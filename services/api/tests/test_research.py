"""Cases advance without showing what comes next, and belong to one person. Data are SYNTHETIC."""

import uuid
from collections.abc import Callable
from datetime import date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.identity.models import Role, User
from app.modules.ingest import sec
from app.modules.ingest.models import IngestionRun, SecFiling
from app.modules.market import service as market_service
from app.modules.market import synthetic
from app.modules.market.bars import BarStore
from app.modules.market.calendar import new_york
from app.modules.market.models import DatasetSnapshot
from tests.conftest import PASSWORD

CASES = "/api/v1/research/cases"
MakeUser = Callable[..., User]
LoginAs = Callable[[str], TestClient]


def key(n: int) -> str:
    return str(synthetic.instrument_id(synthetic.MARKET, f"S{n:03d}"))


def close_of(day: str) -> str:
    return new_york(date.fromisoformat(day), 16).isoformat()


def same(one: str, other: str) -> bool:
    return datetime.fromisoformat(one) == datetime.fromisoformat(other)


@pytest.fixture
def snapshot(db: Session) -> DatasetSnapshot:
    query = select(DatasetSnapshot).where(DatasetSnapshot.source_id == synthetic.MARKET.id)
    found = db.scalars(query).first()
    if found is None:
        store = BarStore(get_settings().data_dir)
        found, _ = market_service.register(db, store, synthetic.market())
    return found


class Researcher:
    def __init__(self, browser: TestClient, snapshot: DatasetSnapshot) -> None:
        self.browser, self.snapshot = browser, snapshot

    def post(self, path: str, **body: Any) -> Any:
        return self.browser.post(f"{CASES}{path}", json=body)

    def open(self, n: int, day: str, **extra: Any) -> Any:
        body = {
            "title": "Prueba",
            "snapshot_id": str(self.snapshot.id),
            "instrument_id": key(n),
            "as_of": close_of(day),
        }
        return self.post("", **body | extra)

    def case(self, n: int, day: str, **extra: Any) -> Any:
        response = self.open(n, day, **extra)
        assert response.status_code == 201, response.text
        return response.json()

    def advance(self, case: Any, sessions: int = 1) -> Any:
        response = self.post(f"/{case['id']}/advance", after=case["as_of"], sessions=sessions)
        assert response.status_code == 200, response.text
        return response.json()

    def write(self, case: Any, base: int, hypothesis: str = "Sube por volumen", **more: Any) -> Any:
        return self.post(f"/{case['id']}/notes", base_revision=base, hypothesis=hypothesis, **more)

    def market(self, case: Any, what: str) -> Any:
        query = {"snapshot_id": case["dataset"]["snapshot_id"], "as_of": case["as_of"]}
        url = f"/api/v1/market/instruments/{case['instrument_id']}{what}"
        response = self.browser.get(url, params=query)
        assert response.status_code == 200, response.text
        return response.json()


@pytest.fixture
def ana(snapshot: DatasetSnapshot, make_user: MakeUser, login_as: LoginAs) -> Researcher:
    make_user("ana@example.com")
    return Researcher(login_as("ana@example.com"), snapshot)


@pytest.fixture
def berta(snapshot: DatasetSnapshot, make_user: MakeUser, login_as: LoginAs) -> Researcher:
    make_user("berta@example.com")
    return Researcher(login_as("berta@example.com"), snapshot)


# --- Replay --------------------------------------------------------------------------------


def test_each_step_reveals_one_session_and_nothing_else(ana: Researcher) -> None:
    case = ana.case(4, "2022-03-08")
    seen = ana.market(case, "/bars")["bars"]
    for day in ("2022-03-09", "2022-03-10", "2022-03-11", "2022-03-14"):
        case = ana.advance(case)
        now = ana.market(case, "/bars")
        assert same(case["as_of"], close_of(day)), "the change of clock on the 13th included"
        assert now["bars"][:-1] == seen, "what had been seen does not change"
        assert now["bars"][-1]["session_date"] == now["visible_through"] == day
        seen = now["bars"]


def test_the_name_changes_when_the_company_changes_it(ana: Researcher) -> None:
    case = ana.case(1, "2022-02-28")
    before = case["symbol"]
    assert "DN01" not in str(case)
    after = ana.advance(case)
    assert (before, after["symbol"]) == ("DM01", "DN01")
    assert ana.browser.get(CASES).json()[0]["symbol"] == "DN01"


