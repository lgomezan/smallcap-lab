"""The screener answers with what was known that day, and always the same. Data are SYNTHETIC."""

import csv
import io
import uuid
from collections.abc import Callable
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.identity.models import User
from app.modules.market import service as market_service
from app.modules.market import synthetic
from app.modules.market.bars import BarStore
from app.modules.market.calendar import new_york
from app.modules.market.dataset import BarRow, Exchange, FactRow, InstrumentType, Metric
from app.modules.market.models import DatasetSnapshot, DataSource
from app.modules.market.pit import ListingStatus
from app.modules.screener import engine, service
from app.modules.screener.models import ScreenerRun
from app.modules.screener.schemas import ScreenerDefinition
from tests.conftest import PASSWORD

PREVIEW, RUNS = "/api/v1/screeners/preview", "/api/v1/screeners/runs"
ANY_PRICE = {"field": "price", "minimum": 0}
MakeUser = Callable[..., User]
LoginAs = Callable[[str], TestClient]


def key(n: int) -> str:
    return str(synthetic.instrument_id(synthetic.MARKET, f"S{n:03d}"))


def close_of(day: str) -> datetime:
    return new_york(date.fromisoformat(day), 16)


def definition(*criteria: dict[str, Any], **changes: Any) -> dict[str, Any]:
    return {
        "instrument_types": ["common_stock", "adr", "etf"],
        "exchanges": ["NASDAQ", "NYSE"],
        "criteria": list(criteria) or [ANY_PRICE],
    } | changes


class Screener:
    def __init__(self, browser: TestClient, snapshot: DatasetSnapshot) -> None:
        self.browser, self.snapshot = browser, snapshot

    def body(self, moment: str | datetime, *criteria: Any, **changes: Any) -> dict[str, Any]:
        as_of = close_of(moment) if isinstance(moment, str) else moment
        return {
            "snapshot_id": str(self.snapshot.id),
            "as_of": as_of.isoformat(),
            "definition": definition(*criteria, **changes),
        }

    def ask(self, moment: str | datetime, *criteria: Any, **changes: Any) -> Any:
        body = self.body(moment, *criteria, **changes)
        pages = []
        for show in ("matched", "excluded"):
            response = self.browser.post(f"{PREVIEW}?show={show}&limit=200", json=body)
            assert response.status_code == 200, response.text
            pages.append(response.json())
        rows = {row["id"]: row for page in pages for row in page["rows"]}
        return pages[0] | {"rows": rows, "matched": [r["id"] for r in pages[0]["rows"]]}

    def save(self, moment: str, *criteria: Any, name: str = "Prueba", **changes: Any) -> Any:
        body = self.body(moment, *criteria, **changes) | {"name": name}
        response = self.browser.post(RUNS, json=body)
        assert response.status_code == 201, response.text
        return response.json()


@pytest.fixture
def snapshot(db: Session) -> DatasetSnapshot:
    query = select(DatasetSnapshot).where(DatasetSnapshot.source_id == synthetic.MARKET.id)
    found = db.scalars(query).first()
    if found is None:
        store = BarStore(get_settings().data_dir)
        found, _ = market_service.register(db, store, synthetic.market())
    return found


@pytest.fixture
def screener(snapshot: DatasetSnapshot, make_user: MakeUser, login_as: LoginAs) -> Screener:
    make_user("ana@example.com")
    return Screener(login_as("ana@example.com"), snapshot)


@pytest.fixture
def database(engine: Engine) -> Engine:
    return engine  # here "engine" is the screener's


# --- What was known ------------------------------------------------------------------------


