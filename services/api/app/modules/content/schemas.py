"""Editorial content. Drafts may be incomplete; `missing_fields` decides what can be published."""

import uuid
from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

SLUG = r"^[a-z0-9]+(-[a-z0-9]+)*$"
Slug = Annotated[str, StringConstraints(pattern=SLUG, max_length=80)]
Line = Annotated[str, StringConstraints(strip_whitespace=True, max_length=400)]
Prose = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20_000)]
ModuleCode = Annotated[str, StringConstraints(pattern=r"^A(0[1-9]|1[0-2])$")]


def _https(value: str) -> str:
    if value and not value.startswith("https://"):
        raise ValueError("must start with https://")
    return value


HttpsUrl = Annotated[str, StringConstraints(max_length=500), AfterValidator(_https)]
Lines = Annotated[list[Line], Field(max_length=20)]
Slugs = Annotated[list[Slug], Field(max_length=20)]


class Kind(StrEnum):
    LESSON = "lesson"
    PLATFORM = "platform"
    PERSON = "person"
    TERM = "term"
    QUIZ = "quiz"


IN_MODULE = {Kind.LESSON, Kind.QUIZ}


class State(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    RETIRED = "retired"


class Level(StrEnum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class Figure(StrEnum):
    """Interactive figures built into the web; content can only pick one of these."""

    ORDER_BOOK = "order_book"
    DILUTION = "dilution"
    CANDLES = "candles"
    SPLIT = "split"
    DRAWDOWN = "drawdown"
    POSITION_SIZE = "position_size"


class _Content(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Line = ""
    summary: Line = ""
    source_ids: Slugs = []


class LessonContent(_Content):
    """Prose fields are Markdown without HTML."""

    kind: Literal["lesson"] = "lesson"
    minutes: int = Field(default=8, ge=1, le=60)
    objectives: Lines = []
    body: Prose = ""
    figure: Figure | None = None
    example: Prose = ""
    mistake: Prose = ""
    exercise: Prose = ""
    solution: Prose = ""
    takeaways: Lines = []


class _ReferenceContent(_Content):
    official_url: HttpsUrl = ""
    level: Level = Level.BEGINNER
    checked_on: date | None = None
    small_caps: Prose = ""
    limitations: Lines = []
    lesson_slugs: Slugs = []


class PlatformContent(_ReferenceContent):
    kind: Literal["platform"] = "platform"
    category: Line = ""
    audience: Line = ""
    uses: Lines = []
    pricing: Line = ""


class PersonContent(_ReferenceContent):
    kind: Literal["person"] = "person"
    strategy_family: Line = ""
    teachings: Lines = []
    observable_rules: Lines = []
    discretionary: Lines = []
    unverified_claims: Lines = []


class TermContent(_Content):
    """Glossary entry: `title` is the term and `summary` its short definition."""

    kind: Literal["term"] = "term"
    aliases: Lines = []
    advanced: Prose = ""
    formula: Line = ""
    example: Prose = ""
    risk_note: Prose = ""
    related_slugs: Slugs = []
    lesson_slugs: Slugs = []


class QuizQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt: Line = ""
    options: Annotated[list[Line], Field(max_length=5)] = []
    correct: int = Field(default=0, ge=0, le=4, description="Index of the right option.")
    rationale: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""
    lesson_slug: Slug | None = Field(default=None, description="Lesson to review after a miss.")

    def is_complete(self) -> bool:
        return (
            all((self.prompt, self.rationale, self.lesson_slug, *self.options))
            and len(self.options) >= 2
            and len(set(self.options)) == len(self.options)
            and self.correct < len(self.options)
        )


QUIZ_MIN, QUIZ_MAX = 4, 8


class QuizContent(_Content):
    """Sources are optional: every question points to a lesson that cites its own."""

    kind: Literal["quiz"] = "quiz"
    questions: Annotated[list[QuizQuestion], Field(max_length=QUIZ_MAX)] = []


Content = Annotated[
    LessonContent | PlatformContent | PersonContent | TermContent | QuizContent,
    Field(discriminator="kind"),
]

_MAY_BE_EMPTY = {"figure", "lesson_slugs", "aliases", "formula"}


def missing_fields(content: BaseModel) -> list[str]:
    """Everything a learner must be able to read, sources included, before publication."""
    optional = _MAY_BE_EMPTY | ({"source_ids"} if isinstance(content, QuizContent) else set())
    missing = [
        name
        for name, value in content
        if name not in optional and (value is None or value == "" or value == [])
    ]
    if isinstance(content, QuizContent) and content.questions:
        enough = len(content.questions) >= QUIZ_MIN
        if not enough or not all(q.is_complete() for q in content.questions):
            missing.append("questions")
    return missing


class SourceIn(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]
    publisher: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)
    ]
    url: Annotated[HttpsUrl, StringConstraints(min_length=12)]
    published_on: date | None = None
    checked_on: date
    language: Literal["es", "en"] = "en"
    level: Level = Level.BEGINNER
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    small_cap_note: Line = ""
    rights: Line = ""


class SourceOut(SourceIn):
    model_config = ConfigDict(from_attributes=True)

    id: str


class LessonSummary(BaseModel):
    slug: str
    module_code: str
    title: str
    summary: str
    minutes: int


class CourseOut(BaseModel):
    code: str
    title: str
    summary: str
    suggested_before: str | None
    lessons: list[LessonSummary]


class PublishedInfo(BaseModel):
    version: int
    published_at: datetime
    sources: list[SourceOut]


class TermSummary(BaseModel):
    slug: str
    title: str
    summary: str
    aliases: list[str]


class TermOut(PublishedInfo):
    slug: str
    content: TermContent
    related: list[TermSummary]
    lessons: list[LessonSummary] = Field(description="Lessons about it that are published now.")


class GlossaryPage(BaseModel):
    items: list[TermSummary]
    total: int = Field(description="Matches for this search.")


class LessonOut(PublishedInfo):
    slug: str
    module_code: str
    module_title: str
    content: LessonContent
    position: int = Field(description="1-based position among the module's published lessons.")
    module_lessons: list[LessonSummary]
    previous: LessonSummary | None
    next: LessonSummary | None
    terms: list[TermSummary] = Field(description="Glossary entries linked to this lesson.")


class ResourceOut(PublishedInfo):
    slug: str
    content: Annotated[PlatformContent | PersonContent, Field(discriminator="kind")]
    lessons: list[LessonSummary] = Field(description="Related lessons that are published now.")


class ResourceLibrary(BaseModel):
    resources: list[ResourceOut]
    sources: list[SourceOut]


class ItemCreate(BaseModel):
    slug: Slug
    module_code: ModuleCode | None = None
    content: Content


class DraftUpdate(BaseModel):
    content: Content


class VersionRef(BaseModel):
    version: int = Field(description="The version the editor is looking at.")


class VersionInfo(BaseModel):
    number: int
    state: State
    updated_at: datetime
    published_at: datetime | None
    from_seed: bool


class VersionOut(VersionInfo):
    content: Content
    missing: list[str]


class ItemSummary(BaseModel):
    id: uuid.UUID
    kind: Kind
    slug: str
    module_code: str | None
    title: str
    published_version: int | None
    draft_version: int | None


class ItemDetail(ItemSummary):
    latest: VersionOut
    versions: list[VersionInfo]
