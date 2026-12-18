import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


def utcnow():
    return datetime.now(timezone.utc)


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    plan: Mapped[str] = mapped_column(String(32), default="premium", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True, nullable=False)  # pending | active | rejected | expired
    payment_method: Mapped[str] = mapped_column(String(24), nullable=False)  # esewa | khalti | bank
    promo_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    discount_npr: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    amount_npr: Mapped[int] = mapped_column(Integer, nullable=False)
    receipt_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
