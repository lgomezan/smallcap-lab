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


class NextAction(StrEnum):
    COMPLETE_ONBOARDING = "complete_onboarding"
    START_LEARNING = "start_learning"
    WAIT_FOR_CONTENT = "wait_for_content"


class LearningDashboard(BaseModel):
    onboarding: OnboardingOut
    total_modules: int
    published_modules: int
    progress_percent: int | None = Field(
        description="Null until lesson progress is recorded (E1.3): it is not measured yet."
    )
    next_action: NextAction
    next_lesson: LessonSummary | None
