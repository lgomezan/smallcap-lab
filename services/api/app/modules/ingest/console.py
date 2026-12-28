"""Ingestions from the console, explained in Spanish."""

import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.modules.ingest import sec, service, simulated
from app.modules.ingest.catalogue import State, cards
from app.modules.ingest.fetching import IngestionError, RawArchive
from app.modules.ingest.models import IngestionRun
from app.modules.market.bars import BarStore, DatasetCorrupted

SOURCES = (simulated.FEED.id, sec.ADAPTER)

_ERRORS = {
    "ALREADY_RUNNING": "ya hay otra ingesta de esa fuente en marcha.",
    "ARCHIVE_DAMAGED": "falta o está alterada una respuesta guardada en la carpeta data.",
    "CONTACT_MISSING": (
        "la SEC pide un contacto a los programas que la consultan. Añade a .env una línea como "
        "SCL_SEC_CONTACT=Tu Nombre tu@correo.com (se enviará a la SEC, a nadie más)."
    ),
    "INVALID_ANSWER": "la fuente ha respondido con un formato que no se reconoce.",
    "NOT_FOUND_IN_SOURCE": "la fuente no tiene lo que se le ha pedido.",
    "NOT_REPLAYABLE": "esa ingesta no existe o no llegó a terminar.",
    "SOURCE_REFUSED": "la fuente ha rechazado la petición. Revisa los datos de acceso.",
    "SOURCE_UNAVAILABLE": "la fuente no responde. Repite el comando para continuar donde estaba.",
}
_STATES = {
    State.READY: "lista",
    State.NEEDS_SETUP: "falta configurarla",
    State.NOT_CONNECTED: "evaluada, sin conectar",
}
_STATUS = {"succeeded": "terminada", "failed": "fallida", "running": "sin terminar"}


def _stop(error: IngestionError) -> SystemExit:
    message = _ERRORS.get(error.code, "ha fallado la ingesta.")
    return SystemExit(f"ERROR: {message} ({error.code}: {error.detail})")


def ingest(db: Session, settings: Settings, source: str, cik: str | None) -> list[str]:
    archive, store = RawArchive(settings.data_dir), BarStore(settings.data_dir)
    try:
        if source == sec.ADAPTER:
            try:
                job = service.sec_job(cik or "")
            except ValueError:
                raise SystemExit("ERROR: indica la empresa con --cik y su número.") from None
            run = service.run(db, archive, service.sec_transport(settings), job)
        else:
            job = service.simulated_job(store)
            run = service.run(db, archive, simulated.SimulatedServer(), job)
    except IngestionError as error:
        raise _stop(error) from None
    return [_line(run), f"  Para repetirla sin conexión: replay --run {run.id}"]


def replay(db: Session, settings: Settings, run_id: uuid.UUID) -> list[str]:
    try:
        same = service.replay(
            db, RawArchive(settings.data_dir), BarStore(settings.data_dir), run_id
        )
    except (IngestionError, DatasetCorrupted) as error:
        if isinstance(error, IngestionError):
            raise _stop(error) from None
        raise
    if not same:
        raise SystemExit("ERROR: el resultado ya no es el mismo que se guardó.")
    return ["Repetida sin conexión: el resultado es idéntico."]


def overview(db: Session, settings: Settings) -> list[str]:
    lines = ["FUENTES"]
    for card in cards(settings):
        label = " (SINTÉTICO/DEMO)" if card.synthetic else ""
        lines.append(f"  {card.name}{label}: {_STATES[card.state]}. {card.cost}.")
        lines += [f"    - {blocker}" for blocker in card.blockers]
    lines += ["", "ÚLTIMAS INGESTAS"]
    found = service.runs(db, 10)
    return lines + ([f"  {_line(run)}" for run, _ in found] or ["  Ninguna todavía."])


def _line(run: IngestionRun) -> str:
    label = " (SINTÉTICO/DEMO)" if run.adapter == simulated.FEED.id else ""
    detail = run.error_code or ", ".join(f"{k}: {v}" for k, v in run.stats.items())
    when = f"{run.started_at:%Y-%m-%d %H:%M} UTC"
    return f"{when} · {run.adapter}{label} · {_STATUS[run.status]} · {detail}"
