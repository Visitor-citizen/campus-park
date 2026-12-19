from fastapi import Depends
from sqlalchemy import and_, delete, false, func, or_, select
from sqlalchemy.orm import Session

from ..core import User, current_user, get_db
from . import models as m, schemas as s
from .common import (
    MANAGERS,
    ROLES,
    add,
    check,
    command,
    decode_file,
    download,
    file_name,
    operations,
    public_dict,
    row,
    router,
)


def account(u):
    return dict(
        id=u.id,
        username=u.username,
        name=u.name,
        role=u.role,
        status=u.status,
        organizationName=(u.profile or {}).get("organizationName"),
    )


def audience(user):
    enterprise = (user.profile or {}).get("enterpriseId") if user.role == "enterprise" else None
    return and_(
        or_(m.Notice.userId == user.id, m.Notice.userId.is_(None)),
        or_(m.Notice.targetRole == user.role, m.Notice.targetRole.is_(None)),
        or_(m.Notice.enterpriseId == enterprise, m.Notice.enterpriseId.is_(None)),
        or_(
            m.Notice.targetRole.is_not(None),
            m.Notice.userId.is_not(None),
            m.Notice.enterpriseId.is_not(None),
        ),
    )


def resource_scope(user):
    if user.role in MANAGERS:
        return True
    return (
        m.Resource.scope.in_(["公开", "入驻企业"])
        if user.role == "enterprise" and (user.profile or {}).get("enterpriseId")
        else m.Resource.scope == "公开"
    )


def select_rows(db, model, condition=True, limit=None):
    query = select(model).where(condition).order_by(model.id.desc())
    if limit:
        query = query.limit(limit)
    return [public_dict(r) for r in db.scalars(query)]


@router.get("/portal")
def portal(db: Session = Depends(get_db)):
    catalogue = select_rows(db, m.Service, m.Service.status == "已上架")
    achievements = select_rows(db, m.Achievement, m.Achievement.status == "可转化")
    demands = select_rows(db, m.Demand, m.Demand.status != "已解决")
    policies = select_rows(db, m.Policy, m.Policy.status == "已发布")
    activities = sorted(
        select_rows(db, m.Activity, m.Activity.status == "报名中"), key=lambda a: a["startsAt"]
    )
    count = db.scalar(select(func.count()).select_from(m.Application))
    passed = db.scalar(
        select(func.count()).select_from(m.Application).where(m.Application.status == "已通过")
    )
    return dict(
        catalog=catalogue,
        achievements=achievements,
        demands=demands,
        policies=policies,
        activities=activities,
        incubating=db.scalar(
            select(func.count()).select_from(m.Enterprise).where(m.Enterprise.status == "在孵")
        ),
        transferable=len(achievements),
        transactionAmount=db.scalar(
            select(func.sum(m.Project.amount)).where(m.Project.status != "待撮合")
        )
        or 0,
        policySuccessRate=round(100 * passed / count) if count else 0,
    )


@router.get("/workspace")
def workspace(db: Session = Depends(get_db), user: User = Depends(current_user)):
    privileged, role = user.role in MANAGERS, user.role
    eid = (user.profile or {}).get("enterpriseId") if role == "enterprise" else None

    def own(model):
        return True if privileged else model.enterpriseId == eid if eid else false()

    orders = own(m.Order)
    if role == "provider":
        orders = and_(m.Order.providerUserId == user.id, m.Order.status.not_in(["待派单", "待接单"]))
    order_ids = select(m.Order.id).where(orders)
    project_filter = own(m.Project)
    if role == "provider":
        project_filter = True
    if role == "university":
        project_filter = m.Project.achievementId.in_(
            select(m.Achievement.id).where(m.Achievement.ownerUserId == user.id)
        )

    scopes = {
        "enterprises": (m.Enterprise, True if privileged else m.Enterprise.id == eid),
        "entries": (m.Entry, True if privileged else m.Entry.userId == user.id),
        "catalog": (m.Service, m.Service.status == "已上架"),
        "spaces": (m.Space, True),
        "contracts": (m.Contract, own(m.Contract)),
        "bookings": (m.Booking, own(m.Booking)),
        "orders": (m.Order, orders),
        "orderEvents": (m.OrderEvent, m.OrderEvent.orderId.in_(order_ids)),
        "orderMessages": (m.OrderMessage, m.OrderMessage.orderId.in_(order_ids)),
        "deliverables": (m.Deliverable, m.Deliverable.orderId.in_(order_ids)),
        "reviews": (m.Review, m.Review.orderId.in_(order_ids)),
        "demands": (m.Demand, own(m.Demand) if role == "enterprise" else True),
        "achievements": (
            m.Achievement,
            True
            if privileged
            else or_(m.Achievement.status == "可转化", m.Achievement.ownerUserId == user.id),
        ),
        "cooperations": (m.Project, project_filter),
        "policies": (m.Policy, True if privileged else m.Policy.status == "已发布"),
        "policyApplications": (m.Application, own(m.Application)),
        "activities": (m.Activity, True),
        "registrations": (m.Registration, own(m.Registration)),
        "bills": (m.Bill, own(m.Bill)),
        "resources": (m.Resource, resource_scope(user)),
    }
    result = {key: select_rows(db, model, where) for key, (model, where) in scopes.items()}
    notices = select_rows(db, m.Notice, audience(user), 60)
    read_ids = set(db.scalars(select(m.NoticeRead.noticeId).where(m.NoticeRead.userId == user.id)))
    for item in notices:
        item["isRead"] = item["id"] in read_ids
    result.update(
        currentUser=account(user),
        availableRoles=granted_roles(db, user),
        notifications=notices,
        auditLogs=select_rows(
            db, m.Audit, True if role == "system" else m.Audit.userId == user.id, 100
        ),
        configs=select_rows(db, m.Config) if role == "system" else [],
        aiLogs=select_rows(db, m.AILog, True, 30) if role == "system" else [],
        users=[account(u) for u in db.scalars(select(User).order_by(User.id))]
        if role == "system"
        else [],
        providerAccounts=[
            account(u)
            for u in db.scalars(select(User).where(User.role == "provider", User.status == "active"))
        ]
        if privileged
        else [],
        operations=[op for op in operations if role in op["roles"]],
    )
    return result


