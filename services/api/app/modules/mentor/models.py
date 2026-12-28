import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MentorExchange(Base):
    """A private question and its reply. The learner can delete them at any time."""

    __tablename__ = "mentor_exchanges"
    __table_args__ = (
        CheckConstraint(
            "outcome IN ('answered', 'references', 'no_evidence')", name="outcome_valid"
        ),
        Index("ix_mentor_exchanges_user_id_created_at", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    question: Mapped[str] = mapped_column(Text)
    outcome: Mapped[str] = mapped_column(String(20))
    fallback: Mapped[str | None] = mapped_column(String(20))
    model: Mapped[str | None] = mapped_column(String(80))
    segments: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    created_at: Mapped[datetime]


class MentorCitation(Base):
    """Points to the exact version of the content that was shown or quoted."""

    __tablename__ = "mentor_citations"

    exchange_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("mentor_exchanges.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_versions.id", ondelete="CASCADE")
    )
    section: Mapped[str] = mapped_column(String(400))
    excerpt: Mapped[str] = mapped_column(Text)


class MentorUsage(Base):
    """Ledger for limits and spend, without the question. Deleting the history or the account
    does not delete it, so neither resets the budget."""

    __tablename__ = "mentor_usage"
    __table_args__ = (
        CheckConstraint("cost_microusd >= 0", name="cost_not_negative"),
        Index("ix_mentor_usage_created_at", "created_at"),
        Index("ix_mentor_usage_user_id_created_at", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    model: Mapped[str | None] = mapped_column(String(80))
    input_tokens: Mapped[int | None]
    output_tokens: Mapped[int | None]
    cost_microusd: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime]
