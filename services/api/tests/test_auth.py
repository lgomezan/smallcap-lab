from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import Settings
from app.core.security import sha256_hex
from app.modules.identity import service
from app.modules.identity.models import AuthAttempt, User, UserSession, UserStatus
from tests.conftest import PASSWORD

LOGIN = "/api/v1/auth/login"
REGISTER = "/api/v1/auth/register"
MakeUser = Callable[..., User]
LoginAs = Callable[[str], TestClient]
Override = Callable[..., Settings]


def code(response: object) -> str:
    return str(response.json()["error"]["code"])  # type: ignore[attr-defined]


def test_login_me_logout(client: TestClient, make_user: MakeUser) -> None:
    make_user("ana@example.com")
    response = client.post(LOGIN, json={"email": " ANA@example.com ", "password": PASSWORD})
    assert response.status_code == 200
    assert response.json()["email"] == "ana@example.com"
    assert "password" not in response.text
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie

    assert client.get("/api/v1/me").status_code == 200
    token = client.cookies["scl_session"]
    assert client.post("/api/v1/auth/logout").status_code == 204
    # The token itself is revoked, not only removed from the browser.
    client.cookies.set("scl_session", token)
    assert client.get("/api/v1/me").status_code == 401


def test_password_and_token_are_stored_hashed(
    client: TestClient, make_user: MakeUser, db: Session
) -> None:
    user = make_user("ana@example.com")
    client.post(LOGIN, json={"email": "ana@example.com", "password": PASSWORD})
    assert user.password_hash.startswith("$argon2id$")
    token = client.cookies["scl_session"]
    assert db.scalar(select(UserSession.token_hash)) == sha256_hex(token) != token


def test_bad_credentials_are_indistinguishable(
    client: TestClient, make_user: MakeUser, db: Session
) -> None:
    make_user("ana@example.com")
    make_user("baja@example.com")
    db.execute(
        update(User).where(User.email == "baja@example.com").values(status=UserStatus.DISABLED)
    )
    db.commit()
    bodies = []
    for email, password in [
        ("ana@example.com", "incorrecta"),
        ("nadie@example.com", PASSWORD),
        ("baja@example.com", PASSWORD),
    ]:
        response = client.post(LOGIN, json={"email": email, "password": password})
        assert response.status_code == 401
        error = response.json()["error"]
        bodies.append((error["code"], error["message"]))
    assert len(set(bodies)) == 1


def test_disabling_a_user_kills_open_sessions(
    make_user: MakeUser, login_as: LoginAs, db: Session
) -> None:
    make_user("ana@example.com")
    ana = login_as("ana@example.com")
    db.execute(update(User).values(status=UserStatus.DISABLED.value))
    db.commit()
    assert ana.get("/api/v1/me").status_code == 401


@pytest.mark.parametrize("field", ["expires_at", "last_seen_at"])
def test_expired_or_idle_session_is_rejected(
    make_user: MakeUser, login_as: LoginAs, db: Session, field: str
) -> None:
    make_user("ana@example.com")
    ana = login_as("ana@example.com")
    db.execute(update(UserSession).values({field: datetime.now(UTC) - timedelta(days=4)}))
    db.commit()
    assert ana.get("/api/v1/me").status_code == 401


def test_logging_in_again_replaces_the_browser_session(
    make_user: MakeUser, login_as: LoginAs, db: Session
) -> None:
    make_user("ana@example.com")
    ana = login_as("ana@example.com")
    first = ana.cookies["scl_session"]
    ana.post(LOGIN, json={"email": "ana@example.com", "password": PASSWORD})
    assert ana.cookies["scl_session"] != first
    assert len(db.scalars(select(UserSession)).all()) == 1


def test_email_limit_blocks_even_the_right_password(
    client: TestClient, make_user: MakeUser, override_settings: Override
) -> None:
    override_settings(auth_max_attempts_per_email=3, auth_max_attempts_per_ip=100)
    make_user("ana@example.com")
    for _ in range(3):
        assert (
            client.post(LOGIN, json={"email": "ana@example.com", "password": "x"}).status_code
            == 401
        )
    response = client.post(LOGIN, json={"email": "ana@example.com", "password": PASSWORD})
    assert response.status_code == 429
    assert code(response) == "RATE_LIMITED"
    assert 0 < int(response.headers["retry-after"]) <= 15 * 60


def test_success_resets_the_email_limit(
    client: TestClient, make_user: MakeUser, override_settings: Override
) -> None:
    override_settings(auth_max_attempts_per_email=2, auth_max_attempts_per_ip=100)
    make_user("ana@example.com")
    for _ in range(3):
        client.post(LOGIN, json={"email": "ana@example.com", "password": "x"})
        response = client.post(LOGIN, json={"email": "ana@example.com", "password": PASSWORD})
        assert response.status_code == 200


