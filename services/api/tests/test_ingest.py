"""Ingestion: rate, retries, resuming, replaying and provenance. No test touches the network."""

import json
import uuid
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app import cli
from app.core.config import Settings, get_settings
from app.modules.identity.models import Role, User
from app.modules.ingest import sec, service, simulated
from app.modules.ingest.fetching import (
    HttpTransport,
    IngestionError,
    RateLimiter,
    RawArchive,
)
from app.modules.ingest.models import IngestionRun, RawCapture, SecFiling
from app.modules.market import synthetic
from app.modules.market.bars import BarStore
from app.modules.market.models import DatasetSnapshot

CIK = "9999999901"  # not assigned: the filings below are invented
MAIN = f"https://data.sec.gov/submissions/CIK{CIK}.json"
OLDER_NAME = f"CIK{CIK}-submissions-001.json"


@pytest.fixture(autouse=True)
def clean(db: Session) -> None:
    db.execute(text("TRUNCATE ingestion_runs CASCADE"))
    db.commit()


@pytest.fixture
def archive() -> RawArchive:
    return RawArchive(get_settings().data_dir)


@pytest.fixture
def store() -> BarStore:
    return BarStore(get_settings().data_dir)


class Server:
    """Answers from a dictionary, counts the requests and can fail once."""

    def __init__(self, answers: dict[str, Any] | None = None) -> None:
        self.answers, self.asked = answers, list[str]()
        self.fail_at: int | None = None
        self._simulated = simulated.SimulatedServer()

    def get(self, url: str) -> bytes:
        self.asked.append(url)
        if self.fail_at == len(self.asked):
            raise IngestionError("SOURCE_UNAVAILABLE", "HTTP 503", resumable=True)
        if self.answers is None:
            return self._simulated.get(url)
        return json.dumps(self.answers[url]).encode()


# --- Network -------------------------------------------------------------------------------


class Clock:
    def __init__(self) -> None:
        self.now, self.pauses = 100.0, list[float]()

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.pauses.append(seconds)
        self.now += seconds


def _http(handler: Callable[[httpx2.Request], httpx2.Response], clock: Clock) -> HttpTransport:
    return HttpTransport(
        "data.sec.gov",
        {"User-Agent": "Test test@example.com"},
        4,
        transport=httpx2.MockTransport(handler),
        clock=clock,
        sleep=clock.sleep,
    )


def test_requests_never_exceed_the_rate() -> None:
    clock = Clock()
    limiter = RateLimiter(4, clock, clock.sleep)
    moments = []
    for _ in range(9):
        limiter.wait()
        moments.append(clock.now)
    assert moments[-1] - moments[0] == pytest.approx(2.0)


def test_a_busy_source_is_retried_as_it_asks() -> None:
    clock, statuses = Clock(), iter([429, 503, 200])

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.headers["User-Agent"] == "Test test@example.com"
        return httpx2.Response(next(statuses), headers={"Retry-After": "7"}, text="ok")

    assert _http(handler, clock).get(MAIN) == b"ok"
    assert clock.pauses.count(7) == 2


@pytest.mark.parametrize(
    ("status", "headers", "code", "requests"),
    [
        (403, {}, "SOURCE_REFUSED", 1),  # insisting would only make it worse
        (404, {}, "NOT_FOUND_IN_SOURCE", 1),
        (302, {"Location": "https://example.com"}, "UNEXPECTED_ANSWER", 1),
        (503, {}, "SOURCE_UNAVAILABLE", 4),
        (429, {"Retry-After": "600"}, "SOURCE_UNAVAILABLE", 1),
    ],
)
def test_failures_are_told_apart(
    status: int, headers: dict[str, str], code: str, requests: int
) -> None:
    seen = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.url.host)
        return httpx2.Response(status, headers=headers)

    with pytest.raises(IngestionError) as error:
        _http(handler, Clock()).get(MAIN)
    assert (error.value.code, seen) == (code, ["data.sec.gov"] * requests)


def test_only_the_host_of_the_source_is_contacted() -> None:
    transport = _http(lambda _: pytest.fail("contacted"), Clock())
    for url in ("https://example.com/", "http://data.sec.gov/", "https://data.sec.gov@evil.com/"):
        with pytest.raises(IngestionError, match="HOST_NOT_ALLOWED"):
            transport.get(url)