@router.post("/platform/markNotificationsRead")
def mark_read(db: Session = Depends(get_db), user: User = Depends(current_user)):
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    unread = db.scalars(
        select(m.Notice.id)
        .where(
            audience(user),
            m.Notice.id.not_in(select(m.NoticeRead.noticeId).where(m.NoticeRead.userId == user.id)),
        )
        .limit(60)
    )
    db.add_all([m.NoticeRead(noticeId=i, userId=user.id) for i in unread])
    return {"ok": True}


@command("上传公共资源", ["park", "system"], "resources")
def resource(db, user, p: s.UploadResource):
    fields = p.model_dump(exclude={"contentType", "contentBase64", "fileName"})
    return add(
        db,
        m.Resource,
        fileName=file_name(p.fileName),
        fileKey="database",
        fileBytes=decode_file(p.contentBase64, 10 * 1024**2),
        **fields,
    )


@router.get("/platform/resources/{identity}/file")
def resource_file(identity: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.scalar(
        select(m.Resource).where(m.Resource.id == identity, resource_scope(user)).with_for_update()
    )
    check(item, "资源不存在或无权下载", 404)
    item.downloads += 1
    return download(
        item.fileName or item.title + ".txt", item.fileBytes or (item.content or "").encode()
    )


@command("保存系统配置", ["system"], "admin")
def config(db, user, p: s.UpdateConfig):
    item = db.scalar(select(m.Config).where(m.Config.configKey == p.key).with_for_update())
    if item:
        item.configValue, item.description = p.value, p.description
        return item
    return add(db, m.Config, configKey=p.key, configValue=p.value, description=p.description)


@command("分配账号角色", ["system"], "admin", "users", key="userId")
def update_role(db, user, p: s.UpdateUserRole):
    check(user.id != p.userId, "请通过其他管理员修改自己的角色")
    target = row(db, User, p.userId)
    db.execute(delete(m.RoleGrant).where(m.RoleGrant.userId == target.id))
    target.role = p.activeRole
    return target


def granted_roles(db, user):
    return sorted(
        {user.role, *db.scalars(select(m.RoleGrant.role).where(m.RoleGrant.userId == user.id))}
    )


@router.get("/platform/availableRoles")
def available_roles(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return {"roles": granted_roles(db, user)}


@command("管理切换权限", ["system"], "admin", "users", key="userId")
def grant_role(db, user, p: s.GrantRole):
    target = row(db, User, p.userId)
    check(target.id != user.id, "请由另一位系统管理员调整本账号的授权", 403)
    grant = db.get(m.RoleGrant, (target.id, p.role))
    if p.permission == "允许切换":
        if not grant:
            add(db, m.RoleGrant, userId=target.id, role=p.role)
    else:
        check(p.role != target.role, "请先分配其他当前角色再撤销此权限")
        if grant:
            db.delete(grant)
    return target


@router.post("/platform/switchRole")
def switch_role(p: s.SwitchRole, db: Session = Depends(get_db), user: User = Depends(current_user)):
    row(db, User, user.id)
    check(p.role in granted_roles(db, user), "该身份尚未获管理员授权", 403)
    if user.role != p.role:
        if not db.get(m.RoleGrant, (user.id, user.role)):
            add(db, m.RoleGrant, userId=user.id, role=user.role)
        user.role = p.role
        add(
            db,
            m.Audit,
            userId=user.id,
            role=p.role,
            module="权限与身份",
            action="切换工作台",
            detail=p.role,
        )
    return {"ok": True, "role": user.role}