def test_a_case_never_says_what_comes_later(ana: Researcher) -> None:
    """The answer about a case has no date after its own moment, except when it was made."""
    case = ana.case(4, "2022-03-08")
    case.pop("created_at")
    assert str(ana.snapshot.last_session) not in str(case)
    assert case["can_advance"] is True


def test_pressing_twice_does_not_reveal_two_sessions(ana: Researcher) -> None:
    case = ana.case(4, "2022-03-08")
    moved = ana.advance(case)
    again = ana.post(f"/{case['id']}/advance", after=case["as_of"])
    assert (again.status_code, again.json()["error"]["code"]) == (409, "CASE_MOVED")
    assert ana.browser.get(f"{CASES}/{case['id']}").json()["as_of"] == moved["as_of"]


def test_the_replay_stops_where_the_data_end(ana: Researcher) -> None:
    case = ana.case(4, "2022-12-28")
    case = ana.advance(case, 20)
    assert same(case["as_of"], close_of(str(ana.snapshot.last_session)))
    assert case["can_advance"] is False
    end = ana.post(f"/{case['id']}/advance", after=case["as_of"])
    assert (end.status_code, end.json()["error"]["code"]) == (409, "REPLAY_ENDED")


def test_a_day_without_a_session_starts_at_the_last_close(ana: Researcher) -> None:
    case = ana.case(4, "2022-03-12")  # a Saturday
    assert same(case["as_of"], close_of("2022-03-11"))
    assert same(ana.advance(case)["as_of"], close_of("2022-03-14"))


@pytest.mark.parametrize(
    ("n", "day", "status"),
    [(4, "2020-06-01", 422), (4, "2024-06-03", 422), (999, "2022-03-15", 404)],
)
def test_a_case_needs_something_to_look_at(ana: Researcher, n: int, day: str, status: int) -> None:
    assert ana.open(n, day).status_code == status


# --- Notebook ------------------------------------------------------------------------------


def test_notes_keep_every_version_and_what_had_been_seen(ana: Researcher, db: Session) -> None:
    case = ana.case(4, "2022-03-08")
    against = ["Que el volumen no se mantenga", "Que emitan acciones"]
    first = ana.write(case, 0, against=against, observations="Primera").json()
    moved = ana.advance(case)
    second = ana.write(case, 1, "Me equivocaba").json()
    assert [first["as_of"], second["as_of"]] == [case["as_of"], moved["as_of"]]
    history = ana.browser.get(f"{CASES}/{case['id']}/notes").json()
    assert [n["revision"] for n in history] == [2, 1]
    assert (history[1]["hypothesis"], history[1]["against"]) == ("Sube por volumen", against)
    assert ana.browser.get(f"{CASES}/{case['id']}").json()["note"] == second

    with pytest.raises(DBAPIError, match="frozen"):
        db.execute(text("UPDATE research_notes SET hypothesis = 'Lo sabía'"))
    db.rollback()


def test_an_old_copy_does_not_overwrite_a_newer_one(ana: Researcher) -> None:
    case = ana.case(4, "2022-03-08")
    ana.write(case, 0)
    stale = ana.write(case, 0, "Otra pestaña")
    assert (stale.status_code, stale.json()["error"]["code"]) == (409, "NOTE_CHANGED")
    assert ana.write(case, 1).json()["revision"] == 1, "the same text is not another version"


def test_a_note_needs_a_hypothesis(ana: Researcher) -> None:
    case = ana.case(4, "2022-03-08")
    assert ana.write(case, 0, "   ").status_code == 422
    assert ana.write(case, 0, against=["x"] * 6).status_code == 422


# --- Privacy (QA-09) -----------------------------------------------------------------------


def test_a_case_is_only_for_its_owner(ana: Researcher, berta: Researcher) -> None:
    case = ana.case(4, "2022-03-08", title="Idea privada de Ana")
    ana.write(case, 0, "Zanahoria confidencial")
    path = f"{CASES}/{case['id']}"
    missing = berta.browser.get(f"{CASES}/{uuid.uuid4()}")
    for response in (
        berta.browser.get(path),
        berta.browser.get(f"{path}/notes"),
        berta.post(f"/{case['id']}/advance", after=case["as_of"]),
        berta.write(case, 1),
        berta.browser.delete(path),
    ):
        assert response.status_code == 404
        assert response.json()["error"]["message"] == missing.json()["error"]["message"]
    assert berta.browser.get(CASES).json() == []
    answer = berta.browser.post(
        "/api/v1/mentor/chat", json={"question": "¿Qué es la zanahoria confidencial de Ana?"}
    )
    for response in (answer, berta.browser.get("/api/v1/me/export")):
        assert response.status_code < 300
        assert "Idea privada" not in response.text
    assert "Zanahoria confidencial" not in berta.browser.get("/api/v1/me/export").json().__str__()
    assert ana.browser.get(path).json()["note"]["hypothesis"] == "Zanahoria confidencial"


