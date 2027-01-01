import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Path
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import error_responses
from app.db.session import Db
from app.modules.content.schemas import SLUG, ModuleCode
from app.modules.content.service import published_lessons
from app.modules.identity.deps import CurrentIdentity
from app.modules.learning import curriculum, progress
from app.modules.learning.models import LearnerProfile
from app.modules.learning.schemas import (
    AcademyMap,
    AttemptOut,
    AttemptSummary,
    ExperienceLevel,
    Goal,
    LearningDashboard,
    LearningProgress,
    LessonProgressOut,
    LessonProgressUpdate,
    NextAction,
    OnboardingOut,
    OnboardingUpdate,
    QuizOut,
    QuizSubmission,
)

router = APIRouter()
SlugPath = Annotated[str, Path(pattern=SLUG, max_length=80)]


def read_onboarding(db: Session, user_id: uuid.UUID) -> OnboardingOut:
    profile = db.get(LearnerProfile, user_id)
    if profile is None:
        return OnboardingOut(completed=False)
    return OnboardingOut(
        completed=True,
        experience_level=(
            ExperienceLevel(profile.experience_level) if profile.experience_level else None
        ),
        goals=[Goal(g) for g in profile.goals],
        weekly_minutes=profile.weekly_minutes,
        locale="es",
        risk_acknowledged_at=profile.risk_acknowledged_at,
    )


@router.get("/me/onboarding", tags=["me"], responses=error_responses(401))
def get_onboarding(identity: CurrentIdentity, db: Db) -> OnboardingOut:
    return read_onboarding(db, identity.user.id)


@router.put("/me/onboarding", tags=["me"], responses=error_responses(401, 403, 422))
def save_onboarding(body: OnboardingUpdate, identity: CurrentIdentity, db: Db) -> OnboardingOut:
    now = datetime.now(UTC)
    answers = {
        "experience_level": body.experience_level.value if body.experience_level else None,
        "goals": [g.value for g in body.goals],
        "weekly_minutes": body.weekly_minutes,
        "locale": body.locale,
    }
    # The first acknowledgement date is preserved when preferences are edited later.
    db.execute(
        insert(LearnerProfile)
        .values(user_id=identity.user.id, risk_acknowledged_at=now, **answers)
        .on_conflict_do_update(
            index_elements=[LearnerProfile.user_id], set_={**answers, "updated_at": now}
        )
    )
    db.commit()
    return read_onboarding(db, identity.user.id)


@router.get("/me/learning-dashboard", tags=["me"], responses=error_responses(401))
def learning_dashboard(identity: CurrentIdentity, db: Db) -> LearningDashboard:
    user_id = identity.user.id
    onboarding = read_onboarding(db, user_id)
    mine = progress.learning_progress(db, user_id)
    action, lesson, quiz = progress.next_step(db, user_id, mine)
    if not onboarding.completed:
        action, lesson, quiz = NextAction.COMPLETE_ONBOARDING, None, None
    return LearningDashboard(
        onboarding=onboarding,
        total_modules=len(curriculum.PLAN),
        published_modules=len(mine.modules),
        progress=mine,
        next_action=action,
        next_lesson=lesson,
        next_quiz=quiz,
        recent_attempts=progress.list_attempts(db, user_id, limit=3),
    )


@router.get("/me/progress", tags=["me"], responses=error_responses(401))
def get_progress(identity: CurrentIdentity, db: Db) -> LearningProgress:
    return progress.learning_progress(db, identity.user.id)


@router.delete("/me/progress", tags=["me"], status_code=204, responses=error_responses(401, 403))
def reset_progress(identity: CurrentIdentity, db: Db) -> None:
    progress.reset_all(db, identity.user.id)


@router.put(
    "/me/lessons/{slug}/progress", tags=["me"], responses=error_responses(401, 403, 404, 422)
)
def save_lesson_progress(
    slug: SlugPath, body: LessonProgressUpdate, identity: CurrentIdentity, db: Db
) -> LessonProgressOut:
    return progress.save_lesson(db, identity.user.id, slug, body.status)


@router.delete(
    "/me/lessons/{slug}/progress",
    tags=["me"],
    status_code=204,
    responses=error_responses(401, 403, 404, 422),
)
def reset_lesson_progress(slug: SlugPath, identity: CurrentIdentity, db: Db) -> None:
    progress.reset_lesson(db, identity.user.id, slug)


@router.get("/quizzes/{module_code}", tags=["quizzes"], responses=error_responses(401, 404, 422))
def get_quiz(module_code: ModuleCode, identity: CurrentIdentity, db: Db) -> QuizOut:
    return progress.get_quiz(db, module_code)


@router.post(
    "/quizzes/{module_code}/attempts",
    tags=["quizzes"],
    status_code=201,
    responses=error_responses(401, 403, 404, 409, 422, 429),
)
def submit_quiz(
    module_code: ModuleCode, body: QuizSubmission, identity: CurrentIdentity, db: Db
) -> AttemptOut:
    return progress.submit_quiz(db, identity.user.id, module_code, body)


@router.get("/me/quiz-attempts", tags=["quizzes"], responses=error_responses(401, 422))
def list_quiz_attempts(
    identity: CurrentIdentity, db: Db, module_code: ModuleCode | None = None
) -> list[AttemptSummary]:
    return progress.list_attempts(db, identity.user.id, module_code)


@router.get(
    "/me/quiz-attempts/{attempt_id}", tags=["quizzes"], responses=error_responses(401, 404, 422)
)
def get_quiz_attempt(attempt_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> AttemptOut:
    return progress.get_attempt(db, identity.user.id, attempt_id)


@router.get("/academy/modules", tags=["academy"], responses=error_responses(401))
def academy_modules(identity: CurrentIdentity, db: Db) -> AcademyMap:
    modules = curriculum.academy_modules([x.module_code for x in published_lessons(db)])
    return AcademyMap(modules=modules, published_modules=sum(m.published for m in modules))
