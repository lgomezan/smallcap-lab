"""Editorial content: who sees which version, and what the shipped Academy contains."""

import re
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.content.schemas import (
    LessonContent,
    PersonContent,
    PlatformContent,
    QuizContent,
    TermContent,
)
from app.modules.content.seed import ACADEMY, read_items, read_sources, seed
from app.modules.content.service import fold
from app.modules.identity.models import Role, User

MakeUser = Callable[..., User]
LoginAs = Callable[[str], TestClient]
ADMIN = "/api/v1/admin/content"
Json = dict[str, Any]


@pytest.fixture
def admin(make_user: MakeUser, login_as: LoginAs) -> TestClient:
    make_user("admin@example.com", Role.ADMIN)
    return login_as("admin@example.com")


@pytest.fixture
def learner(make_user: MakeUser, login_as: LoginAs) -> TestClient:
    make_user("ana@example.com")
    return login_as("ana@example.com")


@pytest.fixture
def source(admin: TestClient) -> str:
    body = {
        "title": "What is Risk?",
        "publisher": "Investor.gov",
        "url": "https://www.investor.gov/risk",
        "checked_on": "2026-12-28",
        "topic": "Riesgo",
    }
    assert admin.put("/api/v1/admin/sources/riesgo", json=body).status_code == 200
    return "riesgo"


def lesson(source: str, **changes: Any) -> Json:
    return {
        "kind": "lesson",
        "title": "Primera versión",
        "summary": "Resumen",
        "source_ids": [source],
        "minutes": 6,
        "objectives": ["Uno"],
        "body": "Texto",
        "example": "Ejemplo",
        "mistake": "Error",
        "exercise": "Ejercicio",
        "solution": "Solución",
        "takeaways": ["Idea"],
        **changes,
    }


def create(admin: TestClient, content: Json, slug: str = "leccion") -> Json:
    body = {"slug": slug, "module_code": "A01", "content": content}
    response = admin.post(ADMIN, json=body)
    assert response.status_code == 201, response.text
    created: Json = response.json()
    return created


def error(response: Any, status: int) -> Json:
    assert response.status_code == status, response.text
    detail: Json = response.json()["error"]
    return detail


def test_learner_only_sees_the_published_version(
    admin: TestClient, learner: TestClient, source: str
) -> None:
    url = "/api/v1/lessons/leccion"
    item = f"{ADMIN}/{create(admin, lesson(source))['id']}"

    # A new draft is invisible everywhere.
    error(learner.get(url), 404)
    error(learner.get("/api/v1/courses/A01"), 404)
    assert learner.get("/api/v1/academy/modules").json()["published_modules"] == 0

    assert admin.post(f"{item}/publish", json={"version": 1}).status_code == 200
    first = learner.get(url).json()
    assert (first["version"], first["content"]["title"]) == (1, "Primera versión")
    assert [s["id"] for s in first["sources"]] == [source]
    assert [x["slug"] for x in learner.get("/api/v1/courses/A01").json()["lessons"]] == ["leccion"]

    # Editing opens version 2 and leaves what learners read untouched.
    edited = admin.put(f"{item}/draft", json={"content": lesson(source, title="Segunda")}).json()
    assert (edited["published_version"], edited["draft_version"]) == (1, 2)
    assert learner.get(url).json() == first

    admin.post(f"{item}/publish", json={"version": 2})
    assert learner.get(url).json()["content"]["title"] == "Segunda"

    # Version 1 is kept exactly as it was published.
    old = admin.get(f"{item}/versions/1").json()
    assert (old["state"], old["content"]["title"]) == ("retired", "Primera versión")

    admin.post(f"{item}/unpublish", json={"version": 2})
    error(learner.get(url), 404)


def test_incomplete_content_cannot_be_published(admin: TestClient, source: str) -> None:
    created = create(admin, lesson(source, source_ids=[], solution=""))
    assert created["latest"]["missing"] == ["source_ids", "solution"]
    detail = error(admin.post(f"{ADMIN}/{created['id']}/publish", json={"version": 1}), 422)
    assert detail["code"] == "CONTENT_INCOMPLETE"
    assert [f["field"] for f in detail["fields"]] == ["source_ids", "solution"]


