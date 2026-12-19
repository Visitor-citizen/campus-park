from datetime import timedelta

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core import User, current_user, get_db
from . import models as m, schemas as s
from .common import (
    add,
    check,
    command,
    company,
    decode_file,
    download,
    file_name,
    notice,
    owned,
    row,
    router,
    state,
)

OPEN = ["待派单", "待接单", "待报价", "待确认", "服务中", "待验收", "整改中"]


def order_for(db, user, identity):
    order = owned(user, row(db, m.Order, identity))
    if user.role == "provider":
        check(
            order.status not in ["待派单", "待接单"] and order.providerUserId == user.id,
            "此订单未派给当前服务商",
            403,
        )
    check(user.role in ["park", "system", "provider", "enterprise"], "无权访问该订单", 403)
    return order


def event(db, order, title, detail):
    add(db, m.OrderEvent, orderId=order.id, title=title, description=detail)
    notice(db, title, detail[:300], "orders", enterpriseId=order.enterpriseId)
    if order.providerUserId:
        notice(db, title, detail[:300], "orders", userId=order.providerUserId)


@command("上架服务", ["park", "provider"], "services")
def publish(db, user, p: s.SaveService):
    fields = p.model_dump()
    provider = (
        (user.profile or {}).get("organizationName") or user.name
        if user.role == "provider"
        else p.provider
    )
    check(provider, "请填写服务机构", 422)
    fields["provider"] = provider
    service = add(db, m.Service, **fields)
    notice(db, "新服务已上架", service.name, "services", targetRole="enterprise")
    return service


@command("提交服务订单", ["enterprise"], "services", "catalog", key="serviceId")
def order_service(db, user, p: s.CreateOrder):
    enterprise = company(user)
    service = row(db, m.Service, p.serviceId)
    state(service, "已上架")
    duplicate = db.scalar(
        select(m.Order.id).where(
            m.Order.enterpriseId == enterprise,
            m.Order.serviceId == service.id,
            m.Order.status.in_(OPEN),
        )
    )
    check(not duplicate, "相同服务已有进行中的订单")
    order = add(
        db,
        m.Order,
        enterpriseId=enterprise,
        serviceId=service.id,
        providerName=service.provider,
        requirement=p.requirement,
        amount=service.price,
    )
    event(db, order, "企业提交服务需求", p.requirement)
    notice(db, "待分派服务订单", service.name, "orders", targetRole="park")
    return order


@command("分派服务商", ["park"], "orders", "orders", states=["待派单", "待接单"])
def dispatch(db, user, p: s.DispatchOrder):
    order = row(db, m.Order, p.id)
    state(order, "待派单", "待接单")
    choices = db.scalars(
        select(User).where(User.role == "provider", User.status == "active").order_by(User.id)
    )
    provider = next(
        (
            u
            for u in choices
            if (
                u.id == p.providerUserId
                if p.providerUserId
                else (u.profile or {}).get("organizationName") == order.providerName
            )
        ),
        None,
    )
    check(provider, "请选择有效的服务商账号", 422)
    order.providerName = (provider.profile or {}).get("organizationName") or provider.name
    order.providerUserId, order.status, order.progress = provider.id, "待报价", 5
    event(db, order, "园区完成派单", order.providerName)
    return order


@command("提交报价", ["provider"], "orders", "orders", states=["待报价"])
def quote(db, user, p: s.SubmitQuote):
    order = order_for(db, user, p.id)
    state(order, "待报价")
    order.amount, order.deliveryDays, order.quoteNote = p.amount, p.deliveryDays, p.quoteNote
    order.quotedAt, order.expectedDeliveryAt = m.utcnow(), m.utcnow() + timedelta(days=p.deliveryDays)
    order.status, order.progress = "待确认", 10
    event(db, order, "服务商提交报价", p.quoteNote)
    return order


@command("确认报价", ["enterprise"], "orders", "orders", states=["待确认"])
def confirm(db, user, p: s.ConfirmQuote):
    order = order_for(db, user, p.id)
    state(order, "待确认")
    order.status, order.progress, order.confirmedAt = "服务中", 20, m.utcnow()
    add(
        db,
        m.Contract,
        enterpriseId=order.enterpriseId,
        title=f"服务订单#{order.id}服务合同",
        type="服务合同",
        amount=order.amount,
        status="履约中",
        endDate=order.expectedDeliveryAt,
    )
    event(db, order, "企业确认报价", "已生成服务合同并进入履约")
    return order


