import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    synthetic: Mapped[bool]
    rights: Mapped[str] = mapped_column(Text)
    redistribution_allowed: Mapped[bool]
    url: Mapped[str | None] = mapped_column(String(500))


class DataLicence(Base):
    """The one person who may see a source with a personal licence. Without it, nobody does."""

    __tablename__ = "data_licences"

    source_id: Mapped[str] = mapped_column(ForeignKey("data_sources.id"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class DatasetSnapshot(Base):
    """A frozen copy of a source. A correction is another snapshot; a trigger rejects updates."""

    __tablename__ = "dataset_snapshots"
    __table_args__ = (
        UniqueConstraint("source_id", "version", name="uq_dataset_snapshots_source_id_version"),
        CheckConstraint("status IN ('ready', 'blocked')", name="status_valid"),
        CheckConstraint("first_session <= last_session", name="range_valid"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("data_sources.id"))
    version: Mapped[str] = mapped_column(String(40))
    checksum: Mapped[str] = mapped_column(String(64), unique=True)
    manifest: Mapped[dict[str, Any]] = mapped_column(JSONB)
    calendar_version: Mapped[str] = mapped_column(String(40))
    first_session: Mapped[date]
    last_session: Mapped[date]
    status: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())  # when ingested


class DatasetBlock(Base):
    """An administrator found something the rules do not see. Lifting it keeps the record."""

    __tablename__ = "dataset_blocks"
    __table_args__ = (
        Index(
            "uq_dataset_blocks_active",
            "snapshot_id",
            unique=True,
            postgresql_where=text("lifted_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("dataset_snapshots.id", ondelete="CASCADE")
    )
    reason: Mapped[str] = mapped_column(String(300))
    blocked_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    lifted_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    lifted_at: Mapped[datetime | None]


class QualityReport(Base):
    __tablename__ = "quality_reports"

    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("dataset_snapshots.id", ondelete="CASCADE"), primary_key=True
    )
    rules_version: Mapped[str] = mapped_column(String(10), primary_key=True)
    blocked: Mapped[bool]
    checks: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    coverage: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Instrument(Base):
    """Permanent identity, shared by every snapshot. It has no ticker: tickers change hands."""

    __tablename__ = "instruments"
    __table_args__ = (
        UniqueConstraint("source_id", "external_id", name="uq_instruments_source_id_external_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("data_sources.id"))
    external_id: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class SnapshotInstrument(Base):
    """What a snapshot says about the nature of an instrument."""

    __tablename__ = "snapshot_instruments"
    __table_args__ = (
        CheckConstraint("instrument_type IN ('common_stock', 'adr', 'etf')", name="type_valid"),
    )

    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("dataset_snapshots.id", ondelete="CASCADE"), primary_key=True
    )
    instrument_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("instruments.id"), primary_key=True)
    instrument_type: Mapped[str] = mapped_column(String(20))
    cik: Mapped[str | None] = mapped_column(String(10))


def _of_snapshot() -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        ["snapshot_id", "instrument_id"],
        ["snapshot_instruments.snapshot_id", "snapshot_instruments.instrument_id"],
        ondelete="CASCADE",
    )


class SymbolHistory(Base):
    __tablename__ = "symbol_history"
    __table_args__ = (
        _of_snapshot(),
        CheckConstraint("valid_to IS NULL OR valid_to >= valid_from", name="period_valid"),
        CheckConstraint("exchange IN ('NASDAQ', 'NYSE')", name="exchange_valid"),
        Index("ix_symbol_history_snapshot_id_symbol", "snapshot_id", "symbol"),
    )

    snapshot_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    instrument_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    valid_from: Mapped[date] = mapped_column(primary_key=True)
    valid_to: Mapped[date | None]
    symbol: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(200))
    exchange: Mapped[str] = mapped_column(String(10))
    source_id: Mapped[str] = mapped_column(ForeignKey("data_sources.id"))


class CorporateAction(Base):
    __tablename__ = "corporate_actions"
    __table_args__ = (
        _of_snapshot(),
        CheckConstraint(
            "action_type IN ('split', 'cash_dividend', 'delisting', 'suspension', 'resumption')",
            name="type_valid",
        ),
        CheckConstraint(
            "(action_type = 'split') = (shares_before IS NOT NULL AND shares_after IS NOT NULL)",
            name="split_has_ratio",
        ),
        CheckConstraint("shares_before > 0 AND shares_after > 0", name="ratio_positive"),
        CheckConstraint(
            "CASE action_type WHEN 'cash_dividend' THEN amount IS NOT NULL "
            "WHEN 'delisting' THEN true ELSE amount IS NULL END",
            name="amount_where_it_applies",
        ),
        CheckConstraint("amount >= 0", name="amount_not_negative"),
        Index("ix_corporate_actions_snapshot_id_instrument_id", "snapshot_id", "instrument_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    snapshot_id: Mapped[uuid.UUID]
    instrument_id: Mapped[uuid.UUID]
    action_type: Mapped[str] = mapped_column(String(20))
    effective_on: Mapped[date]
    published_at: Mapped[datetime | None]
    available_at: Mapped[datetime]
    shares_before: Mapped[int | None]
    shares_after: Mapped[int | None]
    amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 4))
    note: Mapped[str] = mapped_column(Text)
    source_id: Mapped[str] = mapped_column(ForeignKey("data_sources.id"))


class FundamentalFact(Base):
    __tablename__ = "fundamental_facts"
    __table_args__ = (
        _of_snapshot(),
        CheckConstraint(
            "metric IN ('market_cap', 'shares_outstanding', 'revenue')", name="metric_valid"
        ),
        CheckConstraint("revision >= 1", name="revision_positive"),
    )

    snapshot_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    instrument_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    metric: Mapped[str] = mapped_column(String(40), primary_key=True)
    period_end: Mapped[date] = mapped_column(primary_key=True)
    revision: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    value: Mapped[Decimal] = mapped_column(Numeric(28, 4))
    unit: Mapped[str] = mapped_column(String(10))
    published_at: Mapped[datetime | None]
    available_at: Mapped[datetime]
    source_id: Mapped[str] = mapped_column(ForeignKey("data_sources.id"))


class FloatObservation(Base):
    """An unknown float is an absent row, never a zero nor today's figure."""

    __tablename__ = "float_observations"
    __table_args__ = (
        _of_snapshot(),
        CheckConstraint("shares > 0", name="shares_positive"),
        CheckConstraint("confidence IN ('high', 'medium', 'low')", name="confidence_valid"),
    )

    snapshot_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    instrument_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    observed_on: Mapped[date] = mapped_column(primary_key=True)
    available_at: Mapped[datetime] = mapped_column(primary_key=True)
    shares: Mapped[int] = mapped_column(BigInteger)
    confidence: Mapped[str] = mapped_column(String(10))
    published_at: Mapped[datetime | None]
    source_id: Mapped[str] = mapped_column(ForeignKey("data_sources.id"))