# --- Market data ---------------------------------------------------------------------------


def test_the_simulated_provider_reproduces_the_synthetic_market(
    db: Session, archive: RawArchive, store: BarStore
) -> None:
    server = Server()
    run = service.run(db, archive, server, service.simulated_job(store))
    assert (run.status, run.stats["status"], len(server.asked)) == ("succeeded", "ready", 17)
    snapshot = db.get_one(DatasetSnapshot, run.snapshot_id)
    assert snapshot.manifest["source"]["synthetic"] is True
    assert snapshot.manifest["generator"] == {"adapter": "synthetic-feed", "adapter_version": "1"}
    tables = snapshot.manifest["tables"]
    original = synthetic.market()
    first_twelve = {i.id for i in original.instruments[:12]}
    expected = [
        b for b in original.bars if b.instrument_id in first_twelve and b.session_date.year == 2022
    ]
    assert tables["bars"]["rows"] == len(expected) == run.stats["bars"]


def test_repeating_an_ingestion_adds_no_data(
    db: Session, archive: RawArchive, store: BarStore
) -> None:
    first = service.run(db, archive, Server(), service.simulated_job(store))
    second = service.run(db, archive, Server(), service.simulated_job(store))
    assert first.id != second.id
    assert first.snapshot_id == second.snapshot_id
    assert first.result_sha256 == second.result_sha256
    assert second.stats["new_dataset"] is False


def test_an_interrupted_ingestion_continues_where_it_was(
    db: Session, archive: RawArchive, store: BarStore
) -> None:
    server = Server()
    server.fail_at = 6
    with pytest.raises(IngestionError):
        service.run(db, archive, server, service.simulated_job(store))
    failed = db.scalars(select(IngestionRun)).one()
    assert (failed.status, failed.error_code) == ("failed", "SOURCE_UNAVAILABLE")
    server.fail_at = None
    done = service.run(db, archive, server, service.simulated_job(store))
    assert (done.id, done.status, done.error_code) == (failed.id, "succeeded", None)
    assert len(server.asked) == 17 + 1  # only the one that failed was asked twice


def test_closing_the_program_does_not_lose_what_was_downloaded(
    db: Session, archive: RawArchive, store: BarStore
) -> None:
    class Closed(Server):
        def get(self, url: str) -> bytes:
            if len(self.asked) == 5:
                raise KeyboardInterrupt
            return super().get(url)

    with pytest.raises(KeyboardInterrupt):
        service.run(db, archive, Closed(), service.simulated_job(store))
    db.rollback()
    server = Server()
    assert service.run(db, archive, server, service.simulated_job(store)).status == "succeeded"
    assert len(server.asked) == 17 - 5
    assert len(db.scalars(select(IngestionRun)).all()) == 1


def test_old_or_wrong_answers_are_not_reused(
    db: Session, archive: RawArchive, store: BarStore
) -> None:
    server = Server()
    server.fail_at = 3
    with pytest.raises(IngestionError):
        service.run(db, archive, server, service.simulated_job(store))
    db.execute(update(IngestionRun).values(started_at=datetime.now(UTC) - timedelta(days=2)))
    db.commit()
    broken = Server({f"{simulated.BASE}/instruments": {"rows": [{"perma_id": "S001"}]}})
    with pytest.raises(IngestionError, match="INVALID_ANSWER"):
        service.run(db, archive, broken, service.simulated_job(store))
    fresh = Server()
    service.run(db, archive, fresh, service.simulated_job(store))
    assert len(fresh.asked) == 17
    assert len(db.scalars(select(IngestionRun)).all()) == 3


