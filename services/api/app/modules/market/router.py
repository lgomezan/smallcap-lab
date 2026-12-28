"""Historical data. Every question about a company says at what moment it is asked (`as_of`)."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.errors import ApiError, error_responses
from app.db.session import Db
from app.modules.identity.deps import AppSettings, CurrentIdentity, current_identity, require_role
from app.modules.identity.models import Role
from app.modules.market import service
from app.modules.market.bars import BarStore
from app.modules.market.calendar import (
    CALENDAR_VERSION,
    FIRST_DAY,
    LAST_DAY,
    NEW_YORK,
    last_complete_session,
    neighbours,
    new_york,
    sessions_between,
)
from app.modules.market.models import DatasetSnapshot, DataSource, QualityReport
from app.modules.market.pit import ListingStatus
from app.modules.market.schemas import (
    DEMO_LABEL,
    AbsenceOut,
    ActionOut,
    AsOf,
    BarOut,
    BarsOut,
    BlockIn,
    CalendarOut,
    Coverage,
    DatasetRef,
    DatasetSummary,
    FactOut,
    FloatOut,
    InstrumentOut,
    InstrumentPage,
    InstrumentSummary,
    MarketSessionOut,
    MomentOut,
    PriceBasis,
    QualityCheck,
    QualityOut,
    SplitOut,
    SymbolPeriod,
)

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


def bar_store(settings: AppSettings) -> BarStore:
    return BarStore(settings.data_dir)


Bars = Annotated[BarStore, Depends(bar_store)]


def dataset_ref(snapshot: DatasetSnapshot, source: DataSource) -> DatasetRef:
    return DatasetRef(
        snapshot_id=snapshot.id,
        source=source.name,
        version=snapshot.version,
        checksum=snapshot.checksum,
        synthetic=source.synthetic,
        label=DEMO_LABEL if source.synthetic else None,
    )


def _summary(
    db: Db, snapshot: DatasetSnapshot, source: DataSource, report: QualityReport
) -> DatasetSummary:
    manual = service.active_block(db, snapshot.id)
    return DatasetSummary.model_validate(
        dataset_ref(snapshot, source).model_dump()
        | {
            "source_id": source.id,
            "rights": source.rights,
            "redistribution_allowed": source.redistribution_allowed,
            "calendar_version": snapshot.calendar_version,
            "first_session": snapshot.first_session,
            "last_session": snapshot.last_session,
            "ingested_at": snapshot.created_at,
            "universe_complete": report.coverage["universe_complete"],
            "verdict": service.verdict(report, manual),
            "block_reason": manual.reason if manual else None,
        }
    )


def _instrument(known: service.Known) -> InstrumentSummary:
    return InstrumentSummary(
        id=known.id,
        instrument_type=known.instrument_type,
        symbol=known.current.symbol,
        name=known.current.name,
        exchange=known.current.exchange,
        status=known.status,
        former_symbols=known.former_symbols,
    )


def _ordered(start: date | None, end: date | None) -> None:
    if start and end and start > end:
        raise ApiError(422, "VALIDATION_ERROR", "La fecha inicial es posterior a la final.")


@router.get("/market/calendar")
def market_calendar(
    start: Annotated[date, Query(alias="from")], end: Annotated[date, Query(alias="to")]
) -> CalendarOut:
    _ordered(start, end)
    if start < FIRST_DAY or end > LAST_DAY or (end - start).days > 366:
        raise ApiError(
            422,
            "RANGE_NOT_COVERED",
            f"El calendario va de {FIRST_DAY} a {LAST_DAY}, con un máximo de un año por consulta.",
        )
    return CalendarOut(
        calendar_version=CALENDAR_VERSION,
        timezone=NEW_YORK.key,
        sessions=[MarketSessionOut(**vars(s)) for s in sessions_between(start, end)],
    )


@router.get("/market/moments/{day}")
def market_moment(day: date) -> MomentOut:
    if not FIRST_DAY <= day <= LAST_DAY:
        raise ApiError(422, "RANGE_NOT_COVERED", f"El calendario va de {FIRST_DAY} a {LAST_DAY}.")
    session = next(iter(sessions_between(day, day)), None)
    as_of = session.closes_at if session else new_york(day, 16)
    previous, following = neighbours(day)
    return MomentOut(
        day=day,
        as_of=as_of,
        is_session=session is not None,
        last_session=last_complete_session(as_of),
        previous_session=previous,
        next_session=following,
    )


@router.get("/datasets")
def list_datasets(identity: CurrentIdentity, db: Db) -> list[DatasetSummary]:
    return [_summary(db, *row) for row in service.visible_snapshots(db, identity.user.id)]


@router.get("/datasets/{snapshot_id}/quality", responses=error_responses(404))
def dataset_quality(snapshot_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> QualityOut:
    """Also for blocked datasets: it is where the reason is explained."""
    row = next(
        (r for r in service.visible_snapshots(db, identity.user.id) if r[0].id == snapshot_id), None
    )
    if row is None:
        raise ApiError(404, "NOT_FOUND", "No existe ese conjunto de datos.")
    return QualityOut(
        dataset=_summary(db, *row),
        rules_version=row[2].rules_version,
        checks=[QualityCheck.model_validate(check) for check in row[2].checks],
        coverage=Coverage.model_validate(row[2].coverage),
    )


@router.get("/market/instruments", responses=error_responses(404, 409))
def list_instruments(
    snapshot_id: uuid.UUID,
    as_of: AsOf,
    identity: CurrentIdentity,
    db: Db,
    query: Annotated[str, Query(max_length=80)] = "",
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=100_000)] = 0,
) -> InstrumentPage:
    snapshot, source = service.usable_snapshot(db, snapshot_id, identity.user.id)
    universe = service.universe(db, snapshot, as_of)
    found = service.matching(universe, query)
    return InstrumentPage(
        dataset=dataset_ref(snapshot, source),
        as_of=as_of,
        universe={s: sum(k.status is s for k in universe) for s in ListingStatus},
        total=len(found),
        items=[_instrument(known) for known in found[offset : offset + limit]],
    )


@router.get("/market/instruments/{instrument_id}", responses=error_responses(404, 409))
def read_instrument(
    instrument_id: uuid.UUID, snapshot_id: uuid.UUID, as_of: AsOf, identity: CurrentIdentity, db: Db
) -> InstrumentOut:
    snapshot, source = service.usable_snapshot(db, snapshot_id, identity.user.id)
    found = service.profile(db, snapshot, instrument_id, as_of)
    return InstrumentOut(
        dataset=dataset_ref(snapshot, source),
        as_of=as_of,
        instrument=_instrument(found.known),
        symbols=[SymbolPeriod.model_validate(vars(s)) for s in found.known.symbols],
        actions=[ActionOut.model_validate(vars(a)) for a in found.known.actions],
        facts=[FactOut.model_validate(vars(f)) for f in found.facts],
        float_shares=FloatOut.model_validate(vars(found.float_shares))
        if found.float_shares
        else None,
    )


@router.get("/market/instruments/{instrument_id}/bars", responses=error_responses(404, 409, 503))
def read_bars(
    instrument_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    as_of: AsOf,
    identity: CurrentIdentity,
    db: Db,
    store: Bars,
    start: Annotated[date | None, Query(alias="from")] = None,
    end: Annotated[date | None, Query(alias="to")] = None,
    price_basis: PriceBasis = "raw",
) -> BarsOut:
    _ordered(start, end)
    snapshot, source = service.usable_snapshot(db, snapshot_id, identity.user.id)
    adjusted = price_basis == "split_adjusted"
    found = service.history(
        db, store, snapshot, instrument_id, as_of, start, end, adjusted=adjusted
    )
    return BarsOut(
        dataset=dataset_ref(snapshot, source),
        as_of=as_of,
        instrument_id=instrument_id,
        price_basis=price_basis,
        adjusted_for=[SplitOut.model_validate(vars(s)) for s in found.splits],
        visible_through=found.visible_through,
        bars=[BarOut.model_validate(vars(b)) for b in found.bars],
        absences=[AbsenceOut.model_validate(vars(a)) for a in found.absences],
    )


@admin_router.put(
    "/datasets/{snapshot_id}/block", status_code=204, responses=error_responses(404, 409, 422)
)
def block_dataset(snapshot_id: uuid.UUID, body: BlockIn, identity: CurrentIdentity, db: Db) -> None:
    """From now on nobody can query it, not even through what they had saved."""
    service.block(db, snapshot_id, body.reason, identity.user.id)


@admin_router.delete(
    "/datasets/{snapshot_id}/block", status_code=204, responses=error_responses(404, 422)
)
def unblock_dataset(snapshot_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> None:
    service.lift_block(db, snapshot_id, identity.user.id)
