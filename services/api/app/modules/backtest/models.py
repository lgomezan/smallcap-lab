import uuid
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Status(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Part(StrEnum):
    """The dates of a version: one part to adjust the rules, and another kept for the final test."""

    IN_SAMPLE = "in_sample"
    OUT_OF_SAMPLE = "out_of_sample"


ACTIVE = (Status.QUEUED.value, Status.RUNNING.value)


class BacktestRun(Base):
    """What was asked for and how it went. The figures live apart, and only if it succeeded."""

    __tablename__ = "backtest_runs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["strategy_id", "version"],
            ["strategy_versions.strategy_id", "strategy_versions.number"],
            name="fk_backtest_runs_strategy_version",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')",
            name="known_status",
        ),
        CheckConstraint("part IN ('in_sample', 'out_of_sample')", name="known_part"),
        CheckConstraint(
            "part = 'in_sample' OR change_path IS NULL", name="final_test_changes_nothing"
        ),
        CheckConstraint("(change_path IS NULL) = (change_value IS NULL)", name="whole_change"),
        CheckConstraint("(status = 'failed') = (error_code IS NOT NULL)", name="failure_has_code"),
        Index("ix_backtest_runs_user_id_created_at", "user_id", "created_at"),
        Index("ix_backtest_runs_status_created_at", "status", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    strategy_id: Mapped[uuid.UUID]
    version: Mapped[int]
    scenario: Mapped[str] = mapped_column(String(20))
    part: Mapped[str] = mapped_column(String(20), default=Part.IN_SAMPLE.value)
    # One number of the version, moved a little to see how much depends on it.
    change_path: Mapped[str | None] = mapped_column(String(60))
    change_value: Mapped[str | None] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20), default=Status.QUEUED.value)
    attempts: Mapped[int] = mapped_column(default=0)  # also tells one worker from another
    cancel_requested: Mapped[bool] = mapped_column(default=False)
    sessions_done: Mapped[int] = mapped_column(default=0)
    sessions_total: Mapped[int | None]
    error_code: Mapped[str | None] = mapped_column(String(40))
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    started_at: Mapped[datetime | None]
    heartbeat_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]


class BacktestResult(Base):
    """Written once, together with the success of its run. A trigger rejects updates."""

    __tablename__ = "backtest_results"

    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("backtest_runs.id", ondelete="CASCADE"), primary_key=True
    )
    manifest: Mapped[dict[str, Any]] = mapped_column(JSONB)
    outcome: Mapped[dict[str, Any]] = mapped_column(JSONB)
    result_sha256: Mapped[str] = mapped_column(String(64))


class Look(Base):
    """Dates that a person has already seen a result for. Written with the result.

    It has no link to the run or the strategy on purpose: deleting them does not make anyone
    forget what they saw. It only goes with the account. A trigger rejects updates.
    """

    __tablename__ = "backtest_looks"
    __table_args__ = (Index("ix_backtest_looks_user_id_source_id", "user_id", "source_id"),)

    run_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    strategy_id: Mapped[uuid.UUID]
    version: Mapped[int]
    source_id: Mapped[str] = mapped_column(String(60))
    part: Mapped[str] = mapped_column(String(20))
    start_on: Mapped[date]
    end_on: Mapped[date]
    seen_at: Mapped[datetime] = mapped_column(server_default=func.now())


class JournalEntry(Base):
    """What a person wanted to know, and what they learned. A trigger rejects updates."""

    __tablename__ = "experiment_entries"
    __table_args__ = (Index("ix_experiment_entries_strategy_id", "strategy_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    strategy_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("strategies.id", ondelete="CASCADE"))
    version: Mapped[int]
    run_id: Mapped[uuid.UUID | None]  # may have been deleted since then
    observed: Mapped[str | None] = mapped_column(Text)  # its result, written by the server
    reason: Mapped[str] = mapped_column(Text)
    lesson: Mapped[str] = mapped_column(Text)
    next_test: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
