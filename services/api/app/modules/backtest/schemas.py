import uuid
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.backtest.metrics import Fall, ResultMetric
from app.modules.backtest.models import Part, Status
from app.modules.backtest.nearby import Parameter
from app.modules.backtest.service import Scenario
from app.modules.strategy.describe import LineChange


class RunIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    strategy_id: uuid.UUID
    version: Annotated[int, Field(ge=1, le=1_000_000)]
    scenario: Scenario
    part: Part = Part.IN_SAMPLE
    confirmed: bool = False  # needed for the final test: it can only be new once


class SensitivityIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    strategy_id: uuid.UUID
    version: Annotated[int, Field(ge=1, le=1_000_000)]
    parameter: Annotated[str, Field(max_length=60, pattern=r"^[a-z_.0-9]+$")]


class Changed(BaseModel):
    """One number of the version, moved to a nearby value."""

    path: str
    value: str
    text: str


class Headline(BaseModel):
    equity: str
    net: str
    ratio: str
    trades: int


class RunBrief(BaseModel):
    id: uuid.UUID
    strategy_id: uuid.UUID
    version: int
    title: str
    scenario: Scenario
    part: Part
    change: Changed | None
    status: Status
    created_at: datetime
    finished_at: datetime | None
    headline: Headline | None  # only if it succeeded and its data can still be used


class Failure(BaseModel):
    code: str
    message: str


class Point(BaseModel):
    on: date
    equity: str
    cash: str
    positions: int
    old_prices: list[str]


class Rejection(BaseModel):
    reason: str
    text: str
    orders: int


class Holding(BaseModel):
    trade: int
    symbol: str
    shares: int
    price: str
    priced_on: date
    value: str


class BacktestReport(BaseModel):
    label: str | None  # SINTETICO/DEMO when it applies; it goes with every figure
    warnings: list[str]
    initial_cash: str
    final_equity: str
    metrics: list[ResultMetric]
    fall: Fall | None
    series: list[Point]
    signals: int  # orders decided, filled or not
    filled: int
    rejections: list[Rejection]
    holdings: list[Holding]
    manifest: dict[str, Any]
    result_sha256: str


class RunDetail(RunBrief):
    start: date
    end: date  # of its part
    initial_cash: str
    slippage: str  # 0.01 is 1 %
    commission: str
    started_at: datetime | None
    sessions_done: int
    sessions_total: int | None
    cancel_requested: bool
    failure: Failure | None
    unavailable: str | None  # it succeeded, but its data have been blocked since then
    report: BacktestReport | None


class Reasoned(BaseModel):
    """A condition that was met, with the figures compared at that close."""

    text: str
    left: str
    op: str | None
    right: str | None


class Event(BaseModel):
    on: date
    text: str


class OrderOut(BaseModel):
    number: int
    side: Literal["buy", "sell"]
    instrument: uuid.UUID
    symbol: str
    decided_on: date
    quantity: int
    limited_by: str | None
    why: list[Reasoned]
    events: list[Event]
    status: Literal["filled", "rejected"]
    reason: str | None
    trade: int | None
    filled_on: date | None
    filled: int
    open: str | None
    price: str | None
    commission: str | None
    slippage: str | None


class OrderPage(BaseModel):
    label: str | None
    total: int
    items: list[OrderOut]


class TradeOut(BaseModel):
    number: int
    instrument: uuid.UUID
    symbol: str
    opened_on: date
    closed_on: date | None
    closed_by: str | None
    sessions: int | None
    bought: int
    paid: str
    commissions: str
    slippage: str
    dividends: str
    result: str | None  # none while it is open
    ratio: str | None  # of what was paid


class TradePage(BaseModel):
    label: str | None
    total: int
    items: list[TradeOut]


class Move(BaseModel):
    on: date
    kind: str
    text: str
    shares: int  # after it
    price: str
    amount: str
    balance: str


class TradeDetail(BaseModel):
    label: str | None
    trade: TradeOut
    total: int  # trades in the run
    buy: OrderOut
    sell: OrderOut | None
    moves: list[Move]
    holding: Holding | None
    source_id: str  # to open the company as it was known that day


