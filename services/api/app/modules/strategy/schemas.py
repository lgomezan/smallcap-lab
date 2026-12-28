import uuid
from datetime import datetime
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.modules.strategy.describe import Line, LineChange, Problem
from app.modules.strategy.dsl import StrategyDefinition

Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class IdeaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class Origin(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["blank", "template", "idea", "case", "copy"]
    template_id: Annotated[str, StringConstraints(max_length=60)] | None = None
    case_id: uuid.UUID | None = None
    copied_from: uuid.UUID | None = None
    copied_version: Annotated[int, Field(ge=1, le=1_000_000)] | None = None

    @model_validator(mode="after")
    def _only_its_own(self) -> Self:
        given = {
            name
            for name in ("template_id", "case_id", "copied_from", "copied_version")
            if getattr(self, name) is not None
        }
        wanted = {
            "template": {"template_id"},
            "case": {"case_id"},
            "copy": {"copied_from", "copied_version"},
        }.get(self.kind, set())
        if given != wanted:
            raise ValueError("origin does not match")
        return self


class StrategyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    definition: StrategyDefinition
    reviewed: Literal[True]  # a person has read the summary and says so
    origin: Origin


class VersionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base_version: Annotated[int, Field(ge=1, le=1_000_000)]
    definition: StrategyDefinition
    reviewed: Literal[True]
    reason: Reason


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid")

    strategy_id: uuid.UUID
    version: Annotated[int, Field(ge=1, le=1_000_000)]


class ReviewIn(BaseModel):
    """Whatever the form has so far: what is wrong comes back explained instead of rejected."""

    model_config = ConfigDict(extra="forbid")

    definition: dict[str, Any]
    against: Base | None = None


class Check(BaseModel):
    """`blocks`: it can be saved, but not simulated with these data."""

    level: Literal["blocks", "warning"]
    message: str


class Review(BaseModel):
    problems: list[Problem]  # with any of them it cannot be saved
    lines: list[Line]
    checks: list[Check]
    changes: list[LineChange] | None  # against the version asked for
    sha256: str | None


class VersionRef(BaseModel):
    number: int
    created_at: datetime
    reason: str
    sha256: str


class StrategyVersionOut(VersionRef):
    definition: StrategyDefinition
    lines: list[Line]
    checks: list[Check]


class StrategySummary(BaseModel):
    id: uuid.UUID
    title: str  # of the last version, like the hypothesis
    hypothesis: str
    created_at: datetime
    updated_at: datetime
    versions: int


class OriginOut(BaseModel):
    kind: str
    template_id: str | None
    case_id: uuid.UUID | None
    copied_from: uuid.UUID | None
    copied_version: int | None


class StrategyOut(StrategySummary):
    origin: OriginOut
    history: list[VersionRef]
    version: StrategyVersionOut


class RecordedVersion(VersionRef):
    definition: dict[str, Any]


class StrategyRecord(BaseModel):
    """For the person's own copy of their data."""

    id: uuid.UUID
    created_at: datetime
    origin: OriginOut
    versions: list[RecordedVersion]