def test_stale_editor_cannot_publish_or_unpublish(admin: TestClient, source: str) -> None:
    item = f"{ADMIN}/{create(admin, lesson(source))['id']}"
    assert error(admin.post(f"{item}/publish", json={"version": 9}), 409)["code"] == (
        "VERSION_CHANGED"
    )
    admin.post(f"{item}/publish", json={"version": 1})
    error(admin.post(f"{item}/publish", json={"version": 1}), 409)
    error(admin.post(f"{item}/unpublish", json={"version": 9}), 409)


def test_discarding_a_draft_never_touches_the_published_version(
    admin: TestClient, learner: TestClient, source: str
) -> None:
    item = f"{ADMIN}/{create(admin, lesson(source))['id']}"
    admin.post(f"{item}/publish", json={"version": 1})
    error(admin.delete(f"{item}/draft"), 409)
    admin.put(f"{item}/draft", json={"content": lesson(source, title="Descartable")})
    assert admin.delete(f"{item}/draft").status_code == 204
    assert admin.get(item).json()["draft_version"] is None
    assert learner.get("/api/v1/lessons/leccion").status_code == 200

    # An item that was never published disappears with its only draft.
    other = f"{ADMIN}/{create(admin, lesson(source), 'otra')['id']}"
    assert admin.delete(f"{other}/draft").status_code == 204
    error(admin.get(other), 404)


def test_invalid_content_is_rejected(admin: TestClient, source: str) -> None:
    def post(content: Json, slug: str = "x", module: str | None = "A01") -> Any:
        return admin.post(ADMIN, json={"slug": slug, "module_code": module, "content": content})

    assert error(post(lesson("inventada")), 422)["code"] == "UNKNOWN_SOURCE"
    assert error(post(lesson(source), module=None), 422)["code"] == "MODULE_MISMATCH"
    error(post(lesson(source), module="A13"), 422)
    error(post(lesson(source), slug="Con Espacios"), 422)
    error(post(lesson(source, figure="<script>")), 422)
    person = {"kind": "person", "title": "X"}
    error(post({**person, "official_url": "javascript:alert(1)"}, module=None), 422)
    assert (
        error(post({**person, "lesson_slugs": ["nada"]}, module=None), 422)["code"]
        == "UNKNOWN_LESSON"
    )
    created = create(admin, lesson(source), "x")
    assert error(post(lesson(source)), 409)["code"] == "SLUG_TAKEN"
    swapped = admin.put(f"{ADMIN}/{created['id']}/draft", json={"content": person})
    assert error(swapped, 422)["code"] == "KIND_MISMATCH"


def test_source_used_only_by_a_draft_stays_private(
    admin: TestClient, learner: TestClient, source: str
) -> None:
    item = f"{ADMIN}/{create(admin, lesson(source))['id']}"
    library = "/api/v1/academy/resources"
    assert learner.get(library).json()["sources"] == []
    admin.post(f"{item}/publish", json={"version": 1})
    assert [s["id"] for s in learner.get(library).json()["sources"]] == [source]


# --- Shipped content -------------------------------------------------------------------------


def test_shipped_academy_meets_the_e12_scope() -> None:
    items, sources = read_items(), read_sources()
    lessons = [i for i in items if isinstance(i.content, LessonContent)]
    slugs = {i.slug for i in lessons}
    for code in ("A01", "A02", "A03", "A04"):
        module = [i for i in lessons if i.module_code == code]
        assert len(module) >= 3
        assert any(isinstance(i.content, LessonContent) and i.content.figure for i in module)
    assert sum(isinstance(i.content, PlatformContent) for i in items) >= 4
    assert sum(isinstance(i.content, PersonContent) for i in items) >= 3
    assert len({i.slug for i in items}) == len(items)
    for item in items:
        content = item.content
        assert set(content.source_ids) <= set(sources), item.slug
        if isinstance(content, LessonContent):
            assert 5 <= content.minutes <= 12
            text = "\n".join((content.body, content.example, content.mistake, content.exercise))
            assert set(re.findall(r"\(/academy/lesson/([^)]+)\)", text)) <= slugs
        elif not isinstance(content, QuizContent):
            assert set(content.lesson_slugs) <= slugs


