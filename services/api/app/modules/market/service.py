import uuid
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, fields
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import ColumnElement, insert, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.market import pit
from app.modules.market.bars import BarStore, DatasetCorrupted
from app.modules.market.calendar import last_complete_session
from app.modules.market.dataset import (
    ActionRow,
    ActionType,
    BarRow,
    Confidence,
    Dataset,
    Exchange,
    FactRow,
    FloatRow,
    InstrumentRow,
    InstrumentType,
    Metric,
    SymbolRow,
    build_manifest,
    checksum,
    digest,
    snapshot_id,
)
from app.modules.market.models import (
    CorporateAction,
    DataLicence,
    DatasetBlock,
    DatasetSnapshot,
    DataSource,
    FloatObservation,
    FundamentalFact,
    Instrument,
    QualityReport,
    SnapshotInstrument,
    SymbolHistory,
)
from app.modules.market.quality import RULES_VERSION, Severity, assess

MAX_DAYS = 1100

_ROWS: dict[str, tuple[type[Any], type[Any]]] = {
    "symbols": (SymbolHistory, SymbolRow),
    "actions": (CorporateAction, ActionRow),
    "facts": (FundamentalFact, FactRow),
    "floats": (FloatObservation, FloatRow),
}

_ENUMS: dict[str, Callable[[Any], Any]] = {
    "action_type": ActionType,
    "confidence": Confidence,
    "exchange": Exchange,
    "metric": Metric,
}


# --- Registering ---------------------------------------------------------------------------


def register(db: Session, store: BarStore, data: Dataset) -> tuple[DatasetSnapshot, bool]:
    """Stores a dataset once. Repeating it verifies what is stored and changes nothing."""
    manifest = build_manifest(data)
    code = checksum(manifest)
    existing = db.get(DatasetSnapshot, snapshot_id(code))
    if existing is not None:
        try:
            verify(db, store, existing)
        except DatasetCorrupted:
            # Only prices can be recovered: the file is not in the database backup.
            store.write(code, data.bars)
            verify(db, store, existing)
        return existing, False

    if db.scalar(
        select(DatasetSnapshot.id).where(
            DatasetSnapshot.source_id == data.source.id, DatasetSnapshot.version == data.version
        )
    ):
        raise ValueError(f"{data.source.id} {data.version} exists with other data: new version")

    result = assess(data)
    db.merge(DataSource(**{f.name: getattr(data.source, f.name) for f in fields(data.source)}))
    snapshot = DatasetSnapshot(
        id=snapshot_id(code),
        source_id=data.source.id,
        version=data.version,
        checksum=code,
        manifest=manifest,
        calendar_version=data.calendar_version,
        first_session=data.first_session,
        last_session=data.last_session,
        status="blocked" if result.blocked else "ready",
    )
    db.add(snapshot)
    db.flush()
    known = set(db.scalars(select(Instrument.id).where(Instrument.source_id == data.source.id)))
    _insert(
        db,
        Instrument,
        [
            {"id": i.id, "source_id": i.source_id, "external_id": i.external_id}
            for i in data.instruments
            if i.id not in known
        ],
    )
    _insert(
        db,
        SnapshotInstrument,
        [
            {
                "snapshot_id": snapshot.id,
                "instrument_id": i.id,
                "instrument_type": i.instrument_type.value,
                "cik": i.cik,
            }
            for i in data.instruments
        ],
    )
    for name, (model, _) in _ROWS.items():
        _insert(db, model, [{"snapshot_id": snapshot.id, **vars(r)} for r in getattr(data, name)])
    db.add(
        QualityReport(
            snapshot_id=snapshot.id,
            rules_version=RULES_VERSION,
            blocked=result.blocked,
            checks=result.checks,
            coverage=result.coverage,
        )
    )
    store.write(code, data.bars)
    db.flush()
    verify(db, store, snapshot)
    db.commit()
    db.refresh(snapshot)
    return snapshot, True


def _insert(db: Session, model: type[Any], rows: list[dict[str, Any]]) -> None:
    if rows:
        plain = [{k: v.value if isinstance(v, StrEnum) else v for k, v in r.items()} for r in rows]
        db.execute(insert(model), plain)


def verify(db: Session, store: BarStore, snapshot: DatasetSnapshot) -> None:
    """Fails unless every stored row is exactly what the manifest says."""
    tables = snapshot.manifest["tables"]
    if checksum(snapshot.manifest) != snapshot.checksum:
        raise DatasetCorrupted("manifest")
    if digest(_instruments(db, snapshot)) != tables["instruments"]:
        raise DatasetCorrupted("instruments")
    for name in _ROWS:
        if digest(_load(db, snapshot, name)) != tables[name]:
            raise DatasetCorrupted(name)
    store.verify(snapshot.checksum, tables["bars"]["sha256"])


