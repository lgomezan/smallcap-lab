"""Glossary, quizzes and progress: honest scores, saved per user and never shared."""

import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.content.schemas import QuizContent
from app.modules.content.seed import read_items, seed
from app.modules.content.service import fold
from app.modules.identity.models import Role, User
from app.modules.learning import progress

MakeUser = Callable[..., User]
LoginAs = Callable[[str], TestClient]
Json = dict[str, Any]
DASHBOARD = "/api/v1/me/learning-dashboard"
ATTEMPTS = "/api/v1/me/quiz-attempts"
ADMIN = "/api/v1/admin/content"
KEYS = {
    i.module_code: [q.correct for q in i.content.questions]
    for i in read_items()
    if isinstance(i.content, QuizContent)
}


@pytest.fixture
def ana(db: Session, make_user: MakeUser, login_as: LoginAs) -> TestClient:
    seed(db)
    make_user("ana@example.com")
    browser = login_as("ana@example.com")
    browser.put("/api/v1/me/onboarding", json={"risk_acknowledged": True})
    return browser


@pytest.fixture
def bruno(ana: TestClient, make_user: MakeUser, login_as: LoginAs) -> TestClient:
    make_user("bruno@example.com")
    return login_as("bruno@example.com")


def get(browser: TestClient, url: str) -> Json:
    response = browser.get(url)
    assert response.status_code == 200, response.text
    body: Json = response.json()
    return body


def mark(browser: TestClient, slug: str, status: str) -> str:
    response = browser.put(f"/api/v1/me/lessons/{slug}/progress", json={"status": status})
    assert response.status_code == 200, response.text
    saved: str = response.json()["status"]
    return saved


def answer(browser: TestClient, answers: list[int], code: str = "A01", version: int = 1) -> Any:
    body = {"version": version, "answers": answers}
    return browser.post(f"/api/v1/quizzes/{code}/attempts", json=body)


def wrong(code: str, *positions: int) -> list[int]:
    return [(k + 1) % 2 if i in positions else k for i, k in enumerate(KEYS[code])]


def lessons_of(browser: TestClient, code: str) -> list[str]:
    return [x["slug"] for x in get(browser, f"/api/v1/courses/{code}")["lessons"]]


def test_journey_through_a_module(ana: TestClient, login_as: LoginAs) -> None:
    first, second, third = lessons_of(ana, "A01")
    start = get(ana, DASHBOARD)
    assert (start["next_action"], start["next_lesson"]["slug"]) == ("start_learning", first)
    assert start["progress"]["percent"] == 0

    assert mark(ana, second, "in_progress") == "in_progress"
    assert get(ana, DASHBOARD)["next_lesson"]["slug"] == second  # where she left off
    for slug in (second, first, third):
        assert mark(ana, slug, "completed") == "completed"
    assert mark(ana, first, "in_progress") == "completed"  # reopening does not undo it

    pending = get(ana, DASHBOARD)
    assert (pending["next_action"], pending["next_quiz"]) == ("take_quiz", "A01")
    assert pending["progress"]["completed_lessons"] == 3
    assert pending["progress"]["percent"] == 25
    assert pending["progress"]["modules"][0]["completed"] is False

    assert answer(ana, KEYS["A01"]).status_code == 201
    # Another device: everything comes from the database.
    phone = login_as("ana@example.com")
    done = get(phone, DASHBOARD)
    assert done["progress"]["modules"][0]["completed"] is True
    assert done["next_lesson"]["module_code"] == "A02"

    assert phone.delete(f"/api/v1/me/lessons/{first}/progress").status_code == 204
    assert get(ana, DASHBOARD)["progress"]["completed_lessons"] == 2


def test_finishing_everything(ana: TestClient) -> None:
    for code, key in KEYS.items():
        assert code is not None
        for slug in lessons_of(ana, code):
            mark(ana, slug, "completed")
        assert answer(ana, key, code).json()["score"] == len(key)
    dashboard = get(ana, DASHBOARD)
    assert (dashboard["next_action"], dashboard["progress"]["percent"]) == ("all_done", 100)
    assert dashboard["progress"]["review"] == []


