"""Datasets: calendar, determinism, quality rules, storage and immutability. All SYNTHETIC."""

import json
import random
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app import cli
from app.core.config import REPO_ROOT, get_settings
from app.modules.market import service, synthetic
from app.modules.market.bars import BarStore, DatasetCorrupted
from app.modules.market.calendar import is_session, last_complete_session, sessions_between
from app.modules.market.dataset import ActionType, Dataset, build_manifest, checksum, to_csv
from app.modules.market.models import DatasetSnapshot, SymbolHistory
from app.modules.market.quality import RULES, Severity, assess

FIXTURES = REPO_ROOT / "fixtures" / "market_synthetic"


@pytest.fixture
def store() -> BarStore:
    return BarStore(get_settings().data_dir)


# --- Calendar ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("day", "open_"),
    [
        ("2021-12-31", True),  # New Year fell on Saturday and was not moved
        ("2022-01-17", False),
        ("2022-04-15", False),  # Good Friday, not a federal holiday
        ("2021-06-18", True),  # Juneteenth was not a market holiday until 2022
        ("2022-06-20", False),
        ("2022-11-11", True),  # Veterans Day: banks close, the market does not
        ("2022-12-26", False),
        ("2018-12-05", False),
        ("2025-01-09", False),
        ("2022-03-12", False),
    ],
)
def test_calendar_knows_real_closures(day: str, open_: bool) -> None:
    assert is_session(date.fromisoformat(day)) is open_


def test_calendar_sessions_per_year_and_limits() -> None:
    counts = [len(sessions_between(date(y, 1, 1), date(y, 12, 31))) for y in range(2015, 2027)]
    assert counts == [252, 252, 251, 251, 252, 253, 252, 251, 250, 252, 250, 251]
    with pytest.raises(ValueError, match="2015"):
        sessions_between(date(2014, 12, 31), date(2015, 1, 5))


def test_session_times_follow_daylight_saving_and_early_closes() -> None:
    friday, monday = sessions_between(date(2022, 3, 11), date(2022, 3, 14))
    assert (friday.opens_at.hour, friday.closes_at.hour) == (14, 21)
    assert (monday.opens_at.hour, monday.closes_at.hour) == (13, 20)
    assert monday.opens_at.minute == 30
    [black_friday] = sessions_between(date(2022, 11, 25), date(2022, 11, 25))
    assert black_friday.early_close
    assert black_friday.closes_at == datetime(2022, 11, 25, 18, tzinfo=UTC)


def test_a_session_is_complete_only_at_its_close() -> None:
    close = datetime(2022, 3, 14, 20, tzinfo=UTC)
    assert last_complete_session(close - timedelta(seconds=1)) == date(2022, 3, 11)
    assert last_complete_session(close) == date(2022, 3, 14)
    assert last_complete_session(datetime(2014, 6, 1, tzinfo=UTC)) is None


# --- Synthetic datasets --------------------------------------------------------------------


@pytest.mark.parametrize("build", [synthetic.market, synthetic.defects])
def test_generated_data_match_the_committed_manifest(build: Callable[[], Dataset]) -> None:
    """The same bytes on Linux and Windows. To change them, raise the version."""
    manifest = build_manifest(build())
    committed = json.loads((FIXTURES / f"{manifest['source']['id']}.json").read_text("utf-8"))
    assert manifest == committed["manifest"]
    assert checksum(manifest) == committed["checksum"]


def test_order_of_rows_does_not_change_the_checksum() -> None:
    data = synthetic.defects()
    shuffled = random.Random(1).sample(data.bars, len(data.bars))  # noqa: S311
    assert to_csv(shuffled) == to_csv(data.bars)
    assert to_csv(shuffled[1:]) != to_csv(data.bars)


def test_everything_is_marked_as_synthetic() -> None:
    for build in (synthetic.market, synthetic.defects):
        data = build()
        assert data.source.synthetic
        assert all(any(c.isdigit() for c in s.symbol) for s in data.symbols)
        assert all(s.name.startswith("Demo ") for s in data.symbols)
        assert all(i.cik is None for i in data.instruments)


def test_market_covers_the_required_cases() -> None:
    data = synthetic.market()
    result = assess(data)
    assert result.coverage["instruments"] >= 50
    assert result.coverage["delisted"] >= 5
    kinds = {a.action_type for a in data.actions}
    assert kinds == set(ActionType)
    tickers = [s.symbol for s in data.symbols]
    assert {t for t in tickers if tickers.count(t) > 1} == {"DM01", "DM02", "DM17"}
    assert all(result.coverage["bars_absent"].values())  # every reason appears


# --- Quality -------------------------------------------------------------------------------


def _counts(data: Dataset) -> dict[str, int]:
    return {c["code"]: c["count"] for c in assess(data).checks if c["count"]}


def test_market_has_warnings_but_nothing_critical() -> None:
    result = assess(synthetic.market())
    assert not result.blocked
    found = {c["code"]: c["samples"] for c in result.checks if c["count"]}
    assert found.pop("extreme_move") == ["S015 2021-05-19"]
    assert found.pop("unexplained_absence") == [
        "S013 2021-11-08 (3)",
        "S013 2022-02-14 (1)",
        "S014 2022-03-14 (1)",
    ]
    assert found.pop("source_gap") == ["2021-06-16"]
    assert set(found) == {"publication_time_unknown", "zero_volume"}


