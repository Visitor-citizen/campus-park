from sqlalchemy import select

from . import models as m, schemas as s
from .common import add, change, check, command, company, date_utc, notice, owned, row, state

STAGES = ["待撮合", "洽谈中", "合同签订", "中试验证", "产品开发", "产业化", "已完成"]


def milestones(status):
    names = ["合作立项", "合同签订", "中试验证", "产品开发", "产业化"]
    return [{"name": name, "done": i < max(1, STAGES.index(status))} for i, name in enumerate(names)]


@command("维护政策", ["park", "system"], "policies")
def save_policy(db, user, p: s.SavePolicy):
    fields = {**p.model_dump(exclude={"id"}), "deadline": date_utc(p.deadline)}
    policy = change(row(db, m.Policy, p.id), fields) if p.id else add(db, m.Policy, **fields)
    if p.status == "已发布":
        notice(db, "政策已发布", p.title, "policies", targetRole="enterprise")
    return policy


@command("申请政策资助", ["enterprise"], "policies", "policies", key="policyId", states=["已发布"])
def apply(db, user, p: s.ApplyPolicy):
    enterprise = company(user)
    policy = row(db, m.Policy, p.policyId)
    check(policy.status == "已发布" and policy.deadline >= m.utcnow(), "政策不在申报期")
    check(p.amount <= policy.maxAmount, "申报金额超过支持上限", 422)
    prior = db.scalar(
        select(m.Application.id).where(
            m.Application.policyId == p.policyId, m.Application.enterpriseId == enterprise
        )
    )
    check(not prior, "已提交过该政策申报")
    notice(db, "新的政策申报", policy.title, "policies", targetRole="park")
    return add(db, m.Application, enterpriseId=enterprise, **p.model_dump())


@command(
    "审核政策申报", ["park"], "policies", "policyApplications", states=["待初审", "复审中", "公示中"]
)
def review_policy(db, user, p: s.ReviewPolicy):
    application = row(db, m.Application, p.id)
    state(application, "待初审", "复审中", "公示中")
    application.status, application.result = p.status, p.result
    notice(db, "申报进度更新", p.result, "policies", enterpriseId=application.enterpriseId)
    return application


@command("发布技术需求", ["enterprise"], "demands")
def demand(db, user, p: s.CreateDemand):
    fields = {**p.model_dump(), "deadline": date_utc(p.deadline)}
    check(fields["deadline"] > m.utcnow(), "截止时间应晚于当前时间", 422)
    return add(db, m.Demand, enterpriseId=company(user), **fields)


@command("提交科研成果", ["university", "park"], "achievements")
def achievement(db, user, p: s.CreateAchievement):
    notice(db, "新成果待审核", p.title, "achievements", targetRole="park")
    return add(db, m.Achievement, ownerUserId=user.id, status="待审核", **p.model_dump())


@command("审核成果", ["park"], "achievements", "achievements")
def review_achievement(db, user, p: s.ReviewAchievement):
    item = row(db, m.Achievement, p.id)
    item.status, item.score = p.status, p.score
    if item.ownerUserId:
        notice(
            db, "成果审核结果", f"{item.title} · {p.status}", "achievements", userId=item.ownerUserId
        )
    return item


@command(
    "发起合作意向",
    ["enterprise"],
    "achievements",
    "achievements",
    key="achievementId",
    states=["可转化"],
)
def cooperate(db, user, p: s.CreateCooperation):
    enterprise = company(user)
    achievement = row(db, m.Achievement, p.achievementId)
    state(achievement, "可转化")
    if p.demandId:
        owned(user, row(db, m.Demand, p.demandId))
    prior = db.scalar(
        select(m.Project.id).where(
            m.Project.enterpriseId == enterprise, m.Project.achievementId == p.achievementId
        )
    )
    check(not prior, "已对该成果发起过合作意向")
    achievement.views += 1
    notice(db, "合作意向待撮合", achievement.title, "projects", targetRole="park")
    if achievement.ownerUserId:
        notice(db, "收到企业合作意向", achievement.title, "projects", userId=achievement.ownerUserId)
    return add(
        db, m.Project, enterpriseId=enterprise, milestones=milestones("待撮合"), **p.model_dump()
    )


@command("指派技术经理人", ["park", "provider"], "projects", "cooperations", states=["待撮合"])
def assign(db, user, p: s.AssignCooperation):
    project = row(db, m.Project, p.id)
    state(project, "待撮合")
    project.managerName, project.status, project.nextAction = (
        p.managerName,
        "洽谈中",
        "组织双方尽调与洽谈",
    )
    if project.demandId:
        row(db, m.Demand, project.demandId).status = "对接中"
    notice(db, "合作项目已指派", p.managerName, "projects", enterpriseId=project.enterpriseId)
    return project


@command(
    "更新转化里程碑",
    ["park", "provider", "university"],
    "projects",
    "cooperations",
    states=STAGES[1:-1],
)
def advance(db, user, p: s.AdvanceCooperation):
    project = row(db, m.Project, p.id)
    state(project, *STAGES[1:-1])
    if user.role == "university":
        check(
            row(db, m.Achievement, project.achievementId).ownerUserId == user.id,
            "无权更新其他团队的合作",
            403,
        )
    check(STAGES.index(p.status) - STAGES.index(project.status) in (0, 1), "请按顺序推进里程碑")
    if p.status == "合同签订" and project.status != p.status:
        add(
            db,
            m.Contract,
            enterpriseId=project.enterpriseId,
            title=f"成果转化项目#{project.id}技术交易合同",
            type="技术交易",
            status="履约中",
            amount=p.amount,
        )
    if p.status == "已完成" and project.demandId:
        row(db, m.Demand, project.demandId).status = "已解决"
    project.status, project.milestones, project.amount, project.nextAction = (
        p.status,
        milestones(p.status),
        p.amount,
        p.nextAction,
    )
    notice(db, "转化项目进入" + p.status, p.nextAction, "projects", enterpriseId=project.enterpriseId)
    return project