def test_the_notes_can_be_downloaded_as_text(ana: Researcher, berta: Researcher) -> None:
    case = ana.case(4, "2022-03-08", title="Idea\nde Ana")
    empty = ana.browser.get(f"{CASES}/{case['id']}/notes.md")
    assert "Sin notas." in empty.text
    ana.write(case, 0, "Sube\n# No soy un título", against=["Que no", "Que baje"])
    ana.write(case, 1, "Segunda")
    ana.case(5, "2022-03-08", title="Otra")
    one = ana.browser.get(f"{CASES}/{case['id']}/notes.md")
    assert one.headers["content-type"] == "text/markdown; charset=utf-8"
    assert "attachment" in one.headers["content-disposition"]
    assert "SINTETICO-DEMO" in one.headers["content-disposition"]
    assert "## SINTÉTICO/DEMO · DM04 · Idea de Ana\n" in one.text
    assert "> Sube\n> # No soy un título\n\n**Escenario contrario 1**\n\n> Que no" in one.text
    assert one.text.index("Versión 1, viendo") < one.text.index("Versión 2, viendo")
    assert "Otra" not in one.text
    every = ana.browser.get("/api/v1/research/notes.md").text
    assert "Idea de Ana" in every
    assert "· Otra" in every
    assert berta.browser.get(f"{CASES}/{case['id']}/notes.md").status_code == 404
    assert "Idea de Ana" not in berta.browser.get("/api/v1/research/notes.md").text


def test_a_person_takes_or_deletes_what_they_wrote(ana: Researcher, db: Session) -> None:
    kept = ana.case(4, "2022-03-08")
    ana.write(kept, 0)
    ana.write(kept, 1, "Segunda")
    [exported] = ana.browser.get("/api/v1/me/export").json()["research_cases"]
    assert [n["hypothesis"] for n in exported["notes"]] == ["Segunda", "Sube por volumen"]
    gone = ana.case(5, "2022-03-08")
    assert ana.browser.delete(f"{CASES}/{gone['id']}").status_code == 204
    assert [c["id"] for c in ana.browser.get(CASES).json()] == [kept["id"]]
    ana.browser.post("/api/v1/me/deletion", json={"password": PASSWORD})
    for table in ("research_cases", "research_notes"):
        assert db.scalar(text(f"SELECT count(*) FROM {table}")) == 0  # noqa: S608


def test_a_case_remembers_the_search_it_came_from(ana: Researcher, berta: Researcher) -> None:
    def search(who: Researcher, day: str) -> str:
        response = who.browser.post(
            "/api/v1/screeners/runs",
            json={
                "name": "Rupturas",
                "snapshot_id": str(who.snapshot.id),
                "as_of": close_of(day),
                "definition": {
                    "instrument_types": ["common_stock"],
                    "exchanges": ["NASDAQ", "NYSE"],
                    "criteria": [{"field": "price", "minimum": 0}],
                },
            },
        )
        return str(response.json()["id"])

    run = search(ana, "2022-03-08")
    case = ana.case(4, "2022-03-08", run_id=run)
    assert case["run"] == {"id": run, "name": "Rupturas"}
    assert ana.open(4, "2022-03-09", run_id=run).json()["error"]["code"] == "RUN_MISMATCH"
    assert ana.open(4, "2022-03-08", run_id=search(berta, "2022-03-08")).status_code == 404
    assert ana.browser.delete(f"/api/v1/screeners/runs/{run}").status_code == 204
    assert ana.browser.get(f"{CASES}/{case['id']}").json()["run"] is None


# --- Timeline ------------------------------------------------------------------------------


