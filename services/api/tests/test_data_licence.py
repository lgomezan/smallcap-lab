"""Prices with a personal licence: only its holder sees them, whatever the way in."""

from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import cli
from app.modules.identity.models import Role, User
from app.modules.market import synthetic
from app.modules.market.bars import BarStore
from app.modules.market.models import DatasetSnapshot, DataSource
from tests.backtesting import URL, Json, ask, get, rules, save, started, work

AS_OF = "2022-03-15T21:00:00Z"
LoginAs = Callable[[str], TestClient]
MakeUser = Callable[..., User]


@pytest.fixture
def licensed(db: Session, snapshot: DatasetSnapshot) -> Iterator[DatasetSnapshot]:
    """The synthetic data, as if they had been bought by one person."""
    source = db.get_one(DataSource, synthetic.MARKET.id)
    source.synthetic = source.redistribution_allowed = False
    db.commit()
    try:
        yield snapshot
    finally:
        db.rollback()
        source.synthetic = source.redistribution_allowed = True
        db.commit()


@pytest.fixture
def friend(make_user: MakeUser, login_as: LoginAs) -> TestClient:
    make_user("beto@example.com")
    return login_as("beto@example.com")


def console(*words: str) -> None:
    cli.main(["license-data", "--source", synthetic.MARKET.id, *words])


def ways_in(snapshot: DatasetSnapshot, company: str) -> list[str]:
    asked = f"snapshot_id={snapshot.id}&as_of={AS_OF}"
    one = f"/api/v1/market/instruments/{company}"
    return [
        f"/api/v1/datasets/{snapshot.id}/quality",
        f"/api/v1/market/instruments?{asked}",
        f"{one}?{asked}",
        f"{one}/bars?{asked}",
        f"{one}/timeline?{asked}",
    ]


def screen(snapshot: DatasetSnapshot) -> Json:
    definition = {
        "instrument_types": ["common_stock"],
        "exchanges": ["NASDAQ"],
        "criteria": [{"field": "price", "minimum": "1"}],
    }
    return {"snapshot_id": str(snapshot.id), "as_of": AS_OF, "definition": definition}


def test_only_the_holder_sees_the_data(
    ana: TestClient,
    friend: TestClient,
    make_user: MakeUser,
    login_as: LoginAs,
    licensed: DatasetSnapshot,
) -> None:
    make_user("admin@example.com", Role.ADMIN)
    admin = login_as("admin@example.com")
    everybody = (ana, friend, admin)
    assert [get(b, "/api/v1/datasets") for b in everybody] == [[], [], []], "nobody by default"

    console("--email", "Ana@example.com")
    assert [d["snapshot_id"] for d in get(ana, "/api/v1/datasets")] == [str(licensed.id)]
    listed = f"/api/v1/market/instruments?snapshot_id={licensed.id}&as_of={AS_OF}"
    company = get(ana, listed)["items"][0]["id"]
    case = {
        "title": "Demo",
        "snapshot_id": str(licensed.id),
        "instrument_id": company,
        "as_of": AS_OF,
    }
    for url in ways_in(licensed, company):
        assert ana.get(url).status_code == 200, url
        for other in (friend, admin):  # being an administrator changes nothing
            assert other.get(url).status_code == 404, url
    assert ana.post("/api/v1/screeners/preview", json=screen(licensed)).status_code == 200
    assert ana.post("/api/v1/research/cases", json=case).status_code == 201
    for other in (friend, admin):
        assert get(other, "/api/v1/datasets") == []
        assert other.post("/api/v1/screeners/preview", json=screen(licensed)).status_code == 404
        assert other.post("/api/v1/research/cases", json=case).status_code == 404
        saved = save(other, rules(licensed))
        assert ask(other, saved).json()["error"]["code"] == "CANNOT_SIMULATE"
        lab = get(other, f"{URL}/robustness?strategy_id={saved}&version=1")
        assert lab["verdict"]["level"] == "closed"


def test_ending_the_licence_closes_what_came_out_of_it(
    ana: TestClient, store: BarStore, licensed: DatasetSnapshot
) -> None:
    console("--email", "ana@example.com")
    strategy = save(ana, rules(licensed))
    done, waiting = started(ana, strategy), started(ana, strategy, "stress")
    work(store)
    assert get(ana, done)["report"] is not None
    console("--end")
    assert get(ana, "/api/v1/datasets") == []
    assert get(ana, done)["report"] is None
    assert ana.get(f"{done}/trades").status_code == 409
    work(store)
    assert get(ana, waiting)["status"] == "failed", "the worker asks again"


def test_there_is_one_holder_and_only_where_it_is_needed(
    db: Session, ana: TestClient, friend: TestClient, licensed: DatasetSnapshot
) -> None:
    console("--email", "ana@example.com")
    with pytest.raises(SystemExit, match="ya tiene titular"):
        console("--email", "beto@example.com")
    with pytest.raises(SystemExit, match="no existe ninguna cuenta"):
        console("--email", "nadie@example.com")
    console("--end")
    with pytest.raises(SystemExit, match="no tiene titular"):
        console("--end")
    with pytest.raises(SystemExit, match="No hay datos"):
        cli.main(["license-data", "--source", "otra", "--email", "ana@example.com"])


def test_synthetic_data_need_no_licence(
    ana: TestClient, friend: TestClient, snapshot: DatasetSnapshot
) -> None:
    assert get(ana, "/api/v1/datasets") == get(friend, "/api/v1/datasets") != []
    with pytest.raises(SystemExit, match="cualquier cuenta"):
        console("--email", "ana@example.com")
