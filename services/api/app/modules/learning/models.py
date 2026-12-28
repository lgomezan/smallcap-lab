import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class LearnerProfile(Base):
    """Private onboarding answers and preferences, one row per user."""

    __tablename__ = "learner_profiles"
    __table_args__ = (
        CheckConstraint(
            "experience_level IN ('none', 'basic', 'intermediate', 'advanced')",
            name="experience_level_valid",
        ),
        CheckConstraint("weekly_minutes BETWEEN 15 AND 2400", name="weekly_minutes_range"),
        CheckConstraint("locale IN ('es')", name="locale_valid"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    experience_level: Mapped[str | None] = mapped_column(String(20))
    goals: Mapped[list[str]] = mapped_column(ARRAY(String(40)))
    weekly_minutes: Mapped[int | None]
    locale: Mapped[str] = mapped_column(String(5))
    risk_acknowledged_at: Mapped[datetime]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
