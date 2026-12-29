"""Cases: a company, how far it has been looked at, and what its owner wrote meanwhile."""

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.market import service as market
from app.modules.market.calendar import last_complete_session, sessions_between
from app.modules.market.models import DatasetSnapshot, DataSource
from app.modules.market.pit import market_date
from app.modules.market.router import dataset_ref
from app.modules.research.models import ResearchCase, ResearchNote
from app.modules.research.schemas import (
    AdvanceIn,
    CaseIn,
    CaseOut,
    CaseRecord,
    CaseSummary,
    LinkedRun,
    NoteIn,
    NoteOut,
)
from app.modules.screener.models import ScreenerRun

MAX_CASES = 200
MAX_REVISIONS = 500


def _close(snapshot: DatasetSnapshot, as_of: datetime) -> datetime:
    """The replay goes from close to close."""
    session = last_complete_session(as_of)
    if session is None or not snapshot.first_session <= session <= snapshot.last_session:
        raise ApiError(
            422,
            "DATE_NOT_COVERED",
            f"Estos datos van de {snapshot.first_session} a {snapshot.last_session}.",
        )
    return sessions_between(session, session)[0].closes_at


def create(db: Session, user_id: uuid.UUID, request: CaseIn) -> CaseOut:
    count = db.scalar(
        select(func.count()).select_from(ResearchCase).where(ResearchCase.user_id == user_id)
    )
    if (count or 0) >= MAX_CASES:
        raise ApiError(
            409, "TOO_MANY_CASES", f"Puedes tener {MAX_CASES} casos. Borra alguno antes."
        )
    snapshot, _ = market.usable_snapshot(db, request.snapshot_id, user_id)
    as_of = _close(snapshot, request.as_of)
    found = market.profile(db, snapshot, request.instrument_id, as_of)
    if request.run_id is not None:
        run = db.get(ScreenerRun, request.run_id)
        if run is None or run.user_id != user_id:
            raise ApiError(404, "NOT_FOUND", "No existe esa búsqueda guardada.")
        if run.snapshot_id != snapshot.id or _close(snapshot, run.as_of) != as_of:
            raise ApiError(
                422, "RUN_MISMATCH", "Esa búsqueda se hizo con otra fecha o con otros datos."
            )
    case = ResearchCase(
        user_id=user_id,
        title=request.title,
        snapshot_id=snapshot.id,
        instrument_id=request.instrument_id,
        run_id=request.run_id,
        symbol=found.known.current.symbol,
        started_as_of=as_of,
        as_of=as_of,
    )
    db.add(case)
    db.commit()
    return read(db, user_id, case.id)


def _mine(db: Session, user_id: uuid.UUID, key: uuid.UUID, *, locked: bool = False) -> ResearchCase:
    query = select(ResearchCase).where(ResearchCase.id == key, ResearchCase.user_id == user_id)
    case = db.scalars(query.with_for_update() if locked else query).first()
    if case is None:
        raise ApiError(404, "NOT_FOUND", "No existe ese caso.")
    return case


def _note(row: ResearchNote) -> NoteOut:
    return NoteOut.model_validate({name: getattr(row, name) for name in NoteOut.model_fields})


def _summary(
    case: ResearchCase, snapshot: DatasetSnapshot, source: DataSource, revisions: int
) -> CaseSummary:
    return CaseSummary(
        id=case.id,
        title=case.title,
        symbol=case.symbol,
        dataset=dataset_ref(snapshot, source),
        started_as_of=case.started_as_of,
        as_of=case.as_of,
        created_at=case.created_at,
        revisions=revisions,
    )


def my_cases(db: Session, user_id: uuid.UUID) -> list[CaseSummary]:
    revisions = (
        select(func.count())
        .select_from(ResearchNote)
        .where(ResearchNote.case_id == ResearchCase.id)
        .scalar_subquery()
    )
    rows = db.execute(
        select(ResearchCase, DatasetSnapshot, DataSource, revisions)
        .join(DatasetSnapshot, DatasetSnapshot.id == ResearchCase.snapshot_id)
        .join(DataSource, DataSource.id == DatasetSnapshot.source_id)
        .where(ResearchCase.user_id == user_id)
        .order_by(ResearchCase.created_at.desc(), ResearchCase.id)
    )
    return [_summary(*row) for row in rows]