def test_the_future_does_not_change_the_answer(database: Engine, snapshot: DatasetSnapshot) -> None:
    """The same data, cut on the day of the question as if nothing else had happened yet."""
    store = BarStore(get_settings().data_dir)
    limits = [{"field": f, "minimum": -1_000_000} for f in engine.Field]
    question = ScreenerDefinition.model_validate(definition(*limits, match="any"))
    full = synthetic.market()
    for day in ("2021-06-25", "2022-03-09", "2022-04-29"):
        as_of, last = close_of(day), date.fromisoformat(day)
        symbols = [s for s in full.symbols if s.valid_from <= last]
        listed = {s.instrument_id for s in symbols}
        cut = replace(
            full,
            version=f"cut-{day}",
            last_session=last,
            instruments=[i for i in full.instruments if i.id in listed],
            symbols=[
                replace(s, valid_to=None if s.valid_to and s.valid_to >= last else s.valid_to)
                for s in symbols
            ],
            bars=[b for b in full.bars if b.session_date <= last],
            actions=[a for a in full.actions if a.available_at <= as_of],
            facts=[f for f in full.facts if f.available_at <= as_of],
            floats=[],
        )
        # Undone at the end: other tests expect a single version of this source.
        with database.connect() as connection:
            connection.begin()
            db = Session(connection, join_transaction_mode="create_savepoint")
            shorter, _ = market_service.register(db, store, cut)
            assert service._screen(db, store, shorter, question, as_of) == service._screen(
                db, store, db.get_one(DatasetSnapshot, snapshot.id), question, as_of
            )
            db.close()
            connection.rollback()


def test_every_company_of_that_day_is_accounted_for(screener: Screener) -> None:
    found = screener.ask("2022-03-15", {"field": "price", "minimum": 5})
    assert sum(found["counts"].values()) == len(found["rows"]) == 60
    assert found["counts"]["matched"] == found["total"] == len(found["matched"])
    [report] = found["criteria"]
    judged = ("matched", "not_met", "missing_data")
    assert report["met"] + report["not_met"] + sum(report["missing"].values()) == sum(
        found["counts"][v] for v in judged
    )


def test_a_company_that_disappeared_later_takes_part(screener: Screener) -> None:
    """QA-02."""
    before = screener.ask("2022-03-09")
    assert before["universe_complete"] is True
    assert before["rows"][key(4)]["verdict"] == "matched"
    assert before["rows"][key(4)]["flags"] == []  # nobody knew yet
    announced = screener.ask("2022-03-10")["rows"][key(4)]
    assert (announced["verdict"], announced["flags"]) == ("matched", ["announced_event"])
    without = screener.ask("2022-03-10", exclude_flags=["announced_event"])["rows"][key(4)]
    assert without["verdict"] == "flagged"
    assert screener.ask("2022-12-01")["rows"][key(4)]["verdict"] == "delisted"


def test_an_unknown_market_cap_never_passes(screener: Screener) -> None:
    """QA-03."""
    any_cap = {"field": "market_cap", "minimum": 0}
    eve = screener.ask(new_york(date(2022, 5, 16), 16), any_cap)
    row = eve["rows"][key(20)]
    assert (row["verdict"], row["missing"]) == ("missing_data", {"market_cap": "not_known"})
    assert row["values"] == {}
    assert eve["criteria"][0]["availability"] == "partial"
    assert eve["criteria"][0]["missing"]["not_known"] >= 1
    later = screener.ask("2022-05-18", any_cap)["rows"][key(20)]
    assert (later["verdict"], later["market_cap_period"]) == ("matched", "2022-03-31")


def test_an_unknown_only_matters_if_the_rest_does_not_decide(screener: Screener) -> None:
    cap = {"field": "market_cap", "minimum": 0}
    cheap = {"field": "price", "maximum": 0}  # nobody
    day = "2022-03-15"

    def verdict(*criteria: Any, match: str) -> str:
        found = screener.ask(day, *criteria, match=match)["rows"][key(20)]
        return str(found["verdict"])

    assert verdict(cap, ANY_PRICE, match="all") == "missing_data"
    assert verdict(cap, cheap, match="all") == "not_met"
    assert verdict(cap, ANY_PRICE, match="any") == "matched"
    assert verdict(cap, cheap, match="any") == "missing_data"


def test_a_report_after_the_close_is_not_used_that_day(screener: Screener) -> None:
    cap = {"field": "market_cap", "minimum": 0}
    after = screener.ask("2022-03-15", cap)["rows"][key(18)]
    assert after["market_cap_period"] == "2021-09-30"
    minute = screener.ask(new_york(date(2022, 3, 15), 16, 1), cap)["rows"][key(18)]
    assert minute["market_cap_period"] == "2021-12-31"


# --- Figures -------------------------------------------------------------------------------


def _bars(screener: Screener, n: int, day: str, basis: str) -> list[dict[str, Any]]:
    response = screener.browser.get(
        f"/api/v1/market/instruments/{key(n)}/bars",
        params={
            "snapshot_id": str(screener.snapshot.id),
            "as_of": close_of(day).isoformat(),
            "price_basis": basis,
        },
    )
    bars: list[dict[str, Any]] = response.json()["bars"]
    return bars