@command("更新交付进度", ["provider"], "orders", "orders", states=["服务中", "整改中"])
def progress(db, user, p: s.UpdateOrderProgress):
    order = order_for(db, user, p.id)
    state(order, "服务中", "整改中")
    check(order.status == "整改中" or p.progress >= order.progress, "交付进度不可回退")
    order.progress = p.progress
    if p.progress == 100:
        order.status, order.deliveryNote, order.revisionNote = "待验收", p.note, None
    event(db, order, "交付进度已更新", p.note)
    return order


@command("要求整改", ["enterprise"], "orders", "orders", states=["待验收"])
def revision(db, user, p: s.RequestOrderRevision):
    order = order_for(db, user, p.id)
    state(order, "待验收")
    order.status, order.progress, order.revisionNote = "整改中", 80, p.note
    event(db, order, "企业提出整改", p.note)
    return order


@command("验收并评价", ["enterprise"], "orders", "orders", states=["待验收"])
def accept(db, user, p: s.AcceptOrder):
    order = order_for(db, user, p.id)
    state(order, "待验收")
    order.status, order.progress = "已完成", 100
    enterprise = row(db, m.Enterprise, order.enterpriseId)
    enterprise.serviceCount += 1
    enterprise.growthScore = min(100, enterprise.growthScore + 2)
    add(db, m.Review, orderId=order.id, enterpriseId=enterprise.id, rating=p.rating, content=p.content)
    contract = db.scalar(
        select(m.Contract)
        .where(
            m.Contract.enterpriseId == enterprise.id, m.Contract.title == f"服务订单#{order.id}服务合同"
        )
        .with_for_update()
    )
    if contract:
        contract.status = "已完成"
    add(
        db,
        m.Bill,
        enterpriseId=enterprise.id,
        title=f"服务订单#{order.id}服务费",
        category="服务费",
        amount=order.amount,
        dueDate=m.utcnow() + timedelta(days=7),
    )
    event(db, order, "企业验收通过", f"评分 {p.rating}/5 · {p.content}")
    return order


@command("订单留言", ["enterprise", "provider", "park"], "orders", "orders", states=OPEN)
def message(db, user, p: s.SendOrderMessage):
    order = order_for(db, user, p.id)
    state(order, *OPEN)
    add(
        db,
        m.OrderMessage,
        orderId=order.id,
        senderUserId=user.id,
        senderRole=user.role,
        content=p.content,
    )
    event(db, order, "新增订单留言", p.content)
    return order


@command("上传订单材料", ["enterprise", "park", "provider"], "orders", "orders", states=OPEN)
def deliver(db, user, p: s.UploadOrderDeliverable):
    order = order_for(db, user, p.id)
    state(order, *OPEN)
    check(not (user.role == "provider" and p.kind == "需求附件"), "请选择阶段材料、补充材料或最终交付")
    data = decode_file(p.contentBase64, 20 * 1024**2)
    item = add(
        db,
        m.Deliverable,
        orderId=order.id,
        uploaderUserId=user.id,
        uploaderRole=user.role,
        title=p.title,
        kind=p.kind,
        note=p.note,
        fileKey="database",
        fileBytes=data,
        fileName=file_name(p.fileName),
        contentType=p.contentType,
        size=len(data),
    )
    event(db, order, "上传订单材料", p.title)
    return item


@router.get("/platform/deliverables/{identity}/file")
def download_deliverable(
    identity: int, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    item = row(db, m.Deliverable, identity)
    order_for(db, user, item.orderId)
    return download(item.fileName, item.fileBytes)


@command("取消订单", ["enterprise", "provider", "park"], "orders", "orders", states=OPEN)
def cancel(db, user, p: s.CancelOrder):
    order = order_for(db, user, p.id)
    allowed = {"enterprise": OPEN[:4], "provider": OPEN[2:4], "park": OPEN}
    state(order, *allowed[user.role])
    order.status = "已取消"
    event(db, order, "订单已取消", p.reason)
    return order
