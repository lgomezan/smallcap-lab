import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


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


class FilingPage(BaseModel):
    source: str
    rights: str
    cik: str
    as_of: datetime
    updated_at: datetime
    timing: str
    total: int
    items: list[FilingOut]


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
