"""Queue, worker, metrics and what each person can see of a backtest. Data are SYNTHETIC."""

import threading
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiError
from app.db.session import get_engine
from app.modules.backtest import metrics, service, worker
from app.modules.backtest.models import BacktestRun, Status
from app.modules.identity.models import User
from app.modules.market import service as market_service
from app.modules.market import synthetic
from app.modules.market.bars import BarStore
from app.modules.market.dataset import checksum
from app.modules.market.models import DatasetSnapshot
from app.modules.strategy.templates import TEMPLATES

URL = "/api/v1/backtests"
Json = dict[str, Any]


def rules(snapshot: DatasetSnapshot, end: str = "2022-03-31", **sections: Json) -> Json:
    """Trades a lot: it buys whatever closes above its mean of 5 sessions."""
    found = TEMPLATES[0].rules.model_dump(mode="json")
    close = {"kind": "bar", "field": "close", "sessions_ago": 0}
    mean = {
        "kind": "rolling", "summary": "mean", "field": "close", "sessions": 5,
        "includes_today": True, "times": "1",
    }  # fmt: skip
    found["entry"]["all"] = [{"left": close, "op": "gt", "right": mean}]
    found["exit"] |= {"any": [{"left": close, "op": "lt", "right": mean}], "max_sessions": 6}
    found["validation"] = {
        "snapshot_id": str(snapshot.id),
        "start": "2021-06-01",
        "in_sample_end": end,
        "out_of_sample_start": "2022-06-01",
        "end": "2022-12-30",
    }
    for name, values in sections.items():
        found[name] |= values
    return found


@pytest.fixture
def store() -> BarStore:
    return BarStore(get_settings().data_dir)


@pytest.fixture
def snapshot(db: Session, store: BarStore) -> DatasetSnapshot:
    return market_service.register(db, store, synthetic.market())[0]


@pytest.fixture
def ana(make_user: Callable[..., User], login_as: Callable[[str], TestClient]) -> TestClient:
    make_user("ana@example.com")
    return login_as("ana@example.com")


def save(browser: TestClient, definition: Json) -> str:
    body = {"definition": definition, "reviewed": True, "origin": {"kind": "blank"}}
    response = browser.post("/api/v1/strategies", json=body)
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def ask(browser: TestClient, strategy: str, scenario: str = "base") -> Any:
    body = {"strategy_id": strategy, "version": 1, "scenario": scenario}
    return browser.post(URL, json=body)


def started(browser: TestClient, strategy: str, scenario: str = "base") -> str:
    response = ask(browser, strategy, scenario)
    assert response.status_code == 201, response.text
    assert response.json()["status"] == "queued"
    assert response.json()["report"] is None
    return f"{URL}/{response.json()['id']}"


def work(store: BarStore) -> bool:
    return worker.work_once(get_engine(), store)


def get(browser: TestClient, url: str) -> Any:
    response = browser.get(url)
    assert response.status_code == 200, response.text
    return response.json()


# From the request to the result


