import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, StringConstraints

from app.modules.market.dataset import ActionType, Confidence, Exchange, InstrumentType, Metric
from app.modules.market.pit import AbsenceReason, ListingStatus
from app.modules.market.quality import Severity

PriceBasis = Literal["raw", "split_adjusted"]
DEMO_LABEL = "SINTÉTICO/DEMO"


def _reasonable(value: datetime) -> datetime:
    if not 1990 <= value.year <= 2100:
        raise ValueError("out of range")
    return value


# A moment, not a day: before and after the close of a session different things are known.
AsOf = Annotated[AwareDatetime, AfterValidator(_reasonable)]


class DatasetRef(BaseModel):
    """Goes with every answer that carries market data."""

    snapshot_id: uuid.UUID
    source: str
    version: str
    checksum: str
    synthetic: bool
    label: str | None


class DatasetSummary(DatasetRef):
    source_id: str
    rights: str
    redistribution_allowed: bool
    calendar_version: str
    first_session: date
    last_session: date
    ingested_at: datetime
    # Without it, results may leave out the companies that disappeared.
    universe_complete: bool
    verdict: Literal["passed", "warnings", "blocked"]
    block_reason: str | None  # only when a person blocked it


class BlockIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=300)]


class QualityCheck(BaseModel):
    code: str
    severity: Severity
    count: int
    samples: list[str]


class Coverage(BaseModel):
    instruments: int
    delisted: int
    sessions: int
    bars: int
    bars_expected: int
    bars_absent: dict[AbsenceReason, int]
    with_fundamentals: int
    with_market_cap: int
    with_float: int
    corporate_actions: int
    universe_complete: bool


class QualityOut(BaseModel):
    dataset: DatasetSummary
    rules_version: str
    checks: list[QualityCheck]
    coverage: Coverage


class MarketSessionOut(BaseModel):
    session_date: date
    opens_at: datetime
    closes_at: datetime
    early_close: bool


class CalendarOut(BaseModel):
    calendar_version: str
    timezone: str
    sessions: list[MarketSessionOut]


class MomentOut(BaseModel):
    """A day turned into the moment at which its prices were known: the close in New York."""

    day: date
    as_of: datetime
    is_session: bool
    last_session: date | None  # the last one already closed
    previous_session: date | None
    next_session: date | None


class SymbolPeriod(BaseModel):
    symbol: str
    name: str
    exchange: Exchange
    valid_from: date
    valid_to: date | None


class InstrumentSummary(BaseModel):
    id: uuid.UUID
    instrument_type: InstrumentType
    symbol: str
    name: str
    exchange: Exchange
    status: ListingStatus
    former_symbols: list[str]


class InstrumentPage(BaseModel):
    dataset: DatasetRef
    as_of: datetime
    universe: dict[ListingStatus, int]  # everything listed by then, whatever the search
    total: int
    items: list[InstrumentSummary]


class ActionOut(BaseModel):
    action_type: ActionType
    effective_on: date
    published_at: datetime | None
    available_at: datetime
    shares_before: int | None
    shares_after: int | None
    amount: Decimal | None
    note: str
    source_id: str


class FactOut(BaseModel):
    metric: Metric
    period_end: date
    revision: int
    value: Decimal
    unit: str
    published_at: datetime | None
    available_at: datetime
    source_id: str


class FloatOut(BaseModel):
    observed_on: date
    shares: int
    confidence: Confidence
    published_at: datetime | None
    available_at: datetime
    source_id: str


class InstrumentOut(BaseModel):
    dataset: DatasetRef
    as_of: datetime
    instrument: InstrumentSummary
    symbols: list[SymbolPeriod]
    actions: list[ActionOut]
    facts: list[FactOut]
    float_shares: FloatOut | None


class BarOut(BaseModel):
    session_date: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int


class AbsenceOut(BaseModel):
    first_session: date
    last_session: date
    sessions: int
    reason: AbsenceReason


class SplitOut(BaseModel):
    effective_on: date
    shares_before: int
    shares_after: int


class BarsOut(BaseModel):
    dataset: DatasetRef
    as_of: datetime
    instrument_id: uuid.UUID
    price_basis: PriceBasis
    adjusted_for: list[SplitOut]
    visible_through: date | None
    bars: list[BarOut]
    absences: list[AbsenceOut]
