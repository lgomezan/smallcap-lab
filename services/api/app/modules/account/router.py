"""Everything the platform keeps about one person, in a file they can take away."""

from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.errors import error_responses
from app.db.session import Db
from app.modules.backtest import journal, looks
from app.modules.backtest import runs as backtest_runs
from app.modules.backtest.schemas import EntryOut, LookRecord, RunRecord
from app.modules.identity import service as identity_service
from app.modules.identity.deps import AppSettings, CurrentIdentity
from app.modules.identity.schemas import SessionOut, UserOut
from app.modules.learning import progress
from app.modules.learning.router import read_onboarding
from app.modules.learning.schemas import AttemptOut, LessonRecord, OnboardingOut
from app.modules.mentor import service as mentor_service
from app.modules.mentor.schemas import ExchangeOut
from app.modules.research import service as research_service
from app.modules.research.schemas import CaseRecord
from app.modules.screener import service as screener_service
from app.modules.screener.schemas import RunSummary
from app.modules.strategy import service as strategy_service
from app.modules.strategy.schemas import StrategyRecord

router = APIRouter(tags=["me"])

NOTICE = (
    "SINTÉTICO/DEMO: las empresas, los precios y los resultados que aparecen en los ejemplos de "
    "los tests y del mentor son inventados. Este archivo no contiene datos de mercado."
)


class AccountExport(BaseModel):
    notice: str
    exported_at: datetime
    account: UserOut
    onboarding: OnboardingOut
    lessons: list[LessonRecord]
    quiz_attempts: list[AttemptOut]
    mentor_exchanges: list[ExchangeOut]
    screener_runs: list[RunSummary]  # what was asked, without the market data it found
    research_cases: list[CaseRecord]
    strategies: list[StrategyRecord]
    backtests: list[RunRecord]  # each one has its own complete download
    seen_dates: list[LookRecord]
    experiment_journal: list[EntryOut]
    sessions: list[SessionOut]


@router.get("/me/export", responses=error_responses(401))
def export_my_data(identity: CurrentIdentity, db: Db, settings: AppSettings) -> AccountExport:
    user_id = identity.user.id
    return AccountExport(
        notice=NOTICE,
        exported_at=datetime.now(UTC),
        account=UserOut.model_validate(identity.user),
        onboarding=read_onboarding(db, user_id),
        lessons=progress.export_lessons(db, user_id),
        quiz_attempts=progress.export_attempts(db, user_id),
        mentor_exchanges=mentor_service.history(db, user_id, limit=None),
        screener_runs=screener_service.my_runs(db, user_id),
        research_cases=research_service.export(db, user_id),
        strategies=strategy_service.export(db, user_id),
        backtests=backtest_runs.records(db, user_id),
        seen_dates=looks.export(db, user_id),
        experiment_journal=journal.export(db, user_id),
        sessions=identity_service.my_sessions(db, settings, identity.session),
    )
