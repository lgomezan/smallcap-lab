import uuid
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

from app.modules.content.schemas import LessonSummary


class ExperienceLevel(StrEnum):
    NONE = "none"
    BASIC = "basic"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class Goal(StrEnum):
    UNDERSTAND_MARKET = "understand_market"
    READ_CHARTS = "read_charts"
    MANAGE_RISK = "manage_risk"
    RESEARCH_HISTORY = "research_history"
    TEST_STRATEGIES = "test_strategies"


Goals = Annotated[
    list[Goal], Field(max_length=len(Goal)), AfterValidator(lambda v: list(dict.fromkeys(v)))
]


class OnboardingUpdate(BaseModel):
    """The diagnostic is optional (nulls / empty list); the risk notice is not."""

    experience_level: ExperienceLevel | None = None
    goals: Goals = []
    weekly_minutes: int | None = Field(default=None, ge=15, le=2400)
    locale: Literal["es"] = "es"
    risk_acknowledged: Literal[True]


class OnboardingOut(BaseModel):
    completed: bool
    experience_level: ExperienceLevel | None = None
    goals: list[Goal] = []
    weekly_minutes: int | None = None
    locale: Literal["es"] = "es"
    risk_acknowledged_at: datetime | None = None


class Release(StrEnum):
    E1 = "E1"
    E2 = "E2"
    E3 = "E3"


class AcademyModule(BaseModel):
    code: str
    title: str
    summary: str
    planned_release: Release
    lessons: int
    published: bool


class AcademyMap(BaseModel):
    modules: list[AcademyModule]
    published_modules: int


class LessonStatus(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class LessonProgressUpdate(BaseModel):
    """`in_progress` is sent on opening a lesson and never undoes a completed one."""

    status: Literal[LessonStatus.IN_PROGRESS, LessonStatus.COMPLETED]


class LessonProgressOut(BaseModel):
    slug: str
    status: LessonStatus


class LessonRecord(LessonProgressOut):
    module_code: str
    version: int
    updated_at: datetime
    completed_at: datetime | None


class QuizStanding(BaseModel):
    title: str
    questions: int
    attempts: int
    last_score: int | None
    last_total: int | None


class ModuleProgress(BaseModel):
    """Only counts what is published now."""

    code: str
    title: str
    total_lessons: int
    completed_lessons: int
    quiz: QuizStanding | None
    completed: bool = Field(description="Every lesson completed and the quiz answered once.")


class LearningProgress(BaseModel):
    total_lessons: int
    completed_lessons: int
    percent: int
    modules: list[ModuleProgress]
    lessons: list[LessonProgressOut]
    review: list[LessonSummary] = Field(
        description="Lessons behind the questions missed in the latest attempt at each quiz."
    )


class QuizQuestionOut(BaseModel):
    """What is sent before answering: neither the right option nor its explanation."""

    prompt: str
    options: list[str]


class QuizOut(BaseModel):
    module_code: str
    module_title: str
    version: int
    title: str
    summary: str
    questions: list[QuizQuestionOut]


class QuizSubmission(BaseModel):
    version: int = Field(description="The version the learner has just read.")
    answers: Annotated[list[Annotated[int, Field(ge=0, le=4)]], Field(max_length=8)]


class AttemptSummary(BaseModel):
    id: uuid.UUID
    module_code: str
    title: str
    score: int
    total: int
    created_at: datetime


class AnswerReview(BaseModel):
    prompt: str
    options: list[str]
    chosen: int
    correct: int
    rationale: str
    lesson: LessonSummary | None


class AttemptOut(AttemptSummary):
    module_title: str
    version: int
    answers: list[AnswerReview]


class NextAction(StrEnum):
    COMPLETE_ONBOARDING = "complete_onboarding"
    START_LEARNING = "start_learning"
    CONTINUE_LEARNING = "continue_learning"
    TAKE_QUIZ = "take_quiz"
    ALL_DONE = "all_done"
    WAIT_FOR_CONTENT = "wait_for_content"


class LearningDashboard(BaseModel):
    onboarding: OnboardingOut
    total_modules: int
    published_modules: int
    progress: LearningProgress
    next_action: NextAction
    next_lesson: LessonSummary | None
    next_quiz: str | None = Field(description="Module code of the quiz to answer next.")
    recent_attempts: list[AttemptSummary]
