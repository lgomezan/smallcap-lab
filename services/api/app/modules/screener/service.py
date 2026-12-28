import csv
import io
import uuid
from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, defer

from app.core.errors import ApiError
from app.modules.market import service as market
from app.modules.market.bars import BarStore
from app.modules.market.calendar import last_complete_session, sessions_between
from app.modules.market.dataset import BarRow, Exchange, InstrumentType, Metric, checksum
from app.modules.market.models import DatasetSnapshot, DataSource, QualityReport
from app.modules.market.quality import RULES_VERSION
from app.modules.market.router import dataset_ref
from app.modules.screener import engine
from app.modules.screener.models import ScreenerRun
from app.modules.screener.schemas import (
    RunOut,
    RunRequest,
    RunSummary,
    ScreenerDefinition,
    ScreenerRequest,
    ScreenerResult,
    Verification,
)

MAX_RUNS = 200


def _plain(definition: ScreenerDefinition) -> dict[str, Any]:
    """The same question is always written the same way, whatever order it came in."""
    order = {name: n for n, name in enumerate(engine.Field)}

    def bound(value: Any) -> str | None:
        return None if value is None else engine.plain(value)

    return {
        "instrument_types": sorted(definition.instrument_types),
        "exchanges": sorted(definition.exchanges),
        "match": definition.match,
        "criteria": [
            {"field": c.field.value, "minimum": bound(c.minimum), "maximum": bound(c.maximum)}
            for c in sorted(definition.criteria, key=lambda c: order[c.field])
        ],
        "exclude_flags": sorted(definition.exclude_flags),
        "order_by": definition.order_by.value if definition.order_by else None,
        "descending": definition.descending,
    }


def _question(definition: ScreenerDefinition) -> engine.Question:
    normal = ScreenerDefinition.model_validate(_plain(definition))
    return engine.Question(
        instrument_types=frozenset(normal.instrument_types),
        exchanges=frozenset(normal.exchanges),
        match_all=normal.match == "all",
        criteria=[engine.Criterion(c.field, c.minimum, c.maximum) for c in normal.criteria],
        exclude_flags=frozenset(normal.exclude_flags),
        order_by=normal.order_by,
        descending=normal.descending,
    )


def _screen(
    db: Session,
    store: BarStore,
    snapshot: DatasetSnapshot,
    definition: ScreenerDefinition,
    as_of: datetime,
) -> dict[str, Any]:
    session = last_complete_session(as_of)
    if session is None or not snapshot.first_session <= session <= snapshot.last_session:
        raise ApiError(
            422,
            "DATE_NOT_COVERED",
            f"Estos datos van de {snapshot.first_session} a {snapshot.last_session}.",
        )
    sessions = [s.session_date for s in sessions_between(snapshot.first_session, session)]
    window = sessions[-engine.LOOKBACK - 1 :]
    bars: dict[uuid.UUID, list[BarRow]] = {}
    for bar in market.read_bars(store, snapshot, None, window[0], session, as_of):
        bars.setdefault(bar.instrument_id, []).append(bar)
    caps = market.known_facts(db, snapshot, Metric.MARKET_CAP, as_of)
    candidates = [
        engine.Candidate(
            id=known.id,
            symbol=known.current.symbol,
            name=known.current.name,
            exchange=Exchange(known.current.exchange),
            instrument_type=InstrumentType(known.instrument_type),
            status=known.status,
            listed_from=known.symbols[0].valid_from,
            actions=known.actions,
            bars=bars.get(known.id, []),
            market_caps=caps.get(known.id, []),
        )
        for known in market.universe(db, snapshot, as_of)
    ]
    return engine.screen(_question(definition), candidates, window)


def _hash(
    snapshot: DatasetSnapshot,
    as_of: datetime,
    definition: dict[str, Any],
    version: str,
    outcome: dict[str, Any],
) -> str:
    return checksum(
        {
            "dataset": snapshot.checksum,
            "calendar": snapshot.calendar_version,
            "as_of": as_of.astimezone(UTC).isoformat(),
            "definition": definition,
            "engine": version,
            "outcome": outcome,
        }
    )


def _universe_complete(db: Session, snapshot: DatasetSnapshot) -> bool:
    report = db.get(QualityReport, (snapshot.id, RULES_VERSION))
    return bool(report and report.coverage["universe_complete"])


