"""Relational park business tables. Local datetimes are normalized to UTC on input."""

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import deferred

from ..core import Base


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Enterprise(Base):
    __tablename__ = "enterprises"

    id = Column(Integer, primary_key=True)
    name = Column(String(160), nullable=False)
    creditCode = Column(String(32), nullable=False, unique=True)
    legalPerson = Column(String(60), nullable=False)
    contact = Column(String(60), nullable=False)
    phone = Column(String(30), nullable=False)
    industry = Column(String(80), nullable=False)
    stage = Column(String(40), nullable=False, default="初创期")
    status = Column(String(40), nullable=False, default="在孵")
    teamSize = Column(Integer, nullable=False, default=1)
    profileCompleteness = Column(Integer, nullable=False, default=60)
    growthScore = Column(Integer, nullable=False, default=60)
    ipCount = Column(Integer, nullable=False, default=0)
    serviceCount = Column(Integer, nullable=False, default=0)
    financingRound = Column(String(40), nullable=False, default="未融资")
    annualRevenue = Column(Integer, nullable=False, default=0)
    createdAt = Column(DateTime, nullable=False, default=utcnow)
    updatedAt = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class Entry(Base):
    __tablename__ = "entryApplications"

    id = Column(Integer, primary_key=True)
    userId = Column(Integer, ForeignKey("users.id"), index=True)
    enterpriseName = Column(String(160), nullable=False)
    creditCode = Column(String(32), nullable=False)
    legalPerson = Column(String(60), nullable=False)
    contact = Column(String(60), nullable=False)
    phone = Column(String(30), nullable=False)
    industry = Column(String(80), nullable=False)
    teamSize = Column(Integer, nullable=False)
    spaceNeed = Column(String(255), nullable=False)
    servicePackage = Column(String(80), nullable=False)
    status = Column(String(40), nullable=False, default="待初审")
    reviewerComment = Column(Text)
    createdAt = Column(DateTime, nullable=False, default=utcnow)
    updatedAt = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class Space(Base):
    __tablename__ = "spaces"

    id = Column(Integer, primary_key=True)
    building = Column(String(30), nullable=False)
    floor = Column(String(20), nullable=False)
    room = Column(String(30), nullable=False)
    type = Column(String(40), nullable=False)
    area = Column(Integer, nullable=False, default=0)
    capacity = Column(Integer, nullable=False, default=1)
    rent = Column(Integer, nullable=False, default=0)
    status = Column(String(40), nullable=False, default="空闲")
    enterpriseId = Column(Integer, ForeignKey("enterprises.id"), index=True)
    orientation = Column(String(20), nullable=False, default="南向")


class Contract(Base):
    __tablename__ = "contracts"

    id = Column(Integer, primary_key=True)
    enterpriseId = Column(Integer, ForeignKey("enterprises.id"), index=True, nullable=False)
    spaceId = Column(Integer, ForeignKey("spaces.id"), index=True)
    title = Column(String(160), nullable=False)
    type = Column(String(40), nullable=False)
    amount = Column(Integer, nullable=False, default=0)
    status = Column(String(40), nullable=False, default="待签署")
    endDate = Column(DateTime)
    createdAt = Column(DateTime, nullable=False, default=utcnow)


class Service(Base):
    __tablename__ = "serviceCatalog"

    id = Column(Integer, primary_key=True)
    category = Column(String(40), nullable=False)
    name = Column(String(120), nullable=False)
    description = Column(Text, nullable=False)
    provider = Column(String(100), nullable=False)
    price = Column(Integer, nullable=False)
    duration = Column(String(40), nullable=False)
    stages = Column(String(120), nullable=False, default="全阶段")
    status = Column(String(40), nullable=False, default="已上架")


class Order(Base):
    __tablename__ = "serviceOrders"

    id = Column(Integer, primary_key=True)
    enterpriseId = Column(Integer, ForeignKey("enterprises.id"), index=True, nullable=False)
    serviceId = Column(Integer, ForeignKey("serviceCatalog.id"), index=True, nullable=False)
    providerName = Column(String(100), nullable=False)
    requirement = Column(Text, nullable=False)
    status = Column(String(40), nullable=False, default="待派单")
    progress = Column(Integer, nullable=False, default=0)
    amount = Column(Integer, nullable=False)
    providerUserId = Column(Integer, ForeignKey("users.id"), index=True)
    quoteNote = Column(Text)
    deliveryDays = Column(Integer)
    expectedDeliveryAt = Column(DateTime)
    deliveryNote = Column(Text)
    revisionNote = Column(Text)
    quotedAt = Column(DateTime)
    confirmedAt = Column(DateTime)
    createdAt = Column(DateTime, nullable=False, default=utcnow)
    updatedAt = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class OrderEvent(Base):
    __tablename__ = "orderEvents"

    id = Column(Integer, primary_key=True)
    orderId = Column(Integer, ForeignKey("serviceOrders.id"), index=True, nullable=False)
    title = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    createdAt = Column(DateTime, nullable=False, default=utcnow)


