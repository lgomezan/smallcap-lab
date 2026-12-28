"""Which dates each person has already seen. A final test is only new the first time."""

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session

from app.modules.backtest.models import BacktestRun, Look, Part
from app.modules.backtest.schemas import LookRecord, Seen
from app.modules.market.models import DatasetSnapshot


def record(db: Session, run: BacktestRun, manifest: dict[str, Any]) -> None:
    snapshot = db.get_one(DatasetSnapshot, uuid.UUID(manifest["dataset"]["snapshot_id"]))
    db.add(
        Look(
            run_id=run.id,
            user_id=run.user_id,
            strategy_id=run.strategy_id,
            version=run.version,
            source_id=snapshot.source_id,
            part=run.part,
            start_on=date.fromisoformat(manifest["start"]),
            end_on=date.fromisoformat(manifest["end"]),
            seen_at=datetime.now(UTC),
        )
    )


def notices(
    db: Session,
    user_id: uuid.UUID,
    own: tuple[uuid.UUID, int],
    source_id: str,
    dates: tuple[date, date],
    before: datetime,
) -> list[str]:
    """Why a final test in these dates is not a clean one: other rules have been there already."""
    others = func.count(func.distinct(tuple_(Look.strategy_id, Look.version)))
    query = (
        select(Look.part, others)
        .where(
            Look.user_id == user_id,
            Look.source_id == source_id,
            tuple_(Look.strategy_id, Look.version) != own,
            Look.start_on <= dates[1],
            Look.end_on >= dates[0],
            Look.seen_at < before,
        )
        .group_by(Look.part)
    )
    seen = {part: count for part, count in db.execute(query)}
    found = []
    if count := seen.get(Part.OUT_OF_SAMPLE.value):
        found.append(
            f"No es una prueba limpia: ya habías abierto {_finals(count)} con fechas de este "
            "periodo. Cuantas más abras, más fácil es que una salga bien por azar."
        )
    if count := seen.get(Part.IN_SAMPLE.value):
        found.append(
            f"No es una prueba limpia: ya habías ajustado {_versions(count)} mirando parte de "
            "estas fechas."
        )
    return found


def _finals(count: int) -> str:
    return "otra prueba final" if count == 1 else f"otras {count} pruebas finales"


def _versions(count: int) -> str:
    return "otra versión" if count == 1 else f"otras {count} versiones"


def notices_of(db: Session, run: BacktestRun) -> list[str]:
    """As it was when that result was seen for the first time."""
    look = db.get(Look, run.id)
    if look is None or look.part != Part.OUT_OF_SAMPLE.value:
        return []
    return notices(
        db,
        run.user_id,
        (run.strategy_id, run.version),
        look.source_id,
        (look.start_on, look.end_on),
        look.seen_at,
    )


def seen(db: Session, user_id: uuid.UUID, strategy_id: uuid.UUID) -> Seen:
    query = (
        select(Look.part, func.count())
        .where(Look.user_id == user_id, Look.strategy_id == strategy_id)
        .group_by(Look.part)
    )
    found = {part: count for part, count in db.execute(query)}
    return Seen(**{part.value: found.get(part.value, 0) for part in Part})


def export(db: Session, user_id: uuid.UUID) -> list[LookRecord]:
    query = select(Look).where(Look.user_id == user_id).order_by(Look.seen_at)
    return [LookRecord.model_validate(look, from_attributes=True) for look in db.scalars(query)]
