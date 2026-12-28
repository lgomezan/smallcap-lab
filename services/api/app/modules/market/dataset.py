"""The contents of a dataset, before and after storage, and the manifest that identifies them.

Everything except prices says when it became known (`available_at`). A session's bar becomes
known at the close of that session.
"""

import csv
import hashlib
import io
import json
import uuid
from collections.abc import Iterable, Sequence
from dataclasses import astuple, dataclass, field, fields
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

SNAPSHOT_NAMESPACE = uuid.UUID("5b0f6a53-64b5-5c60-9a64-0c5f3c2a7d11")
MANIFEST_VERSION = 1


class InstrumentType(StrEnum):
    COMMON_STOCK = "common_stock"
    ADR = "adr"
    ETF = "etf"


class Exchange(StrEnum):
    NASDAQ = "NASDAQ"
    NYSE = "NYSE"


class ActionType(StrEnum):
    SPLIT = "split"
    CASH_DIVIDEND = "cash_dividend"
    DELISTING = "delisting"
    SUSPENSION = "suspension"
    RESUMPTION = "resumption"


class Metric(StrEnum):
    MARKET_CAP = "market_cap"
    SHARES_OUTSTANDING = "shares_outstanding"
    REVENUE = "revenue"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass(frozen=True)
class InstrumentRow:
    id: uuid.UUID
    source_id: str
    external_id: str
    instrument_type: InstrumentType
    cik: str | None = None


@dataclass(frozen=True)
class SymbolRow:
    instrument_id: uuid.UUID
    symbol: str
    name: str
    exchange: Exchange
    valid_from: date
    valid_to: date | None  # last day included; None while it is still in use
    source_id: str


@dataclass(frozen=True)
class BarRow:
    """Raw prices, as traded: never adjusted by splits or dividends."""

    instrument_id: uuid.UUID
    session_date: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    source_id: str


@dataclass(frozen=True)
class ActionRow:
    instrument_id: uuid.UUID
    action_type: ActionType
    effective_on: date  # first day with the change in force
    published_at: datetime | None
    available_at: datetime
    source_id: str
    shares_before: int | None = None  # a 1-for-10 reverse split is 10 -> 1
    shares_after: int | None = None
    amount: Decimal | None = None  # USD per share; in a delisting, what was paid if it was said
    note: str = ""


@dataclass(frozen=True)
class FactRow:
    instrument_id: uuid.UUID
    metric: Metric
    period_end: date
    revision: int
    value: Decimal
    unit: str
    published_at: datetime | None
    available_at: datetime
    source_id: str


@dataclass(frozen=True)
class FloatRow:
    instrument_id: uuid.UUID
    observed_on: date
    shares: int
    confidence: Confidence
    published_at: datetime | None
    available_at: datetime
    source_id: str


@dataclass(frozen=True)
class SourceInfo:
    id: str
    name: str
    synthetic: bool
    rights: str
    redistribution_allowed: bool
    url: str | None = None


@dataclass
class Dataset:
    source: SourceInfo
    version: str
    calendar_version: str
    first_session: date
    last_session: date
    universe_complete: bool  # includes, with evidence, everything that was listed
    generator: dict[str, Any]
    source_gaps: list[date] = field(default_factory=list)  # sessions the source admits to lack
    instruments: list[InstrumentRow] = field(default_factory=list)
    symbols: list[SymbolRow] = field(default_factory=list)
    bars: list[BarRow] = field(default_factory=list)
    actions: list[ActionRow] = field(default_factory=list)
    facts: list[FactRow] = field(default_factory=list)
    floats: list[FloatRow] = field(default_factory=list)


TABLES = ("instruments", "symbols", "bars", "actions", "facts", "floats")


def _text(value: object) -> str:
    match value:
        case None:
            return ""
        case datetime():
            return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        case Decimal():
            return f"{value:.4f}"
        case _:
            return str(value)


def to_csv(rows: Iterable[Any]) -> str:
    """One text for the same rows on any system, whatever order they come in."""
    output = io.StringIO()
    csv.writer(output, lineterminator="\n").writerows(
        sorted([_text(value) for value in astuple(row)] for row in rows)
    )
    return output.getvalue()


def digest(rows: Sequence[Any]) -> dict[str, Any]:
    return {"rows": len(rows), "sha256": hashlib.sha256(to_csv(rows).encode()).hexdigest()}


def build_manifest(dataset: Dataset) -> dict[str, Any]:
    return {
        "manifest_version": MANIFEST_VERSION,
        "source": {f.name: getattr(dataset.source, f.name) for f in fields(SourceInfo)},
        "version": dataset.version,
        "calendar_version": dataset.calendar_version,
        "first_session": dataset.first_session.isoformat(),
        "last_session": dataset.last_session.isoformat(),
        "universe_complete": dataset.universe_complete,
        "source_gaps": [day.isoformat() for day in sorted(dataset.source_gaps)],
        "generator": dataset.generator,
        "tables": {name: digest(getattr(dataset, name)) for name in TABLES},
    }


def checksum(manifest: dict[str, Any]) -> str:
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def snapshot_id(manifest_checksum: str) -> uuid.UUID:
    """The same data have the same identity in every installation."""
    return uuid.uuid5(SNAPSHOT_NAMESPACE, manifest_checksum)
