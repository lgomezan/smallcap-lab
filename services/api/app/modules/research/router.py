"""Private cases. The prices come from the market routes, asked at the case's own moment."""

import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Response

from app.core.errors import error_responses
from app.db.session import Db
from app.modules.identity.deps import CurrentIdentity
from app.modules.research import service
from app.modules.research.schemas import (
    AdvanceIn,
    CaseIn,
    CaseOut,
    CaseRecord,
    CaseSummary,
    NoteIn,
    NoteOut,
)
from app.modules.research.writing import as_text

router = APIRouter(prefix="/research", tags=["research"], responses=error_responses(401, 422))


@router.post("/cases", status_code=201, responses=error_responses(403, 404, 409))
def create_case(body: CaseIn, identity: CurrentIdentity, db: Db) -> CaseOut:
    return service.create(db, identity.user.id, body)


@router.get("/cases")
def list_cases(identity: CurrentIdentity, db: Db) -> list[CaseSummary]:
    return service.my_cases(db, identity.user.id)


@router.get("/cases/{case_id}", responses=error_responses(404))
def read_case(case_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> CaseOut:
    return service.read(db, identity.user.id, case_id)


@router.delete("/cases/{case_id}", status_code=204, responses=error_responses(403, 404))
def delete_case(case_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> None:
    service.delete(db, identity.user.id, case_id)


@router.post("/cases/{case_id}/advance", responses=error_responses(403, 404, 409))
def advance_case(case_id: uuid.UUID, body: AdvanceIn, identity: CurrentIdentity, db: Db) -> CaseOut:
    """Reveals the next session. It cannot be undone: what has been seen is seen."""
    return service.advance(db, identity.user.id, case_id, body)


@router.get("/cases/{case_id}/notes", responses=error_responses(404))
def list_notes(case_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> list[NoteOut]:
    return service.history(db, identity.user.id, case_id)


@router.post("/cases/{case_id}/notes", responses=error_responses(403, 404, 409))
def write_note(case_id: uuid.UUID, body: NoteIn, identity: CurrentIdentity, db: Db) -> NoteOut:
    return service.write(db, identity.user.id, case_id, body)


MARKDOWN: dict[int | str, dict[str, Any]] = {200: {"content": {"text/markdown": {}}}}


def _file(cases: list[CaseRecord], name: str) -> Response:
    kind = "SINTETICO-DEMO-" if any(case.dataset.synthetic for case in cases) else ""
    return Response(
        as_text(cases, datetime.now(UTC)),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="notas-{kind}{name}.md"'},
    )


@router.get("/notes.md", response_class=Response, responses=MARKDOWN)
def export_all_notes(identity: CurrentIdentity, db: Db) -> Response:
    return _file(service.export(db, identity.user.id), "todas")


@router.get(
    "/cases/{case_id}/notes.md", response_class=Response, responses=MARKDOWN | error_responses(404)
)
def export_notes(case_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> Response:
    return _file(service.export(db, identity.user.id, case_id), str(case_id)[:8])