def test_each_defect_is_found_once_and_blocks() -> None:
    result = assess(synthetic.defects())
    assert result.blocked
    critical = {c["code"]: c["count"] for c in result.checks if c["severity"] == "critical"}
    assert critical == {code: 1 for code, s in RULES.items() if s is Severity.CRITICAL}
    samples = {c["code"]: c["samples"] for c in result.checks}
    assert samples["bar_without_session"] == ["X06 2022-01-17"]
    assert samples["duplicate_bar"] == ["X04 2022-02-08"]


def test_a_removed_bar_is_reported_and_never_filled() -> None:
    data = synthetic.market()
    victim = next(b for b in data.bars if b.session_date == date(2022, 5, 4))
    changed = replace(data, bars=[b for b in data.bars if b is not victim])
    assert _counts(changed)["unexplained_absence"] == _counts(data)["unexplained_absence"] + 1


def test_a_split_absent_from_the_actions_is_an_extreme_move() -> None:
    data = synthetic.market()
    changed = replace(
        data, actions=[a for a in data.actions if a.action_type is not ActionType.SPLIT]
    )
    assert _counts(changed)["extreme_move"] == 1 + 5


# --- Storage -------------------------------------------------------------------------------


@pytest.fixture
def market(db: Session, store: BarStore) -> DatasetSnapshot:
    return service.register(db, store, synthetic.market())[0]


def test_registering_twice_changes_nothing(
    db: Session, store: BarStore, market: DatasetSnapshot
) -> None:
    again, created = service.register(db, store, synthetic.market())
    assert (again.id, again.created_at, created) == (market.id, market.created_at, False)
    assert market.status == "ready"
    assert service.register(db, store, synthetic.defects())[0].status == "blocked"


def test_a_correction_needs_another_version(
    db: Session, store: BarStore, market: DatasetSnapshot
) -> None:
    data = synthetic.market()
    corrected = replace(data, bars=data.bars[1:])
    with pytest.raises(ValueError, match="new version"):
        service.register(db, store, corrected)
    second, created = service.register(db, store, replace(corrected, version="1-corregida"))
    try:
        assert created
        assert second.id != market.id
        service.verify(db, store, market)  # the first one is intact
        first = data.bars[0]
        as_of = datetime(2023, 1, 1, tzinfo=UTC)
        for snapshot, sessions in ((market, 1), (second, 0)):
            day = first.session_date
            found = service.history(db, store, snapshot, first.instrument_id, as_of, day, day)
            assert len(found.bars) == sessions
    finally:
        db.delete(second)
        db.commit()


@pytest.mark.parametrize(
    "table",
    [
        "dataset_snapshots",
        "snapshot_instruments",
        "symbol_history",
        "corporate_actions",
        "fundamental_facts",
        "float_observations",
        "quality_reports",
    ],
)
def test_stored_rows_cannot_be_rewritten(db: Session, market: DatasetSnapshot, table: str) -> None:
    column = "id" if table == "dataset_snapshots" else "snapshot_id"
    with pytest.raises(DBAPIError, match="frozen"):
        db.execute(text(f"UPDATE {table} SET {column} = {column}"))  # noqa: S608
    db.rollback()


def test_tampered_metadata_are_detected(
    db: Session, store: BarStore, market: DatasetSnapshot
) -> None:
    db.execute(text("SET LOCAL session_replication_role = replica"))  # skips the trigger
    db.execute(update(SymbolHistory).where(SymbolHistory.symbol == "DN01").values(symbol="XX99"))
    with pytest.raises(DatasetCorrupted, match="symbols"):
        service.verify(db, store, market)
    db.rollback()
    service.verify(db, store, market)


def _file(snapshot: DatasetSnapshot) -> Path:
    return get_settings().data_dir / "snapshots" / snapshot.checksum / "bars.parquet"


def test_damaged_prices_are_refused_and_rebuilt(
    db: Session, store: BarStore, market: DatasetSnapshot
) -> None:
    path = _file(market)
    good = path.read_bytes()
    other = service.register(db, store, synthetic.defects())[0]
    for content in (good[:1000], b"", _file(other).read_bytes(), None):
        if content is None:
            path.unlink()
        else:
            path.write_bytes(content)
        with pytest.raises(DatasetCorrupted):
            service.verify(db, store, market)
        service.register(db, store, synthetic.market())
        service.verify(db, store, market)
    assert list(path.parent.iterdir()) == [path]  # no temporary files left


def test_console_loads_and_explains(db: Session, capsys: pytest.CaptureFixture[str]) -> None:
    cli.main(["seed-market"])
    assert "SINTÉTICO/DEMO" in capsys.readouterr().out
    cli.main(["market-report"])
    report = capsys.readouterr().out
    assert "SINTÉTICO/DEMO" in report
    assert "BLOQUEADO" in report
    assert "2022-02-28: el instrumento S001 se llamaba DM01" in report
    assert "2022-03-01: el instrumento S001 se llamaba DN01" in report
    assert "2022-03-15: capitalización del instrumento S020: desconocida" in report
