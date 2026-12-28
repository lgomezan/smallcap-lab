import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class IngestionRun(Base):
    """One attempt to bring something from a source, with its outcome."""

    __tablename__ = "ingestion_runs"
    __table_args__ = (
        CheckConstraint("status IN ('running', 'succeeded', 'failed')", name="status_valid"),
        Index("ix_ingestion_runs_adapter_started_at", "adapter", "started_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    adapter: Mapped[str] = mapped_column(String(60))
    adapter_version: Mapped[str] = mapped_column(String(20))
    params: Mapped[dict[str, str]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(10), default="running")
    started_at: Mapped[datetime] = mapped_column(server_default=func.now())
    finished_at: Mapped[datetime | None]
    error_code: Mapped[str | None] = mapped_column(String(40))
    error_detail: Mapped[str | None] = mapped_column(String(300))
    resumable: Mapped[bool] = mapped_column(default=True)
    result_sha256: Mapped[str | None] = mapped_column(String(64))
    stats: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    snapshot_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("dataset_snapshots.id", ondelete="SET NULL")
    )


class RawCapture(Base):
    """Where each original answer came from. The body is in the archive."""

    __tablename__ = "raw_captures"

    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("ingestion_runs.id", ondelete="CASCADE"), primary_key=True
    )
    key: Mapped[str] = mapped_column(String(200), primary_key=True)
    url: Mapped[str] = mapped_column(String(500))
    fetched_at: Mapped[datetime] = mapped_column(server_default=func.now())
    sha256: Mapped[str] = mapped_column(String(64))
    size: Mapped[int]


class SecFiling(Base):
    """What EDGAR said of a filing. If it later says something else, that is another revision."""

    __tablename__ = "sec_filings"
    __table_args__ = (
        CheckConstraint("revision >= 1", name="revision_positive"),
        Index("ix_sec_filings_cik_available_at", "cik", "available_at"),
    )

    cik: Mapped[str] = mapped_column(String(10), primary_key=True)
    accession: Mapped[str] = mapped_column(String(20), primary_key=True)
    revision: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    form: Mapped[str] = mapped_column(String(40))
    filed_on: Mapped[date]
    period_end: Mapped[date | None]
    accepted_raw: Mapped[str | None] = mapped_column(String(40))  # exactly as EDGAR gave it
    available_at: Mapped[datetime]
    items: Mapped[str] = mapped_column(Text)
    document: Mapped[str | None] = mapped_column(String(300))
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ingestion_runs.id"))
    first_seen_at: Mapped[datetime] = mapped_column(server_default=func.now())
