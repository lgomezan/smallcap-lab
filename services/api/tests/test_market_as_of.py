"""Nothing known later may show up in an answer about the past. All data are SYNTHETIC."""

from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.identity.models import User
from app.modules.market import service, synthetic
from app.modules.market.bars import BarStore
from app.modules.market.calendar import new_york
from app.modules.market.dataset import Metric
from app.modules.market.models import DatasetSnapshot

LATER = datetime(2023, 6, 1, tzinfo=UTC)


class Market:
    def __init__(self, browser: TestClient, snapshot: DatasetSnapshot) -> None:
        self.browser, self.snapshot = browser, snapshot

    def get(self, path: str, as_of: datetime, **params: Any) -> Any:
        params |= {"snapshot_id": self.snapshot.id, "as_of": as_of.isoformat()}
        return self.browser.get(f"/api/v1/market/instruments{path}", params=params)

    def instrument(self, n: int, as_of: datetime) -> Any:
        response = self.get(f"/{key(n)}", as_of)
        assert response.status_code == 200, response.text
        return response.json()

    def bars(self, n: int, as_of: datetime, start: str, end: str) -> Any:
        response = self.get(f"/{key(n)}/bars", as_of, **{"from": start, "to": end})
        assert response.status_code == 200, response.text
        return response.json()

    def search(self, query: str, as_of: datetime) -> list[Any]:
        found: list[Any] = self.get("", as_of, query=query, limit=100).json()["items"]
        return found


def key(n: int) -> str:
    return str(synthetic.instrument_id(synthetic.MARKET, f"S{n:03d}"))


def close_of(year: int, month: int, day: int) -> datetime:
    return new_york(date(year, month, day), 16)


@pytest.fixture
def market(
    db: Session, make_user: Callable[..., User], login_as: Callable[[str], TestClient]
) -> Market:
    # Registering again verifies every row, which test_market_data already covers.
    query = select(DatasetSnapshot).where(DatasetSnapshot.source_id == synthetic.MARKET.id)
    snapshot = db.scalars(query).first()
    if snapshot is None:
        snapshot, _ = service.register(db, BarStore(get_settings().data_dir), synthetic.market())
    make_user("ana@example.com")
    return Market(login_as("ana@example.com"), snapshot)


# --- Identity ------------------------------------------------------------------------------


def test_renamed_ticker_keeps_its_identity(market: Market) -> None:
    before = market.instrument(1, close_of(2022, 2, 28))
    assert before["instrument"]["symbol"] == "DM01"
    assert [s["valid_to"] for s in before["symbols"]] == [None]  # the end is not known yet
    assert "DN01" not in str(before)
    after = market.instrument(1, close_of(2022, 3, 1))
    assert after["instrument"]["symbol"] == "DN01"
    assert [s["valid_to"] for s in after["symbols"]] == ["2022-02-28", None]
    bars = market.bars(1, LATER, "2022-02-25", "2022-03-02")["bars"]
    assert [b["session_date"][5:] for b in bars] == ["02-25", "02-28", "03-01", "03-02"]


def test_a_reused_ticker_names_different_companies(market: Market) -> None:
    [first] = market.search("DM02", close_of(2021, 3, 1))
    assert (first["id"], first["status"]) == (key(2), "listed")
    [gone] = market.search("DM02", close_of(2021, 10, 1))
    assert (gone["id"], gone["status"]) == (key(2), "delisted")
    both = market.search("dm02", close_of(2022, 2, 1))
    assert {(i["id"], i["status"]) for i in both} == {(key(2), "delisted"), (key(3), "listed")}
    # DM01 was given up by one company and taken by another.
    taken = {i["id"]: i["symbol"] for i in market.search("DM01", close_of(2022, 10, 3))}
    assert taken == {key(1): "DN01", key(35): "DM01"}


def test_what_is_not_listed_yet_does_not_exist(market: Market) -> None:
    eve = close_of(2022, 1, 14)
    assert market.get(f"/{key(16)}", eve).status_code == 404
    assert market.get(f"/{key(16)}/bars", eve).status_code == 404
    unknown = market.get("/00000000-0000-0000-0000-000000000000", eve)
    assert (
        unknown.json()["error"]["message"]
        == (market.get(f"/{key(16)}", eve).json()["error"]["message"])
    )
    assert market.instrument(16, close_of(2022, 1, 18))["instrument"]["status"] == "listed"
    totals = [
        market.get("", moment).json()["total"]
        for moment in (close_of(2021, 1, 4), close_of(2021, 7, 6), LATER)
    ]
    assert totals == [57, 58, 60]


