"""The experiment journal. An entry is never changed: a correction is another entry."""

import uuid
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.backtest import runs
from app.modules.backtest.metrics import written
from app.modules.backtest.models import BacktestRun, JournalEntry, Part
from app.modules.backtest.schemas import EntryIn, EntryOut
from app.modules.strategy import service as strategies
from app.modules.strategy.models import Strategy

MAX_ENTRIES = 500


def add(db: Session, user_id: uuid.UUID, request: EntryIn) -> EntryOut:
    strategies.owned(db, user_id, request.strategy_id)
    strategies.read_definition(db, user_id, request.strategy_id, request.version)
    count = select(func.count()).where(JournalEntry.strategy_id == request.strategy_id)
    if (db.scalar(count) or 0) >= MAX_ENTRIES:
        raise ApiError(
            409, "TOO_MANY_ENTRIES", f"El diario de una estrategia guarda {MAX_ENTRIES} entradas."
        )
    entry = JournalEntry(
        **request.model_dump(),
        observed=_observed(db, user_id, request, request.run_id) if request.run_id else None,
    )
    db.add(entry)
    db.commit()
    return EntryOut.model_validate(entry, from_attributes=True)


def _observed(db: Session, user_id: uuid.UUID, request: EntryIn, key: uuid.UUID) -> str:
    """The figures as they were, written by the server: they stay even if the run is deleted."""
    run = runs.read(db, user_id, key)
    if (run.strategy_id, run.version) != (request.strategy_id, request.version):
        raise ApiError(409, "OTHER_VERSION", "Ese backtest es de otra versión.")
    what = "Prueba final" if run.part is Part.OUT_OF_SAMPLE else "Parte de ajuste"
    costs = {"optimistic": "optimistas", "base": "base", "stress": "de estrés"}[run.scenario]
    text = f"{what}, costes {costs}"
    if run.change:
        text += f", variante ({run.change.text})"
    if run.report is None:
        why = run.failure.message if run.failure else "No hay ninguna cifra."
        return f"{text}. Sin resultado. {why}"
    values = {m.key: written(m) for m in run.report.metrics}
    label = "SINTÉTICO/DEMO. " if run.report.label else ""
    return (
        f"{label}{text}: resultado neto {values['net']}, caída máxima {values['drawdown']}, "
        f"{values['closed']} operaciones cerradas, profit factor {values['profit_factor']}. "
        f"Huella {run.report.result_sha256[:16]}."
    )


def entries(db: Session, user_id: uuid.UUID, strategy_id: uuid.UUID) -> list[EntryOut]:
    strategies.read_definition(db, user_id, strategy_id, 1)  # it is theirs
    query = select(JournalEntry).where(JournalEntry.strategy_id == strategy_id)
    return _out(db, db.scalars(query.order_by(JournalEntry.created_at.desc())).all())


def _out(db: Session, rows: Sequence[JournalEntry]) -> list[EntryOut]:
    wanted = [row.run_id for row in rows if row.run_id]
    alive = set(db.scalars(select(BacktestRun.id).where(BacktestRun.id.in_(wanted))))
    return [
        EntryOut.model_validate(row, from_attributes=True).model_copy(
            update={"run_id": row.run_id if row.run_id in alive else None}
        )
        for row in rows
    ]


def export(db: Session, user_id: uuid.UUID) -> list[EntryOut]:
    query = (
        select(JournalEntry)
        .join(Strategy, Strategy.id == JournalEntry.strategy_id)
        .where(Strategy.user_id == user_id)
        .order_by(JournalEntry.created_at)
    )
    return _out(db, db.scalars(query).all())
