"""Private strategies. Nothing here runs a simulation or sends an order."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.core.errors import error_responses
from app.db.session import Db
from app.modules.identity.deps import CurrentIdentity
from app.modules.strategy import ideas, service
from app.modules.strategy.describe import LineChange
from app.modules.strategy.schemas import (
    IdeaIn,
    Review,
    ReviewIn,
    StrategyIn,
    StrategyOut,
    StrategySummary,
    StrategyVersionOut,
    VersionIn,
)
from app.modules.strategy.templates import TEMPLATES, Template

router = APIRouter(prefix="/strategies", tags=["strategies"], responses=error_responses(401, 422))

Number = Annotated[int, Path(ge=1, le=1_000_000)]
Which = Annotated[int, Query(ge=1, le=1_000_000)]


@router.get("/templates")
def list_templates(identity: CurrentIdentity) -> list[Template]:
    """Educational examples. They have no dates or data: those are chosen by each person."""
    return TEMPLATES


@router.post("/ideas", responses=error_responses(403))
def read_idea(body: IdeaIn, identity: CurrentIdentity) -> ideas.IdeaOut:
    """Fixed patterns, no AI. The text is neither saved nor sent anywhere."""
    return ideas.read(body.text)


@router.post("/review", responses=error_responses(403, 404))
def review_strategy(body: ReviewIn, identity: CurrentIdentity, db: Db) -> Review:
    return service.review(db, identity.user.id, body)


@router.post("", status_code=201, responses=error_responses(403, 404, 409))
def create_strategy(body: StrategyIn, identity: CurrentIdentity, db: Db) -> StrategyOut:
    return service.create(db, identity.user.id, body)


@router.get("")
def list_strategies(identity: CurrentIdentity, db: Db) -> list[StrategySummary]:
    return service.my_strategies(db, identity.user.id)


@router.get("/{strategy_id}", responses=error_responses(404))
def read_strategy(strategy_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> StrategyOut:
    return service.read(db, identity.user.id, strategy_id)


@router.delete("/{strategy_id}", status_code=204, responses=error_responses(403, 404))
def delete_strategy(strategy_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> None:
    service.delete(db, identity.user.id, strategy_id)


@router.post("/{strategy_id}/versions", status_code=201, responses=error_responses(403, 404, 409))
def add_version(
    strategy_id: uuid.UUID, body: VersionIn, identity: CurrentIdentity, db: Db
) -> StrategyOut:
    return service.add_version(db, identity.user.id, strategy_id, body)


@router.get("/{strategy_id}/versions/{number}", responses=error_responses(404))
def read_version(
    strategy_id: uuid.UUID, number: Number, identity: CurrentIdentity, db: Db
) -> StrategyVersionOut:
    return service.read_version(db, identity.user.id, strategy_id, number)


@router.get("/{strategy_id}/changes", responses=error_responses(404))
def compare_versions(
    strategy_id: uuid.UUID, before: Which, after: Which, identity: CurrentIdentity, db: Db
) -> list[LineChange]:
    return service.compare(db, identity.user.id, strategy_id, before, after)
