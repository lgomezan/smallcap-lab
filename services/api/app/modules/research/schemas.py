import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.modules.market.schemas import AsOf, DatasetRef


def _text(maximum: int, minimum: int = 0) -> StringConstraints:
    return StringConstraints(strip_whitespace=True, min_length=minimum, max_length=maximum)


class CaseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[str, _text(120, 1)]
    snapshot_id: uuid.UUID
    instrument_id: uuid.UUID
    as_of: AsOf
    run_id: uuid.UUID | None = None  # the saved search it came from


class AdvanceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    after: AsOf  # where the person was: pressing twice does not reveal two sessions
    sessions: Annotated[int, Field(ge=1, le=20)] = 1


class NoteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base_revision: Annotated[int, Field(ge=0, le=1_000_000)]  # the one being corrected; 0 if none
    hypothesis: Annotated[str, _text(4000, 1)]
    against: Annotated[list[Annotated[str, _text(2000, 1)]], Field(max_length=5)] = []
    observations: Annotated[str, _text(10_000)] = ""


class NoteOut(BaseModel):
    revision: int
    as_of: datetime  # how far its author had seen
    created_at: datetime
    hypothesis: str
    against: list[str]
    observations: str


class CaseSummary(BaseModel):
    id: uuid.UUID
    title: str
    symbol: str  # the ticker at `as_of`
    dataset: DatasetRef
    started_as_of: datetime
    as_of: datetime
    created_at: datetime
    revisions: int


class LinkedRun(BaseModel):
    id: uuid.UUID
    name: str


class CaseOut(CaseSummary):
    instrument_id: uuid.UUID
    universe_complete: bool
    can_advance: bool
    run: LinkedRun | None
    note: NoteOut | None  # the last one


class CaseRecord(CaseSummary):
    """For the person's own copy of their data."""

    notes: list[NoteOut]