def _notes(db: Session, key: uuid.UUID) -> Sequence[ResearchNote]:
    query = select(ResearchNote).where(ResearchNote.case_id == key)
    return db.scalars(query.order_by(ResearchNote.revision.desc())).all()


def read(db: Session, user_id: uuid.UUID, key: uuid.UUID) -> CaseOut:
    """Also when its data were blocked later: what a person wrote is still theirs."""
    case = _mine(db, user_id, key)
    snapshot = db.get_one(DatasetSnapshot, case.snapshot_id)
    source = db.get_one(DataSource, snapshot.source_id)
    notes = _notes(db, key)
    run = db.get(ScreenerRun, case.run_id) if case.run_id else None
    return CaseOut(
        **_summary(case, snapshot, source, len(notes)).model_dump(),
        instrument_id=case.instrument_id,
        universe_complete=market.universe_complete(db, snapshot),
        can_advance=market_date(case.as_of) < snapshot.last_session,
        run=LinkedRun(id=run.id, name=run.name) if run else None,
        note=_note(notes[0]) if notes else None,
    )


def advance(db: Session, user_id: uuid.UUID, key: uuid.UUID, request: AdvanceIn) -> CaseOut:
    case = _mine(db, user_id, key, locked=True)
    snapshot, _ = market.usable_snapshot(db, case.snapshot_id, user_id)
    if request.after != case.as_of:
        raise ApiError(
            409, "CASE_MOVED", "Este caso ya estaba en otra sesión. Se muestra dónde va ahora."
        )
    today = market_date(case.as_of)
    ahead = sessions_between(today, snapshot.last_session)[1:]
    if not ahead:
        raise ApiError(409, "REPLAY_ENDED", "Los datos terminan aquí: no hay más sesiones.")
    case.as_of = ahead[: request.sessions][-1].closes_at
    found = market.profile(db, snapshot, case.instrument_id, case.as_of)
    case.symbol = found.known.current.symbol
    db.commit()
    return read(db, user_id, key)


def write(db: Session, user_id: uuid.UUID, key: uuid.UUID, request: NoteIn) -> NoteOut:
    case = _mine(db, user_id, key, locked=True)  # two tabs cannot write the same revision
    last = next(iter(_notes(db, key)), None)
    revision = last.revision if last else 0
    if request.base_revision != revision:
        raise ApiError(
            409,
            "NOTE_CHANGED",
            "Hay una versión más nueva de estas notas. Copia tu texto y recarga la página.",
        )
    if revision >= MAX_REVISIONS:
        raise ApiError(409, "TOO_MANY_REVISIONS", f"Un caso guarda {MAX_REVISIONS} versiones.")
    text = (request.hypothesis, request.against, request.observations)
    if last and (last.hypothesis, last.against, last.observations) == text:
        return _note(last)
    note = ResearchNote(
        case_id=case.id,
        revision=revision + 1,
        as_of=case.as_of,
        hypothesis=request.hypothesis,
        against=request.against,
        observations=request.observations,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return _note(note)


def history(db: Session, user_id: uuid.UUID, key: uuid.UUID) -> list[NoteOut]:
    return [_note(row) for row in _notes(db, _mine(db, user_id, key).id)]


def delete(db: Session, user_id: uuid.UUID, key: uuid.UUID) -> None:
    db.delete(_mine(db, user_id, key))
    db.commit()


def export(db: Session, user_id: uuid.UUID, key: uuid.UUID | None = None) -> list[CaseRecord]:
    """All the cases, or one."""
    if key is not None:
        _mine(db, user_id, key)
    return [
        CaseRecord(**case.model_dump(), notes=[_note(row) for row in _notes(db, case.id)])
        for case in my_cases(db, user_id)
        if key in (None, case.id)
    ]