def _instruments(db: Session, snapshot: DatasetSnapshot) -> list[InstrumentRow]:
    rows = db.execute(
        select(
            Instrument.id,
            Instrument.source_id,
            Instrument.external_id,
            SnapshotInstrument.instrument_type,
            SnapshotInstrument.cik,
        )
        .join(SnapshotInstrument, SnapshotInstrument.instrument_id == Instrument.id)
        .where(SnapshotInstrument.snapshot_id == snapshot.id)
    )
    return [
        InstrumentRow(key, source, external, InstrumentType(kind), cik)
        for key, source, external, kind, cik in rows
    ]


def _load(
    db: Session, snapshot: DatasetSnapshot, name: str, *conditions: ColumnElement[bool]
) -> list[Any]:
    model, row_type = _ROWS[name]
    columns = [getattr(model, f.name) for f in fields(row_type)]
    query = select(*columns).where(model.snapshot_id == snapshot.id, *conditions)
    convert = [_ENUMS.get(f.name, _same) for f in fields(row_type)]
    return [
        row_type(*(f(value) for f, value in zip(convert, row, strict=True)))
        for row in db.execute(query)
    ]


def _same(value: object) -> object:
    return value


# --- Asking --------------------------------------------------------------------------------


@dataclass(frozen=True)
class Known:
    """An instrument as it could be known at a moment."""

    id: uuid.UUID
    instrument_type: str
    symbols: list[SymbolRow]
    status: pit.ListingStatus
    actions: list[ActionRow]  # announced by then, some perhaps not in force yet

    @property
    def current(self) -> SymbolRow:
        return self.symbols[-1]

    @property
    def former_symbols(self) -> list[str]:
        """Without repeating, and without the one it has: it may have kept or recovered it."""
        former = dict.fromkeys(s.symbol for s in self.symbols)
        return [symbol for symbol in former if symbol != self.current.symbol]


def snapshots(db: Session) -> Sequence[tuple[DatasetSnapshot, DataSource, QualityReport]]:
    rows = db.execute(
        select(DatasetSnapshot, DataSource, QualityReport)
        .join(DataSource, DataSource.id == DatasetSnapshot.source_id)
        .join(QualityReport, QualityReport.snapshot_id == DatasetSnapshot.id)
        .where(QualityReport.rules_version == RULES_VERSION)
        .order_by(DatasetSnapshot.source_id, DatasetSnapshot.created_at, DatasetSnapshot.id)
    )
    return [(s, source, report) for s, source, report in rows]


def may_see(db: Session, source: DataSource, user_id: uuid.UUID) -> bool:
    """Not even an administrator sees prices licensed to somebody else."""
    if source.synthetic or source.redistribution_allowed:
        return True
    licence = db.get(DataLicence, source.id)
    return licence is not None and licence.user_id == user_id


def visible_snapshots(
    db: Session, user_id: uuid.UUID
) -> list[tuple[DatasetSnapshot, DataSource, QualityReport]]:
    return [row for row in snapshots(db) if may_see(db, row[1], user_id)]


def license_to(db: Session, source_id: str, user_id: uuid.UUID) -> None:
    source = db.get(DataSource, source_id, with_for_update=True)
    if source is None:
        raise ApiError(404, "NOT_FOUND", "No hay datos de esa fuente.")
    if source.synthetic or source.redistribution_allowed:
        raise ApiError(409, "NOT_NEEDED", "Esa fuente ya la puede ver cualquier cuenta.")
    if db.get(DataLicence, source_id):
        raise ApiError(409, "ALREADY_LICENSED", "Esa fuente ya tiene titular. Retíralo antes.")
    db.add(DataLicence(source_id=source_id, user_id=user_id))
    db.commit()


def end_licence(db: Session, source_id: str) -> None:
    licence = db.get(DataLicence, source_id)
    if licence is None:
        raise ApiError(404, "NOT_FOUND", "Esa fuente no tiene titular.")
    db.delete(licence)
    db.commit()


def usable_snapshot(
    db: Session, key: uuid.UUID, user_id: uuid.UUID
) -> tuple[DatasetSnapshot, DataSource]:
    """The only door to the data of a snapshot. `user_id` is who is going to see them."""
    snapshot = db.get(DatasetSnapshot, key)
    source = db.get_one(DataSource, snapshot.source_id) if snapshot else None
    if snapshot is None or source is None or not may_see(db, source, user_id):
        raise ApiError(404, "NOT_FOUND", "No existe ese conjunto de datos.")
    if snapshot.status == "blocked" or active_block(db, key):
        raise ApiError(
            409,
            "DATASET_BLOCKED",
            "Este conjunto de datos está bloqueado y no se puede consultar. "
            "El motivo está en Mercado, en la sección Calidad.",
        )
    return snapshot, source


