import json
import os
from datetime import timedelta
from pathlib import Path

from sqlalchemy import select

from ..core import User, ensure_user
from . import models as m
from .common import add

FIXTURES = (
    m.Enterprise,
    m.Entry,
    m.Space,
    m.Contract,
    m.Service,
    m.Order,
    m.Policy,
    m.Application,
    m.Demand,
    m.Achievement,
    m.Project,
    m.Activity,
    m.Registration,
    m.Booking,
    m.Bill,
    m.Resource,
    m.Config,
    m.Notice,
    m.OrderMessage,
    m.OrderEvent,
)
REFS = {
    "enterpriseId": m.Enterprise,
    "spaceId": m.Space,
    "serviceId": m.Service,
    "orderId": m.Order,
    "policyId": m.Policy,
    "demandId": m.Demand,
    "achievementId": m.Achievement,
    "activityId": m.Activity,
}
NAMES = {
    "park": "园区运营中心",
    "enterprise": "陈明",
    "system": "系统管理员",
    "provider": "技术经理人·林岚",
    "university": "武汉大学智能感知团队",
}


def seed(db):
    password = os.environ["DEMO_PASSWORD"]
    marker = db.scalar(select(m.Config.id).where(m.Config.configKey == "demo.roleExpansion.v2"))
    if marker:
        return
    collision = db.scalar(select(User.username).where(User.username.in_(NAMES)).limit(1))
    if collision:
        raise ValueError(f"同名账号 {collision} 已存在，无法安全初始化演示账号")
    users = {role: ensure_user(db, role, password, name, role) for role, name in NAMES.items()}
    fixture = json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8"))
    ids = {}
    today = m.utcnow()
    for model in FIXTURES:
        ids[model] = []
        for index, row in enumerate(fixture[model.__tablename__]):
            for key, value in row.items():
                if key in REFS and value:
                    row[key] = ids[REFS[key]][value - 1]
                elif isinstance(value, str) and value.startswith("@day:"):
                    _, days, hour = value.split(":")
                    row[key] = (today + timedelta(days=int(days))).replace(
                        hour=int(hour) - 8, minute=0, second=0, microsecond=0
                    )
            if model is m.Entry:
                row["userId"] = None
            if model is m.Order and row["providerName"] == "长江科技金融服务中心":
                row["providerUserId"] = users["provider"].id
            if model is m.Achievement and index in (0, 5, 6, 7):
                row["ownerUserId"] = users["university"].id
            if model is m.OrderMessage:
                row["senderUserId"] = users[row["senderRole"]].id
            ids[model].append(add(db, model, **row).id)
    users["enterprise"].profile = {
        **(users["enterprise"].profile or {}),
        "enterpriseId": ids[m.Enterprise][0],
    }
    users["provider"].profile = {
        **(users["provider"].profile or {}),
        "organizationName": "长江科技金融服务中心",
    }
    add(
        db,
        m.Config,
        configKey="demo.roleExpansion.v2",
        configValue=today.isoformat(),
        description="演示资料初始化时间",
    )