class OrderMessage(Base):
    __tablename__ = "orderMessages"

    id = Column(Integer, primary_key=True)
    orderId = Column(Integer, ForeignKey("serviceOrders.id"), index=True, nullable=False)
    senderUserId = Column(Integer, ForeignKey("users.id"), index=True)
    senderRole = Column(String(40), nullable=False)
    content = Column(Text, nullable=False)
    createdAt = Column(DateTime, nullable=False, default=utcnow)


class Deliverable(Base):
    __tablename__ = "orderDeliverables"

    id = Column(Integer, primary_key=True)
    orderId = Column(Integer, ForeignKey("serviceOrders.id"), index=True, nullable=False)
    uploaderUserId = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    uploaderRole = Column(String(40), nullable=False)
    title = Column(String(160), nullable=False)
    fileKey = Column(String(512), nullable=False)
    fileName = Column(String(255), nullable=False)
    contentType = Column(String(120))
    size = Column(Integer, nullable=False)
    kind = Column(String(40), nullable=False, default="阶段材料")
    note = Column(Text)
    createdAt = Column(DateTime, nullable=False, default=utcnow)
    fileBytes = deferred(Column(LargeBinary))


class AIAttachment(Base):
    __tablename__ = "aiAttachments"

    id = Column(Integer, primary_key=True)
    userId = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    fileKey = Column(String(512), nullable=False)
    fileName = Column(String(255), nullable=False)
    contentType = Column(String(120), nullable=False)
    size = Column(Integer, nullable=False)
    textContent = Column(Text)
    parseStatus = Column(String(40), nullable=False)
    createdAt = Column(DateTime, nullable=False, default=utcnow)
    fileBytes = deferred(Column(LargeBinary))


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True)
    orderId = Column(Integer, ForeignKey("serviceOrders.id"), index=True, nullable=False, unique=True)
    enterpriseId = Column(Integer, ForeignKey("enterprises.id"), index=True, nullable=False)
    rating = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    createdAt = Column(DateTime, nullable=False, default=utcnow)


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True)
    enterpriseId = Column(Integer, ForeignKey("enterprises.id"), index=True, nullable=False)
    spaceId = Column(Integer, ForeignKey("spaces.id"), index=True, nullable=False)
    purpose = Column(String(160), nullable=False)
    startAt = Column(DateTime, nullable=False)
    endAt = Column(DateTime, nullable=False)
    status = Column(String(40), nullable=False, default="已确认")
    createdAt = Column(DateTime, nullable=False, default=utcnow)


class Policy(Base):
    __tablename__ = "policies"

    id = Column(Integer, primary_key=True)
    title = Column(String(180), nullable=False)
    level = Column(String(40), nullable=False)
    category = Column(String(60), nullable=False)
    deadline = Column(DateTime, nullable=False)
    maxAmount = Column(Integer, nullable=False)
    summary = Column(Text, nullable=False)
    conditions = Column(Text, nullable=False)
    industries = Column(String(180), nullable=False, default="全行业")
    status = Column(String(40), nullable=False, default="已发布")
    createdAt = Column(DateTime, nullable=False, default=utcnow)


class Application(Base):
    __tablename__ = "policyApplications"

    __table_args__ = (UniqueConstraint("enterpriseId", "policyId"),)
    id = Column(Integer, primary_key=True)
    policyId = Column(Integer, ForeignKey("policies.id"), index=True, nullable=False)
    enterpriseId = Column(Integer, ForeignKey("enterprises.id"), index=True, nullable=False)
    amount = Column(Integer, nullable=False)
    materials = Column(Text, nullable=False)
    status = Column(String(40), nullable=False, default="待初审")
    result = Column(Text)
    createdAt = Column(DateTime, nullable=False, default=utcnow)
    updatedAt = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class Demand(Base):
    __tablename__ = "techDemands"

    id = Column(Integer, primary_key=True)
    enterpriseId = Column(Integer, ForeignKey("enterprises.id"), index=True, nullable=False)
    title = Column(String(180), nullable=False)
    field = Column(String(80), nullable=False)
    description = Column(Text, nullable=False)
    budget = Column(Integer, nullable=False)
    deadline = Column(DateTime, nullable=False)
    tags = Column(String(255), nullable=False)
    status = Column(String(40), nullable=False, default="征集中")
    createdAt = Column(DateTime, nullable=False, default=utcnow)


class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True)
    ownerUserId = Column(Integer, ForeignKey("users.id"), index=True)
    teamName = Column(String(140), nullable=False)
    title = Column(String(180), nullable=False)
    field = Column(String(80), nullable=False)
    maturity = Column(String(40), nullable=False)
    cooperation = Column(String(60), nullable=False)
    summary = Column(Text, nullable=False)
    technicalIndicators = Column(Text, nullable=False)
    ipStatus = Column(String(120), nullable=False)
    status = Column(String(40), nullable=False, default="可转化")
    score = Column(Integer, nullable=False, default=75)
    views = Column(Integer, nullable=False, default=0)
    createdAt = Column(DateTime, nullable=False, default=utcnow)