# --- Delisting and suspension --------------------------------------------------------------


def test_delisted_companies_stay_in_the_historical_universe(market: Market) -> None:
    """QA-02."""
    past = market.instrument(5, close_of(2021, 6, 1))
    assert past["instrument"]["status"] == "listed"
    assert past["actions"] == []
    assert len(market.bars(5, LATER, "2021-01-04", "2022-12-30")["bars"]) == 439
    listed = {i["id"] for i in market.get("", close_of(2021, 6, 1), limit=100).json()["items"]}
    assert {key(n) for n in (2, 4, 5, 6, 12, 31, 32)} <= listed


def test_a_future_delisting_is_told_only_once_announced(market: Market) -> None:
    announced = new_york(date(2022, 3, 10), 8)
    assert market.instrument(4, announced - timedelta(seconds=1))["actions"] == []
    known = market.instrument(4, announced)
    assert [a["effective_on"] for a in known["actions"]] == ["2022-06-21"]
    assert known["instrument"]["status"] == "listed"
    assert market.instrument(4, close_of(2022, 6, 21))["instrument"]["status"] == "delisted"


def test_a_late_notice_leaves_the_absence_unexplained_until_it_arrives(market: Market) -> None:
    before = close_of(2022, 8, 17)
    assert market.instrument(6, before)["instrument"]["status"] == "listed"
    assert market.instrument(6, before)["symbols"][0]["valid_to"] is None
    assert market.bars(6, before, "2022-08-12", "2022-08-31")["absences"] == [
        {
            "first_session": "2022-08-15",
            "last_session": "2022-08-17",
            "sessions": 3,
            "reason": "unknown",
        }
    ]
    after = close_of(2022, 8, 19)
    assert market.instrument(6, after)["symbols"][0]["valid_to"] == "2022-08-14"
    [absence] = market.bars(6, after, "2022-08-12", "2022-08-31")["absences"]
    assert (absence["sessions"], absence["reason"]) == (5, "delisted")


def test_suspension_and_return(market: Market) -> None:
    during = close_of(2022, 1, 20)
    assert market.instrument(11, during)["instrument"]["status"] == "suspended"
    assert "resumption" not in str(market.instrument(11, during))
    [absence] = market.bars(11, LATER, "2022-01-03", "2022-01-31")["absences"]
    assert (absence["first_session"], absence["last_session"]) == ("2022-01-12", "2022-01-24")
    assert (absence["sessions"], absence["reason"]) == (8, "suspended")  # 17 January: holiday
    assert market.instrument(11, close_of(2022, 1, 25))["instrument"]["status"] == "listed"


def test_the_universe_is_counted_as_of_the_moment(market: Market) -> None:
    def ask(as_of: datetime, query: str = "") -> Any:
        return market.get("", as_of, query=query).json()

    first, last = ask(close_of(2021, 1, 4)), ask(close_of(2022, 12, 30))
    assert first["universe"] == {"listed": 57, "suspended": 0, "delisted": 0}
    assert first["total"] == 57
    assert last["universe"] == {"listed": 53, "suspended": 0, "delisted": 7}
    # A search does not change the size of the universe.
    assert ask(close_of(2022, 12, 30), "DM01")["universe"] == last["universe"]


def test_a_search_by_an_old_ticker_says_so_and_prefers_who_uses_it_now(market: Market) -> None:
    now, before = market.search("dm01", close_of(2022, 10, 3))
    assert (now["id"], now["symbol"], now["former_symbols"]) == (key(35), "DM01", ["DM35"])
    assert (before["id"], before["symbol"], before["former_symbols"]) == (key(1), "DN01", ["DM01"])
    [only] = market.search("DM01", close_of(2022, 2, 28))
    assert (only["id"], only["former_symbols"]) == (key(1), [])