class RunExport(BaseModel):
    """Everything about a run, to check it elsewhere or to take it away."""

    label: str | None
    notice: str
    warnings: list[str]
    run: RunBrief
    strategy: dict[str, Any]
    manifest: dict[str, Any]
    result_sha256: str
    metrics: list[ResultMetric]
    fall: Fall | None
    outcome: dict[str, Any]


class RunRecord(BaseModel):
    """For the person's own copy of their data: what was asked, and how it ended."""

    id: uuid.UUID
    strategy_id: uuid.UUID
    version: int
    scenario: str
    part: str
    change_path: str | None
    change_value: str | None
    status: str
    created_at: datetime
    finished_at: datetime | None
    error_code: str | None
    result_sha256: str | None


class DatasetUsed(BaseModel):
    source: str
    version: str
    checksum: str


class ComparedRun(BaseModel):
    run: RunBrief
    start: date
    end: date
    initial_cash: str
    metrics: list[ResultMetric] | None  # none without a result that can be used
    dataset: DatasetUsed | None
    result_sha256: str | None


class CostRow(BaseModel):
    scenario: Scenario
    slippage: str
    done: ComparedRun | None


class FinalTest(BaseModel):
    start: date
    end: date
    ready: bool
    reason: str | None  # why it cannot be done yet
    notices: list[str]  # what these dates have already been used for
    done: list[ComparedRun]


class SensitivityPoint(BaseModel):
    value: str
    original: bool
    done: ComparedRun | None


class Sensitivity(BaseModel):
    parameter: Parameter
    points: list[SensitivityPoint]


class Finding(BaseModel):
    key: str
    label: str
    state: Literal["ok", "warning", "pending"]
    text: str


class Credibility(BaseModel):
    """What the evidence allows to say. Even the best level promises nothing."""

    level: Literal["closed", "demo", "exploratory", "unfinished", "weak", "no_objections"]
    title: str
    text: str
    checks: list[Finding]


class Robustness(BaseModel):
    label: str | None
    strategy_id: uuid.UUID
    version: int
    title: str
    refuted_if: str
    blockers: list[str]
    verdict: Credibility
    costs: list[CostRow]
    final_test: FinalTest
    sensitivity: list[Sensitivity]


class RuleDifferences(BaseModel):
    run_id: uuid.UUID
    changes: list[LineChange]  # against the first one


class Comparison(BaseModel):
    label: str | None
    warnings: list[str]
    runs: list[ComparedRun]
    differences: list[RuleDifferences]


Note = Annotated[str, Field(min_length=1, max_length=2000)]


class EntryIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    strategy_id: uuid.UUID
    version: Annotated[int, Field(ge=1, le=1_000_000)]
    run_id: uuid.UUID | None = None
    reason: Note
    lesson: Note
    next_test: Note


class EntryOut(BaseModel):
    id: uuid.UUID
    strategy_id: uuid.UUID
    version: int
    run_id: uuid.UUID | None  # none if it was deleted
    observed: str | None
    reason: str
    lesson: str
    next_test: str
    created_at: datetime


class AuditedVersion(BaseModel):
    number: int
    created_at: datetime
    reason: str
    sha256: str


class AuditedRun(BaseModel):
    done: ComparedRun
    failure: Failure | None
    manifest: dict[str, Any] | None


class Seen(BaseModel):
    """Results that this person has seen with any version of the strategy, deleted ones included."""

    in_sample: int
    out_of_sample: int


class Audit(BaseModel):
    label: str | None
    notice: str
    generated_at: datetime
    title: str
    version: int
    strategy_sha256: str
    strategy: dict[str, Any]
    versions: list[AuditedVersion]
    engine: str
    dataset: dict[str, Any]
    verdict: Credibility
    assumptions: list[str]
    limitations: list[str]
    seen: Seen
    final_test: FinalTest
    runs: list[AuditedRun]
    journal: list[EntryOut]


class LookRecord(BaseModel):
    strategy_id: uuid.UUID
    version: int
    part: str
    start_on: date
    end_on: date
    seen_at: datetime