@pytest.mark.parametrize(("n", "day"), [(1, "2022-03-15"), (8, "2022-05-10"), (7, "2022-10-03")])
def test_figures_match_an_independent_calculation(screener: Screener, n: int, day: str) -> None:
    raw, adjusted = (_bars(screener, n, day, b) for b in ("raw", "split_adjusted"))
    close = [float(b["close"]) for b in adjusted]
    high = [float(b["high"]) for b in adjusted]
    volume = [b["volume"] for b in adjusted]
    expected = {
        "price": float(raw[-1]["close"]),
        "change_1": close[-1] / close[-2] - 1,
        "change_5": close[-1] / close[-6] - 1,
        "change_20": close[-1] / close[-21] - 1,
        "from_high_20": close[-1] / max(high[-21:-1]) - 1,
        "from_high_50": close[-1] / max(high[-51:-1]) - 1,
        "relative_volume_20": volume[-1] / (sum(volume[-21:-1]) / 20),
        "average_volume_20": sum(volume[-21:-1]) / 20,
        "average_dollar_volume_20": sum(float(b["close"]) * b["volume"] for b in raw[-21:-1]) / 20,
    }
    values = screener.ask(day)["rows"][key(n)]["values"]
    for name, value in expected.items():
        assert float(values[name]) == pytest.approx(value, abs=2e-6, rel=1e-9), name


def test_a_split_is_not_a_price_change(screener: Screener) -> None:
    """QA-13: the raw price jumps tenfold; the change does not."""
    found = screener.ask("2022-05-02", {"field": "change_1", "minimum": "0.5"})
    row = found["rows"][key(8)]
    assert row["verdict"] == "not_met"
    assert abs(float(row["values"]["change_1"])) < 0.4
    assert row["flags"] == ["recent_split"]


def test_each_absence_has_its_reason(screener: Screener) -> None:
    change = {"field": "change_20", "minimum": -1}
    high = {"field": "from_high_50", "minimum": -1}

    start = screener.ask("2021-01-08", change)
    assert start["criteria"][0]["availability"] == "not_valid"
    assert start["rows"][key(1)]["missing"] == {"change_20": "before_data"}
    young = screener.ask("2022-01-25", change)["rows"][key(16)]
    assert young["missing"] == {"change_20": "recently_listed"}
    # The source lacks 2021-06-16 for everybody: no figure is made up with fewer sessions.
    gap = screener.ask("2021-06-30", change)
    assert gap["counts"]["matched"] == 0
    assert gap["criteria"][0]["availability"] == "missing"
    assert gap["rows"][key(1)]["missing"] == {"change_20": "missing_session"}
    # Back after eight sessions suspended.
    back = screener.ask("2022-01-25", high)["rows"][key(11)]
    assert (back["missing"], back["flags"]) == (
        {"from_high_50": "missing_session"},
        ["missing_sessions"],
    )
    assert screener.ask("2022-01-20", high)["rows"][key(11)]["verdict"] == "suspended"


def _candidate(volume: int) -> tuple[engine.Candidate, list[date]]:
    days = [date(2022, 3, d) for d in range(1, 22)]
    one = Decimal(1)
    bars = [BarRow(uuid.uuid4(), day, one, one, one, one, volume, "x") for day in days]
    candidate = engine.Candidate(
        uuid.uuid4(), "X1", "X", Exchange.NYSE, InstrumentType.ADR, ListingStatus.LISTED,
        days[0], [], bars, [],
    )  # fmt: skip
    return candidate, days


def test_relative_volume_without_volume_is_unknown() -> None:
    assert engine.Measures(*_candidate(0)).value(engine.Field.RELATIVE_VOLUME) == "no_volume"
    assert engine.Measures(*_candidate(7)).value(engine.Field.RELATIVE_VOLUME) == 1


def test_the_current_session_is_not_part_of_what_it_is_compared_with() -> None:
    candidate, days = _candidate(100)
    two = Decimal(2)
    today = replace(candidate.bars[-1], high=Decimal(4), close=two, volume=300)
    measures = engine.Measures(replace(candidate, bars=[*candidate.bars[:-1], today]), days)
    assert measures.value(engine.Field.HIGH_20) == 1  # twice the previous highest price
    assert measures.value(engine.Field.RELATIVE_VOLUME) == 3
    assert measures.value(engine.Field.DOLLAR_VOLUME) == 100


