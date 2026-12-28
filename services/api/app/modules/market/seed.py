"""Registers the synthetic datasets and explains in the console what they contain."""

from collections.abc import Iterator
from datetime import date

from sqlalchemy.orm import Session

from app.modules.market import service, synthetic
from app.modules.market.bars import BarStore
from app.modules.market.calendar import new_york

DATASETS = (synthetic.market, synthetic.defects)


def seed(db: Session, store: BarStore) -> int:
    """How many were new."""
    return sum(service.register(db, store, build())[1] for build in DATASETS)


_STATUS = {"listed": "cotiza", "suspended": "suspendida", "delisted": "excluida"}
_VERDICTS = {
    "passed": "APTO",
    "warnings": "APTO CON AVISOS",
    "blocked": "BLOQUEADO: no se puede consultar",
}


def report(db: Session, store: BarStore) -> Iterator[str]:
    yield "DATOS HISTÓRICOS (SINTÉTICO/DEMO: ninguna cifra es real)"
    for snapshot, source, quality in service.snapshots(db):
        service.verify(db, store, snapshot)
        coverage = quality.coverage
        yield ""
        yield f"{source.name}, versión {snapshot.version}: {_VERDICTS[service.verdict(quality)]}"
        period = f"{snapshot.first_session} a {snapshot.last_session}"
        yield f"  Sesiones: {coverage['sessions']} ({period})"
        yield f"  Instrumentos: {coverage['instruments']}"
        yield f"  Excluidos de bolsa durante el periodo: {coverage['delisted']}"
        yield f"  Barras diarias: {coverage['bars']} (huella comprobada: {snapshot.checksum[:12]}…)"
        for check in quality.checks:
            if check["count"]:
                name = f"[{check['severity']:8}] {check['code']}"
                yield f"  {name}: {check['count']} (p. ej. {check['samples'][0]})"

    ready = [s for s, _, _ in service.snapshots(db) if s.source_id == synthetic.MARKET.id]
    if not ready:
        return
    snapshot = ready[-1]
    yield ""
    yield "LO QUE SE SABÍA EN CADA MOMENTO"
    renamed = synthetic.instrument_id(synthetic.MARKET, "S001")
    late = synthetic.instrument_id(synthetic.MARKET, "S020")
    for day in (date(2022, 2, 28), date(2022, 3, 1)):
        known = service.profile(db, snapshot, renamed, new_york(day, 16)).known
        yield f"  {day}: el instrumento S001 se llamaba {known.current.symbol}"
    for day in (date(2022, 3, 15), date(2022, 5, 17)):
        facts = service.profile(db, snapshot, late, new_york(day, 16)).facts
        caps = [f.value for f in facts if f.metric == "market_cap"]
        value = f"{caps[-1]:,.0f} USD" if caps else "desconocida, así que no se usa ninguna"
        yield f"  {day}: capitalización del instrumento S020: {value}"
    for day in (date(2021, 8, 2), date(2022, 2, 2)):
        found = service.matching(service.universe(db, snapshot, new_york(day, 16)), "DM02")
        names = ", ".join(f"{k.current.name} ({_STATUS[k.status]})" for k in found)
        yield f"  {day}: DM02 correspondía a {names}"