def test_a_day_becomes_the_moment_of_its_close(market: Market) -> None:
    def ask(day: str) -> Any:
        return market.browser.get(f"/api/v1/market/moments/{day}").json()

    summer, early, holiday = ask("2022-03-15"), ask("2021-11-26"), ask("2022-01-17")
    assert summer == {
        "day": "2022-03-15",
        "as_of": "2022-03-15T20:00:00Z",
        "is_session": True,
        "last_session": "2022-03-15",
        "previous_session": "2022-03-14",
        "next_session": "2022-03-16",
    }
    assert early["as_of"] == "2021-11-26T18:00:00Z"
    assert (holiday["is_session"], holiday["last_session"]) == (False, "2022-01-14")
    assert (holiday["previous_session"], holiday["next_session"]) == ("2022-01-14", "2022-01-18")
    for wrong in ("1900-01-01", "2022-02-30", "ayer"):
        assert market.browser.get(f"/api/v1/market/moments/{wrong}").status_code == 422


# --- Prices --------------------------------------------------------------------------------


def test_the_bar_of_a_session_appears_at_its_close(market: Market) -> None:
    week = ("2022-03-14", "2022-03-18")
    close = close_of(2022, 3, 15)
    before = market.bars(8, close - timedelta(seconds=1), *week)
    assert [b["session_date"] for b in before["bars"]] == ["2022-03-14"]
    assert before["visible_through"] == "2022-03-14"
    assert before["absences"] == []  # what has not happened is not an absence
    assert [b["session_date"] for b in market.bars(8, close, *week)["bars"]][-1] == "2022-03-15"
    early = market.bars(8, new_york(date(2021, 11, 26), 13), "2021-11-26", "2021-11-26")
    assert len(early["bars"]) == 1


def test_no_answer_holds_anything_later_than_the_question(market: Market) -> None:
    for as_of in (close_of(2021, 5, 3), close_of(2022, 3, 15), close_of(2022, 9, 9)):
        limit, today = as_of.astimezone(UTC), as_of.date()
        for n in range(1, 61):
            response = market.get(f"/{key(n)}", as_of)
            if response.status_code == 404:
                continue
            body = response.json()
            rows = [*body["actions"], *body["facts"]] + [
                f for f in [body["float_shares"]] if f is not None
            ]
            for row in rows:
                assert datetime.fromisoformat(row["available_at"]) <= limit
            for period in body["symbols"]:
                assert date.fromisoformat(period["valid_from"]) <= today
                assert period["valid_to"] is None or date.fromisoformat(period["valid_to"]) < today
        bars = market.bars(1, as_of, "2021-01-04", "2022-12-30")
        assert max(b["session_date"] for b in bars["bars"]) == today.isoformat()
        assert all(a["last_session"] <= today.isoformat() for a in bars["absences"])


def test_prices_are_raw_and_splits_are_told_apart(market: Market) -> None:
    body = market.bars(8, LATER, "2022-04-29", "2022-05-02")
    assert body["price_basis"] == "raw"
    before, after = (float(b["close"]) for b in body["bars"])
    assert 8 < after / before < 12
    [split] = market.instrument(8, close_of(2022, 4, 29))["actions"]
    assert (split["shares_before"], split["shares_after"]) == (10, 1)
    assert market.instrument(8, close_of(2022, 4, 19))["actions"] == []


def test_adjusted_prices_only_use_splits_already_in_force(market: Market) -> None:
    """QA-13: the same past day has other figures once a split applies, never before."""
    day = ("2022-04-29", "2022-04-29")

    def close(as_of: datetime, basis: str) -> tuple[float, int, list[Any]]:
        params = {"from": day[0], "to": day[1], "price_basis": basis}
        body = market.get(f"/{key(8)}/bars", as_of, **params).json()
        assert body["price_basis"] == basis
        [bar] = body["bars"]
        return float(bar["close"]), bar["volume"], body["adjusted_for"]

    raw, volume, none = close(LATER, "raw")
    assert none == []
    # Announced on 20 April, in force on 2 May: on the 29th nothing changes yet.
    assert close(close_of(2022, 4, 29), "split_adjusted") == (raw, volume, [])
    # On the morning of the split the last price is still the one of the day before.
    assert close(new_york(date(2022, 5, 2), 10), "split_adjusted") == (raw, volume, [])
    adjusted, fewer, [split] = close(close_of(2022, 5, 2), "split_adjusted")
    assert adjusted == pytest.approx(raw * 10)
    assert fewer == pytest.approx(volume / 10, abs=0.5)
    assert split == {"effective_on": "2022-05-02", "shares_before": 10, "shares_after": 1}


