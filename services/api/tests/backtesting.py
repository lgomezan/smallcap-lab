"""What the tests of backtests have in common."""

from typing import Any

from fastapi.testclient import TestClient

from app.db.session import get_engine
from app.modules.backtest import worker
from app.modules.market.bars import BarStore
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
