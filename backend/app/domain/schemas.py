from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class SwitchRole(Input):
    role: Literal["park", "system", "enterprise", "provider", "university"]


class SubmitEntry(Input):
    enterpriseName: str = Field(min_length=2, max_length=160)
    creditCode: str = Field(min_length=18, max_length=18)
    legalPerson: str = Field(min_length=2, max_length=60)
    contact: str = Field(min_length=2, max_length=60)
    phone: str = Field(min_length=6, max_length=30)
    industry: str = Field(min_length=2, max_length=80)
    teamSize: int = Field(ge=1, le=10000)
    spaceNeed: str = Field(min_length=2, max_length=255)
    servicePackage: str = Field(min_length=2, max_length=80)
    saveDraft: bool = Field(default=False)


class ReviewEntry(Input):
    id: int = Field(ge=1, le=2147483647)
    decision: Literal["已通过", "待补正", "已驳回"]
    comment: str = Field(min_length=2, max_length=10000)


class SignContract(Input):
    id: int = Field(ge=1, le=2147483647)


class BookSpace(Input):
    spaceId: int = Field(ge=1, le=2147483647)
    purpose: str = Field(min_length=2, max_length=160)
    startAt: datetime
    endAt: datetime


class CancelBooking(Input):
    id: int = Field(ge=1, le=2147483647)


class SaveService(Input):
    category: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=4, max_length=120)
    description: str = Field(min_length=10, max_length=10000)
    provider: str | None = Field(default=None, min_length=2, max_length=100)
    price: int = Field(ge=0, le=2147483647)
    duration: str = Field(min_length=2, max_length=40)
    stages: str = Field(min_length=2, max_length=120)


class CreateOrder(Input):
    serviceId: int = Field(ge=1, le=2147483647)
    requirement: str = Field(min_length=5, max_length=4000)


class DispatchOrder(Input):
    id: int = Field(ge=1, le=2147483647)
    providerUserId: int | None = Field(default=None, ge=1, le=2147483647)


class SubmitQuote(Input):
    id: int = Field(ge=1, le=2147483647)
    amount: int = Field(ge=0, le=100000000)
    deliveryDays: int = Field(ge=1, le=365)
    quoteNote: str = Field(min_length=5, max_length=3000)


class ConfirmQuote(Input):
    id: int = Field(ge=1, le=2147483647)


class UpdateOrderProgress(Input):
    id: int = Field(ge=1, le=2147483647)
    progress: int = Field(ge=20, le=100)
    note: str = Field(min_length=2, max_length=3000)


class RequestOrderRevision(Input):
    id: int = Field(ge=1, le=2147483647)
    note: str = Field(min_length=5, max_length=3000)


class AcceptOrder(Input):
    id: int = Field(ge=1, le=2147483647)
    rating: int = Field(ge=1, le=5)
    content: str = Field(min_length=2, max_length=2000)


class SendOrderMessage(Input):
    id: int = Field(ge=1, le=2147483647)
    content: str = Field(min_length=1, max_length=2000)


class UploadOrderDeliverable(Input):
    id: int = Field(ge=1, le=2147483647)
    title: str = Field(min_length=2, max_length=160)
    kind: Literal["需求附件", "阶段材料", "最终交付", "补充材料"]
    note: str | None = Field(default=None, max_length=1000)
    fileName: str = Field(min_length=1, max_length=255)
    contentType: str | None = Field(default=None, max_length=120)
    contentBase64: str = Field(min_length=1, max_length=27962028)


class CancelOrder(Input):
    id: int = Field(ge=1, le=2147483647)
    reason: str = Field(min_length=3, max_length=1000)


class SavePolicy(Input):
    id: int | None = Field(default=None, ge=1, le=2147483647)
    title: str = Field(min_length=4, max_length=180)
    level: str = Field(min_length=2, max_length=40)
    category: str = Field(min_length=2, max_length=60)
    deadline: datetime
    maxAmount: int = Field(ge=1, le=2147483647)
    summary: str = Field(min_length=10, max_length=10000)
    conditions: str = Field(min_length=5, max_length=10000)
    industries: str = Field(min_length=2, max_length=180)
    status: Literal["草稿", "已发布", "已截止"]


class ApplyPolicy(Input):
    policyId: int = Field(ge=1, le=2147483647)
    amount: int = Field(ge=1, le=2147483647)
    materials: str = Field(min_length=5, max_length=10000)