def test_two_splits_accumulate(market: Market) -> None:
    def closes(basis: str) -> list[float]:
        params = {"from": "2021-05-28", "to": "2022-09-01", "price_basis": basis}
        body = market.get(f"/{key(9)}/bars", LATER, **params).json()
        return [float(b["close"]) for b in body["bars"]]

    raw, adjusted = closes("raw"), closes("split_adjusted")
    assert adjusted[0] == pytest.approx(raw[0] * 100)
    assert adjusted[1] == pytest.approx(raw[1] * 20)
    assert adjusted[-1] == raw[-1]


def test_each_missing_session_has_its_reason(market: Market) -> None:
    """QA-14 and data gaps: a holiday is not an absence; nothing is filled in."""
    gap = market.bars(13, LATER, "2021-11-05", "2021-11-12")
    assert [(a["sessions"], a["reason"]) for a in gap["absences"]] == [(3, "unknown")]
    assert len(gap["bars"]) == 3
    outage = market.bars(13, LATER, "2021-06-15", "2021-06-17")
    assert [(a["first_session"], a["reason"]) for a in outage["absences"]] == [
        ("2021-06-16", "no_coverage")
    ]
    holiday = market.bars(8, LATER, "2022-06-17", "2022-06-21")
    assert (len(holiday["bars"]), holiday["absences"]) == (2, [])
    new = market.bars(16, LATER, "2022-01-13", "2022-01-18")
    assert [(a["sessions"], a["reason"]) for a in new["absences"]] == [(2, "not_listed")]


# --- Fundamentals and float ----------------------------------------------------------------


def _values(body: Any, metric: Metric, period: str) -> list[tuple[int, float]]:
    return [
        (f["revision"], float(f["value"]))
        for f in body["facts"]
        if f["metric"] == metric and f["period_end"] == period
    ]


def test_a_report_published_after_the_close_is_unknown_at_the_close(market: Market) -> None:
    close = close_of(2022, 3, 15)
    assert not _values(market.instrument(18, close), Metric.REVENUE, "2021-12-31")
    minute_later = market.instrument(18, close + timedelta(minutes=1))
    assert _values(minute_later, Metric.REVENUE, "2021-12-31")


def test_later_market_cap_never_fills_the_past(market: Market) -> None:
    """QA-03."""
    past = market.instrument(20, close_of(2022, 3, 15))
    assert not [f for f in past["facts"] if f["metric"] == "market_cap"]
    assert [f for f in past["facts"] if f["metric"] == "revenue"]
    now = market.instrument(20, close_of(2022, 5, 17))
    assert [f["period_end"] for f in now["facts"] if f["metric"] == "market_cap"] == ["2022-03-31"]


def test_a_revision_applies_only_from_its_publication(market: Market) -> None:
    [(revision, original)] = _values(
        market.instrument(19, close_of(2022, 6, 10)), Metric.REVENUE, "2021-12-31"
    )
    [(later_revision, restated)] = _values(
        market.instrument(19, close_of(2022, 6, 13)), Metric.REVENUE, "2021-12-31"
    )
    assert (revision, later_revision) == (1, 2)
    assert restated < original


def test_availability_counts_and_not_publication(market: Market) -> None:
    facts = market.instrument(26, LATER)["facts"]
    fact = facts[0]
    published = datetime.fromisoformat(fact["published_at"])
    assert datetime.fromisoformat(fact["available_at"]) == published + timedelta(days=1)
    same = [f for f in market.instrument(26, published)["facts"] if f == fact]
    assert same == []
    assert market.instrument(22, LATER)["facts"][0]["published_at"] is None


def test_unknown_float_stays_unknown(market: Market) -> None:
    assert market.instrument(1, LATER)["float_shares"] is None
    assert market.instrument(8, close_of(2021, 7, 1))["float_shares"] is None
    first = market.instrument(8, close_of(2022, 7, 1))["float_shares"]
    assert first["observed_on"] == "2021-06-30"
    assert market.instrument(8, LATER)["float_shares"]["observed_on"] == "2022-06-30"


