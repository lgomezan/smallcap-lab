import uuid
from datetime import UTC, datetime

from fastapi import APIRouter
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import error_responses
from app.db.session import Db
from app.modules.content.service import published_lessons
from app.modules.identity.deps import CurrentIdentity
from app.modules.learning import curriculum
from app.modules.learning.models import LearnerProfile
from app.modules.learning.schemas import (
    AcademyMap,
    ExperienceLevel,
    Goal,
    LearningDashboard,
    NextAction,
    OnboardingOut,
    OnboardingUpdate,
)

router = APIRouter()


def _read_onboarding(db: Session, user_id: uuid.UUID) -> OnboardingOut:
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
    return _read_onboarding(db, identity.user.id)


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
    return _read_onboarding(db, identity.user.id)


@router.get("/me/learning-dashboard", tags=["me"], responses=error_responses(401))
def learning_dashboard(identity: CurrentIdentity, db: Db) -> LearningDashboard:
    onboarding = _read_onboarding(db, identity.user.id)
    lessons = published_lessons(db)
    if not onboarding.completed:
        next_action = NextAction.COMPLETE_ONBOARDING
    else:
        next_action = NextAction.START_LEARNING if lessons else NextAction.WAIT_FOR_CONTENT
    return LearningDashboard(
        onboarding=onboarding,
        total_modules=len(curriculum.PLAN),
        published_modules=len({lesson.module_code for lesson in lessons}),
        progress_percent=None,
        next_action=next_action,
        next_lesson=lessons[0] if next_action is NextAction.START_LEARNING else None,
    )


@router.get("/academy/modules", tags=["academy"], responses=error_responses(401))
def academy_modules(identity: CurrentIdentity, db: Db) -> AcademyMap:
    modules = curriculum.academy_modules([x.module_code for x in published_lessons(db)])
    return AcademyMap(modules=modules, published_modules=sum(m.published for m in modules))