class Project(Base):
    __tablename__ = "cooperations"

    __table_args__ = (UniqueConstraint("enterpriseId", "achievementId"),)
    id = Column(Integer, primary_key=True)
    achievementId = Column(Integer, ForeignKey("achievements.id"), index=True, nullable=False)
    demandId = Column(Integer, ForeignKey("techDemands.id"), index=True)
    enterpriseId = Column(Integer, ForeignKey("enterprises.id"), index=True, nullable=False)
    managerName = Column(String(60), nullable=False, default="待指派")
    message = Column(Text, nullable=False)
    status = Column(String(40), nullable=False, default="待撮合")
    amount = Column(Integer, nullable=False, default=0)
    nextAction = Column(String(180), nullable=False, default="等待园区指派技术经理人")
    milestones = Column(JSON, nullable=False)
    createdAt = Column(DateTime, nullable=False, default=utcnow)
    updatedAt = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class Activity(Base):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True)
    title = Column(String(180), nullable=False)
    type = Column(String(40), nullable=False)
    location = Column(String(120), nullable=False)
    startsAt = Column(DateTime, nullable=False)
    capacity = Column(Integer, nullable=False)
    registeredCount = Column(Integer, nullable=False, default=0)
    status = Column(String(40), nullable=False, default="报名中")
    summary = Column(Text, nullable=False)


class Registration(Base):
    __tablename__ = "registrations"

    __table_args__ = (UniqueConstraint("enterpriseId", "activityId"),)
    id = Column(Integer, primary_key=True)
    activityId = Column(Integer, ForeignKey("activities.id"), index=True, nullable=False)
    enterpriseId = Column(Integer, ForeignKey("enterprises.id"), index=True, nullable=False)
    status = Column(String(40), nullable=False, default="已报名")
    createdAt = Column(DateTime, nullable=False, default=utcnow)


class Bill(Base):
    __tablename__ = "bills"

    id = Column(Integer, primary_key=True)
    enterpriseId = Column(Integer, ForeignKey("enterprises.id"), index=True, nullable=False)
    title = Column(String(140), nullable=False)
    category = Column(String(40), nullable=False)
    amount = Column(Integer, nullable=False)
    dueDate = Column(DateTime, nullable=False)
    status = Column(String(40), nullable=False, default="待支付")
    paymentReference = Column(String(100))
    invoiceStatus = Column(String(40), nullable=False, default="未申请")
    paidAt = Column(DateTime)


class Resource(Base):
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True)
    title = Column(String(180), nullable=False)
    category = Column(String(60), nullable=False)
    stage = Column(String(40), nullable=False)
    scope = Column(String(40), nullable=False, default="入驻企业")
    fileKey = Column(String(512))
    fileName = Column(String(255))
    content = Column(Text)
    downloads = Column(Integer, nullable=False, default=0)
    createdAt = Column(DateTime, nullable=False, default=utcnow)
    fileBytes = deferred(Column(LargeBinary))


class Notice(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    userId = Column(Integer, ForeignKey("users.id"), index=True)
    targetRole = Column(String(40))
    enterpriseId = Column(Integer, ForeignKey("enterprises.id"), index=True)
    title = Column(String(160), nullable=False)
    content = Column(Text, nullable=False)
    link = Column(String(160), nullable=False, default="/workspace")
    isRead = Column(Integer, nullable=False, default=0)
    createdAt = Column(DateTime, nullable=False, default=utcnow)


class Audit(Base):
    __tablename__ = "auditLogs"

    id = Column(Integer, primary_key=True)
    userId = Column(Integer, ForeignKey("users.id"), index=True)
    role = Column(String(30), nullable=False)
    action = Column(String(100), nullable=False)
    module = Column(String(60), nullable=False)
    entityId = Column(String(60))
    detail = Column(Text, nullable=False)
    createdAt = Column(DateTime, nullable=False, default=utcnow)


class AILog(Base):
    __tablename__ = "aiLogs"

    id = Column(Integer, primary_key=True)
    userId = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    scene = Column(String(60), nullable=False)
    input = Column(Text, nullable=False)
    output = Column(Text, nullable=False)
    status = Column(String(30), nullable=False)
    createdAt = Column(DateTime, nullable=False, default=utcnow)


class Config(Base):
    __tablename__ = "systemConfigs"

    id = Column(Integer, primary_key=True)
    configKey = Column(String(100), nullable=False, unique=True)
    configValue = Column(Text, nullable=False)
    description = Column(String(180), nullable=False)
    updatedAt = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class NoticeRead(Base):
    __tablename__ = "notice_reads"
    noticeId = Column(Integer, ForeignKey("notifications.id"), primary_key=True)
    userId = Column(Integer, ForeignKey("users.id"), primary_key=True)


class RoleGrant(Base):
    __tablename__ = "role_grants"
    userId = Column(Integer, ForeignKey("users.id"), primary_key=True)
    role = Column(String(40), primary_key=True)
