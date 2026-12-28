"""Password, export and deletion: only with the password, only one's own, and complete."""

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.base import Base
from app.main import app
from app.modules.content.models import ContentVersion
from app.modules.content.seed import seed
from app.modules.identity.models import Role, User
from tests.conftest import CSRF, PASSWORD

MakeUser = Callable[..., User]
LoginAs = Callable[[str], TestClient]
NEW = "otra-clave-bien-larga"
DELETION = "/api/v1/me/deletion"


def change(browser: TestClient, current: str, new: str) -> Any:
    return browser.put(
        "/api/v1/me/password", json={"current_password": current, "new_password": new}
    )


def use_everything(browser: TestClient) -> None:
    browser.put(
        "/api/v1/me/onboarding", json={"experience_level": "none", "risk_acknowledged": True}
    )
    browser.put("/api/v1/me/lessons/que-es-una-accion/progress", json={"status": "completed"})
    quiz = browser.get("/api/v1/quizzes/A01").json()
    answers = [0] * len(quiz["questions"])
    sent = browser.post(
        "/api/v1/quizzes/A01/attempts", json={"version": quiz["version"], "answers": answers}
    )
    assert sent.status_code == 201
    asked = browser.post("/api/v1/mentor/chat", json={"question": "¿Qué es el float?"})
    assert asked.status_code == 201


def test_changing_the_password_closes_every_other_session(
    make_user: MakeUser, login_as: LoginAs
) -> None:
    make_user("ana@example.com")
    here, stolen = login_as("ana@example.com"), login_as("ana@example.com")
    old_cookie = here.cookies["scl_session"]
    assert change(here, PASSWORD, NEW).status_code == 200
    assert here.cookies["scl_session"] != old_cookie
    assert here.get("/api/v1/me").status_code == 200
    assert stolen.get("/api/v1/me").status_code == 401
    credentials = {"email": "ana@example.com", "password": PASSWORD}
    assert here.post("/api/v1/auth/login", json=credentials).status_code == 401
    credentials["password"] = NEW
    assert here.post("/api/v1/auth/login", json=credentials).status_code == 200


@pytest.mark.parametrize(
    ("current", "new", "status", "code"),
    [
        ("no-es-esta-clave", NEW, 403, "WRONG_PASSWORD"),
        (PASSWORD, "corta", 422, "VALIDATION_ERROR"),
        (PASSWORD, "aaaaaaaaaaaaaa", 422, "WEAK_PASSWORD"),
    ],
)
def test_rejected_password_change_changes_nothing(
    make_user: MakeUser, login_as: LoginAs, current: str, new: str, status: int, code: str
) -> None:
    make_user("ana@example.com")
    browser = login_as("ana@example.com")
    response = change(browser, current, new)
    assert (response.status_code, response.json()["error"]["code"]) == (status, code)
    assert browser.get("/api/v1/me").status_code == 200
    login_as("ana@example.com")


def test_guessing_the_password_from_an_open_session_is_limited(
    make_user: MakeUser, login_as: LoginAs, override_settings: Callable[..., Settings]
) -> None:
    make_user("ana@example.com")
    browser = login_as("ana@example.com")
    override_settings(auth_max_attempts_per_email=2)
    codes = [change(browser, "no-es-esta-clave", NEW).status_code for _ in range(2)]
    codes.append(browser.post(DELETION, json={"password": PASSWORD}).status_code)
    assert codes == [403, 403, 429]
    assert browser.get("/api/v1/me").status_code == 200


def test_export_has_everything_of_mine_and_nothing_of_others(
    db: Session, make_user: MakeUser, login_as: LoginAs
) -> None:
    seed(db)
    make_user("ana@example.com")
    make_user("bruno@example.com")
    ana, bruno = login_as("ana@example.com"), login_as("bruno@example.com")
    use_everything(ana)

    mine = ana.get("/api/v1/me/export").json()
    assert "SINTÉTICO/DEMO" in mine["notice"]
    assert mine["account"]["email"] == "ana@example.com"
    assert mine["onboarding"]["experience_level"] == "none"
    assert [(x["slug"], x["status"]) for x in mine["lessons"]] == [
        ("que-es-una-accion", "completed")
    ]
    assert len(mine["quiz_attempts"][0]["answers"]) == 6
    assert mine["mentor_exchanges"][0]["question"] == "¿Qué es el float?"

    response = bruno.get("/api/v1/me/export")
    theirs = response.json()
    assert theirs["lessons"] == theirs["quiz_attempts"] == theirs["mentor_exchanges"] == []
    assert "ana@example.com" not in response.text
    for secret in ("password", "token_hash", "argon2"):
        assert secret not in response.text


def test_deleting_the_account_leaves_no_trace_of_the_person(
    db: Session, make_user: MakeUser, login_as: LoginAs
) -> None:
    seed(db)
    ana_id = make_user("ana@example.com").id
    make_user("bruno@example.com")
    ana, phone, bruno = (login_as(f"{n}@example.com") for n in ("ana", "ana", "bruno"))
    use_everything(ana)
    use_everything(bruno)

    assert ana.post(DELETION, json={"password": "no-es-esta-clave"}).status_code == 403
    assert ana.post(DELETION, json={"password": PASSWORD}).status_code == 204
    assert phone.get("/api/v1/me").status_code == 401
    # Any future table with personal data is checked too.
    for table in Base.metadata.sorted_tables:
        content = "\n".join(str(tuple(row)) for row in db.execute(select(table)))
        assert str(ana_id) not in content, table.name
        assert "ana@example.com" not in content, table.name
    assert len(bruno.get("/api/v1/me/export").json()["quiz_attempts"]) == 1


