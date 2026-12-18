from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def utcnow():
    return datetime.now(timezone.utc)


class Profile(Base):
    __tablename__ = "profiles"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    age: Mapped[int] = mapped_column(Integer, default=22, nullable=False)
    gender: Mapped[str] = mapped_column(String(32), default="Other", nullable=False)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_city: Mapped[str] = mapped_column(String(100), default="Itahari", index=True, nullable=False)
    hometown: Mapped[str] = mapped_column(String(100), default="Itahari", nullable=False)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True, default=26.6646)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True, default=87.2718)
    intent: Mapped[str] = mapped_column(String(40), default="Serious", nullable=False)
    languages: Mapped[str] = mapped_column(String(80), default="Nepali / English", nullable=False)
    relocation_pref: Mapped[str] = mapped_column(String(80), default="Prefer Nearby", nullable=False)
    weekend_vibe: Mapped[str] = mapped_column(String(100), default="Chiya & talks", nullable=False)
    prompt1_title: Mapped[str] = mapped_column(String(80), default="SUNDAY PLAN", nullable=False)
    prompt1_text: Mapped[str] = mapped_column(String(240), default="Momo & evening walk, followed by strong chiya.", nullable=False)
    prompt2_title: Mapped[str] = mapped_column(String(80), default="BEST WAY TO BREAK THE ICE", nullable=False)
    prompt2_text: Mapped[str] = mapped_column(String(240), default="Send a Quick Hi and tell me your favorite spot in town.", nullable=False)
    voice_intro_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    blur_until_match: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    hide_exact_distance: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    incognito: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    face_match_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="profile")