def test_an_old_market_cap_is_not_used() -> None:
    candidate, days = _candidate(1)  # the last day is 2022-03-21

    def cap(period: date) -> Decimal | engine.Missing:
        then = new_york(period, 17)
        fact = FactRow(
            candidate.id, Metric.MARKET_CAP, period, 1, Decimal(9), "USD", then, then, "x"
        )
        return engine.Measures(replace(candidate, market_caps=[fact]), days).value(
            engine.Field.MARKET_CAP
        )

    assert cap(date(2021, 9, 30)) == 9
    assert cap(date(2021, 6, 30)) == "outdated"


# --- The question --------------------------------------------------------------------------


def test_limits_are_included(screener: Screener) -> None:
    price = screener.ask("2022-03-15")["rows"][key(1)]["values"]["price"]
    exact = {"field": "price", "minimum": price, "maximum": price}
    assert key(1) in screener.ask("2022-03-15", exact)["matched"]


def test_order_is_complete_and_unknown_goes_last(screener: Screener) -> None:
    by_cap = screener.ask("2022-03-15", order_by="market_cap", descending=False)
    caps = [by_cap["rows"][i]["values"].get("market_cap") for i in by_cap["matched"]]
    known = [Decimal(c) for c in caps if c is not None]
    assert known == sorted(known)
    assert 0 < len(known) < len(caps)
    assert caps[len(known) :] == [None] * (len(caps) - len(known))
    symbols = [by_cap["rows"][i]["symbol"] for i in screener.ask("2022-03-15")["matched"]]
    assert symbols == sorted(symbols)


def test_types_and_exchanges(screener: Screener) -> None:
    found = screener.ask("2022-03-15", instrument_types=["etf"], exchanges=["NYSE"])
    kinds = {(found["rows"][i]["instrument_type"], found["rows"][i]["exchange"])
             for i in found["matched"]}  # fmt: skip
    assert kinds == {("etf", "NYSE")}
    assert found["rows"][key(1)]["verdict"] == "instrument_type"
    assert found["counts"]["exchange"] == 1


def test_meaningless_questions_are_rejected(screener: Screener) -> None:
    def status(*criteria: Any, moment: str = "2022-03-15", **changes: Any) -> int:
        body = screener.body(moment, **changes)
        if criteria:
            body["definition"]["criteria"] = list(criteria)
        return screener.browser.post(PREVIEW, json=body).status_code

    assert status(ANY_PRICE) == 200
    for wrong in (
        {"field": "price"},
        {"field": "price", "minimum": 2, "maximum": 1},
        {"field": "price", "minimum": "NaN"},
        {"field": "price", "minimum": "Infinity"},
        {"field": "__class__", "minimum": 1},
        {"field": "price", "minimum": 1, "formula": "1+1"},
    ):
        assert status(wrong) == 422, wrong
    assert status(ANY_PRICE, ANY_PRICE) == 422
    assert status(criteria=[]) == 422
    assert status(instrument_types=[]) == 422
    assert status(exclude_flags=["other"]) == 422
    # Outside the data there is nothing to say, not the nearest day.
    assert status(moment="2020-12-31") == status(moment="2023-01-03") == 422


# --- Saving --------------------------------------------------------------------------------


def test_the_same_search_gives_the_same_result(screener: Screener) -> None:
    """QA-08, also when the same question is written in another order."""
    limits = [{"field": "price", "minimum": "1.50"}, {"field": "change_5", "maximum": 0}]
    first = screener.save("2022-03-15", *limits)
    second = screener.save("2022-03-15", *reversed(limits), exchanges=["NYSE", "NASDAQ"])
    assert first["result_sha256"] == second["result_sha256"]
    assert first["result_sha256"] == screener.ask("2022-03-15", *limits)["result_sha256"]
    other = screener.save("2022-03-15", {"field": "price", "minimum": "1.51"}, limits[1])
    assert other["result_sha256"] != first["result_sha256"]
    check = screener.browser.post(f"{RUNS}/{first['id']}/verification").json()
    assert (check["identical"], check["result_sha256"]) == (True, first["result_sha256"])


