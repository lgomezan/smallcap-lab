import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, func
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


class LessonProgress(Base):
    """One row per user and opened lesson; no row means the lesson was never opened."""

    __tablename__ = "lesson_progress"
    __table_args__ = (
        CheckConstraint("status IN ('in_progress', 'completed')", name="status_valid"),
        CheckConstraint("(status = 'completed') = (completed_at IS NOT NULL)", name="completed_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_items.id", ondelete="CASCADE"), primary_key=True
    )
    status: Mapped[str] = mapped_column(String(20))
    version: Mapped[int]
    updated_at: Mapped[datetime]
    completed_at: Mapped[datetime | None]


class QuizAttempt(Base):
    """Never modified, only deleted with a full reset. It points to the version answered."""

    __tablename__ = "quiz_attempts"
    __table_args__ = (
        CheckConstraint("score BETWEEN 0 AND cardinality(answers)", name="score_range"),
        Index("ix_quiz_attempts_user_id_created_at", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("content_versions.id"))
    answers: Mapped[list[int]] = mapped_column(ARRAY(Integer))
    score: Mapped[int]
    created_at: Mapped[datetime]
