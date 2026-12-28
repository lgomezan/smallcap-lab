from typing import Annotated

from fastapi import APIRouter, Query

from app.core.errors import error_responses
from app.db.session import Db
from app.modules.content.schemas import SLUG
from app.modules.identity.deps import AppSettings, CurrentIdentity
from app.modules.mentor import service
from app.modules.mentor.provider import Model
from app.modules.mentor.schemas import ChatRequest, ExchangeOut, MentorOverview

router = APIRouter(tags=["mentor"])


@router.get("/mentor", responses=error_responses(401, 404, 422))
def mentor_overview(
    identity: CurrentIdentity,
    db: Db,
    model: Model,
    about: Annotated[str | None, Query(pattern=SLUG, max_length=80)] = None,
) -> MentorOverview:
    return service.overview(db, model, about)


@router.post("/mentor/chat", status_code=201, responses=error_responses(401, 403, 404, 422, 429))
def ask_mentor(
    body: ChatRequest, identity: CurrentIdentity, db: Db, settings: AppSettings, model: Model
) -> ExchangeOut:
    return service.ask(db, settings, identity.user.id, body, model)


@router.get("/me/mentor-exchanges", responses=error_responses(401))
def list_mentor_exchanges(identity: CurrentIdentity, db: Db) -> list[ExchangeOut]:
    return service.history(db, identity.user.id)


@router.delete("/me/mentor-exchanges", status_code=204, responses=error_responses(401, 403))
def delete_mentor_exchanges(identity: CurrentIdentity, db: Db) -> None:
    service.delete_history(db, identity.user.id)