def test_quiz_is_graded_on_the_server(ana: TestClient) -> None:
    quiz = get(ana, "/api/v1/quizzes/A01")
    assert set(quiz["questions"][0]) == {"prompt", "options"}, "the answers must not travel"

    result = answer(ana, wrong("A01", 0, 5)).json()
    assert (result["score"], result["total"]) == (4, 6)
    missed = [a for a in result["answers"] if a["chosen"] != a["correct"]]
    assert len(missed) == 2
    assert all(a["rationale"] and a["lesson"] for a in result["answers"])
    review = get(ana, "/api/v1/me/progress")["review"]
    assert [x["slug"] for x in review] == [missed[0]["lesson"]["slug"], missed[1]["lesson"]["slug"]]

    # Trying again keeps both attempts and only the latest decides what to review.
    answer(ana, KEYS["A01"])
    assert [a["score"] for a in ana.get(ATTEMPTS).json()] == [6, 4]
    after = get(ana, "/api/v1/me/progress")
    assert after["review"] == []
    assert after["modules"][0]["quiz"] == {
        "title": "Test: Qué es la bolsa",
        "questions": 6,
        "attempts": 2,
        "last_score": 6,
        "last_total": 6,
    }
    assert ana.get(ATTEMPTS, params={"module_code": "A02"}).json() == []


@pytest.mark.parametrize("answers", [[], [0], [0] * 7, [4] * 6, [-1] * 6, [0] * 500, ["x"] * 6])
def test_invalid_answers_are_not_saved(ana: TestClient, answers: list[Any]) -> None:
    assert answer(ana, answers).status_code == 422
    assert ana.get(ATTEMPTS).json() == []


def test_a_client_cannot_send_its_own_score(ana: TestClient) -> None:
    body = {"version": 1, "answers": wrong("A01", 0), "score": 6}
    response = ana.post("/api/v1/quizzes/A01/attempts", json=body)
    assert response.json()["score"] == 5


def test_two_people_have_separate_progress(ana: TestClient, bruno: TestClient) -> None:
    slug = lessons_of(ana, "A01")[0]
    mark(ana, slug, "completed")
    hers = answer(ana, KEYS["A01"]).json()["id"]
    mark(bruno, slug, "in_progress")
    his = answer(bruno, wrong("A01", 0, 1, 2)).json()["id"]

    a, b = get(ana, "/api/v1/me/progress"), get(bruno, "/api/v1/me/progress")
    assert (a["completed_lessons"], b["completed_lessons"]) == (1, 0)
    assert (a["modules"][0]["quiz"]["last_score"], b["modules"][0]["quiz"]["last_score"]) == (6, 3)
    assert [x["id"] for x in ana.get(ATTEMPTS).json()] == [hers]
    assert [x["id"] for x in bruno.get(ATTEMPTS).json()] == [his]

    foreign, missing = bruno.get(f"{ATTEMPTS}/{hers}"), bruno.get(f"{ATTEMPTS}/{uuid.uuid4()}")
    assert foreign.status_code == missing.status_code == 404
    assert foreign.json()["error"]["message"] == missing.json()["error"]["message"]
    bruno.delete(f"/api/v1/me/lessons/{slug}/progress")
    assert get(ana, "/api/v1/me/progress")["completed_lessons"] == 1


def test_starting_again_only_clears_ones_own_learning(ana: TestClient, bruno: TestClient) -> None:
    slug = lessons_of(ana, "A01")[0]
    for person in (ana, bruno):
        mark(person, slug, "completed")
        assert answer(person, KEYS["A01"]).status_code == 201
    asked = ana.post("/api/v1/mentor/chat", json={"question": "¿Qué es el float?"})
    assert asked.is_success, asked.text

    assert ana.delete("/api/v1/me/progress").status_code == 204
    mine = get(ana, DASHBOARD)
    assert (mine["next_action"], mine["progress"]["completed_lessons"]) == ("start_learning", 0)
    assert mine["onboarding"]["completed"] is True
    assert mine["recent_attempts"] == ana.get(ATTEMPTS).json() == []
    export = get(ana, "/api/v1/me/export")
    assert "¿Qué es el float?" in str(export)
    assert ana.delete("/api/v1/me/progress").status_code == 204  # nothing left: still fine

    assert get(bruno, "/api/v1/me/progress")["completed_lessons"] == 1
    assert len(bruno.get(ATTEMPTS).json()) == 1


