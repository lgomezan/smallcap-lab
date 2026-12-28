from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from app.modules.identity.models import User

MakeUser = Callable[..., User]
LoginAs = Callable[[str], TestClient]
ONBOARDING = "/api/v1/me/onboarding"


@pytest.fixture
def ana(make_user: MakeUser, login_as: LoginAs) -> TestClient:
    make_user("ana@example.com")
    return login_as("ana@example.com")


def test_onboarding_persists_across_sessions(ana: TestClient, login_as: LoginAs) -> None:
    body = {
        "experience_level": "none",
        "goals": ["manage_risk", "read_charts", "manage_risk"],
        "weekly_minutes": 90,
        "risk_acknowledged": True,
    }
    saved = ana.put(ONBOARDING, json=body).json()
    assert saved["completed"] is True
    assert saved["goals"] == ["manage_risk", "read_charts"]
    assert login_as("ana@example.com").get(ONBOARDING).json() == saved


def test_diagnostic_can_be_skipped_and_edited_later(ana: TestClient) -> None:
    first = ana.put(ONBOARDING, json={"risk_acknowledged": True}).json()
    assert first["completed"] is True
    assert first["experience_level"] is None
    second = ana.put(ONBOARDING, json={"weekly_minutes": 60, "risk_acknowledged": True}).json()
    assert second["weekly_minutes"] == 60
    assert second["risk_acknowledged_at"] == first["risk_acknowledged_at"]


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"risk_acknowledged": False},
        {"risk_acknowledged": True, "goals": ["hacerse_rico"]},
        {"risk_acknowledged": True, "weekly_minutes": 5},
        {"risk_acknowledged": True, "experience_level": "guru"},
    ],
)
def test_invalid_onboarding_is_rejected(ana: TestClient, body: dict[str, object]) -> None:
    assert ana.put(ONBOARDING, json=body).status_code == 422
    assert ana.get(ONBOARDING).json()["completed"] is False


def test_dashboard_reports_only_real_state(ana: TestClient) -> None:
    url = "/api/v1/me/learning-dashboard"
    before = ana.get(url).json()
    assert before["next_action"] == "complete_onboarding"
    assert before["published_modules"] == 0
    assert (before["progress"]["percent"], before["progress"]["total_lessons"]) == (0, 0)
    ana.put(ONBOARDING, json={"risk_acknowledged": True})
    assert ana.get(url).json()["next_action"] == "wait_for_content"


def test_academy_map_does_not_claim_published_content(ana: TestClient) -> None:
    academy = ana.get("/api/v1/academy/modules").json()
    assert [m["code"] for m in academy["modules"]] == [f"A{i:02d}" for i in range(1, 13)]
    assert academy["published_modules"] == 0
    assert not any(m["published"] for m in academy["modules"])
