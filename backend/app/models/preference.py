from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Preference(Base):
    __tablename__ = "preferences"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    interested_in: Mapped[str] = mapped_column(String(32), default="Everyone", nullable=False)
    min_age: Mapped[int] = mapped_column(Integer, default=18, nullable=False)
    max_age: Mapped[int] = mapped_column(Integer, default=35, nullable=False)
    max_distance_km: Mapped[int] = mapped_column(Integer, default=500, nullable=False)
    intent_filter: Mapped[str] = mapped_column(String(32), default="All", nullable=False)
    open_to_ldr: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    hide_from_contacts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    hide_from_hometown: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user = relationship("User", back_populates="preference")
