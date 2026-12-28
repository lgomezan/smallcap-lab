"""The final test, nearby values, comparisons, the journal and the audit."""

import csv
import io
import uuid
from collections.abc import Callable
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.backtest import nearby, verdict
from app.modules.backtest.models import BacktestRun, Look
from app.modules.backtest.schemas import CostRow, Credibility, FinalTest, Sensitivity
from app.modules.identity.models import User
from app.modules.market import service as market_service
from app.modules.market.bars import BarStore
from app.modules.market.models import DatasetSnapshot
from app.modules.strategy.dsl import StrategyDefinition, to_json
from app.modules.strategy.templates import TEMPLATES
from tests.backtesting import URL, Json, ask, get, rules, save, work

FINAL = {"part": "out_of_sample", "confirmed": True}


def final(browser: TestClient, strategy: str, version: int = 1, **more: Any) -> Any:
    body = {"strategy_id": strategy, "version": version, "scenario": "base"} | FINAL | more
    return browser.post(URL, json=body)


def done(browser: TestClient, store: BarStore, response: Any) -> Any:
    assert response.status_code == 201, response.text
    while work(store):
        pass
    run = get(browser, f"{URL}/{response.json()['id']}")
    assert run["status"] == "succeeded", run
    return run


def new_version(browser: TestClient, strategy: str, base: int, definition: Json) -> None:
    body = {"definition": definition, "reviewed": True, "base_version": base, "reason": "Otra"}
    response = browser.post(f"/api/v1/strategies/{strategy}/versions", json=body)
    assert response.status_code == 201, response.text


def lab(browser: TestClient, strategy: str, version: int = 1) -> Any:
    return get(browser, f"{URL}/robustness?strategy_id={strategy}&version={version}")


# --- The final test (QA-12) -----------------------------------------------------------------