def universe(db: Session, snapshot: DatasetSnapshot, as_of: datetime) -> list[Known]:
    """Everything that had been listed by then, what was already delisted included."""
    types = {i.id: i.instrument_type for i in _instruments(db, snapshot)}
    today = pit.market_date(as_of)
    symbols: dict[uuid.UUID, list[SymbolRow]] = {}
    for row in _load(db, snapshot, "symbols", SymbolHistory.valid_from <= today):
        symbols.setdefault(row.instrument_id, []).append(row)
    actions: dict[uuid.UUID, list[ActionRow]] = {}
    for row in _load(db, snapshot, "actions", CorporateAction.available_at <= as_of):
        actions.setdefault(row.instrument_id, []).append(row)
    found = [
        _known(key, types[key], rows, actions.get(key, []), as_of) for key, rows in symbols.items()
    ]
    return sorted(found, key=lambda k: (k.current.symbol, k.id))


def matching(found: Iterable[Known], query: str) -> list[Known]:
    """By any ticker or name they had had. An exact ticker in use comes first."""
    wanted = query.strip().casefold()
    matches = [
        known
        for known in found
        if any(wanted in s.symbol.casefold() or wanted in s.name.casefold() for s in known.symbols)
    ]
    return sorted(matches, key=lambda k: k.current.symbol.casefold() != wanted)


@dataclass(frozen=True)
class Member:
    """All that a snapshot has about an instrument but its prices, the future included."""

    instrument: InstrumentRow
    symbols: list[SymbolRow]
    actions: list[ActionRow]
    market_caps: list[FactRow]


def members(db: Session, snapshot: DatasetSnapshot) -> list[Member]:
    """For a simulator, which has its own clock. Nobody else should ask for this."""
    found = {i.id: Member(i, [], [], []) for i in _instruments(db, snapshot)}
    for row in _load(db, snapshot, "symbols"):
        found[row.instrument_id].symbols.append(row)
    for row in _load(db, snapshot, "actions"):
        found[row.instrument_id].actions.append(row)
    is_cap = FundamentalFact.metric == Metric.MARKET_CAP.value
    for row in _load(db, snapshot, "facts", is_cap):
        found[row.instrument_id].market_caps.append(row)
    return list(found.values())


def _known(
    key: uuid.UUID,
    instrument_type: str,
    symbols: Iterable[SymbolRow],
    actions: Sequence[ActionRow],
    as_of: datetime,
) -> Known:
    return Known(
        key,
        instrument_type,
        pit.known_symbols(symbols, actions, as_of),
        pit.listing_status(actions, as_of),
        pit.known_actions(actions, as_of),
    )


@dataclass(frozen=True)
class Profile:
    known: Known
    facts: list[FactRow]
    float_shares: FloatRow | None


def profile(db: Session, snapshot: DatasetSnapshot, key: uuid.UUID, as_of: datetime) -> Profile:
    member = db.get(SnapshotInstrument, (snapshot.id, key))
    symbols = _load(db, snapshot, "symbols", SymbolHistory.instrument_id == key)
    actions = _load(db, snapshot, "actions", CorporateAction.instrument_id == key)
    if member is None or not pit.known_symbols(symbols, actions, as_of):
        # The same answer for "does not exist" and "not listed yet": the latter is the future.
        raise ApiError(404, "NOT_FOUND", "No había ningún instrumento así en esa fecha.")
    return Profile(
        _known(key, member.instrument_type, symbols, actions, as_of),
        pit.known_facts(_load(db, snapshot, "facts", FundamentalFact.instrument_id == key), as_of),
        pit.known_float(
            _load(db, snapshot, "floats", FloatObservation.instrument_id == key), as_of
        ),
    )


def known_facts(
    db: Session, snapshot: DatasetSnapshot, metric: Metric, as_of: datetime
) -> dict[uuid.UUID, list[FactRow]]:
    """What had been published by then about every instrument, oldest period first."""
    rows = _load(
        db,
        snapshot,
        "facts",
        FundamentalFact.metric == metric.value,
        FundamentalFact.available_at <= as_of,
    )
    by_instrument: dict[uuid.UUID, list[FactRow]] = {}
    for row in rows:
        by_instrument.setdefault(row.instrument_id, []).append(row)
    return {key: pit.known_facts(facts, as_of) for key, facts in by_instrument.items()}