def test_shipped_glossary_has_no_loose_ends() -> None:
    items = read_items()
    terms = {i.slug: i.content for i in items if isinstance(i.content, TermContent)}
    lessons = {i.slug for i in items if isinstance(i.content, LessonContent)}
    assert len(terms) >= 40
    names = [fold(name) for t in terms.values() for name in (t.title, *t.aliases)]
    assert sorted(names) == sorted(set(names)), "two entries claim the same name"
    for slug, term in terms.items():
        assert term.related_slugs, slug
        assert term.lesson_slugs, slug
        assert set(term.related_slugs) <= set(terms) - {slug}, slug
    assert {s for t in terms.values() for s in t.lesson_slugs} == lessons


def test_shipped_quizzes_cover_every_lesson() -> None:
    items = read_items()
    quizzes = {i.module_code: i.content for i in items if isinstance(i.content, QuizContent)}
    assert set(quizzes) == {"A01", "A02", "A03", "A04"}
    for code, quiz in quizzes.items():
        module = {
            i.slug for i in items if isinstance(i.content, LessonContent) and i.module_code == code
        }
        assert {q.lesson_slug for q in quiz.questions} == module, code
        # The position of the right answer must not give it away.
        assert len({q.correct for q in quiz.questions}) >= 3, code


def test_seed_is_visible_repeatable_and_updates(
    db: Session, learner: TestClient, tmp_path: Path
) -> None:
    total = len(read_items())
    assert seed(db).created == total
    assert seed(db).unchanged == total

    lessons = [
        x["slug"]
        for code in ("A01", "A02", "A03", "A04")
        for x in learner.get(f"/api/v1/courses/{code}").json()["lessons"]
    ]
    pages = [learner.get(f"/api/v1/lessons/{slug}").json() for slug in lessons]
    assert all(page["sources"] for page in pages)
    assert [page["next"] and page["next"]["slug"] for page in pages] == [*lessons[1:], None]
    library = learner.get("/api/v1/academy/resources").json()
    assert all(r["sources"] and r["lessons"] for r in library["resources"])
    learner.put("/api/v1/me/onboarding", json={"risk_acknowledged": True})
    dashboard = learner.get("/api/v1/me/learning-dashboard").json()
    assert (dashboard["published_modules"], dashboard["next_action"]) == (4, "start_learning")
    assert dashboard["next_lesson"]["slug"] == lessons[0]

    # A newer release of the project publishes its new text; going back works as well.
    shutil.copytree(ACADEMY, tmp_path / "academy")
    path = next((tmp_path / "academy" / "lessons").glob("a01-1*"))
    path.write_text(
        path.read_text(encoding="utf-8").replace('title = "Qué es', 'title = "Nueva: qué es'),
        encoding="utf-8",
    )
    assert seed(db, tmp_path / "academy").updated == 1
    assert learner.get(f"/api/v1/lessons/{lessons[0]}").json()["content"]["title"].startswith("Nue")
    assert seed(db).updated == 1


def test_seed_never_overwrites_an_editor(db: Session, admin: TestClient, tmp_path: Path) -> None:
    seed(db)
    listed = {i["slug"]: i for i in admin.get(ADMIN).json()}
    mine, hidden = listed["que-es-una-accion"], listed["tipos-de-orden"]
    content = admin.get(f"{ADMIN}/{mine['id']}").json()["latest"]["content"]
    admin.put(f"{ADMIN}/{mine['id']}/draft", json={"content": {**content, "title": "Mía"}})
    admin.post(f"{ADMIN}/{mine['id']}/publish", json={"version": 2})
    admin.post(f"{ADMIN}/{hidden['id']}/unpublish", json={"version": 1})
    source = admin.get("/api/v1/admin/sources").json()[0]
    admin.put(f"/api/v1/admin/sources/{source['id']}", json={**source, "title": "Editada"})

    shutil.copytree(ACADEMY, tmp_path / "academy")
    for path in (tmp_path / "academy" / "lessons").glob("a01-*"):
        text = path.read_text(encoding="utf-8").replace('summary = "', 'summary = "Cambio. ')
        path.write_text(text, encoding="utf-8")
    assert set(seed(db, tmp_path / "academy").kept) == {"que-es-una-accion", "tipos-de-orden"}
    assert admin.get(f"{ADMIN}/{mine['id']}").json()["title"] == "Mía"
    assert admin.get(f"{ADMIN}/{hidden['id']}").json()["published_version"] is None
    assert "Editada" in [s["title"] for s in admin.get("/api/v1/admin/sources").json()]