def test_the_final_test_waits_for_the_rules_and_for_a_confirmation(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    strategy = save(ana, rules(snapshot))
    assert final(ana, strategy).json()["error"]["code"] == "NOT_READY"
    assert not lab(ana, strategy)["final_test"]["ready"]
    adjusted = done(ana, store, ask(ana, strategy))
    assert final(ana, strategy, scenario="stress").json()["error"]["code"] == "NOT_READY"
    assert final(ana, strategy, confirmed=False).json()["error"]["code"] == "NOT_CONFIRMED"
    ready = lab(ana, strategy)["final_test"]
    assert (ready["ready"], ready["done"], ready["notices"]) == (True, [], [])

    run = done(ana, store, final(ana, strategy))
    assert (run["part"], run["start"], run["end"]) == ("out_of_sample", "2022-06-01", "2022-12-30")
    days = [point["on"] for point in run["report"]["series"]]
    assert days[0] == "2022-06-01"
    assert days[-1] == "2022-12-30"
    assert max(p["on"] for p in adjusted["report"]["series"]) <= "2022-03-31"
    assert run["report"]["manifest"]["part"] == "out_of_sample"
    assert Decimal(run["report"]["series"][0]["cash"]) == 10_000  # it starts again
    assert any("Es la prueba final" in w for w in run["report"]["warnings"])
    assert not any("limpia" in w for w in run["report"]["warnings"])
    assert final(ana, strategy).json()["error"]["code"] == "ALREADY_OPENED"


def test_changing_the_rules_after_the_final_test_leaves_a_mark_that_cannot_be_deleted(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    definition = rules(snapshot)
    strategy = save(ana, definition)
    done(ana, store, ask(ana, strategy))
    first = done(ana, store, final(ana, strategy))

    definition["exit"]["max_sessions"] = 4
    new_version(ana, strategy, 1, definition)
    second = {"strategy_id": strategy, "version": 2, "scenario": "base"}
    done(ana, store, ana.post(URL, json=second))
    assert ana.delete(f"{URL}/{first['id']}").status_code == 204
    notices = lab(ana, strategy, 2)["final_test"]["notices"]
    assert len(notices) == 1
    assert "ya habías abierto otra prueba final" in notices[0]
    run = done(ana, store, final(ana, strategy, 2))
    assert notices[0] in run["report"]["warnings"]

    # Copying the rules into another strategy, and deleting the first one, does not hide it.
    copy = save(ana, definition)
    done(ana, store, ask(ana, copy))
    assert ana.delete(f"/api/v1/strategies/{strategy}").status_code == 204
    assert "otras 2 pruebas finales" in lab(ana, copy)["final_test"]["notices"][0]


def test_dates_used_for_adjusting_are_not_new_either(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    wide = save(ana, rules(snapshot, validation={
        "in_sample_end": "2022-08-31", "out_of_sample_start": "2022-10-03",
    }))  # fmt: skip
    done(ana, store, ask(ana, wide))
    other = save(ana, rules(snapshot))
    clean = lab(ana, other)["final_test"]["notices"]
    assert len(clean) == 1
    assert "ya habías ajustado otra versión" in clean[0]
    # What comes later does not spoil what was seen before.
    done(ana, store, ask(ana, other))
    done(ana, store, final(ana, other))
    assert lab(ana, other)["final_test"]["notices"] == clean
    third = save(ana, rules(snapshot, exit={"max_sessions": 9}))
    done(ana, store, ask(ana, third))
    done(ana, store, final(ana, third))
    assert lab(ana, other)["final_test"]["notices"] == clean


def test_what_was_seen_and_written_cannot_be_changed(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot, db: Session
) -> None:
    strategy = save(ana, rules(snapshot))
    run = done(ana, store, ask(ana, strategy))
    entry(ana, strategy, run["id"])
    for change in ("backtest_looks SET part = 'in_sample'", "experiment_entries SET lesson = ''"):
        with pytest.raises(DBAPIError, match="are frozen"):
            db.execute(text(f"UPDATE {change}"))
        db.rollback()


# --- Nearby values ---------------------------------------------------------------------------


def test_only_the_numbers_of_the_rules_move_and_only_a_little(snapshot: DatasetSnapshot) -> None:
    dates = rules(snapshot)["validation"]
    definition = StrategyDefinition.model_validate(
        TEMPLATES[0].rules.model_dump(mode="json") | {"validation": dates}
    )
    found = {p.path: (p.value, p.nearby) for p in nearby.parameters(definition)}
    assert found == {
        "entry.all.0.right.sessions": ("20", ["16", "18", "22", "24"]),
        "entry.all.1.right.sessions": ("20", ["16", "18", "22", "24"]),
        "entry.all.1.right.times": ("2", ["1.6", "1.8", "2.2", "2.4"]),
        "exit.any.0.right.sessions": ("10", ["8", "9", "11", "12"]),
        "exit.max_sessions": ("15", ["11", "13", "17", "19"]),
    }
    moved = nearby.changed(definition, "entry.all.1.right.times", "2.2")
    before, after = to_json(definition), to_json(moved)
    assert after["entry"]["all"][1]["right"].pop("times") == "2.2"
    before["entry"]["all"][1]["right"].pop("times")
    assert before == after
    for path, value in (("exit.max_sessions", "16"), ("sizing.initial_cash", "9000")):
        with pytest.raises(ValueError, match="nearby"):
            nearby.changed(definition, path, value)


def test_values_that_would_not_be_valid_are_left_out(snapshot: DatasetSnapshot) -> None:
    definition = StrategyDefinition.model_validate(rules(snapshot, exit={"max_sessions": 2}))
    found = {p.path: p.nearby for p in nearby.parameters(definition)}
    assert found["exit.max_sessions"] == ["1", "3", "4"]


def test_nearby_values_are_simulated_apart_and_say_what_they_are(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    strategy = save(ana, rules(snapshot))
    original = done(ana, store, ask(ana, strategy))
    body = {"strategy_id": strategy, "version": 1, "parameter": "exit.max_sessions"}
    asked = ana.post(f"{URL}/sensitivity", json=body)
    assert asked.status_code == 201, asked.text
    assert [r["change"]["value"] for r in asked.json()] == ["4", "5", "7", "8"]
    assert ana.post(f"{URL}/sensitivity", json=body).json()["error"]["code"] == "NOTHING_LEFT"
    while work(store):
        pass
    found = next(
        s for s in lab(ana, strategy)["sensitivity"]
        if s["parameter"]["path"] == "exit.max_sessions"
    )  # fmt: skip
    assert [(p["value"], p["original"]) for p in found["points"]] == [
        ("4", False), ("5", False), ("6", True), ("7", False), ("8", False),
    ]  # fmt: skip
    assert found["points"][2]["done"]["run"]["id"] == original["id"]
    hashes = {p["done"]["result_sha256"] for p in found["points"]}
    assert len(hashes) == 5
    run = get(ana, f"{URL}/{found['points'][0]['done']['run']['id']}")
    assert (run["part"], run["scenario"]) == ("in_sample", "base")
    assert any("Es una variante" in w for w in run["report"]["warnings"])
    # It is what a version with that number would give.
    definition = rules(snapshot, exit={"max_sessions": 4})
    same = done(ana, store, ask(ana, save(ana, definition)))
    assert run["report"]["series"] == same["report"]["series"]
    exported = get(ana, f"{URL}/{run['id']}/export")
    assert exported["strategy"]["exit"]["max_sessions"] == 4
    body["parameter"] = "sizing.initial_cash"
    assert ana.post(f"{URL}/sensitivity", json=body).status_code == 404


# --- The verdict -----------------------------------------------------------------------------


def costs(*nets: str) -> list[CostRow]:
    return [
        CostRow.model_validate(
            {"scenario": scenario, "slippage": "0", "done": compared(scenario, "in_sample", net)}
        )
        for scenario, net in zip(("optimistic", "base", "stress"), nets, strict=True)
    ]


def compared(scenario: str, part: str, net: str, closed: str = "40") -> Json:
    def metric(key: str, value: str) -> Json:
        return {"key": key, "label": key, "unit": "usd", "value": value, "formula": ""}

    return {
        "run": {
            "id": str(uuid.uuid4()), "strategy_id": str(uuid.uuid4()), "version": 1, "title": "x",
            "scenario": scenario, "part": part, "change": None, "status": "succeeded",
            "created_at": "2026-01-01T00:00:00Z", "finished_at": None, "headline": None,
        },
        "start": "2021-01-01", "end": "2021-12-31", "initial_cash": "1000",
        "metrics": [metric("net", net), metric("closed", closed), metric("best_share", "0.2")],
        "dataset": None, "result_sha256": None,
    }  # fmt: skip


def judged(**changes: Any) -> Credibility:
    test = FinalTest.model_validate({
        "start": "2022-01-01", "end": "2022-12-31", "ready": True, "reason": None, "notices": [],
        "done": [compared("base", "out_of_sample", "10")],
    })  # fmt: skip
    point = {"value": "4", "original": False, "done": compared("base", "in_sample", "5")}
    tried = {
        "parameter": {"path": "p", "label": "p", "value": "5", "nearby": ["4"]},
        "points": [point],
    }
    usual: Json = {
        "blocked": False, "synthetic": False, "universe_complete": True, "caps": (5, 5),
        "costs": costs("30", "20", "10"), "final": test,
        "sensitivity": [Sensitivity.model_validate(tried)],
    }  # fmt: skip
    return verdict.judge(**(usual | changes))


def test_no_evidence_is_enough_to_promise_anything() -> None:
    best = judged()
    assert best.level == "no_objections"
    assert {c.state for c in best.checks} == {"ok"}
    assert "no demuestra" in best.text
    said = " ".join(" ".join(pair) for pair in verdict.LEVELS.values()).lower()
    for claim in ("rentable", "ganadora", "libre de sesgo", "sin sesgo", "garantiza", "fiable"):
        assert claim not in said


def test_what_the_data_lack_weighs_more_than_any_profit() -> None:
    assert judged(blocked=True).level == "closed"
    assert judged(synthetic=True).level == "demo"
    assert judged(universe_complete=False).level == "exploratory"
    assert judged(caps=(4, 5)).level == "exploratory"
    assert judged(synthetic=True, universe_complete=False).level == "demo"


def test_each_weak_point_lowers_the_verdict() -> None:
    clean = judged().checks
    test = FinalTest(
        start="2022-01-01", end="2022-12-31", ready=True, reason=None, notices=[], done=[]
    )
    assert judged(final=test).level == "unfinished"
    assert judged(sensitivity=[]).level == "unfinished"
    assert judged(costs=costs("30", "20", "-1")).level == "weak"

    def with_final(net: str, closed: str, notices: list[str]) -> str:
        done = [compared("base", "out_of_sample", net, closed)]
        found = judged(
            final=FinalTest.model_validate(test.model_dump() | {"done": done, "notices": notices})
        )
        assert [c.key for c in found.checks if c.state != "ok"] in ([], ["final"])
        return str(found.level)

    assert with_final("10", "30", []) == "no_objections"
    assert with_final("0", "30", []) == "weak"
    assert with_final("10", "29", []) == "weak"
    assert with_final("10", "30", ["No es una prueba limpia"]) == "weak"
    assert [c.key for c in clean] == [
        "real", "universe", "point_in_time", "sample", "one_trade", "costs", "sensitivity", "final",
    ]  # fmt: skip


def test_with_the_demo_data_it_never_says_more_than_an_exercise(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    strategy = save(ana, rules(snapshot))
    for scenario in ("optimistic", "base", "stress"):
        done(ana, store, ask(ana, strategy, scenario))
    done(ana, store, final(ana, strategy))
    found = lab(ana, strategy)
    assert (found["label"], found["verdict"]["level"]) == ("SINTETICO/DEMO", "demo")
    nets = [
        Decimal(next(m["value"] for m in row["done"]["metrics"] if m["key"] == "slippage"))
        for row in found["costs"]
    ]
    assert nets == sorted(nets)
    assert nets[0] < nets[-1]
    states = {c["key"]: c["state"] for c in found["verdict"]["checks"]}
    assert states["real"] == "warning"
    assert states["sensitivity"] == "pending"


# --- Comparing --------------------------------------------------------------------------------


def test_a_comparison_says_what_is_not_alike(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    one = save(ana, rules(snapshot))
    base = done(ana, store, ask(ana, one))
    other = done(ana, store, ask(ana, save(ana, rules(snapshot, exit={"max_sessions": 3}))))
    path = f"{URL}/compare?run={base['id']}&run="
    alike = get(ana, path + other["id"])
    assert [r["run"]["id"] for r in alike["runs"]] == [base["id"], other["id"]]
    assert not any("en igualdad" in w for w in alike["warnings"])
    assert any("tuvo suerte" in w for w in alike["warnings"])
    changes = alike["differences"][0]["changes"]
    assert [(c["label"], c["before"][:1], c["after"][:1]) for c in changes] == [
        ("Tiempo máximo", "6", "3")
    ]

    stress = done(ana, store, ask(ana, one, "stress"))
    assert any("cambian los costes." in w for w in get(ana, path + stress["id"])["warnings"])
    last = done(ana, store, final(ana, one))
    assert any("cambian las fechas." in w for w in get(ana, path + last["id"])["warnings"])
    assert ana.get(path + base["id"]).status_code == 422
    waiting = ask(ana, one, "optimistic").json()["id"]
    assert ana.get(path + waiting).json()["error"]["code"] == "NO_RESULT"

    response = ana.get(f"{URL}/compare/export.csv?run={base['id']}&run={stress['id']}")
    assert "SINTETICO-DEMO" in response.headers["content-disposition"]
    table = list(csv.DictReader(io.StringIO(response.text.removeprefix("\ufeff"))))
    assert [row["etiqueta"] for row in table] == ["SINTETICO/DEMO"] * 2
    assert [row["costes"] for row in table] == ["base", "stress"]
    assert table[0]["sharpe"] == "N/A"
    assert table[0]["huella_resultado"] == base["report"]["result_sha256"]


def test_a_title_cannot_become_a_formula(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    strategy = save(ana, rules(snapshot, metadata={"title": "=1+1"}))
    keys = [done(ana, store, ask(ana, strategy, s))["id"] for s in ("base", "stress")]
    text = ana.get(f"{URL}/compare/export.csv?run={keys[0]}&run={keys[1]}").text
    assert ",'=1+1," in text


# --- The journal ------------------------------------------------------------------------------


def entry(browser: TestClient, strategy: str, run: str | None, version: int = 1) -> Any:
    body = {
        "strategy_id": strategy, "version": version, "run_id": run,
        "reason": "Ver si la salida importa", "lesson": "# Poco | nada", "next_test": "Otra",
    }  # fmt: skip
    return browser.post(f"{URL}/journal", json=body)


def test_the_journal_keeps_the_figures_even_without_the_run(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot
) -> None:
    strategy = save(ana, rules(snapshot))
    run = done(ana, store, ask(ana, strategy))
    written = entry(ana, strategy, run["id"])
    assert written.status_code == 201, written.text
    observed = written.json()["observed"]
    assert observed.startswith("SINTÉTICO/DEMO. Parte de ajuste, costes base: resultado neto ")
    assert run["report"]["result_sha256"][:16] in observed
    assert entry(ana, strategy, None).json()["observed"] is None
    ana.delete(f"{URL}/{run['id']}")
    found = get(ana, f"{URL}/journal?strategy_id={strategy}")
    assert [(e["run_id"], e["observed"]) for e in found] == [(None, None), (None, observed)]
    for method in ("put", "patch", "delete"):
        assert getattr(ana, method)(f"{URL}/journal/{found[0]['id']}").status_code in (404, 405)
    other = save(ana, rules(snapshot))
    run = done(ana, store, ask(ana, other))
    assert entry(ana, strategy, run["id"]).json()["error"]["code"] == "OTHER_VERSION"


# --- The audit --------------------------------------------------------------------------------


def test_the_audit_has_all_it_takes_to_repeat_and_to_doubt(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot, db: Session
) -> None:
    strategy = save(ana, rules(snapshot))
    deleted = done(ana, store, ask(ana, strategy))
    run = done(ana, store, ask(ana, strategy))
    ana.delete(f"{URL}/{deleted['id']}")
    failed = ask(ana, strategy, "stress").json()["id"]
    db.execute(update(BacktestRun).where(BacktestRun.id == uuid.UUID(failed)).values(
        status="failed", error_code="SIMULATION_STOPPED", error_message="Falta un dato."
    ))  # fmt: skip
    db.commit()
    entry(ana, strategy, run["id"])
    query = f"strategy_id={strategy}&version=1"
    response = ana.get(f"{URL}/audit?{query}")
    assert "SINTETICO-DEMO" in response.headers["content-disposition"]
    found = response.json()
    assert found["label"] == "SINTETICO/DEMO"
    assert found["verdict"]["level"] == "demo"
    assert found["seen"] == {"in_sample": 2, "out_of_sample": 0}  # also what was deleted
    assert found["dataset"]["checksum"] == snapshot.checksum
    assert found["strategy_sha256"] == run["report"]["manifest"]["strategy_sha256"]
    assert found["assumptions"]
    assert found["limitations"]
    assert [r["done"]["result_sha256"] for r in found["runs"]] == [
        run["report"]["result_sha256"], None,
    ]  # fmt: skip
    assert found["runs"][1]["done"]["metrics"] is None
    assert found["runs"][1]["failure"]["message"] == "Falta un dato."

    report = ana.get(f"{URL}/audit/report.md?{query}")
    assert "SINTETICO-DEMO" in report.headers["content-disposition"]
    assert report.text.startswith("# SINTÉTICO/DEMO · Informe de «")
    for wanted in (
        found["strategy_sha256"], snapshot.checksum, run["report"]["result_sha256"],
        "sin resultado: Falta un dato. | Sin cifras |", "2 de ajuste y 0 de prueba final",
        "aprendido:** # Poco \\| nada", "## Límites",
    ):  # fmt: skip
        assert wanted in report.text


def test_blocked_data_close_everything(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot, monkeypatch: pytest.MonkeyPatch
) -> None:
    strategy = save(ana, rules(snapshot))
    keys = [done(ana, store, ask(ana, strategy, s))["id"] for s in ("base", "stress")]

    def blocked(*_: object) -> None:
        raise ApiError(409, "DATASET_BLOCKED", "Bloqueado: precios dudosos")

    monkeypatch.setattr(market_service, "usable_snapshot", blocked)
    found = lab(ana, strategy)
    assert found["verdict"]["level"] == "closed"
    assert all(row["done"] is None or row["done"]["metrics"] is None for row in found["costs"])
    assert ana.get(f"{URL}/compare?run={keys[0]}&run={keys[1]}").status_code == 409
    assert ana.get(f"{URL}/audit?strategy_id={strategy}&version=1").status_code == 409


def test_nobody_else_reaches_the_lab(
    ana: TestClient,
    store: BarStore,
    snapshot: DatasetSnapshot,
    make_user: Callable[..., User],
    login_as: Callable[[str], TestClient],
) -> None:
    strategy = save(ana, rules(snapshot))
    keys = [done(ana, store, ask(ana, strategy, s))["id"] for s in ("base", "stress")]
    entry(ana, strategy, keys[0])
    make_user("bruno@example.com")
    bruno = login_as("bruno@example.com")
    query = f"strategy_id={strategy}&version=1"
    for path in (
        f"robustness?{query}", f"audit?{query}", f"audit/report.md?{query}",
        f"journal?{query}", f"compare?run={keys[0]}&run={keys[1]}",
        f"compare/export.csv?run={keys[0]}&run={keys[1]}",
    ):  # fmt: skip
        assert bruno.get(f"{URL}/{path}").status_code == 404, path
    assert entry(bruno, strategy, None).status_code == 404
    assert final(bruno, strategy).status_code == 404
    body = {"strategy_id": strategy, "version": 1, "parameter": "exit.max_sessions"}
    assert bruno.post(f"{URL}/sensitivity", json=body).status_code == 404
    theirs = save(bruno, rules(snapshot))
    assert entry(bruno, theirs, keys[0]).status_code == 404
    # What one person has seen says nothing about another.
    done(ana, store, final(ana, strategy))
    done(bruno, store, ask(bruno, theirs))
    assert lab(bruno, theirs)["final_test"]["notices"] == []
    assert len(get(ana, "/api/v1/me/export")["experiment_journal"]) == 1
    assert len(get(ana, "/api/v1/me/export")["seen_dates"]) == 3
    assert get(bruno, "/api/v1/me/export")["experiment_journal"] == []


def test_seen_dates_go_with_the_account(
    ana: TestClient, store: BarStore, snapshot: DatasetSnapshot, db: Session
) -> None:
    done(ana, store, ask(ana, save(ana, rules(snapshot))))
    assert db.query(Look).count() == 1
    db.execute(delete(User))
    db.commit()
    assert db.query(Look).count() == 0