def test_a_run_from_beginning_to_end(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    url = started(ana, save(ana, rules(snapshot)))
    assert ana.get(f"{url}/trades").json()["error"]["code"] == "NO_RESULT"
    assert work(store)
    assert not work(store), "there is nothing else to do"
    run = get(ana, url)
    assert run["status"] == "succeeded"
    assert run["sessions_done"] == run["sessions_total"] == len(run["report"]["series"])
    report = run["report"]
    assert report["label"] == "SINTETICO/DEMO"
    assert report["series"][-1]["equity"] == report["final_equity"] == run["headline"]["equity"]
    assert report["series"][-1]["on"] == run["end"] == "2022-03-31"
    found = {m["key"]: m for m in report["metrics"]}
    assert all((m["value"] is None) == (m["reason"] is not None) for m in found.values())
    assert Decimal(found["net"]["value"]) == Decimal(run["headline"]["net"])

    trades = get(ana, f"{url}/trades?limit=200")
    assert trades["label"] == "SINTETICO/DEMO"
    assert trades["total"] == run["headline"]["trades"]
    closed = [t for t in trades["items"] if t["closed_on"]]
    assert int(found["closed"]["value"]) == len(closed) > 20
    kept = sum(Decimal(h["value"]) for h in report["holdings"])
    still = sum(Decimal(t["paid"]) - Decimal(t["dividends"]) for t in trades["items"]
                if not t["closed_on"])  # fmt: skip
    results = sum(Decimal(t["result"]) for t in closed)
    assert Decimal(found["net"]["value"]) == results + kept - still

    orders = get(ana, f"{url}/orders?limit=200")
    assert orders["total"] == report["signals"]
    for one in report["rejections"]:
        page = get(ana, f"{url}/orders?show={one['reason']}&limit=1")
        assert page["total"] == one["orders"]
        assert page["items"][0]["reason"] == one["text"]
    assert get(ana, f"{url}/orders?show=filled&limit=1")["total"] == report["filled"]


def test_a_trade_can_be_worked_out_again_from_its_record(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    url = started(ana, save(ana, rules(snapshot)))
    work(store)
    for number in (1, 2, 3):
        found = get(ana, f"{url}/trades/{number}")
        trade, buy, sell = found["trade"], found["buy"], found["sell"]
        assert buy["decided_on"] < buy["filled_on"] == trade["opened_on"]
        paid = buy["filled"] * Decimal(buy["price"]) + Decimal(buy["commission"])
        got = sell["filled"] * Decimal(sell["price"]) - Decimal(sell["commission"])
        assert paid == Decimal(trade["paid"])
        assert got - paid + Decimal(trade["dividends"]) == Decimal(trade["result"])
        assert sum(Decimal(m["amount"]) for m in found["moves"]) == Decimal(trade["result"])
        assert "cierre" in buy["why"][0]["text"].lower()
        assert Decimal(buy["why"][0]["left"]) > Decimal(buy["why"][0]["right"])
        assert sell["why"]
    assert ana.get(f"{url}/trades/100000").status_code == 404


def test_the_stored_result_is_the_one_its_hash_says(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot, db: Session
) -> None:
    strategy = save(ana, rules(snapshot))
    found = []
    for _ in range(2):
        url = started(ana, strategy)
        work(store)
        response = ana.get(f"{url}/export")
        assert "SINTETICO-DEMO" in response.headers["content-disposition"]
        found.append(response.json())
    first, second = found
    assert first["result_sha256"] == second["result_sha256"]
    content = {"manifest": first["manifest"], "outcome": first["outcome"]}
    assert checksum(content) == first["result_sha256"]
    assert first["label"] == "SINTETICO/DEMO"
    assert "no demuestra" in first["notice"]
    with pytest.raises(DBAPIError, match="backtest_results"):
        db.execute(text("UPDATE backtest_results SET result_sha256 = 'x'"))


# When it does not end well


def test_a_failure_is_not_a_result_with_zero_trades(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot, monkeypatch: pytest.MonkeyPatch
) -> None:
    strategy = save(ana, rules(snapshot))
    url = started(ana, strategy)

    def explode(*_: object) -> None:
        raise RuntimeError("secret detail")

    with monkeypatch.context() as patch:
        patch.setattr(service, "load", explode)
        assert work(store)
    run = get(ana, url)
    assert (run["status"], run["report"], run["headline"]) == ("failed", None, None)
    assert run["failure"]["code"] == "INTERNAL"
    assert "secret" not in run["failure"]["message"]
    for path in ("trades", "orders", "trades/1", "export"):
        assert ana.get(f"{url}/{path}").json()["error"]["code"] == "NO_RESULT"
    assert ask(ana, strategy).status_code == 201, "it can be tried again"


def test_it_says_why_it_stopped(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    held = rules(snapshot, "2021-09-30")
    close = {"kind": "bar", "field": "close", "sessions_ago": 0}
    zero = {"kind": "number", "value": "0.01"}
    held["universe"] |= {"minimum_close": None, "market_cap": None, "liquidity": None}
    held["entry"]["all"] = [{"left": close, "op": "gt", "right": zero}]
    held["exit"] |= {"any": [{"left": close, "op": "lt", "right": zero}], "max_sessions": 200}
    held["portfolio"] |= {"max_positions": 50, "volume_fraction": "0.1"}
    held["sizing"] |= {"position_fraction": "0.02", "risk": None}
    url = started(ana, save(ana, held))
    work(store)
    run = get(ana, url)
    assert run["failure"]["code"] == "SIMULATION_STOPPED"
    assert "01/09/2021" in run["failure"]["message"]
    assert run["report"] is None


def test_zero_trades_is_a_result_without_invented_figures(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    nothing = rules(snapshot)
    nothing["entry"]["all"][0]["right"] = {"kind": "number", "value": "999999"}
    url = started(ana, save(ana, nothing))
    work(store)
    run = get(ana, url)
    assert run["status"] == "succeeded"
    found = {m["key"]: m for m in run["report"]["metrics"]}
    for key in ("win_rate", "profit_factor", "expectancy", "average_gain", "median_sessions"):
        assert found[key]["value"] is None
        assert found[key]["reason"] == "No se cerró ninguna operación."
    assert (found["net"]["value"], found["drawdown"]["value"]) == ("0", "0")
    assert run["report"]["fall"] is None


# The queue


def test_cancelling(ana: TestClient, store: BarStore, snapshot: DatasetSnapshot) -> None:
    strategy = save(ana, rules(snapshot))
    queued = started(ana, strategy)
    assert ana.post(f"{queued}/cancel").json()["status"] == "cancelled"
    assert not work(store)

    running = started(ana, strategy)
    real = service.simulate

    def slow(*args: Any, **more: Any) -> Any:
        assert ana.post(f"{running}/cancel").json()["cancel_requested"]
        return real(*args, **more)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(service, "simulate", slow)
        work(store)
    run = get(ana, running)
    assert (run["status"], run["report"]) == ("cancelled", None)
    assert ana.post(f"{running}/cancel").json()["status"] == "cancelled"


def test_cancelling_when_it_has_just_finished(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = started(ana, save(ana, rules(snapshot)))
    real = service.simulate

    def finished(*args: Any, **more: Any) -> Any:
        result = real(*args, **more)
        assert ana.post(f"{url}/cancel").json()["cancel_requested"]
        return result

    monkeypatch.setattr(service, "simulate", finished)
    work(store)
    run = get(ana, url)
    assert (run["status"], run["report"]) == ("cancelled", None)


def test_a_worker_thought_lost_writes_nothing_when_it_comes_back(
    ana: TestClient,
    store: BarStore,
    snapshot: DatasetSnapshot,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = started(ana, save(ana, rules(snapshot)))
    real = service.simulate

    def slow(*args: Any, **more: Any) -> Any:
        result = real(*args, **more)
        db.execute(update(BacktestRun).values(attempts=2))  # another one has it now
        db.commit()
        return result

    monkeypatch.setattr(service, "simulate", slow)
    work(store)
    run = get(ana, url)
    assert (run["status"], run["report"]) == ("running", None)


def test_a_run_whose_worker_disappeared_is_taken_up_again_once(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot, db: Session
) -> None:
    url = started(ana, save(ana, rules(snapshot)))
    now = datetime.now(UTC)
    with Session(get_engine()) as other:
        first = worker._claim(other, now)
    assert not work(store), "it is still alive"
    assert first
    long_ago = now - timedelta(minutes=5)
    db.execute(update(BacktestRun).values(heartbeat_at=long_ago))
    db.commit()
    assert work(store)
    assert get(ana, url)["status"] == "succeeded"
    # The first worker comes back late: it no longer has any say.
    worker._finish(get_engine(), *first, Status.FAILED, None, "INTERNAL", "tarde")
    assert get(ana, url)["status"] == "succeeded"

    again = started(ana, get(ana, url)["strategy_id"], "stress")
    for _ in range(2):
        with Session(get_engine()) as other:
            worker._claim(other, datetime.now(UTC))
        key = again.rsplit("/")[-1]
        change = update(BacktestRun).where(BacktestRun.id == uuid.UUID(key))
        db.execute(change.values(heartbeat_at=long_ago))
        db.commit()
    work(store)
    run = get(ana, again)
    assert (run["status"], run["failure"]["code"]) == ("failed", "WORKER_LOST")


def test_closing_the_program_puts_it_back_in_the_queue(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    url = started(ana, save(ana, rules(snapshot)))
    stop = threading.Event()
    stop.set()
    worker.work_once(get_engine(), store, stop)
    assert get(ana, url)["status"] == "queued"
    background = worker.Worker(get_engine(), store, pause=0.05)
    background.start()
    done = threading.Event()
    for _ in range(100):
        if get(ana, url)["status"] == "succeeded":
            break
        done.wait(0.1)
    background.stop()
    assert get(ana, url)["status"] == "succeeded"


def test_limits_of_the_queue(ana: TestClient, snapshot: DatasetSnapshot) -> None:
    strategy = save(ana, rules(snapshot))
    for scenario in ("optimistic", "base", "stress"):
        started(ana, strategy, scenario)
    assert ask(ana, strategy).json()["error"]["code"] == "ALREADY_RUNNING"
    other = save(ana, rules(snapshot, "2022-02-28"))
    assert ask(ana, other).json()["error"]["code"] == "TOO_MANY_ACTIVE"
    assert ask(ana, other, "mejor").status_code == 422
    impossible = save(ana, rules(snapshot) | {"validation": {
        "snapshot_id": str(uuid.UUID(int=5)), "start": "2021-06-01", "in_sample_end": "2022-03-31",
        "out_of_sample_start": "2022-06-01", "end": "2022-12-30"}})  # fmt: skip
    assert ask(ana, impossible).json()["error"]["code"] == "CANNOT_SIMULATE"


# Whose it is


def test_nobody_else_sees_it(
    ana: TestClient,
    store: BarStore,
    snapshot: DatasetSnapshot,
    make_user: Callable[..., User],
    login_as: Callable[[str], TestClient],
) -> None:
    strategy = save(ana, rules(snapshot))
    url = started(ana, strategy)
    work(store)
    make_user("eva@example.com")
    eva = login_as("eva@example.com")
    assert get(eva, URL) == []
    assert eva.get(f"{URL}?strategy_id={strategy}").json() == []
    assert ask(eva, strategy).status_code == 404
    for path in ("", "/trades", "/trades/1", "/orders", "/export"):
        assert eva.get(url + path).status_code == 404
    assert eva.post(f"{url}/cancel").status_code == 404
    assert eva.delete(url).status_code == 404
    assert len(get(ana, URL)) == len(get(ana, "/api/v1/me/export")["backtests"]) == 1
    assert ana.delete(url).status_code == 204
    assert get(ana, URL) == []


def test_blocking_the_dataset_closes_its_results(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = started(ana, save(ana, rules(snapshot)))
    work(store)

    def blocked(*_: object) -> None:
        raise ApiError(409, "DATASET_BLOCKED", "Bloqueado: precios dudosos")

    monkeypatch.setattr(market_service, "usable_snapshot", blocked)
    run = get(ana, url)
    assert (run["report"], run["headline"]) == (None, None)
    assert run["unavailable"] == "Bloqueado: precios dudosos"
    assert get(ana, URL)[0]["headline"] is None
    for path in ("trades", "trades/1", "orders", "export"):
        assert ana.get(f"{url}/{path}").json()["error"]["code"] == "DATASET_BLOCKED"


# Metrics, worked out by hand


def outcome(equity: list[int], results: list[int | None]) -> Json:
    sessions = [
        {"on": f"2022-01-{n:02}", "equity": str(e), "cash": str(e // 2)}
        for n, e in enumerate(equity, 3)
    ]
    trades = [
        {
            "closed_on": None if r is None else "2022-01-05",
            "result": None if r is None else str(r),
            "sessions": None if r is None else n, "commissions": "2", "slippage": "1.5",
            "dividends": "0", "paid": "100",
        }
        for n, r in enumerate(results, 1)
    ]  # fmt: skip
    return {"sessions": sessions, "trades": trades}


def figures(found: Json, initial: int = 1000) -> dict[str, metrics.ResultMetric]:
    return {m.key: m for m in metrics.report(found, Decimal(initial)).metrics}


def test_metrics_by_hand() -> None:
    found = figures(outcome([1000, 1200, 900, 1300, 1100], [300, -100, 0, -50, None]))
    expected = {
        "net": "100",
        "return": "0.1",
        "drawdown": "0.25",  # 1.200 → 900
        "closed": "4",
        "open": "1",
        "win_rate": "0.25",  # one that ends level has not won
        "profit_factor": "2",
        "expectancy": "37.5",
        "average_gain": "300",
        "average_loss": "-75",
        "best_share": "1",
        "median_sessions": "2.5",
        "longest": "4",
        "commissions": "10",
        "slippage": "7.5",
        "exposure": "0.5",
        "turnover": "0.454545",  # 500 ÷ 1.100
    }
    assert {key: found[key].value for key in expected} == expected
    assert found["cagr"].value is None
    assert "hay 5" in (found["cagr"].reason or "")
    assert found["sharpe"].value is found["benchmark"].value is None


def test_without_losses_the_profit_factor_is_not_infinite() -> None:
    found = figures(outcome([1000, 1100], [50, 50]))
    assert found["profit_factor"].value is None
    assert "infinito" in (found["profit_factor"].reason or "")
    assert (found["win_rate"].value, found["average_loss"].value) == ("1", None)


def test_the_worst_fall_says_when_and_for_how_long() -> None:
    fall = metrics.worst_fall(outcome([1000, 1200, 900, 1100, 1200, 1150], [])["sessions"])
    assert fall
    assert (fall.amount, fall.ratio, fall.sessions) == ("300", "0.25", 3)
    assert [str(d) for d in (fall.peak_on, fall.lowest_on, fall.recovered_on)] == [
        "2022-01-04", "2022-01-05", "2022-01-07",
    ]  # fmt: skip
    never = metrics.worst_fall(outcome([1000, 800, 900], [])["sessions"])
    assert never
    assert (never.recovered_on, never.sessions) == (None, 2)


def test_a_yearly_figure_needs_a_year() -> None:
    long = {
        "sessions": [
            {"on": f"{2021 + (n >= 252)}-01-04", "equity": "1000" if n < 252 else "1210",
             "cash": "0"}
            for n in range(253)
        ],
        "trades": [],
    }  # fmt: skip
    value = figures(long)["cagr"].value
    assert value
    assert abs(Decimal(value) - Decimal("0.21")) < Decimal("0.001")