def test_a_run_can_be_replayed_offline(db: Session, archive: RawArchive, store: BarStore) -> None:
    run = service.run(db, archive, Server(), service.simulated_job(store))
    assert service.replay(db, archive, store, run.id)
    capture = db.scalars(select(RawCapture).where(RawCapture.key == "bars/2022-05")).one()
    assert capture.url == f"{simulated.BASE}/bars/2022-05"
    path = get_settings().data_dir / "raw" / capture.sha256[:2] / capture.sha256
    original = path.read_bytes()
    path.write_bytes(original.replace(b'"volume": ', b'"volume": 1', 1))
    with pytest.raises(IngestionError, match="ARCHIVE_DAMAGED"):
        service.replay(db, archive, store, run.id)
    assert archive.write(original) == capture.sha256  # downloading it again repairs it
    assert service.replay(db, archive, store, run.id)
    with pytest.raises(IngestionError, match="NOT_REPLAYABLE"):
        service.replay(db, archive, store, uuid.uuid4())


def test_two_ingestions_of_a_source_do_not_overlap(
    db: Session, archive: RawArchive, store: BarStore
) -> None:
    job = service.simulated_job(store)

    class Nested(Server):
        def get(self, url: str) -> bytes:
            with Session(db.get_bind()) as other, pytest.raises(IngestionError) as error:
                service.run(other, archive, Server(), job)
            assert error.value.code == "ALREADY_RUNNING"
            return super().get(url)

    assert service.run(db, archive, Nested(), job).status == "succeeded"


def test_original_answers_cannot_be_rewritten(
    db: Session, archive: RawArchive, store: BarStore
) -> None:
    service.run(db, archive, Server(), service.simulated_job(store))
    with pytest.raises(DBAPIError, match="frozen"):
        db.execute(update(RawCapture).values(size=1))
    db.rollback()


# --- SEC -----------------------------------------------------------------------------------


def _columns(*rows: tuple[str, str, str, str, str, str, str]) -> dict[str, list[str]]:
    names = (
        "accessionNumber",
        "filingDate",
        "reportDate",
        "acceptanceDateTime",
        "form",
        "items",
        "primaryDocument",
    )
    columns = zip(*rows, strict=True) if rows else [()] * len(names)
    return {name: list(column) for name, column in zip(names, columns, strict=True)}


ANNUAL = (
    "9999999901-22-000002",
    "2022-03-15",
    "2021-12-31",
    "2022-03-15T20:01:00.000Z",
    "10-K",
    "",
    "demo-10k.htm",
)
NIGHT = (
    "9999999901-22-000003",
    "2022-05-02",  # accepted on Friday evening, dated on Monday
    "2022-04-29",
    "2022-04-29T22:30:00.000Z",
    "8-K",
    "3.03,9.01",
    "../../evil.htm",
)
OLD = ("9999999901-10-000001", "2010-06-01", "", "", "S-1", "", "")


def _edgar(*recent: tuple[str, str, str, str, str, str, str]) -> dict[str, Any]:
    return {
        MAIN: {
            "cik": CIK,
            "name": "Demo Nombre Actual",
            "formerNames": [{"name": "Demo  Nombre Anterior"}, "raro"],
            "tickers": ["DM99"],
            "filings": {"recent": _columns(*recent), "files": [{"name": OLDER_NAME}]},
        },
        f"https://data.sec.gov/submissions/{OLDER_NAME}": _columns(OLD),
    }


def _utc(*parts: int) -> datetime:
    return datetime(*parts, tzinfo=UTC)  # type: ignore[arg-type, misc]


@pytest.mark.parametrize(
    ("accepted", "filed_on", "expected"),
    [
        # 20:01 "Z" may be 16:01 or 20:01 in New York: the later one counts.
        ("2022-03-15T20:01:00.000Z", date(2022, 3, 15), _utc(2022, 3, 16, 0, 1)),
        ("2022-01-14T16:05:00.000Z", date(2022, 1, 14), _utc(2022, 1, 14, 21, 5)),  # winter
        ("2022-04-29T22:30:00.000Z", date(2022, 5, 2), _utc(2022, 5, 2, 10)),  # next business day
        ("2022-03-15T16:01:00-04:00", date(2022, 3, 15), _utc(2022, 3, 15, 20, 1)),
        (None, date(2010, 6, 1), _utc(2010, 6, 2, 4)),  # unknown time: the day after
    ],
)
def test_a_filing_is_known_at_the_latest_possible_moment(
    accepted: str | None, filed_on: date, expected: datetime
) -> None:
    assert sec.available_at(accepted, filed_on) == expected