def test_attempts_are_limited_even_in_parallel(
    ana: TestClient, bruno: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(progress, "ATTEMPTS_PER_HOUR", 3)
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda _: answer(ana, KEYS["A01"]).status_code, range(8)))
    assert sorted(codes) == [201] * 3 + [429] * 5
    assert answer(bruno, KEYS["A01"]).status_code == 201


def test_editing_a_quiz_keeps_old_results(
    ana: TestClient, make_user: MakeUser, login_as: LoginAs
) -> None:
    old = answer(ana, KEYS["A01"]).json()
    make_user("admin@example.com", Role.ADMIN)
    admin = login_as("admin@example.com")
    item = next(i for i in admin.get(ADMIN).json() if i["slug"] == "test-a01")
    url = f"{ADMIN}/{item['id']}"
    content = admin.get(url).json()["latest"]["content"]
    content["questions"][0] |= {"prompt": "Nueva", "correct": 0}

    incomplete = {**content, "questions": content["questions"][:3]}
    assert admin.put(f"{url}/draft", json={"content": incomplete}).json()["latest"]["missing"] == [
        "questions"
    ]
    unknown = {**content, "questions": [{**content["questions"][0], "lesson_slug": "nada"}]}
    assert admin.put(f"{url}/draft", json={"content": unknown}).status_code == 422
    admin.put(f"{url}/draft", json={"content": content})
    assert get(ana, "/api/v1/quizzes/A01")["version"] == 1
    admin.post(f"{url}/publish", json={"version": 2})

    assert answer(ana, KEYS["A01"], version=1).status_code == 409
    assert get(ana, f"{ATTEMPTS}/{old['id']}") == old
    second = {"slug": "otro", "module_code": "A01", "content": {"kind": "quiz", "title": "Otro"}}
    assert admin.post(ADMIN, json=second).json()["error"]["code"] == "QUIZ_EXISTS"

    # Without a published quiz the module depends on its lessons only.
    admin.post(f"{url}/unpublish", json={"version": 2})
    assert ana.get("/api/v1/quizzes/A01").status_code == 404
    assert get(ana, "/api/v1/me/progress")["modules"][0]["quiz"] is None


def test_unpublished_lessons_do_not_count(
    ana: TestClient, make_user: MakeUser, login_as: LoginAs
) -> None:
    slug = lessons_of(ana, "A01")[0]
    mark(ana, slug, "completed")
    make_user("admin@example.com", Role.ADMIN)
    admin = login_as("admin@example.com")
    item = next(i for i in admin.get(ADMIN).json() if i["slug"] == slug)
    admin.post(f"{ADMIN}/{item['id']}/unpublish", json={"version": 1})
    mine = get(ana, "/api/v1/me/progress")
    assert (mine["completed_lessons"], mine["total_lessons"]) == (0, 11)
    url = f"/api/v1/me/lessons/{slug}/progress"
    assert ana.put(url, json={"status": "completed"}).status_code == 404
    assert ana.put(url, json={"status": "not_started"}).status_code == 422


def test_glossary_search(ana: TestClient) -> None:
    def slugs(query: str) -> list[str]:
        found = ana.get("/api/v1/glossary", params={"q": query}).json()
        assert found["total"] == len(found["items"])
        return [x["slug"] for x in found["items"]]

    everything = get(ana, "/api/v1/glossary")
    assert everything["total"] >= 40
    titles = [fold(x["title"]) for x in everything["items"]]
    assert titles == sorted(titles)
    assert slugs("DILUCION") == slugs("dilución")
    assert slugs("dilución")[0] == "dilucion"
    assert slugs("market cap") == ["capitalizacion-bursatil"]
    assert slugs("zzz") == []
    page = get(ana, "/api/v1/glossary?limit=5&offset=5")
    assert page["items"] == everything["items"][5:10]


def test_glossary_links_work_both_ways(ana: TestClient) -> None:
    for item in get(ana, "/api/v1/glossary")["items"]:
        term = get(ana, f"/api/v1/glossary/{item['slug']}")
        assert term["sources"], item["slug"]
        assert term["lessons"], item["slug"]
        for other in term["related"]:
            back = get(ana, f"/api/v1/glossary/{other['slug']}")["related"]
            assert item["slug"] in [x["slug"] for x in back]
    assert ana.get("/api/v1/glossary/nada").status_code == 404
    lesson = get(ana, "/api/v1/lessons/float-y-dilucion")
    assert "float" in [x["slug"] for x in lesson["terms"]]
