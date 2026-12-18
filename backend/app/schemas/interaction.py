from pydantic import BaseModel, Field


class LikeRequest(BaseModel):
    to_user_id: str
    action: str = Field(pattern="^(like|pass|wave)$")
    opener_text: str | None = Field(default=None, max_length=300)


class LikeRespondRequest(BaseModel):
    decision: str = Field(pattern="^(accept|reject)$")


class MessageCreateRequest(BaseModel):
    body: str = Field(min_length=1, max_length=2000)
    message_type: str = Field(default="text", pattern="^(text|voice|icebreaker)$")


class ReportRequest(BaseModel):
    reported_id: str
    reason: str = Field(min_length=2, max_length=80)
    details: str | None = Field(default=None, max_length=500)


class BlockRequest(BaseModel):
    blocked_id: str


class PromoRequest(BaseModel):
    code: str = Field(max_length=40)


class SubscriptionReviewRequest(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")
