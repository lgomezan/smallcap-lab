import uuid
from datetime import UTC, datetime

from fastapi import APIRouter
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import error_responses
from app.db.session import Db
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
    return LearningDashboard(
        onboarding=onboarding,
        total_modules=len(curriculum.MODULES),
        published_modules=curriculum.PUBLISHED_COUNT,
        progress_percent=None,
        next_action=(
            NextAction.WAIT_FOR_CONTENT if onboarding.completed else NextAction.COMPLETE_ONBOARDING
        ),
    )


@router.get("/academy/modules", tags=["academy"], responses=error_responses(401))
def academy_modules(identity: CurrentIdentity) -> AcademyMap:
    return AcademyMap(
        modules=list(curriculum.MODULES), published_modules=curriculum.PUBLISHED_COUNT
    )
