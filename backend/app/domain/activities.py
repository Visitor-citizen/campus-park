from sqlalchemy import select

from . import models as m, schemas as s
from .common import add, check, command, company, date_utc, notice, owned, row, state


@command("发布活动", ["park"], "activities")
def create(db, user, p: s.CreateActivity):
    starts = date_utc(p.startsAt)
    check(starts > m.utcnow(), "活动开始时间应晚于当前时间", 422)
    return add(db, m.Activity, **{**p.model_dump(), "startsAt": starts})


@command("调整活动状态", ["park"], "activities", "activities", states=["报名中", "进行中"])
def update(db, user, p: s.UpdateActivityStatus):
    activity = row(db, m.Activity, p.id)
    valid = {"报名中": ["进行中", "已取消"], "进行中": ["已结束", "已取消"]}
    check(p.status in valid.get(activity.status, []), "无法切换至该状态")
    activity.status = p.status
    notice(db, "活动" + p.status, activity.title, "activities", targetRole="enterprise")
    return activity


@command("企业报名", ["enterprise"], "activities", "activities", key="activityId", states=["报名中"])
def register(db, user, p: s.RegisterActivity):
    activity = row(db, m.Activity, p.activityId)
    state(activity, "报名中")
    check(activity.registeredCount < activity.capacity, "活动名额已满")
    eid = company(user)
    item = db.scalar(
        select(m.Registration)
        .where(m.Registration.enterpriseId == eid, m.Registration.activityId == activity.id)
        .with_for_update()
    )
    if item:
        state(item, "已取消")
        item.status = "已报名"
    else:
        item = add(db, m.Registration, activityId=activity.id, enterpriseId=eid)
    activity.registeredCount += 1
    return item


@command("取消报名", ["enterprise"], "activities", "registrations", states=["已报名"])
def cancel(db, user, p: s.CancelRegistration):
    item = db.get(m.Registration, p.id)
    check(item, "报名记录不存在", 404)
    activity = row(db, m.Activity, item.activityId)
    item = owned(user, row(db, m.Registration, p.id))
    state(item, "已报名")
    item.status = "已取消"
    activity.registeredCount = max(0, activity.registeredCount - 1)
    return item


@command("确认签到", ["park"], "activities", "registrations", key="registrationId", states=["已报名"])
def check_in(db, user, p: s.CheckInActivity):
    item = row(db, m.Registration, p.registrationId)
    state(item, "已报名")
    state(row(db, m.Activity, item.activityId), "进行中")
    item.status = "已签到"
    return item
