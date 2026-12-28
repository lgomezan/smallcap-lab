import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator
from pydantic import Field as Limits

from app.modules.market.dataset import Exchange, InstrumentType
from app.modules.market.schemas import AsOf, DatasetRef
from app.modules.screener.engine import Availability, Field, Flag, Missing, Verdict

Bound = Annotated[
    Decimal, Limits(ge=-1_000_000_000_000_000, le=1_000_000_000_000_000, decimal_places=6)
]


class CriterionIn(BaseModel):
    """Limits included. Changes and distances are ratios: 0.05 is 5 %."""

    model_config = ConfigDict(extra="forbid")

    field: Field
    minimum: Bound | None = None
    maximum: Bound | None = None

    @model_validator(mode="after")
    def _makes_sense(self) -> Self:
        if self.minimum is None and self.maximum is None:
            raise ValueError("no limits")
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("minimum above maximum")
        return self


class ScreenerDefinition(BaseModel):
    """Only these fields and this comparison exist: there is nothing to execute."""

    model_config = ConfigDict(extra="forbid")

    instrument_types: Annotated[set[InstrumentType], Limits(min_length=1)]
    exchanges: Annotated[set[Exchange], Limits(min_length=1)]
    match: Literal["all", "any"] = "all"
    criteria: Annotated[list[CriterionIn], Limits(min_length=1, max_length=len(Field))]
    exclude_flags: set[Flag] = set()
    order_by: Field | None = None
    descending: bool = True

    @model_validator(mode="after")
    def _one_criterion_per_field(self) -> Self:
        if len({c.field for c in self.criteria}) != len(self.criteria):
            raise ValueError("repeated field")
        return self


class ScreenerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    snapshot_id: uuid.UUID
    as_of: AsOf
    definition: ScreenerDefinition


class RunRequest(ScreenerRequest):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class CriterionReport(BaseModel):
    """What a limit did by itself, among the instruments that it was applied to."""

    field: Field
    met: int
    not_met: int
    missing: dict[Missing, int]
    availability: Availability


class RowOut(BaseModel):
    id: uuid.UUID
    symbol: str
    name: str
    exchange: Exchange
    instrument_type: InstrumentType
    verdict: Verdict
    values: dict[Field, Decimal]
    missing: dict[Field, Missing]
    flags: list[Flag]
    market_cap_period: date | None


class ScreenerResult(BaseModel):
    dataset: DatasetRef
    universe_complete: bool
    as_of: datetime
    session: date  # the last one closed by then: its close is the price
    engine_version: str
    result_sha256: str
    definition: ScreenerDefinition
    counts: dict[Verdict, int]
    criteria: list[CriterionReport]
    total: int  # rows with what was asked to be shown, in all pages
    rows: list[RowOut]


class RunSummary(BaseModel):
    id: uuid.UUID
    name: str
    created_at: datetime
    as_of: datetime
    dataset: DatasetRef
    definition: ScreenerDefinition
    matched: int
    result_sha256: str


class RunOut(ScreenerResult):
    id: uuid.UUID
    name: str
    created_at: datetime
    export_allowed: bool


class Verification(BaseModel):
    """The search, made again from scratch with the same data."""

    identical: bool
    engine_version: str  # the one used now
    result_sha256: str