def test_filings_are_saved_once_and_changes_are_revisions(db: Session, archive: RawArchive) -> None:
    job = service.sec_job("CIK9999999901")
    first = service.run(db, archive, Server(_edgar(NIGHT, ANNUAL)), job)
    assert first.stats == {
        "filings": 3,
        "new": 3,
        "revised": 0,
        "gone": 0,
        "without_time": 1,
        "name_today": "Demo Nombre Actual",
        "former_names": "Demo Nombre Anterior",
    }
    again = service.run(db, archive, Server(_edgar(NIGHT, ANNUAL)), job)
    assert (again.stats["new"], again.stats["revised"]) == (0, 0)

    corrected = (*ANNUAL[:3], "2022-03-15T21:01:00.000Z", *ANNUAL[4:])
    third = service.run(db, archive, Server(_edgar(corrected)), job)
    assert (third.stats["revised"], third.stats["gone"]) == (1, 1)
    rows = db.scalars(select(SecFiling).where(SecFiling.accession == ANNUAL[0])).all()
    assert sorted((r.revision, r.accepted_raw) for r in rows) == [
        (1, ANNUAL[3]),
        (2, corrected[3]),
    ]
    assert {r.run_id for r in rows} == {first.id, third.id}
    with pytest.raises(DBAPIError, match="frozen"):
        db.execute(update(SecFiling).values(form="10-Q"))
    db.rollback()
    for run in (first, third):
        assert service.replay(db, archive, BarStore(get_settings().data_dir), run.id)


def _broken() -> Iterator[Any]:
    answers = _edgar(ANNUAL)
    main = answers[MAIN]
    yield []
    yield main | {"cik": "9999999902"}
    yield main | {"filings": {}}
    yield main | {"filings": main["filings"] | {"files": [{"name": "../../passwd"}]}}
    yield main | {"filings": main["filings"] | {"files": [{"name": OLDER_NAME[:-5] + "2.json"}]}}
    short = main["filings"]["recent"] | {"form": []}
    yield main | {"filings": {"recent": short, "files": []}}
    for wrong in (("x", *ANNUAL[1:]), (ANNUAL[0], "15/03/2022", *ANNUAL[2:])):
        yield main | {"filings": {"recent": _columns(wrong), "files": []}}


@pytest.mark.parametrize("answer", list(_broken()))
def test_unrecognised_answers_save_nothing(
    db: Session, archive: RawArchive, answer: object
) -> None:
    with pytest.raises(IngestionError, match="INVALID_ANSWER"):
        service.run(db, archive, Server({MAIN: answer}), service.sec_job(CIK))
    assert db.scalars(select(SecFiling)).all() == []
    [run] = db.scalars(select(IngestionRun)).all()
    assert (run.status, run.resumable) == ("failed", False)


def test_filings_as_of_a_moment(
    db: Session,
    archive: RawArchive,
    make_user: Callable[..., User],
    login_as: Callable[[str], TestClient],
) -> None:
    make_user("ana@example.com")
    browser = login_as("ana@example.com")
    url = f"/api/v1/sec/issuers/{CIK}/filings"

    def ask(as_of: datetime, **params: Any) -> Any:
        return browser.get(url, params={"as_of": as_of.isoformat(), **params})

    missing = ask(_utc(2023, 1, 1))
    assert (missing.status_code, missing.json()["error"]["code"]) == (404, "NOT_INGESTED")
    service.run(db, archive, Server(_edgar(NIGHT, ANNUAL)), service.sec_job(CIK))

    assert ask(_utc(2022, 3, 16, 0, 0)).json()["total"] == 1
    known = ask(_utc(2022, 3, 16, 0, 1)).json()
    assert [f["form"] for f in known["items"]] == ["10-K", "S-1"]
    annual = known["items"][0]
    folder = "https://www.sec.gov/Archives/edgar/data/9999999901/999999990122000002/"
    assert annual["document_url"] == folder + "demo-10k.htm"
    assert annual["index_url"] == folder + "9999999901-22-000002-index.htm"
    assert annual["accepted_raw"] == ANNUAL[3]
    assert "tardía" in known["timing"]
    # Names and tickers in EDGAR are today's: showing them would tell the future.
    assert "Demo Nombre Actual" not in str(known)
    [company] = browser.get("/api/v1/sec/issuers").json()
    assert company["cik"] == CIK
    assert (company["name_today"], company["former_names"]) == (
        "Demo Nombre Actual",
        "Demo Nombre Anterior",
    )

    assert ask(_utc(2022, 5, 2, 9, 59)).json()["total"] == 2
    night = ask(_utc(2022, 5, 2, 10), form="8-K").json()
    assert night["total"] == 1
    assert night["items"][0]["document_url"] is None  # the name was not a plain file


