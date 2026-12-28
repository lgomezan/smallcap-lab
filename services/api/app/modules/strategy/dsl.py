"""The only language of a strategy: daily bars, buying only, decided at the close, at the next open.

Every rule is one of the types below. There are no expressions, names of functions or code: what is
not here cannot be written, and what is not decided is an error instead of a default.
"""

import hashlib
import json
import uuid
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Any, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    model_validator,
)
from pydantic_core import PydanticCustomError

from app.modules.market.calendar import FIRST_DAY, LAST_DAY
from app.modules.market.dataset import Exchange, InstrumentType

SCHEMA_VERSION = "1.0"
MAX_SESSIONS = 250


def _plain(value: Decimal) -> Decimal:
    """2, 2.0 and 2E+0 are the same rule and must give the same hash."""
    return Decimal(format(value.normalize(), "f"))


Exact = Annotated[Decimal, Field(decimal_places=6), AfterValidator(_plain)]


def _text(maximum: int) -> StringConstraints:
    return StringConstraints(strip_whitespace=True, min_length=1, max_length=maximum)


Amount = Annotated[Exact, Field(gt=0, le=1_000_000_000_000_000)]
Sessions = Annotated[int, Field(ge=2, le=MAX_SESSIONS)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BarField(StrEnum):
    OPEN = "open"
    HIGH = "high"
    LOW = "low"
    CLOSE = "close"
    VOLUME = "volume"


class Summary(StrEnum):
    MAX = "max"
    MIN = "min"
    MEAN = "mean"


class Op(StrEnum):
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"


class BarValue(Strict):
    """One bar. 0 sessions ago is the one that has just closed: there is no way to ask ahead."""

    kind: Literal["bar"]
    field: BarField
    sessions_ago: Annotated[int, Field(ge=0, le=MAX_SESSIONS)]


class Rolling(Strict):
    """A summary of several sessions. Whether today's is one of them has to be said."""

    kind: Literal["rolling"]
    summary: Summary
    field: BarField
    sessions: Sessions
    includes_today: StrictBool
    times: Annotated[Exact, Field(gt=0, le=100)]


class Change(Strict):
    """Change of the close against the one some sessions ago, as a ratio: 0.05 is 5 %."""

    kind: Literal["change"]
    sessions: Annotated[int, Field(ge=1, le=MAX_SESSIONS)]


class Number(Strict):
    kind: Literal["number"]
    value: Annotated[Exact, Field(ge=-1_000_000_000_000, le=1_000_000_000_000)]


Measured = Annotated[BarValue | Rolling | Change, Field(discriminator="kind")]
Operand = Annotated[BarValue | Rolling | Change | Number, Field(discriminator="kind")]


def _unit(operand: BarValue | Rolling | Change) -> str:
    if isinstance(operand, Change):
        return "ratio"
    return "shares" if operand.field == BarField.VOLUME else "price"


class Condition(Strict):
    left: Measured
    op: Op
    right: Operand

    @model_validator(mode="after")
    def _makes_sense(self) -> Self:
        if self.left == self.right:
            raise PydanticCustomError("same_operand", "Compara una medida consigo misma.")
        if not isinstance(self.right, Number) and _unit(self.left) != _unit(self.right):
            raise PydanticCustomError(
                "different_units",
                "Compara cosas distintas: precio con precio, volumen con volumen "
                "o porcentaje con porcentaje.",
            )
        return self


class Metadata(Strict):
    title: Annotated[str, _text(80)]
    hypothesis: Annotated[str, _text(4000)]
    refuted_if: Annotated[str, _text(2000)]  # what would show that the hypothesis is wrong


class MarketCap(Strict):
    """Only with what had been published by then. Unknown is never inside the range."""

    minimum: Amount | None
    maximum: Amount | None

    @model_validator(mode="after")
    def _range(self) -> Self:
        if self.minimum is None and self.maximum is None:
            raise PydanticCustomError("no_limits", "Pon un mínimo, un máximo o quita este filtro.")
        if self.minimum and self.maximum and self.minimum > self.maximum:
            raise PydanticCustomError("reversed", "El mínimo es mayor que el máximo.")
        return self


class Liquidity(Strict):
    """Mean of close times volume in the sessions before the signal."""

    minimum_dollar_volume: Amount
    sessions: Sessions


def _in_order[T: StrEnum](values: list[T]) -> list[T]:
    return sorted(set(values))


class Universe(Strict):
    exchanges: Annotated[
        list[Exchange], Field(min_length=1, max_length=10), AfterValidator(_in_order)
    ]
    instrument_types: Annotated[
        list[InstrumentType], Field(min_length=1, max_length=10), AfterValidator(_in_order)
    ]
    minimum_close: Amount | None
    market_cap: MarketCap | None
    liquidity: Liquidity | None


class Entry(Strict):
    """All the conditions, with the session closed. The order goes to the next open."""

    all: Annotated[list[Condition], Field(min_length=1, max_length=8)]
    fill: Literal["next_open"]
    without_price: Literal["cancel"]


class Delisting(StrEnum):
    """What a share is worth when it leaves the exchange and nobody says what was paid for it."""

    STOP = "announced_amount_or_stop"
    NOTHING = "announced_amount_or_nothing"
    LAST_PRICE = "announced_amount_or_last_price"


class Exit(Strict):
    """Any of the conditions, or the time limit. Stops inside a day need more than daily bars."""

    any: Annotated[list[Condition], Field(max_length=5)]
    max_sessions: Annotated[int, Field(ge=1, le=MAX_SESSIONS)]
    fill: Literal["next_open"]
    without_price: Literal["retry_next_session"]
    delisting: Delisting


class Risk(Strict):
    """Smaller positions in what moves more. It is a guide for the size, not a limit to losses."""

    fraction: Annotated[Exact, Field(gt=0, le=Decimal("0.1"))]
    atr_sessions: Sessions
    atr_times: Annotated[Exact, Field(gt=0, le=20)]


class Sizing(Strict):
    initial_cash: Annotated[Exact, Field(ge=100, le=1_000_000_000)]
    position_fraction: Annotated[Exact, Field(gt=0, le=1)]
    risk: Risk | None


class Priority(StrEnum):
    DOLLAR_VOLUME = "dollar_volume"
    INSTRUMENT_ID = "instrument_id"


class Portfolio(Strict):
    max_positions: Annotated[int, Field(ge=1, le=50)]
    volume_fraction: Annotated[Exact, Field(gt=0, le=Decimal("0.1"))]
    volume_sessions: Sessions
    priority: Priority
    short_selling: Literal[False]
    margin: Literal[False]


class Costs(Strict):
    """Basis points against us in every fill. Assumptions, not a measure of the market."""

    commission_per_order: Annotated[Exact, Field(ge=0, le=1000)]
    slippage_bps_optimistic: Annotated[Exact, Field(ge=0, le=2000)]
    slippage_bps_base: Annotated[Exact, Field(ge=0, le=2000)]
    slippage_bps_stress: Annotated[Exact, Field(ge=0, le=2000)]

    @model_validator(mode="after")
    def _worse_each_time(self) -> Self:
        if not self.slippage_bps_optimistic <= self.slippage_bps_base <= self.slippage_bps_stress:
            raise PydanticCustomError(
                "cost_order", "El slippage debe ir de menos a más: optimista, base y estrés."
            )
        return self


Day = Annotated[date, Field(ge=FIRST_DAY, le=LAST_DAY)]


class Validation(Strict):
    """The last part is kept apart: it is only for checking, once the rules are decided."""

    snapshot_id: uuid.UUID
    start: Day
    in_sample_end: Day
    out_of_sample_start: Day
    end: Day

    @model_validator(mode="after")
    def _in_order(self) -> Self:
        if not self.start < self.in_sample_end < self.out_of_sample_start < self.end:
            raise PydanticCustomError(
                "date_order",
                "Las fechas deben ir en orden: inicio, fin del ajuste, inicio de la prueba "
                "final y fin.",
            )
        return self


class StrategyRules(Strict):
    """All but the dates and the data. It is what a template can offer."""

    schema_version: Literal["1.0"]
    bar: Literal["1d"]
    decided: Literal["after_close"]
    metadata: Metadata
    universe: Universe
    entry: Entry
    exit: Exit
    sizing: Sizing
    portfolio: Portfolio
    costs: Costs


class StrategyDefinition(StrategyRules):
    validation: Validation


def to_json(definition: StrategyDefinition) -> dict[str, Any]:
    return definition.model_dump(mode="json")


def digest(definition: StrategyDefinition) -> str:
    text = json.dumps(
        to_json(definition), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(text.encode()).hexdigest()


def sessions_needed(definition: StrategyRules) -> int:
    """How many sessions before the first signal have to exist."""
    needed = [definition.portfolio.volume_sessions]
    if definition.universe.liquidity:
        needed.append(definition.universe.liquidity.sessions)
    if definition.sizing.risk:
        needed.append(definition.sizing.risk.atr_sessions)
    for condition in [*definition.entry.all, *definition.exit.any]:
        for operand in (condition.left, condition.right):
            if isinstance(operand, BarValue):
                needed.append(operand.sessions_ago)
            elif isinstance(operand, Rolling | Change):
                needed.append(operand.sessions)
    return max(needed)
