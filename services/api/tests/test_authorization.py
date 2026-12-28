"""Two real users: neither can enumerate, read, change or delete the other's private data."""

import uuid
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity.models import Role, User

SAMPLES = {
    "{session_id}": str(uuid.uuid4()),
    "{snapshot_id}": str(uuid.uuid4()),
    "{instrument_id}": str(uuid.uuid4()),
    "{item_id}": str(uuid.uuid4()),
    "{number}": "1",
    "{cik}": "9999999901",
    "{day}": "2022-03-15",
    "{run_id}": str(uuid.uuid4()),
    "{case_id}": str(uuid.uuid4()),
    "{strategy_id}": str(uuid.uuid4()),
    "{module_code}": "A01",
    "{slug}": "que-es-una-accion",
    "{attempt_id}": str(uuid.uuid4()),
    "{source_id}": "sec-risk",
}

MakeUser = Callable[..., User]
LoginAs = Callable[[str], TestClient]

ONBOARDING = "/api/v1/me/onboarding"
PUBLIC = {
    ("get", "/health"),
    ("get", "/health/ready"),
    ("get", "/api/v1/meta"),
    ("post", "/api/v1/auth/login"),
    ("post", "/api/v1/auth/register"),
    ("post", "/api/v1/auth/logout"),
}


def test_every_non_public_endpoint_requires_a_session(client: TestClient) -> None:
    checked = 0
    for path, operations in app.openapi()["paths"].items():
        for method in operations:
            if (method, path) in PUBLIC:
                continue
            url = path
            for name, value in SAMPLES.items():
                url = url.replace(name, value)
            assert "{" not in url, f"add a sample value for {path}"
            assert client.request(method, url).status_code == 401, f"{method} {path}"
            checked += 1
    assert checked >= 20


def test_admin_changes_leave_a_trace_with_who_made_them(
    make_user: MakeUser, login_as: LoginAs, caplog: pytest.LogCaptureFixture
) -> None:
    admin = make_user("admin@example.com", Role.ADMIN)
    browser = login_as("admin@example.com")
    browser.get("/api/v1/admin/content")
    browser.delete(f"/api/v1/admin/content/{uuid.uuid4()}/draft")
    [record] = [r for r in caplog.records if r.getMessage() == "restricted_change"]
    assert record.__dict__["user_id"] == admin.id
    assert record.__dict__["path"].endswith("/draft")


def test_onboarding_is_isolated(make_user: MakeUser, login_as: LoginAs) -> None:
    make_user("a@example.com")
    make_user("b@example.com")
    a, b = login_as("a@example.com"), login_as("b@example.com")
    b.put(ONBOARDING, json={"experience_level": "advanced", "risk_acknowledged": True})

    assert a.get(ONBOARDING).json()["completed"] is False
    a.put(ONBOARDING, json={"experience_level": "none", "risk_acknowledged": True})
    assert b.get(ONBOARDING).json()["experience_level"] == "advanced"


def test_sessions_are_isolated(make_user: MakeUser, login_as: LoginAs) -> None:
    make_user("a@example.com")
    make_user("b@example.com")
    a, b = login_as("a@example.com"), login_as("b@example.com")
    b_session = b.get("/api/v1/me/sessions").json()[0]["id"]

    assert b_session not in a.get("/api/v1/me/sessions").text
    foreign = a.delete(f"/api/v1/me/sessions/{b_session}")
    missing = a.delete(f"/api/v1/me/sessions/{uuid.uuid4()}")
    assert foreign.status_code == missing.status_code == 404
    assert foreign.json()["error"]["message"] == missing.json()["error"]["message"]
    assert b.get("/api/v1/me").status_code == 200


def test_user_can_close_own_other_session(make_user: MakeUser, login_as: LoginAs) -> None:
    make_user("a@example.com")
    laptop, phone = login_as("a@example.com"), login_as("a@example.com")
    sessions = laptop.get("/api/v1/me/sessions").json()
    assert [s["current"] for s in sessions].count(True) == 1
    other = next(s["id"] for s in sessions if not s["current"])
    assert laptop.delete(f"/api/v1/me/sessions/{other}").status_code == 204
    assert phone.get("/api/v1/me").status_code == 401
    assert laptop.get("/api/v1/me").status_code == 200


@pytest.mark.parametrize("role", [Role.LEARNER, Role.RESEARCHER])
def test_admin_endpoints_reject_other_roles(
    make_user: MakeUser, login_as: LoginAs, role: Role
) -> None:
    make_user("a@example.com", role)
    browser = login_as("a@example.com")
    checked = 0
    for path, operations in app.openapi()["paths"].items():
        if not path.startswith("/api/v1/admin/"):
            continue
        for name, value in SAMPLES.items():
            path = path.replace(name, value)
        for method in operations:
            response = browser.request(method, path)
            assert response.status_code == 403, f"{method} {path}"
            assert set(response.json()) == {"error"}
            checked += 1
    assert checked >= 11


def test_admin_sees_accounts_but_no_private_data(make_user: MakeUser, login_as: LoginAs) -> None:
    make_user("admin@example.com", Role.ADMIN)
    make_user("b@example.com")
    login_as("b@example.com").put(
        ONBOARDING, json={"experience_level": "advanced", "risk_acknowledged": True}
    )
    page = login_as("admin@example.com").get("/api/v1/admin/users?limit=1&offset=1").json()
    assert page["total"] == 2
    assert [u["email"] for u in page["items"]] == ["b@example.com"]
    assert set(page["items"][0]) == {"id", "email", "role", "status", "created_at"}
