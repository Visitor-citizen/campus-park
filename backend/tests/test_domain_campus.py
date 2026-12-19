"""Exercise the public HTTP entry points in process, without opening any ports."""

from datetime import datetime, timedelta, timezone
import base64

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import core
from app.domain import models as m, seed
from app.main import app


@pytest.fixture()
def campus(monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", "offline-fixture-password")
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    core.Base.metadata.create_all(engine)
    with Session(engine) as db:
        seed(db)
        db.commit()
    actor = {"name": "enterprise"}

    def user(request: core.Request):
        db = core.get_db(request)
        return db.scalar(select(core.User).where(core.User.username == actor["name"]))

    monkeypatch.setattr(core, "engine", lambda: engine)
    app.dependency_overrides[core.current_user] = user
    with TestClient(app) as client:
        yield client, actor, engine
    app.dependency_overrides.pop(core.current_user)
    engine.dispose()


def post(client, action, **data):
    response = client.post("/api/platform/" + action, json=data)
    assert response.status_code == 200, response.text
    return response.json()


def test_order_delivery_bill_and_invoice(campus):
    client, actor, engine = campus
    data = client.get("/api/workspace").json()
    catalogue = next(x for x in data["catalog"] if x["category"] == "创业辅导")
    oid = post(
        client, "createOrder", serviceId=catalogue["id"], requirement="请提供创业商业模式诊断服务"
    )["id"]
    assert (
        client.post(
            "/api/platform/createOrder",
            json={"serviceId": catalogue["id"], "requirement": "重复下单须拦截"},
        ).status_code
        == 409
    )
    actor["name"] = "park"
    provider = client.get("/api/workspace").json()["providerAccounts"][0]["id"]
    post(client, "dispatchOrder", id=oid, providerUserId=provider)
    actor["name"] = "provider"
    post(client, "submitQuote", id=oid, amount=1280, deliveryDays=3, quoteNote="提交完整的书面诊断报告")
    actor["name"] = "enterprise"
    post(client, "confirmQuote", id=oid)
    actor["name"] = "provider"
    file_id = post(
        client,
        "uploadOrderDeliverable",
        id=oid,
        title="阶段报告",
        kind="阶段材料",
        fileName="交付报告.txt",
        contentBase64=base64.b64encode(b"report").decode(),
    )["id"]
    assert client.get(f"/api/platform/deliverables/{file_id}/file").content == b"report"
    post(client, "updateOrderProgress", id=oid, progress=100, note="完成首版交付")
    actor["name"] = "enterprise"
    post(client, "requestOrderRevision", id=oid, note="补充营业收入测算")
    actor["name"] = "provider"
    post(client, "updateOrderProgress", id=oid, progress=100, note="已补充项目测算")
    actor["name"] = "enterprise"
    post(client, "acceptOrder", id=oid, rating=5, content="材料完整")
    assert (
        client.post(
            "/api/platform/acceptOrder", json={"id": oid, "rating": 5, "content": "重试验收"}
        ).status_code
        == 409
    )
    bill = next(
        b for b in client.get("/api/workspace").json()["bills"] if b["title"] == f"服务订单#{oid}服务费"
    )
    post(client, "registerTransfer", id=bill["id"], reference="TRANSFER-123")
    actor["name"] = "park"
    post(client, "verifyBill", id=bill["id"])
    actor["name"] = "enterprise"
    post(client, "requestInvoice", id=bill["id"])
    actor["name"] = "park"
    post(client, "completeInvoice", id=bill["id"])
    with Session(engine) as db:
        assert db.get(m.Bill, bill["id"]).invoiceStatus == "已开票"
        assert db.scalar(select(func.count()).select_from(m.Review).where(m.Review.orderId == oid)) == 1
        assert db.scalar(select(func.count()).select_from(core.Outbox)) >= 12


def test_roles_scoping_and_bookings(campus):
    client, actor, engine = campus
    assert client.post("/api/platform/switchRole", json={"role": "system"}).status_code == 403
    actor["name"] = "system"
    users = client.get("/api/workspace").json()["users"]
    owner = next(u for u in users if u["username"] == "enterprise")
    post(client, "grantRole", userId=owner["id"], role="university", permission="允许切换")
    actor["name"] = "enterprise"
    assert set(client.get("/api/platform/availableRoles").json()["roles"]) == {
        "enterprise",
        "university",
    }
    post(client, "switchRole", role="university")
    post(client, "switchRole", role="enterprise")
    data = client.get("/api/workspace").json()
    assert len(data["enterprises"]) == 1 and not data["users"]
    space = next(s for s in data["spaces"] if s["type"] == "会议室")
    start = datetime.now(timezone.utc) + timedelta(days=20)
    fields = dict(
        spaceId=space["id"],
        startAt=start.isoformat(),
        endAt=(start + timedelta(hours=1)).isoformat(),
        purpose="离线验证会议",
    )
    booking = post(client, "bookSpace", **fields)["id"]
    assert client.post("/api/platform/bookSpace", json=fields).status_code == 409
    post(client, "cancelBooking", id=booking)
    post(client, "bookSpace", **fields)
    with Session(engine) as db:
        private = db.scalar(
            select(m.Order.id).where(m.Order.enterpriseId != data["enterprises"][0]["id"])
        )
    assert (
        client.post(
            "/api/platform/sendOrderMessage", json={"id": private, "content": "测试"}
        ).status_code
        == 403
    )


def test_entry_to_signed_contract(campus):
    client, actor, engine = campus
    with Session(engine) as db:
        core.ensure_user(db, "new-enterprise", "test-entry-password", "新企业", "enterprise")
        db.commit()
    actor["name"] = "new-enterprise"
    payload = dict(
        enterpriseName="校内孵化测试企业",
        creditCode="ABCDEF123456789012",
        legalPerson="王鹏",
        contact="王鹏",
        phone="13100000001",
        industry="软件技术",
        teamSize=5,
        spaceNeed="共享空间",
        servicePackage="初创服务",
    )
    entry = post(client, "submitEntry", **payload, saveDraft=True)["id"]
    assert post(client, "submitEntry", **payload)["id"] == entry
    actor["name"] = "park"
    post(client, "reviewEntry", id=entry, decision="已通过", comment="材料齐全")
    actor["name"] = "new-enterprise"
    data = client.get("/api/workspace").json()
    assert len(data["enterprises"]) == len(data["bills"]) == len(data["contracts"]) == 1
    post(client, "signContract", id=data["contracts"][0]["id"])
    assert client.get("/api/workspace").json()["contracts"][0]["status"] == "履约中"


def test_activities_policies_and_transfer(campus):
    client, actor, engine = campus
    actor["name"] = "park"
    future = (datetime.now(timezone.utc) + timedelta(days=15)).isoformat()
    act = post(
        client,
        "createActivity",
        title="成果对接交流会",
        type="研讨",
        location="办公楼",
        startsAt=future,
        capacity=1,
        summary="组织入园企业与科研团队洽谈合作",
    )["id"]
    actor["name"] = "enterprise"
    reg = post(client, "registerActivity", activityId=act)["id"]
    assert client.post("/api/platform/registerActivity", json={"activityId": act}).status_code == 409
    actor["name"] = "park"
    post(client, "updateActivityStatus", id=act, status="进行中")
    post(client, "checkInActivity", registrationId=reg)
    policy = post(
        client,
        "savePolicy",
        title="创新研发设备专项",
        level="园区",
        category="研发",
        deadline=future,
        maxAmount=50000,
        summary="鼓励园区企业投入新设备并提升研发能力",
        conditions="具备有效经营资质",
        industries="全行业",
        status="已发布",
    )["id"]
    actor["name"] = "enterprise"
    application = post(
        client, "applyPolicy", policyId=policy, amount=12000, materials="提交研发经费证明"
    )["id"]
    actor["name"] = "park"
    post(client, "reviewPolicy", id=application, status="复审中", result="材料已收悉")
    actor["name"] = "university"
    project = post(
        client,
        "createAchievement",
        title="节能照明控制系统",
        teamName="电气实验室",
        field="节能控制",
        maturity="中试阶段",
        cooperation="联合开发",
        summary="自适应采集照度数据并控制照明输出",
        technicalIndicators="响应时间一秒",
        ipStatus="已申请专利",
    )["id"]
    assert project not in [a["id"] for a in client.get("/api/portal").json()["achievements"]]
    actor["name"] = "park"
    post(client, "reviewAchievement", id=project, status="可转化", score=86)
    actor["name"] = "enterprise"
    coop = post(client, "createCooperation", achievementId=project, message="讨论园区照明节能应用")[
        "id"
    ]
    actor["name"] = "park"
    post(client, "assignCooperation", id=coop, managerName="陈经理")
    actor["name"] = "university"
    for stage in ("合同签订", "中试验证", "产品开发", "产业化", "已完成"):
        post(
            client,
            "advanceCooperation",
            id=coop,
            status=stage,
            amount=55000,
            nextAction="整理本阶段材料",
        )
    with Session(engine) as db:
        assert db.get(m.Project, coop).status == "已完成"


def test_ai_attachment_ownership_and_gateway(campus, monkeypatch):
    client, actor, engine = campus
    attachment = client.post(
        "/api/ai/attachments",
        json={
            "fileName": "需求.txt",
            "contentBase64": base64.b64encode("高校合作需求".encode()).decode(),
        },
    ).json()
    payload = {
        "scene": "需求解析",
        "messages": [{"role": "user", "content": "帮助解析"}],
        "attachmentIds": [attachment["id"]],
    }
    assert client.get(f"/api/ai/attachments/{attachment['id']}/file").content.decode() == "高校合作需求"
    actor["name"] = "provider"
    assert client.get(f"/api/ai/attachments/{attachment['id']}/file").status_code == 404
    assert client.post("/api/ai/chat", json=payload).status_code == 403
    actor["name"] = "enterprise"
    from app.domain import assistant

    captured = []

    def fake_gateway(messages, structured=False):
        captured.append(messages)
        return "参考所附需求，建议安排双方交流。"

    monkeypatch.setattr(assistant, "generate", fake_gateway)
    assert client.post("/api/ai/chat", json=payload).status_code == 200
    assert "高校合作需求" in str(captured)
    assert client.delete("/api/ai/attachments/" + str(attachment["id"])).status_code == 200
    assert client.get("/api/openapi.json").status_code == 200
