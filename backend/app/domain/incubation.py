from datetime import timedelta

from sqlalchemy import select

from ..core import User
from . import models as m, schemas as s
from .common import add, change, check, command, company, date_utc, notice, owned, row, state


@command("提交入驻申请", ["enterprise"], "entries")
def submit_entry(db, user, p: s.SubmitEntry):
    check(not (user.profile or {}).get("enterpriseId"), "该账号已经关联企业")
    current = db.scalar(
        select(m.Entry)
        .where(m.Entry.userId == user.id, m.Entry.status.in_(["待初审", "待核查", "草稿", "待补正"]))
        .with_for_update()
    )
    if current:
        state(current, "草稿", "待补正")
    fields = {**p.model_dump(exclude={"saveDraft"}), "status": "草稿" if p.saveDraft else "待初审"}
    entry = change(current, fields) if current else add(db, m.Entry, userId=user.id, **fields)
    if not p.saveDraft:
        notice(db, "新的入驻申请", p.enterpriseName, "entries", targetRole="park")
    return entry


@command("审核入驻", ["park"], "entries", "entries", states=["待初审", "待核查"])
def review_entry(db, user, p: s.ReviewEntry):
    entry = row(db, m.Entry, p.id)
    state(entry, "待初审", "待核查")
    if p.decision == "已通过":
        check(
            not db.scalar(select(m.Enterprise.id).where(m.Enterprise.creditCode == entry.creditCode)),
            "企业档案已存在",
        )
        fields = {
            k: getattr(entry, k)
            for k in ["creditCode", "legalPerson", "contact", "phone", "industry", "teamSize"]
        }
        enterprise = add(
            db,
            m.Enterprise,
            name=entry.enterpriseName,
            profileCompleteness=78,
            growthScore=62,
            **fields,
        )
        if entry.userId:
            account = row(db, User, entry.userId)
            check(not (account.profile or {}).get("enterpriseId"), "申请人已关联其他企业")
            account.profile = {**(account.profile or {}), "enterpriseId": enterprise.id}
        space = db.scalar(
            select(m.Space)
            .where(
                m.Space.status == "空闲",
                m.Space.type == ("独立办公室" if entry.teamSize > 8 else "共享工位"),
            )
            .order_by(m.Space.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if space:
            space.status, space.enterpriseId = "已预定", enterprise.id
            add(
                db,
                m.Contract,
                enterpriseId=enterprise.id,
                spaceId=space.id,
                title=f"{space.building}-{space.room}空间租赁合同",
                type="空间租赁",
                amount=space.rent * 12,
                status="待签署",
            )
        add(
            db,
            m.Bill,
            enterpriseId=enterprise.id,
            title="首月物业服务费",
            category="物业费",
            amount=max(300, entry.teamSize * 80),
            dueDate=m.utcnow() + timedelta(days=14),
        )
    entry.status, entry.reviewerComment = p.decision, p.comment
    if entry.userId:
        notice(db, "入驻申请" + p.decision, p.comment, "space", userId=entry.userId)
    return entry


@command("签署合同", ["enterprise"], "space", "contracts", states=["待签署"])
def sign_contract(db, user, p: s.SignContract):
    contract = owned(user, row(db, m.Contract, p.id))
    state(contract, "待签署")
    contract.status = "履约中"
    if contract.spaceId:
        row(db, m.Space, contract.spaceId).status = "已入驻"
    notice(db, "空间合同已签署", contract.title, "space", targetRole="park")
    return contract


@command("预约空间", ["enterprise"], "space", "spaces", key="spaceId", states=["空闲"])
def book_space(db, user, p: s.BookSpace):
    space = row(db, m.Space, p.spaceId)
    check(space.type in ["路演厅", "会议室", "共享工位"] and space.status == "空闲", "该空间暂不可预约")
    start, end = date_utc(p.startAt), date_utc(p.endAt)
    check(m.utcnow() < start < end, "请选择有效的未来时段", 422)
    overlap = db.scalar(
        select(m.Booking.id).where(
            m.Booking.spaceId == space.id,
            m.Booking.status == "已确认",
            m.Booking.startAt < end,
            m.Booking.endAt > start,
        )
    )
    check(not overlap, "该时段已有预约")
    return add(
        db,
        m.Booking,
        enterpriseId=company(user),
        spaceId=space.id,
        purpose=p.purpose,
        startAt=start,
        endAt=end,
    )


@command("取消预约", ["enterprise", "park"], "space", "bookings", states=["已确认"])
def cancel_booking(db, user, p: s.CancelBooking):
    booking = owned(user, row(db, m.Booking, p.id))
    state(booking, "已确认")
    booking.status = "已取消"
    return booking


@command("维护成长档案", ["enterprise"], "growth")
def update_enterprise(db, user, p: s.UpdateEnterprise):
    enterprise = row(db, m.Enterprise, company(user))
    change(enterprise, p.model_dump())
    enterprise.profileCompleteness = min(100, max(70, enterprise.profileCompleteness) + 5)
    notice(db, "企业档案已更新", enterprise.name, "growth", targetRole="park")
    return enterprise


@command("评估孵化阶段", ["park"], "growth", "enterprises")
def evaluate(db, user, p: s.EvaluateEnterprise):
    enterprise = row(db, m.Enterprise, p.id)
    score = min(
        100,
        round(
            enterprise.growthScore * 0.55
            + enterprise.profileCompleteness * 0.2
            + min(20, enterprise.ipCount * 2)
            + min(15, enterprise.serviceCount * 3)
        ),
    )
    stages = ["萌芽期", "初创期", "成长期", "成熟期", "已毕业"]
    if score >= 60:
        enterprise.stage = stages[min(4, stages.index(enterprise.stage) + 1)]
        enterprise.growthScore = score
        if enterprise.stage == "已毕业":
            enterprise.status = "已毕业"
    notice(
        db,
        "孵化阶段评估完成",
        f"综合评分 {score} · {enterprise.stage}",
        "growth",
        enterpriseId=enterprise.id,
    )
    return enterprise


@command("登记转账", ["enterprise"], "bills", "bills", states=["待支付"])
def transfer(db, user, p: s.RegisterTransfer):
    bill = owned(user, row(db, m.Bill, p.id))
    state(bill, "待支付")
    bill.status, bill.paymentReference = "待核销", p.reference
    return bill


@command("核销账单", ["park"], "bills", "bills", states=["待核销"])
def verify_bill(db, user, p: s.VerifyBill):
    bill = row(db, m.Bill, p.id)
    state(bill, "待核销")
    bill.status, bill.paidAt = "已支付", m.utcnow()
    notice(db, "账单已核销", bill.title, "bills", enterpriseId=bill.enterpriseId)
    return bill


@command("申请发票", ["enterprise"], "bills", "bills", states=["已支付"])
def request_invoice(db, user, p: s.RequestInvoice):
    bill = owned(user, row(db, m.Bill, p.id))
    state(bill, "已支付")
    check(bill.invoiceStatus == "未申请", "已存在开票记录")
    bill.invoiceStatus = "开票中"
    return bill


@command("确认开票", ["park"], "bills", "bills", states=["已支付"])
def complete_invoice(db, user, p: s.CompleteInvoice):
    bill = row(db, m.Bill, p.id)
    state(bill, "已支付")
    check(bill.invoiceStatus == "开票中", "企业尚未申请开票")
    bill.invoiceStatus = "已开票"
    notice(db, "开票完成", bill.title, "bills", enterpriseId=bill.enterpriseId)
    return bill