def read_bars(
    store: BarStore,
    snapshot: DatasetSnapshot,
    key: uuid.UUID | None,
    start: date,
    end: date,
    as_of: datetime,
) -> list[BarRow]:
    expected = snapshot.manifest["tables"]["bars"]["sha256"]
    try:
        return store.read(snapshot.checksum, expected, key, start, end, as_of)
    except DatasetCorrupted:
        raise ApiError(
            503,
            "DATASET_CORRUPTED",
            "Los precios guardados no coinciden con los registrados, así que no se muestran.",
        ) from None


@dataclass(frozen=True)
class History:
    bars: list[BarRow]
    absences: list[pit.Absence]
    visible_through: date | None
    splits: list[ActionRow]  # those that `bars` are adjusted for


def history(
    db: Session,
    store: BarStore,
    snapshot: DatasetSnapshot,
    key: uuid.UUID,
    as_of: datetime,
    start: date | None,
    end: date | None,
    *,
    adjusted: bool = False,
) -> History:
    known = profile(db, snapshot, key, as_of)
    start = max(start or snapshot.first_session, snapshot.first_session)
    end = min(end or snapshot.last_session, snapshot.last_session)
    if (end - start).days > MAX_DAYS:
        raise ApiError(422, "RANGE_TOO_LONG", f"Pide como máximo {MAX_DAYS} días de una vez.")
    last = last_complete_session(as_of)
    if last is None or last < snapshot.first_session:
        return History([], [], None, [])
    bars = read_bars(store, snapshot, key, start, end, as_of)
    absences = pit.explain_absences(
        {b.session_date for b in bars},
        known.known.symbols,
        known.known.actions,
        [date.fromisoformat(day) for day in snapshot.manifest["source_gaps"]],
        start,
        end,
        as_of,
    )
    visible_through = min(last, snapshot.last_session)
    splits = pit.splits_in_force(known.known.actions, as_of, visible_through) if adjusted else []
    return History(pit.adjust(bars, splits), absences, visible_through, splits)


def active_block(db: Session, key: uuid.UUID) -> DatasetBlock | None:
    query = select(DatasetBlock).where(DatasetBlock.snapshot_id == key)
    return db.scalars(query.where(DatasetBlock.lifted_at.is_(None))).first()


def block(db: Session, key: uuid.UUID, reason: str, user_id: uuid.UUID) -> None:
    if db.get(DatasetSnapshot, key, with_for_update=True) is None:
        raise ApiError(404, "NOT_FOUND", "No existe ese conjunto de datos.")
    if active_block(db, key):
        raise ApiError(409, "ALREADY_BLOCKED", "Este conjunto de datos ya estaba bloqueado.")
    db.add(DatasetBlock(snapshot_id=key, reason=reason, blocked_by=user_id))
    db.commit()


def lift_block(db: Session, key: uuid.UUID, user_id: uuid.UUID) -> None:
    """Only what a person blocked: a critical failure of the rules cannot be waved through."""
    found = active_block(db, key)
    if found is None:
        raise ApiError(404, "NOT_FOUND", "Nadie ha bloqueado ese conjunto de datos a mano.")
    found.lifted_at, found.lifted_by = datetime.now(UTC), user_id
    db.commit()


def coverage(db: Session, snapshot: DatasetSnapshot) -> dict[str, Any]:
    report = db.get(QualityReport, (snapshot.id, RULES_VERSION))
    return report.coverage if report else {}


def universe_complete(db: Session, snapshot: DatasetSnapshot) -> bool:
    return bool(coverage(db, snapshot).get("universe_complete"))


def issuer(db: Session, snapshot: DatasetSnapshot, key: uuid.UUID) -> str | None:
    """Its number at the SEC, if the source gives it."""
    member = db.get(SnapshotInstrument, (snapshot.id, key))
    return member.cik if member else None


def published_facts(
    db: Session, snapshot: DatasetSnapshot, key: uuid.UUID, as_of: datetime
) -> list[FactRow]:
    """Every revision, also those replaced since: each one was news on its day."""
    return _load(
        db,
        snapshot,
        "facts",
        FundamentalFact.instrument_id == key,
        FundamentalFact.available_at <= as_of,
    )


def verdict(report: QualityReport, manual: DatasetBlock | None = None) -> str:
    if report.blocked or manual:
        return "blocked"
    warned = any(c["count"] and c["severity"] == Severity.WARNING for c in report.checks)
    return "warnings" if warned else "passed"
