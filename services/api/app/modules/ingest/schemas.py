import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

from app.modules.market.schemas import ActionOut, DatasetRef, FactOut

Filings = Literal["included", "not_linked", "not_ingested"]


class FilingOut(BaseModel):
    accession: str
    form: str
    filed_on: date
    period_end: date | None
    accepted_raw: str | None
    available_at: datetime
    items: str
    index_url: str
    document_url: str | None


class IssuerOut(BaseModel):
    """A company whose list of documents has been downloaded."""

    cik: str
    # Seen from today, to recognise the company: not what it was called on the date asked for.
    name_today: str | None
    former_names: str | None
    updated_at: datetime


class FilingPage(BaseModel):
    source: str
    rights: str
    cik: str
    as_of: datetime
    updated_at: datetime
    timing: str
    total: int
    items: list[FilingOut]


class TimelineEntry(BaseModel):
    """Something that became known, at the moment it could be read."""

    kind: Literal["action", "facts", "filing"]
    published_at: datetime | None  # None when the source does not say it, or not clearly
    available_at: datetime
    source: str
    action: ActionOut | None = None
    facts: list[FactOut] = []
    filing: FilingOut | None = None


class TimelineOut(BaseModel):
    dataset: DatasetRef
    as_of: datetime
    # Whether the documents of the company at the SEC are part of it, and if not, why.
    filings: Filings
    total: int
    items: list[TimelineEntry]  # newest first


class IngestionOut(BaseModel):
    id: uuid.UUID
    adapter: str
    adapter_version: str
    params: dict[str, str]
    status: Literal["running", "succeeded", "failed"]
    started_at: datetime
    finished_at: datetime | None
    error_code: str | None
    answers: int
    result_sha256: str | None
    snapshot_id: uuid.UUID | None
    stats: dict[str, int | bool | str]