class ReviewPolicy(Input):
    id: int = Field(ge=1, le=2147483647)
    status: Literal["复审中", "公示中", "已通过", "已驳回"]
    result: str = Field(min_length=2, max_length=10000)


class CreateDemand(Input):
    title: str = Field(min_length=4, max_length=180)
    field: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=10, max_length=10000)
    budget: int = Field(ge=1, le=2147483647)
    deadline: datetime
    tags: str = Field(min_length=2, max_length=255)


class CreateAchievement(Input):
    title: str = Field(min_length=4, max_length=180)
    teamName: str = Field(min_length=2, max_length=140)
    field: str = Field(min_length=2, max_length=80)
    maturity: str = Field(min_length=2, max_length=40)
    cooperation: str = Field(min_length=2, max_length=60)
    summary: str = Field(min_length=10, max_length=10000)
    technicalIndicators: str = Field(min_length=4, max_length=10000)
    ipStatus: str = Field(min_length=2, max_length=120)


class ReviewAchievement(Input):
    id: int = Field(ge=1, le=2147483647)
    status: Literal["可转化", "已下架"]
    score: int = Field(ge=0, le=100)


class CreateCooperation(Input):
    achievementId: int = Field(ge=1, le=2147483647)
    demandId: int | None = Field(default=None, ge=1, le=2147483647)
    message: str = Field(min_length=5, max_length=10000)


class AssignCooperation(Input):
    id: int = Field(ge=1, le=2147483647)
    managerName: str = Field(min_length=2, max_length=60)


class AdvanceCooperation(Input):
    id: int = Field(ge=1, le=2147483647)
    status: Literal["洽谈中", "合同签订", "中试验证", "产品开发", "产业化", "已完成"]
    amount: int = Field(ge=0, le=2147483647)
    nextAction: str = Field(min_length=2, max_length=180)


class CreateActivity(Input):
    title: str = Field(min_length=4, max_length=180)
    type: str = Field(min_length=2, max_length=40)
    location: str = Field(min_length=2, max_length=120)
    startsAt: datetime
    capacity: int = Field(ge=1, le=100000)
    summary: str = Field(min_length=10, max_length=10000)


class UpdateActivityStatus(Input):
    id: int = Field(ge=1, le=2147483647)
    status: Literal["报名中", "进行中", "已结束", "已取消"]


class CancelRegistration(Input):
    id: int = Field(ge=1, le=2147483647)


class RegisterActivity(Input):
    activityId: int = Field(ge=1, le=2147483647)


class CheckInActivity(Input):
    registrationId: int = Field(ge=1, le=2147483647)


class RegisterTransfer(Input):
    id: int = Field(ge=1, le=2147483647)
    reference: str = Field(min_length=4, max_length=100)


class VerifyBill(Input):
    id: int = Field(ge=1, le=2147483647)


class RequestInvoice(Input):
    id: int = Field(ge=1, le=2147483647)


class CompleteInvoice(Input):
    id: int = Field(ge=1, le=2147483647)


class UpdateEnterprise(Input):
    contact: str = Field(min_length=2, max_length=60)
    phone: str = Field(min_length=6, max_length=30)
    teamSize: int = Field(ge=1, le=10000)
    financingRound: str = Field(min_length=2, max_length=40)
    annualRevenue: int = Field(ge=0, le=2147483647)
    ipCount: int = Field(ge=0, le=100000)


class EvaluateEnterprise(Input):
    id: int = Field(ge=1, le=2147483647)


class UploadResource(Input):
    title: str = Field(min_length=2, max_length=180)
    category: str = Field(min_length=2, max_length=60)
    stage: str = Field(min_length=2, max_length=40)
    scope: Literal["公开", "入驻企业", "管理员"]
    fileName: str = Field(min_length=1, max_length=255)
    contentType: str | None = Field(default=None, max_length=120)
    contentBase64: str = Field(min_length=1, max_length=27962028)


class UpdateConfig(Input):
    key: str = Field(min_length=2, max_length=100)
    value: str = Field(min_length=1, max_length=10000)
    description: str = Field(min_length=2, max_length=180)
    confirm: Literal[True]


class UpdateUserRole(Input):
    userId: int = Field(ge=1, le=2147483647)
    activeRole: Literal["park", "system", "enterprise", "provider", "university"]


class GrantRole(Input):
    userId: int = Field(ge=1)
    role: Literal["park", "system", "enterprise", "provider", "university"]
    permission: Literal["允许切换", "撤销授权"]
