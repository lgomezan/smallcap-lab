"""Where data come from. Ingestions are started from the console, never from here."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.core.errors import ApiError, error_responses
from app.db.session import Db
from app.modules.identity.deps import AppSettings, current_identity, require_role
from app.modules.identity.models import Role
from app.modules.ingest import sec, service
from app.modules.ingest.catalogue import SourceCard, cards
from app.modules.ingest.schemas import FilingOut, FilingPage, IngestionOut
from app.modules.market.schemas import AsOf

router = APIRouter(
    tags=["market"],
    dependencies=[Depends(current_identity)],
    responses=error_responses(401, 422),
)
admin_router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_role(Role.ADMIN))],
    responses=error_responses(401, 403),
)

TIMING = (
    "La hora de aceptación de la SEC puede estar en hora de Nueva York o universal. "
    "Se usa la más tardía, así que un documento puede aparecer unas horas después de publicarse."
)


@router.get("/sec/issuers/{cik}/filings", responses=error_responses(404))
def list_filings(
    cik: Annotated[str, Path(pattern=r"^[0-9]{1,10}$")],
    as_of: AsOf,
    db: Db,
    form: Annotated[str | None, Query(max_length=40)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=100_000)] = 0,
) -> FilingPage:
    code = cik.zfill(10)
    last = service.last_filings_run(db, code)
    if last is None or last.finished_at is None:
        raise ApiError(404, "NOT_INGESTED", "No se han descargado los documentos de esa empresa.")
    total, rows = service.filings(db, code, as_of, form, limit, offset)
    items = []
    for row in rows:
        index, document = sec.urls(code, row.accession, row.document)
        names = FilingOut.model_fields.keys() - {"index_url", "document_url"}
        values = {name: getattr(row, name) for name in names}
        items.append(FilingOut(**values, index_url=index, document_url=document))
    return FilingPage(
        source="SEC EDGAR",
        rights="Información pública de la SEC.",
        cik=code,
        as_of=as_of,
        updated_at=last.finished_at,
        timing=TIMING,
        total=total,
        items=items,
    )


@admin_router.get("/data-sources")
def list_data_sources(settings: AppSettings) -> list[SourceCard]:
    return cards(settings)


@admin_router.get("/ingestions", responses=error_responses(422))
def list_ingestions(db: Db, limit: Annotated[int, Query(ge=1, le=100)] = 50) -> list[IngestionOut]:
    names = IngestionOut.model_fields.keys() - {"answers"}
    return [
        IngestionOut(**{name: getattr(run, name) for name in names}, answers=answers)
        for run, answers in service.runs(db, limit)
    ]