def test_the_timeline_grows_only_with_what_becomes_known(ana: Researcher) -> None:
    before = ana.case(4, "2022-03-09")
    after = ana.advance(before)
    known, later = ana.market(before, "/timeline"), ana.market(after, "/timeline")
    assert later["items"][-len(known["items"]) :] == known["items"]
    new = later["items"][: later["total"] - known["total"]]
    assert [entry["kind"] for entry in new] == ["action"], "announced after the close of the 9th"
    moments = [datetime.fromisoformat(e["available_at"]) for e in later["items"]]
    assert moments == sorted(moments, reverse=True)
    assert max(moments) <= datetime.fromisoformat(after["as_of"])
    assert later["filings"] == "not_linked"


def test_documents_of_the_company_enter_the_timeline(
    ana: Researcher, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    cik = "9999999955"
    monkeypatch.setattr(market_service, "issuer", lambda *_: cik)
    case = ana.case(4, "2022-03-09")
    assert ana.market(case, "/timeline")["filings"] == "not_ingested"
    moment = datetime.fromisoformat(close_of("2022-03-09"))
    run = IngestionRun(
        adapter=sec.ADAPTER,
        adapter_version="1",
        params={"cik": cik},
        status="succeeded",
        finished_at=moment,
    )
    db.add(run)
    db.flush()
    for number, day in enumerate(("2022-03-09", "2022-03-10"), 1):
        db.add(
            SecFiling(
                cik=cik,
                accession=f"9999999955-22-00000{number}",
                revision=1,
                form="8-K",
                filed_on=date.fromisoformat(day),
                available_at=datetime.fromisoformat(close_of(day)),
                items="",
                run_id=run.id,
            )
        )
    db.commit()
    try:
        entries = [e for e in ana.market(case, "/timeline")["items"] if e["kind"] == "filing"]
        assert [e["filing"]["filed_on"] for e in entries] == ["2022-03-09"]
        assert entries[0]["filing"]["index_url"].startswith("https://www.sec.gov/")
    finally:
        db.execute(text("DELETE FROM sec_filings WHERE cik = :cik"), {"cik": cik})
        db.execute(text("DELETE FROM ingestion_runs WHERE id = :id"), {"id": run.id})
        db.commit()


# --- Blocking ------------------------------------------------------------------------------


def test_a_blocked_dataset_is_closed_to_everyone(
    ana: Researcher, make_user: MakeUser, login_as: LoginAs
) -> None:
    case = ana.case(4, "2022-03-08")
    ana.write(case, 0)
    make_user("admin@example.com", Role.ADMIN)
    admin = login_as("admin@example.com")
    url = f"/api/v1/admin/datasets/{ana.snapshot.id}/block"
    reason = {"reason": "El proveedor avisa de precios erróneos"}
    assert ana.browser.put(url, json=reason).status_code == 403
    assert admin.delete(url).status_code == 404
    try:
        assert admin.put(url, json=reason).status_code == 204
        assert admin.put(url, json=reason).status_code == 409
        [mine] = [
            d
            for d in ana.browser.get("/api/v1/datasets").json()
            if d["snapshot_id"] == str(ana.snapshot.id)
        ]
        assert (mine["verdict"], mine["block_reason"]) == ("blocked", reason["reason"])
        for response in (
            ana.open(4, "2022-03-08"),
            ana.post(f"/{case['id']}/advance", after=case["as_of"]),
            ana.browser.get(
                f"/api/v1/market/instruments/{key(4)}/timeline",
                params={"snapshot_id": str(ana.snapshot.id), "as_of": case["as_of"]},
            ),
        ):
            assert (response.status_code, response.json()["error"]["code"]) == (
                409,
                "DATASET_BLOCKED",
            )
        kept = ana.browser.get(f"{CASES}/{case['id']}").json()
        assert kept["note"]["hypothesis"] == "Sube por volumen", "their words are still theirs"
    finally:
        lifted = admin.delete(url)
    assert lifted.status_code == 204
    assert ana.open(4, "2022-03-08").status_code == 201


def test_what_the_rules_blocked_cannot_be_opened_by_hand(
    db: Session, make_user: MakeUser, login_as: LoginAs
) -> None:
    store = BarStore(get_settings().data_dir)
    defects, _ = market_service.register(db, store, synthetic.defects())
    boss = make_user("admin@example.com", Role.ADMIN)
    admin = login_as("admin@example.com")
    assert admin.delete(f"/api/v1/admin/datasets/{defects.id}/block").status_code == 404
    with pytest.raises(Exception, match="DATASET_BLOCKED"):
        market_service.usable_snapshot(db, defects.id, boss.id)
