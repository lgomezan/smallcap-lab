import uuid
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.backtest.metrics import Fall, ResultMetric
from app.modules.backtest.models import Status
from app.modules.backtest.service import Scenario


class RunIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    strategy_id: uuid.UUID
    version: Annotated[int, Field(ge=1, le=1_000_000)]
    scenario: Scenario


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
    end: date  # of the part for adjusting: the final test is not read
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
    status: str
    created_at: datetime
    finished_at: datetime | None
    error_code: str | None
    result_sha256: str | None