def _result(
    db: Session,
    snapshot: DatasetSnapshot,
    source: DataSource,
    run: ScreenerRun,
    *,
    matched: bool,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    outcome = run.outcome
    wanted = [
        r for r in outcome["rows"] if (r["verdict"] == engine.Verdict.MATCHED.value) is matched
    ]
    return {
        "dataset": dataset_ref(snapshot, source),
        "universe_complete": _universe_complete(db, snapshot),
        "as_of": run.as_of,
        "session": outcome["session"],
        "engine_version": run.engine_version,
        "result_sha256": run.result_sha256,
        "definition": run.definition,
        "counts": outcome["counts"],
        "criteria": outcome["criteria"],
        "total": len(wanted),
        "rows": wanted[offset : offset + limit],
    }


def _execute(
    db: Session, store: BarStore, request: ScreenerRequest
) -> tuple[ScreenerRun, DatasetSnapshot, DataSource]:
    """A run that has not been stored."""
    snapshot, source = market.usable_snapshot(db, request.snapshot_id)
    outcome = _screen(db, store, snapshot, request.definition, request.as_of)
    definition = _plain(request.definition)
    run = ScreenerRun(
        snapshot_id=snapshot.id,
        as_of=request.as_of,
        definition=definition,
        engine_version=engine.ENGINE_VERSION,
        outcome=outcome,
        result_sha256=_hash(snapshot, request.as_of, definition, engine.ENGINE_VERSION, outcome),
    )
    return run, snapshot, source


def preview(
    db: Session,
    store: BarStore,
    request: ScreenerRequest,
    *,
    matched: bool,
    limit: int,
    offset: int,
) -> ScreenerResult:
    run, snapshot, source = _execute(db, store, request)
    return ScreenerResult.model_validate(
        _result(db, snapshot, source, run, matched=matched, limit=limit, offset=offset)
    )


def save(db: Session, store: BarStore, user_id: uuid.UUID, request: RunRequest) -> RunSummary:
    count = db.scalar(
        select(func.count()).select_from(ScreenerRun).where(ScreenerRun.user_id == user_id)
    )
    if (count or 0) >= MAX_RUNS:
        raise ApiError(
            409, "TOO_MANY_RUNS", f"Puedes guardar {MAX_RUNS} búsquedas. Borra alguna antes."
        )
    run, snapshot, source = _execute(db, store, request)
    run.user_id, run.name = user_id, request.name
    db.add(run)
    db.commit()
    db.refresh(run)
    return _summary(run, snapshot, source, run.outcome["counts"][engine.Verdict.MATCHED.value])


def _summary(
    run: ScreenerRun, snapshot: DatasetSnapshot, source: DataSource, matched: int
) -> RunSummary:
    return RunSummary(
        id=run.id,
        name=run.name,
        created_at=run.created_at,
        as_of=run.as_of,
        dataset=dataset_ref(snapshot, source),
        definition=ScreenerDefinition.model_validate(run.definition),
        matched=matched,
        result_sha256=run.result_sha256,
    )


def my_runs(db: Session, user_id: uuid.UUID) -> list[RunSummary]:
    matched = ScreenerRun.outcome["counts"][engine.Verdict.MATCHED.value].as_integer()
    rows = db.execute(
        select(ScreenerRun, DatasetSnapshot, DataSource, matched)
        .options(defer(ScreenerRun.outcome))  # whole answers, only to list their names
        .join(DatasetSnapshot, DatasetSnapshot.id == ScreenerRun.snapshot_id)
        .join(DataSource, DataSource.id == DatasetSnapshot.source_id)
        .where(ScreenerRun.user_id == user_id)
        .order_by(ScreenerRun.created_at.desc(), ScreenerRun.id)
    )
    return [_summary(*row) for row in rows]


def _mine(
    db: Session, user_id: uuid.UUID, key: uuid.UUID
) -> tuple[ScreenerRun, DatasetSnapshot, DataSource]:
    run = db.get(ScreenerRun, key)
    if run is None or run.user_id != user_id:
        raise ApiError(404, "NOT_FOUND", "No existe esa búsqueda guardada.")
    # A dataset blocked later is not served, not even through an old search.
    return run, *market.usable_snapshot(db, run.snapshot_id)


def read(
    db: Session, user_id: uuid.UUID, key: uuid.UUID, *, matched: bool, limit: int, offset: int
) -> RunOut:
    run, snapshot, source = _mine(db, user_id, key)
    return RunOut.model_validate(
        _result(db, snapshot, source, run, matched=matched, limit=limit, offset=offset)
        | {
            "id": run.id,
            "name": run.name,
            "created_at": run.created_at,
            "export_allowed": source.redistribution_allowed,
        }
    )


def verify(db: Session, store: BarStore, user_id: uuid.UUID, key: uuid.UUID) -> Verification:
    run, _, _ = _mine(db, user_id, key)
    again, _, _ = _execute(
        db,
        store,
        ScreenerRequest(
            snapshot_id=run.snapshot_id,
            as_of=run.as_of,
            definition=ScreenerDefinition.model_validate(run.definition),
        ),
    )
    return Verification(
        identical=again.result_sha256 == run.result_sha256 and again.outcome == run.outcome,
        engine_version=again.engine_version,
        result_sha256=again.result_sha256,
    )


def delete(db: Session, user_id: uuid.UUID, key: uuid.UUID) -> None:
    run = db.get(ScreenerRun, key)
    if run is None or run.user_id != user_id:
        raise ApiError(404, "NOT_FOUND", "No existe esa búsqueda guardada.")
    db.delete(run)
    db.commit()


# --- Taking it away ------------------------------------------------------------------------

_COLUMNS = {
    engine.Field.PRICE: "cierre_usd_sin_ajustar",
    engine.Field.CHANGE_1: "cambio_1_sesion",
    engine.Field.CHANGE_5: "cambio_5_sesiones",
    engine.Field.CHANGE_20: "cambio_20_sesiones",
    engine.Field.HIGH_20: "distancia_maximo_20_previas",
    engine.Field.HIGH_50: "distancia_maximo_50_previas",
    engine.Field.RELATIVE_VOLUME: "volumen_relativo_20_previas",
    engine.Field.VOLUME: "volumen_medio_20_previas",
    engine.Field.DOLLAR_VOLUME: "volumen_medio_usd_20_previas",
    engine.Field.MARKET_CAP: "capitalizacion_usd",
}
_VERDICTS = {
    engine.Verdict.MATCHED: "cumple",
    engine.Verdict.NOT_MET: "no cumple",
    engine.Verdict.MISSING_DATA: "excluida: faltan datos",
    engine.Verdict.FLAGGED: "excluida: aviso",
    engine.Verdict.EXCHANGE: "excluida: bolsa",
    engine.Verdict.INSTRUMENT_TYPE: "excluida: tipo de instrumento",
    engine.Verdict.SUSPENDED: "excluida: suspendida",
    engine.Verdict.DELISTED: "excluida: ya no cotizaba",
}
_MISSING = {
    engine.Missing.BEFORE_DATA: "los datos no empiezan tan atrás",
    engine.Missing.RECENTLY_LISTED: "cotizaba desde hacía poco",
    engine.Missing.MISSING_SESSION: "falta alguna sesión",
    engine.Missing.NO_VOLUME: "sin volumen",
    engine.Missing.NOT_KNOWN: "no se conocía",
    engine.Missing.OUTDATED: "dato demasiado antiguo",
}
_FLAGS = {
    engine.Flag.RECENT_SPLIT: "split reciente",
    engine.Flag.ANNOUNCED_EVENT: "evento anunciado",
    engine.Flag.MISSING_SESSIONS: "sesiones sin precio",
}


def export(db: Session, user_id: uuid.UUID, key: uuid.UUID) -> tuple[date, str]:
    """Every row says what it is and where it comes from: a table loses its title easily."""
    run, snapshot, source = _mine(db, user_id, key)
    if not source.redistribution_allowed:
        raise ApiError(
            403, "EXPORT_NOT_ALLOWED", "Los derechos de estos datos no permiten descargarlos."
        )
    text = io.StringIO()
    writer = csv.writer(text, lineterminator="\r\n")
    writer.writerows(_table(run, snapshot, source, complete=_universe_complete(db, snapshot)))
    return date.fromisoformat(run.outcome["session"]), text.getvalue()


def _table(
    run: ScreenerRun, snapshot: DatasetSnapshot, source: DataSource, *, complete: bool
) -> Iterator[list[str]]:
    ref = dataset_ref(snapshot, source)
    origin = {
        "etiqueta": ref.label or "",
        "cobertura": "universo completo"
        if complete
        else "parcial: pueden faltar empresas que dejaron de cotizar",
        "fuente": source.name,
        "version": snapshot.version,
        "huella_datos": snapshot.checksum,
        "consulta_utc": run.as_of.astimezone(UTC).isoformat(),
        "sesion": run.outcome["session"],
        "criterios": _describe(run.definition),
        "motor": run.engine_version,
        "huella_resultado": run.result_sha256,
    }
    yield [
        *origin, "resultado", "ticker_en_esa_fecha", "nombre_en_esa_fecha", "bolsa", "tipo",
        "identificador", *_COLUMNS.values(), "capitalizacion_a_fecha_de", "datos_que_faltan",
        "avisos",
    ]  # fmt: skip
    for row in run.outcome["rows"]:
        missing = [f"{_COLUMNS[engine.Field(k)]}: {_MISSING[engine.Missing(v)]}"
                   for k, v in row["missing"].items()]  # fmt: skip
        yield [
            *map(_safe, origin.values()),
            _VERDICTS[engine.Verdict(row["verdict"])],
            _safe(row["symbol"]),
            _safe(row["name"]),
            row["exchange"],
            row["instrument_type"],
            row["id"],
            *(row["values"].get(name.value, "") for name in _COLUMNS),
            row["market_cap_period"] or "",
            "; ".join(missing),
            "; ".join(_FLAGS[engine.Flag(flag)] for flag in row["flags"]),
        ]


def _describe(definition: dict[str, Any]) -> str:
    limits = [
        " ".join(
            [_COLUMNS[engine.Field(c["field"])]]
            + ([f">= {c['minimum']}"] if c["minimum"] is not None else [])
            + ([f"<= {c['maximum']}"] if c["maximum"] is not None else [])
        )
        for c in definition["criteria"]
    ]
    scope = "/".join(definition["instrument_types"] + definition["exchanges"])
    joined = (" Y " if definition["match"] == "all" else " O ").join(limits)
    without = [_FLAGS[engine.Flag(f)] for f in definition["exclude_flags"]]
    return f"{scope}: {joined}" + (f"; sin {', '.join(without)}" if without else "")


def _safe(text: str) -> str:
    """A spreadsheet would run a name that starts like a formula."""
    return f"'{text}" if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text