# --- Contract ------------------------------------------------------------------------------


def test_every_answer_identifies_its_synthetic_dataset(market: Market) -> None:
    answers = [
        market.get("", LATER).json(),
        market.instrument(1, LATER),
        market.bars(1, LATER, "2022-01-03", "2022-01-05"),
    ]
    for answer in answers:
        assert answer["dataset"]["label"] == "SINTÉTICO/DEMO"
        assert answer["dataset"]["synthetic"] is True
        assert answer["dataset"]["checksum"] == market.snapshot.checksum
    repeated = market.bars(1, LATER, "2022-01-03", "2022-01-05")
    assert repeated == answers[2]


def test_the_moment_is_mandatory_and_needs_a_time_zone(market: Market) -> None:
    url = f"/api/v1/market/instruments/{key(1)}"
    params = {"snapshot_id": str(market.snapshot.id)}
    assert market.browser.get(url, params=params).status_code == 422
    for bad in (
        "2022-03-15",
        "2022-03-15T16:00:00",
        "0001-01-01T00:00:00+14:00",
        "9999-12-31T23:59:59-14:00",
    ):
        response = market.browser.get(url, params=params | {"as_of": bad})
        assert response.status_code == 422, bad


def test_a_blocked_dataset_explains_why_but_gives_no_prices(market: Market, db: Session) -> None:
    store = BarStore(get_settings().data_dir)
    blocked, _ = service.register(db, store, synthetic.defects())
    datasets = {d["source_id"]: d for d in market.browser.get("/api/v1/datasets").json()}
    assert datasets["synthetic-defects"]["verdict"] == "blocked"
    assert datasets["synthetic-market"]["verdict"] == "warnings"
    quality = market.browser.get(f"/api/v1/datasets/{blocked.id}/quality").json()
    assert quality["dataset"]["label"] == "SINTÉTICO/DEMO"
    assert sum(c["count"] for c in quality["checks"] if c["severity"] == "critical") == 11
    x01 = synthetic.instrument_id(synthetic.DEFECTS, "X01")
    for path in ("", f"/{x01}", f"/{x01}/bars"):
        response = Market(market.browser, blocked).get(path, LATER)
        assert (response.status_code, response.json()["error"]["code"]) == (409, "DATASET_BLOCKED")


def test_damaged_prices_are_not_served(market: Market) -> None:
    path = get_settings().data_dir / "snapshots" / market.snapshot.checksum / "bars.parquet"
    good = path.read_bytes()
    path.write_bytes(good[:-100])
    try:
        response = market.get(f"/{key(1)}/bars", LATER)
    finally:
        path.write_bytes(good)
    assert (response.status_code, response.json()["error"]["code"]) == (503, "DATASET_CORRUPTED")
    assert "bars.parquet" not in response.text


def test_ranges_pages_and_access(market: Market, client: TestClient) -> None:
    reversed_range = market.get(
        f"/{key(1)}/bars", LATER, **{"from": "2022-02-01", "to": "2022-01-01"}
    )
    assert reversed_range.status_code == 422
    outside = market.bars(1, LATER, "1900-01-01", "2020-01-01")
    assert (outside["bars"], outside["absences"]) == ([], [])
    before = market.get("", datetime(2014, 1, 1, tzinfo=UTC)).json()
    assert (before["total"], before["items"]) == (0, [])
    pages = [market.get("", LATER, limit=25, offset=o).json()["items"] for o in (0, 25, 50, 75)]
    assert [len(p) for p in pages] == [25, 25, 10, 0]
    assert len({i["id"] for page in pages for i in page}) == 60
    calendar = "/api/v1/market/calendar"
    week = market.browser.get(calendar, params={"from": "2022-01-14", "to": "2022-01-18"}).json()
    assert [s["session_date"] for s in week["sessions"]] == ["2022-01-14", "2022-01-18"]
    for wrong in (("2010-01-01", "2010-02-01"), ("2020-01-01", "2022-01-01")):
        params = {"from": wrong[0], "to": wrong[1]}
        assert market.browser.get(calendar, params=params).status_code == 422
    for url in (calendar, "/api/v1/datasets", "/api/v1/market/instruments"):
        assert client.get(url).status_code == 401