def test_the_last_admin_cannot_leave_and_content_survives_an_editor(
    db: Session, make_user: MakeUser, login_as: LoginAs
) -> None:
    seed(db)
    make_user("uno@example.com", Role.ADMIN)
    one = login_as("uno@example.com")
    alone = one.post(DELETION, json={"password": PASSWORD})
    assert (alone.status_code, alone.json()["error"]["code"]) == (409, "LAST_ADMIN")

    item = one.get("/api/v1/admin/content").json()[0]
    url = f"/api/v1/admin/content/{item['id']}"
    content = one.get(url).json()["latest"]["content"]
    assert one.put(f"{url}/draft", json={"content": content}).status_code == 200
    versions = db.scalar(select(func.count()).select_from(ContentVersion))
    make_user("dos@example.com", Role.ADMIN)
    assert one.post(DELETION, json={"password": PASSWORD}).status_code == 204
    db.expire_all()
    assert db.scalar(select(func.count()).select_from(ContentVersion)) == versions
    assert login_as("dos@example.com").get(url).json()["latest"]["number"] == 2


# --- Hostile input ---------------------------------------------------------------------------


def _sample(schema: Any, components: Any, value: Any) -> Any:
    """A body with the right shape and `value` wherever its type fits."""
    if "$ref" in schema:
        schema = components[schema["$ref"].split("/")[-1]]
    if options := schema.get("anyOf") or schema.get("oneOf"):
        return _sample(options[0], components, value)
    if "const" in schema or "enum" in schema:
        return schema["const"] if "const" in schema else schema["enum"][0]
    match schema.get("type"):
        case "object":
            fields = schema.get("properties", {})
            return {k: _sample(v, components, value) for k, v in fields.items()}
        case "array":
            return [_sample(schema["items"], components, value)]
        case "integer":
            return value if isinstance(value, int) else 1
        case "string":
            return value if isinstance(value, str) else "texto"
    return value


HOSTILE = ["a\x00bcd", "", "%_'; DROP TABLE users;--", "𝕏" * 600, 10**30, -1, None]


def test_no_endpoint_breaks_with_hostile_input(
    db: Session, make_user: MakeUser, login_as: LoginAs
) -> None:
    seed(db)
    make_user("admin@example.com", Role.ADMIN)
    browser = TestClient(app, headers=CSRF, raise_server_exceptions=False)
    browser.cookies = login_as("admin@example.com").cookies
    item = browser.get("/api/v1/admin/content").json()[0]["id"]
    samples = {
        "session_id": item,
        "snapshot_id": item,
        "instrument_id": item,
        "item_id": item,
        "attempt_id": item,
        "module_code": "A01",
        "slug": "que-es-una-accion",
        "source_id": "sec-risk",
        "cik": "9999999901",
        "day": "2022-03-15",
        "run_id": str(uuid.uuid4()),
        "case_id": str(uuid.uuid4()),
        "strategy_id": str(uuid.uuid4()),
    }
    spec = app.openapi()
    checked = 0
    for path, operations in spec["paths"].items():
        for method, operation in operations.items():
            if path.endswith("/logout"):
                continue
            for value in HOSTILE:
                number = value if isinstance(value, int) else 1
                url = path.format(**samples, number=number)
                query: Any = {
                    p["name"]: value for p in operation.get("parameters", []) if p["in"] == "query"
                }
                body = None
                if "requestBody" in operation:
                    schema = operation["requestBody"]["content"]["application/json"]["schema"]
                    body = _sample(schema, spec["components"]["schemas"], value)
                response = browser.request(method, url, params=query, json=body)
                assert response.status_code < 500, f"{method} {path} with {value!r:.20}"
                checked += 1
    assert checked > 200


def test_values_that_the_database_cannot_store_are_a_422(
    db: Session, make_user: MakeUser, login_as: LoginAs
) -> None:
    seed(db)
    make_user("admin@example.com", Role.ADMIN)
    browser = login_as("admin@example.com")
    question = browser.post("/api/v1/mentor/chat", json={"question": "¿Qué es el float?\x00"})
    assert (question.status_code, question.json()["error"]["code"]) == (422, "VALIDATION_ERROR")
    item = browser.get("/api/v1/admin/content").json()[0]["id"]
    url = f"/api/v1/admin/content/{item}"
    content = browser.get(url).json()["latest"]["content"] | {"summary": "nulo \x00 dentro"}
    assert browser.put(f"{url}/draft", json={"content": content}).status_code == 422
    assert browser.get(f"{url}/versions/{10**30}").status_code in (404, 422)
    assert browser.get("/api/v1/me").status_code == 200


def test_malformed_and_oversized_bodies(client: TestClient) -> None:
    url = "/api/v1/auth/login"
    for body in (b"\xff\xfe{", b"[" * 100_000, b'{"email":"a@example.com","password":"\\ud800"}'):
        assert client.post(url, content=body).status_code in (400, 401, 422)
    large = client.post(url, content=b" " * 1_000_001)
    assert (large.status_code, large.json()["error"]["code"]) == (413, "TOO_LARGE")
    # Without a declared length, too.
    chunks = client.post(url, content=(b" " * 100_000 for _ in range(12)))
    assert chunks.status_code == 413