def test_ip_limit_covers_many_emails(client: TestClient, override_settings: Override) -> None:
    override_settings(auth_max_attempts_per_ip=3)
    statuses = [
        client.post(LOGIN, json={"email": f"u{i}@example.com", "password": "x"}).status_code
        for i in range(5)
    ]
    assert statuses == [401, 401, 401, 429, 429]


def test_parallel_attempts_cannot_exceed_the_limit(
    client: TestClient, override_settings: Override
) -> None:
    override_settings(auth_max_attempts_per_email=3, auth_max_attempts_per_ip=100)

    def attempt(_: int) -> int:
        body = {"email": "ana@example.com", "password": "x"}
        return int(client.post(LOGIN, json=body).status_code)

    with ThreadPoolExecutor(8) as pool:
        statuses = list(pool.map(attempt, range(8)))
    assert statuses.count(401) <= 3
    assert set(statuses) <= {401, 429}


def test_many_sign_ins_at_once_wait_for_their_turn(
    client: TestClient, make_user: MakeUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each one needs 64 MB: thirty together stopped a server of 512 MB."""
    make_user("ana@example.com")
    body = {"email": "ana@example.com", "password": PASSWORD}
    monkeypatch.setattr(security, "MAX_WAIT_SECONDS", 0.01)
    with security._turn(), security._turn():
        busy = client.post(LOGIN, json=body)
        assert (busy.status_code, code(busy)) == (503, "BUSY")
        assert busy.headers["retry-after"]
    assert client.post(LOGIN, json=body).status_code == 200


def test_what_has_expired_is_deleted_without_waiting_for_anybody(
    make_user: MakeUser, login_as: LoginAs, db: Session, override_settings: Override
) -> None:
    settings = override_settings()
    now = datetime.now(UTC)
    make_user("ana@example.com")
    ana = login_as("ana@example.com")
    for field in ("expires_at", "last_seen_at"):
        old = login_as("ana@example.com")
        db.execute(
            update(UserSession)
            .where(UserSession.token_hash == sha256_hex(old.cookies["scl_session"]))
            .values({field: now - timedelta(days=4)})
        )
    db.query(AuthAttempt).delete()
    db.add(AuthAttempt(key_hash="a" * 64, created_at=now - timedelta(minutes=16)))
    db.add(AuthAttempt(key_hash="b" * 64, created_at=now))
    db.commit()
    service.forget_expired(db, settings)
    assert db.scalars(select(AuthAttempt.key_hash)).all() == ["b" * 64]
    assert len(db.scalars(select(UserSession)).all()) == 1
    assert ana.get("/api/v1/me").status_code == 200


def test_registration_is_off_by_default(client: TestClient, db: Session) -> None:
    assert client.get("/api/v1/meta").json()["registration_enabled"] is False
    response = client.post(REGISTER, json={"email": "ana@example.com", "password": PASSWORD})
    assert response.status_code == 403
    assert code(response) == "REGISTRATION_DISABLED"
    assert db.scalar(select(User)) is None


def test_registration_when_enabled(client: TestClient, override_settings: Override) -> None:
    override_settings(registration_enabled=True)
    body = {"email": "Ana@Example.com", "password": PASSWORD, "role": "admin"}
    response = client.post(REGISTER, json=body)
    assert response.status_code == 201
    assert response.json()["role"] == "learner"  # a role cannot be self-assigned
    assert client.get("/api/v1/me").json()["email"] == "ana@example.com"
    duplicate = client.post(REGISTER, json=body)
    assert duplicate.status_code == 409
    assert code(duplicate) == "EMAIL_ALREADY_REGISTERED"


@pytest.mark.parametrize(
    ("password", "expected"),
    [("corta", "VALIDATION_ERROR"), ("aaaaaaaaaaaaaa", "WEAK_PASSWORD")],
)
def test_weak_passwords_rejected_without_echo(
    client: TestClient, override_settings: Override, password: str, expected: str
) -> None:
    override_settings(registration_enabled=True)
    response = client.post(REGISTER, json={"email": "ana@example.com", "password": password})
    assert response.status_code == 422
    assert code(response) == expected
    assert password not in response.text


def test_csrf_defence(make_user: MakeUser, login_as: LoginAs) -> None:
    make_user("ana@example.com")
    ana = login_as("ana@example.com")
    logout = "/api/v1/auth/logout"
    foreign = ana.post(logout, headers={"Origin": "https://evil.example"})
    assert foreign.status_code == 403
    assert code(foreign) == "CSRF_REJECTED"
    assert ana.post(logout, headers={"X-SCL-Request": ""}).status_code == 403
    assert ana.get("/api/v1/me").status_code == 200  # still signed in
    assert ana.post(logout, headers={"Origin": "http://testserver"}).status_code == 204