@pytest.mark.parametrize("form", ["DRS", "DRS/A", "DRSLTR", "CORRESP", "UPLOAD"])
def test_what_was_released_later_is_saved_but_never_served(
    db: Session, archive: RawArchive, form: str
) -> None:
    """EDGAR dates a confidential draft on the day it was sent, not when it became public."""
    secret = ("9999999901-22-000009", *ANNUAL[1:4], form, "", "draft.htm")
    run = service.run(db, archive, Server(_edgar(ANNUAL, secret)), service.sec_job(CIK))
    assert run.stats["filings"] == 3
    total, rows = service.filings(db, CIK, _utc(2030, 1, 1), None, 50, 0)
    assert (total, {r.form for r in rows}) == (2, {"10-K", "S-1"})
    assert service.filings(db, CIK, _utc(2030, 1, 1), form, 50, 0) == (0, [])


# --- Configuration and console -------------------------------------------------------------


def test_only_administrators_see_sources_and_runs(
    db: Session,
    archive: RawArchive,
    store: BarStore,
    make_user: Callable[..., User],
    login_as: Callable[[str], TestClient],
    override_settings: Callable[..., Settings],
) -> None:
    make_user("ana@example.com")
    make_user("root@example.com", Role.ADMIN)
    run = service.run(db, archive, Server(), service.simulated_job(store))
    learner, admin = login_as("ana@example.com"), login_as("root@example.com")
    for path in ("data-sources", "ingestions"):
        assert learner.get(f"/api/v1/admin/{path}").status_code == 403
    [shown] = admin.get("/api/v1/admin/ingestions").json()
    assert (shown["id"], shown["answers"], shown["status"]) == (str(run.id), 17, "succeeded")

    def states() -> dict[str, str]:
        answer = admin.get("/api/v1/admin/data-sources")
        assert "contacto@example.com" not in answer.text
        return {card["id"]: card["state"] for card in answer.json()}

    override_settings(sec_contact="")
    assert states() == {
        "synthetic-feed": "ready",
        "sec-edgar": "needs_setup",
        "sharadar": "not_connected",
    }
    override_settings(sec_contact="contacto@example.com")
    assert states()["sec-edgar"] == "ready"


def test_the_contact_cannot_smuggle_headers() -> None:
    url = get_settings().database_url
    assert Settings(database_url=url, sec_contact="Ana Demo ana@example.com").sec_contact
    for wrong in ("ana", "ana@example.com\r\nX-Other: 1", "Añá a@example.com", "a@b@c"):
        with pytest.raises(ValidationError):
            Settings(database_url=url, sec_contact=wrong)


def test_console_journey(
    db: Session, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "sec_contact", "")
    with pytest.raises(SystemExit, match="SCL_SEC_CONTACT"):
        cli.main(["ingest", "--source", "sec-edgar", "--cik", "320193"])
    with pytest.raises(SystemExit, match="--cik"):
        cli.main(["ingest", "--source", "sec-edgar"])
    assert db.scalars(select(IngestionRun)).all() == []
    cli.main(["ingest", "--source", "synthetic-feed"])
    assert "SINTÉTICO/DEMO" in capsys.readouterr().out
    run = db.scalars(select(IngestionRun)).one()
    cli.main(["replay", "--run", str(run.id)])
    cli.main(["ingestions"])
    shown = capsys.readouterr().out
    assert "idéntico" in shown
    assert "Sharadar (plan personal): evaluada, sin conectar" in shown
