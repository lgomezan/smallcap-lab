"""Historical screener. It describes a day of the past: it recommends nothing."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Response

from app.core.errors import error_responses
from app.db.session import Db
from app.modules.identity.deps import CurrentIdentity
from app.modules.market.router import Bars
from app.modules.screener import service
from app.modules.screener.schemas import (
    RunOut,
    RunRequest,
    RunSummary,
    ScreenerRequest,
    ScreenerResult,
    Verification,
)

router = APIRouter(tags=["screener"], responses=error_responses(401, 422))

Show = Annotated[Literal["matched", "excluded"], Query()]
Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0, le=100_000)]


@router.post("/screeners/preview", responses=error_responses(403, 404, 409, 503))
def preview_screener(
    body: ScreenerRequest,
    identity: CurrentIdentity,
    db: Db,
    store: Bars,
    show: Show = "matched",
    limit: Limit = 50,
    offset: Offset = 0,
) -> ScreenerResult:
    """Answers without storing anything."""
    return service.preview(
        db, store, identity.user.id, body, matched=show == "matched", limit=limit, offset=offset
    )


@router.post("/screeners/runs", status_code=201, responses=error_responses(403, 404, 409, 503))
def create_screener_run(
    body: RunRequest, identity: CurrentIdentity, db: Db, store: Bars
) -> RunSummary:
    return service.save(db, store, identity.user.id, body)


@router.get("/screeners/runs")
def list_screener_runs(identity: CurrentIdentity, db: Db) -> list[RunSummary]:
    return service.my_runs(db, identity.user.id)


@router.get("/screeners/runs/{run_id}", responses=error_responses(404, 409))
def read_screener_run(
    run_id: uuid.UUID,
    identity: CurrentIdentity,
    db: Db,
    show: Show = "matched",
    limit: Limit = 50,
    offset: Offset = 0,
) -> RunOut:
    return service.read(
        db, identity.user.id, run_id, matched=show == "matched", limit=limit, offset=offset
    )


@router.post("/screeners/runs/{run_id}/verification", responses=error_responses(403, 404, 409, 503))
def verify_screener_run(
    run_id: uuid.UUID, identity: CurrentIdentity, db: Db, store: Bars
) -> Verification:
    return service.verify(db, store, identity.user.id, run_id)


@router.get(
    "/screeners/runs/{run_id}/export.csv",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}}, **error_responses(403, 404, 409)},
)
def export_screener_run(run_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> Response:
    session, text = service.export(db, identity.user.id, run_id)
    # The mark at the start is what makes Excel read the accents.
    return Response(
        ("\ufeff" + text).encode(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="screener-{session}.csv"'},
    )


@router.delete("/screeners/runs/{run_id}", status_code=204, responses=error_responses(403, 404))
def delete_screener_run(run_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> None:
    service.delete(db, identity.user.id, run_id)
