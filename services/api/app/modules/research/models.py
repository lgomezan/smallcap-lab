import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ResearchCase(Base):
    """One company followed session by session. `as_of` is how far its owner has looked."""

    __tablename__ = "research_cases"
    __table_args__ = (
        CheckConstraint("as_of >= started_as_of", name="never_goes_back"),
        Index("ix_research_cases_user_id_created_at", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(120))
    snapshot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("dataset_snapshots.id"))
    instrument_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("instruments.id"))
    run_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("screener_runs.id", ondelete="SET NULL")
    )
    symbol: Mapped[str] = mapped_column(String(20))  # the one it had at `as_of`
    started_as_of: Mapped[datetime]
    as_of: Mapped[datetime]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class ResearchNote(Base):
    """What was thought and how far had been seen when writing it. A trigger rejects updates."""

    __tablename__ = "research_notes"
    __table_args__ = (CheckConstraint("revision >= 1", name="revision_positive"),)

    case_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("research_cases.id", ondelete="CASCADE"), primary_key=True
    )
    revision: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    as_of: Mapped[datetime]
    hypothesis: Mapped[str] = mapped_column(Text)
    against: Mapped[list[str]] = mapped_column(JSONB)
    observations: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
