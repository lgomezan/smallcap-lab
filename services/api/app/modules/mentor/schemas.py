import uuid
from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.modules.content.schemas import Kind, Level, Slug, SourceOut


class Outcome(StrEnum):
    ANSWERED = "answered"
    REFERENCES = "references"
    NO_EVIDENCE = "no_evidence"


class Fallback(StrEnum):
    """Why the reply shows passages instead of a written answer."""

    NOT_CONFIGURED = "not_configured"
    BUDGET = "budget"
    DAILY_LIMIT = "daily_limit"
    PROVIDER_ERROR = "provider_error"
    UNVERIFIED = "unverified"


class ChatRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]
    about: Slug | None = Field(default=None, description="Lesson or term being read.")
    level: Level = Level.BEGINNER


class Segment(BaseModel):
    text: str
    citations: list[int] = Field(description="Positions in the list of citations.")


class CitationOut(BaseModel):
    position: int
    kind: Kind
    slug: str
    module_code: str | None
    title: str
    section: str
    excerpt: str
    version: int
    current: bool = Field(description="Whether this exact version is still the published one.")


class ExchangeOut(BaseModel):
    id: uuid.UUID
    question: str
    outcome: Outcome
    fallback: Fallback | None
    segments: list[Segment]
    citations: list[CitationOut]
    sources: list[SourceOut] = Field(description="Original sources behind the cited content.")
    quiz_modules: list[str] = Field(description="Published quizzes about the cited lessons.")
    created_at: datetime


class MentorContext(BaseModel):
    slug: str
    kind: Kind
    title: str


class MentorOverview(BaseModel):
    ai_enabled: bool
    about: MentorContext | None
    suggestions: list[str]
