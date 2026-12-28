import io
import json
import logging

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import Engine, create_engine, inspect
from sqlalchemy.orm import Session

from alembic import command
from app import cli
from app.core.config import Settings
from app.core.logging import JsonFormatter
from app.db.session import get_db
from app.db.throwaway import recreate
from app.main import app
from app.modules.identity import service
from tests.conftest import CSRF, PASSWORD, alembic_config


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.json() == {"status": "ok"}
    assert response.headers["x-request-id"]
    assert client.get("/health/ready").status_code == 200


def test_database_down_is_a_clear_503() -> None:
    dead = create_engine(
        "postgresql+psycopg://nobody:x@127.0.0.1:1/none", connect_args={"connect_timeout": 1}
    )
    app.dependency_overrides[get_db] = lambda: Session(dead)
    try:
        client = TestClient(app, headers=CSRF)
        assert client.get("/health").status_code == 200
        response = client.get("/health/ready")
    finally:
        app.dependency_overrides.pop(get_db)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "DATABASE_UNAVAILABLE"


def test_unknown_route_uses_the_error_envelope(client: TestClient) -> None:
    response = client.get("/api/v1/nope")
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "NOT_FOUND"
    assert error["request_id"] == response.headers["x-request-id"]


def test_unexpected_error_hides_details(client: TestClient) -> None:
    def boom() -> None:
        raise RuntimeError("detalle interno")

    app.dependency_overrides[get_db] = boom
    try:
        response = client.get("/health/ready")
    finally:
        app.dependency_overrides.pop(get_db)
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "detalle interno" not in response.text


def test_migrations_match_models_and_are_reversible(engine: Engine) -> None:
    config = alembic_config()
    command.check(config)
    engine.dispose()
    command.downgrade(config, "base")
    assert set(inspect(engine).get_table_names()) == {"alembic_version"}
    command.upgrade(config, "head")
    assert {"users", "user_sessions", "learner_profiles"} <= set(inspect(engine).get_table_names())


def test_production_refuses_insecure_configuration() -> None:
    url = "postgresql+psycopg://u:p@db/x"
    with pytest.raises(ValidationError, match="SCL_COOKIE_SECURE"):
        Settings(env="production", database_url=url, cookie_secure=False)
    with pytest.raises(ValidationError, match="SCL_WEB_ORIGINS"):
        Settings(
            env="production", database_url=url, cookie_secure=True, web_origins="http://x.example"
        )
    good = Settings(
        env="production", database_url=url, cookie_secure=True, web_origins="https://x.example"
    )
    assert good.session_cookie_name == "__Host-scl_session"


def test_logs_drop_unlisted_fields() -> None:
    record = logging.LogRecord("scl", logging.INFO, "", 0, "event", None, None)
    record.__dict__.update(password="secreto", status=200)
    entry = json.loads(JsonFormatter().format(record))
    assert entry["status"] == 200
    assert "secreto" not in json.dumps(entry)


def test_cli_creates_admin_and_resets_password(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    args = ["--email", "Jefa@example.com", "--password-stdin"]
    login = "/api/v1/auth/login"
    monkeypatch.setattr("sys.stdin", io.StringIO(PASSWORD + "\n"))
    cli.main(["create-user", "--role", "admin", *args])
    user = service.get_user_by_email(db, "jefa@example.com")
    assert user is not None
    assert user.role == "admin"
    assert client.post(login, json={"email": user.email, "password": PASSWORD}).status_code == 200

    monkeypatch.setattr("sys.stdin", io.StringIO("otra-clave-bien-larga\n"))
    cli.main(["reset-password", *args])
    assert client.get("/api/v1/me").status_code == 401  # old session closed
    assert client.post(login, json={"email": user.email, "password": PASSWORD}).status_code == 401

    monkeypatch.setattr("sys.stdin", io.StringIO("corta\n"))
    with pytest.raises(SystemExit, match="12"):
        cli.main(["reset-password", *args])


def test_only_throwaway_databases_can_be_recreated() -> None:
    with pytest.raises(ValueError, match="_test"):
        recreate("postgresql+psycopg://u:p@127.0.0.1:1/smallcaplab")
