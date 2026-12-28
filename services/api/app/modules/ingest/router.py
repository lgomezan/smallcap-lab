"""Where data come from. Ingestions are started from the console, never from here."""

import uuid
from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.core.errors import ApiError, error_responses
from app.db.session import Db
from app.modules.identity.deps import AppSettings, CurrentIdentity, current_identity, require_role
from app.modules.identity.models import Role
from app.modules.ingest import sec, service
from app.modules.ingest.catalogue import SourceCard, cards
from app.modules.ingest.models import SecFiling
from app.modules.ingest.schemas import (
    FilingOut,
    FilingPage,
    Filings,
    IngestionOut,
    IssuerOut,
    TimelineEntry,
    TimelineOut,
)
from app.modules.market import service as market
from app.modules.market.router import dataset_ref
from app.modules.market.schemas import ActionOut, AsOf, FactOut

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
    "Se usa la más tardía, así que un documento puede aparecer unas horas después de publicarse. "
    "No se incluyen los borradores de registro ni las cartas con la SEC: se publican semanas "
    "después de su fecha, y no consta cuándo."
)


def _filing(row: SecFiling) -> FilingOut:
    index, document = sec.urls(row.cik, row.accession, row.document)
    names = FilingOut.model_fields.keys() - {"index_url", "document_url"}
    values = {name: getattr(row, name) for name in names}
    return FilingOut(**values, index_url=index, document_url=document)


@router.get("/sec/issuers")
def list_issuers(db: Db) -> list[IssuerOut]:
    return [
        IssuerOut(
            cik=run.params["cik"],
            name_today=run.stats.get("name_today") or None,
            former_names=run.stats.get("former_names") or None,
            updated_at=run.finished_at or run.started_at,
        )
        for run in service.issuers(db)
    ]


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
    return FilingPage(
        source="SEC EDGAR",
        rights="Información pública de la SEC.",
        cik=code,
        as_of=as_of,
        updated_at=last.finished_at,
        timing=TIMING,
        total=total,
        items=[_filing(row) for row in rows],
    )


@router.get("/market/instruments/{instrument_id}/timeline", responses=error_responses(404, 409))
def read_timeline(
    instrument_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    as_of: AsOf,
    identity: CurrentIdentity,
    db: Db,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> TimelineOut:
    """Events, results and documents in the order in which they could be known."""
    snapshot, source = market.usable_snapshot(db, snapshot_id, identity.user.id)
    known = market.profile(db, snapshot, instrument_id, as_of).known
    items = [
        TimelineEntry(
            kind="action",
            published_at=action.published_at,
            available_at=action.available_at,
            source=source.name,
            action=ActionOut.model_validate(vars(action)),
        )
        for action in known.actions
    ]
    together: dict[tuple[datetime, date], list[FactOut]] = {}
    for fact in market.published_facts(db, snapshot, instrument_id, as_of):
        group = together.setdefault((fact.available_at, fact.period_end), [])
        group.append(FactOut.model_validate(vars(fact)))
    items += [
        TimelineEntry(
            kind="facts",
            published_at=facts[0].published_at,
            available_at=available_at,
            source=source.name,
            facts=sorted(facts, key=lambda f: f.metric),
        )
        for (available_at, _), facts in together.items()
    ]
    cik = market.issuer(db, snapshot, instrument_id)
    rest = 0
    if cik and service.last_filings_run(db, cik):
        documents, rows = service.filings(db, cik, as_of, None, limit, 0)
        rest = documents - len(rows)
        items += [
            TimelineEntry(
                kind="filing",
                published_at=None,
                available_at=row.available_at,
                source="SEC EDGAR",
                filing=_filing(row),
            )
            for row in rows
        ]
        filings: Filings = "included"
    else:
        filings = "not_ingested" if cik else "not_linked"
    items.sort(key=lambda i: i.available_at, reverse=True)
    return TimelineOut(
        dataset=dataset_ref(snapshot, source),
        as_of=as_of,
        filings=filings,
        total=len(items) + rest,
        items=items[:limit],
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