def test_a_different_calculation_is_noticed(
    screener: Screener, monkeypatch: pytest.MonkeyPatch
) -> None:
    run = screener.save("2022-03-15", {"field": "market_cap", "minimum": 0})
    monkeypatch.setattr(engine, "MAX_CAP_AGE_DAYS", 1)
    assert screener.browser.post(f"{RUNS}/{run['id']}/verification").json()["identical"] is False
    kept = screener.browser.get(f"{RUNS}/{run['id']}").json()
    assert (kept["counts"]["matched"], kept["result_sha256"]) == (
        run["matched"],
        run["result_sha256"],
    )


def test_a_saved_search_cannot_be_altered(db: Session, screener: Screener) -> None:
    screener.save("2022-03-15")
    with pytest.raises(DBAPIError, match="screener_runs"):
        db.execute(text("UPDATE screener_runs SET name = 'otra'"))
    db.rollback()


def test_pages(screener: Screener) -> None:
    run = screener.save("2022-03-15")
    url = f"{RUNS}/{run['id']}"
    everything = screener.browser.get(f"{url}?limit=200").json()
    pages = [screener.browser.get(f"{url}?limit=20&offset={n}").json() for n in (0, 20, 40)]
    assert [r["id"] for p in pages for r in p["rows"]] == [r["id"] for r in everything["rows"]]
    assert everything["total"] == run["matched"]


def test_searches_are_private(
    db: Session, screener: Screener, make_user: MakeUser, login_as: LoginAs
) -> None:
    ana = screener.browser
    run = screener.save("2022-03-15", name="Secreto de Ana")
    make_user("bruno@example.com")
    bruno = login_as("bruno@example.com")
    url = f"{RUNS}/{run['id']}"
    for method, path in (
        ("get", url),
        ("delete", url),
        ("get", f"{url}/export.csv"),
        ("post", f"{url}/verification"),
    ):
        assert bruno.request(method, path).status_code == 404, path
    assert bruno.get(RUNS).json() == []
    assert "Secreto" not in bruno.get("/api/v1/me/export").text
    [mine] = ana.get("/api/v1/me/export").json()["screener_runs"]
    assert mine["name"] == "Secreto de Ana"
    assert ana.get(RUNS).json() == [mine]

    assert ana.delete(url).status_code == 204
    assert ana.get(url).status_code == 404
    screener.save("2022-03-15")
    assert ana.post("/api/v1/me/deletion", json={"password": PASSWORD}).status_code == 204
    assert db.scalars(select(ScreenerRun.id)).all() == []


def test_there_is_a_limit_of_saved_searches(
    screener: Screener, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(service, "MAX_RUNS", 1)
    screener.save("2022-03-15")
    again = screener.browser.post(RUNS, json=screener.body("2022-03-15") | {"name": "Otra"})
    assert again.json()["error"]["code"] == "TOO_MANY_RUNS"


# --- CSV -----------------------------------------------------------------------------------


def test_every_exported_row_says_what_it_is(screener: Screener) -> None:
    run = screener.save("2022-03-15", {"field": "market_cap", "minimum": 0})
    response = screener.browser.get(f"{RUNS}/{run['id']}/export.csv")
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert 'filename="screener-2022-03-15.csv"' in response.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert len(rows) == 60
    for row in rows:
        assert row["etiqueta"] == "SINTÉTICO/DEMO"
        assert row["huella_datos"] == screener.snapshot.checksum
        assert row["huella_resultado"] == run["result_sha256"]
        assert row["sesion"] == "2022-03-15"
        assert None not in row
        assert None not in row.values()
    assert sum(r["resultado"] == "cumple" for r in rows) == run["matched"]
    [unknown] = [r for r in rows if r["identificador"] == key(20)]
    assert unknown["capitalizacion_usd"] == ""
    assert unknown["datos_que_faltan"] == "capitalizacion_usd: no se conocía"


def test_a_name_cannot_become_a_formula() -> None:
    assert service._safe('=HYPERLINK("x")') == '\'=HYPERLINK("x")'
    assert service._safe("Demo") == "Demo"


def test_without_rights_there_is_no_export(db: Session, screener: Screener) -> None:
    run = screener.save("2022-03-15")
    source = db.get_one(DataSource, synthetic.MARKET.id)
    source.redistribution_allowed = False
    db.commit()
    try:
        url = f"{RUNS}/{run['id']}"
        assert screener.browser.get(f"{url}/export.csv").status_code == 403
        assert screener.browser.get(url).json()["export_allowed"] is False
    finally:
        source.redistribution_allowed = True
        db.commit()
