"""Integration tests run against a real, throwaway PostgreSQL database named *_test."""

import os
import tempfile
from collections.abc import Callable, Iterator

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from alembic import command
from app.db.throwaway import recreate, throwaway_url


def _prepare_environment() -> str:
    from app.core.config import get_settings

    base = os.environ.get("SCL_TEST_DATABASE_URL") or get_settings().database_url
    rendered = throwaway_url(base, "_test")
    os.environ.update(
        SCL_ENV="test",
        SCL_DATABASE_URL=rendered,
        SCL_WEB_ORIGINS="http://testserver",
        SCL_REGISTRATION_ENABLED="false",
        SCL_COOKIE_SECURE="false",
        SCL_PROXY_SECRET="",
        SCL_DATA_DIR=tempfile.mkdtemp(prefix="scl-test-data-"),
        SCL_MENTOR_API_KEY="",  # tests never reach a paid service
    )
    get_settings.cache_clear()
    return rendered


TEST_URL = _prepare_environment()

from app.core.config import Settings, get_settings  # noqa: E402
from app.db.session import get_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.identity import service  # noqa: E402
from app.modules.identity.models import Role, User  # noqa: E402
from app.modules.market import service as market_service  # noqa: E402
from app.modules.market import synthetic  # noqa: E402
from app.modules.market.bars import BarStore  # noqa: E402
from app.modules.market.models import DatasetSnapshot  # noqa: E402

PASSWORD = "correcto-caballo-grapa"
CSRF = {"X-SCL-Request": "1"}


def alembic_config() -> Config:
    from app.core.config import REPO_ROOT

    return Config(str(REPO_ROOT / "services" / "api" / "alembic.ini"))


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    recreate(TEST_URL)
    command.upgrade(alembic_config(), "head")
    yield get_engine()
    get_engine().dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    with engine.begin() as connection:
        connection.execute(
            text("TRUNCATE users, auth_attempts, content_items, knowledge_sources CASCADE")
        )
    with Session(engine, expire_on_commit=False) as session:
        yield session


@pytest.fixture
def override_settings() -> Iterator[Callable[..., Settings]]:
    def apply(**changes: object) -> Settings:
        settings = get_settings().model_copy(update=changes)
        app.dependency_overrides[get_settings] = lambda: settings
        return settings

    yield apply
    app.dependency_overrides.pop(get_settings, None)


@pytest.fixture
def client(db: Session) -> TestClient:
    return TestClient(app, headers=CSRF)


@pytest.fixture
def make_user(db: Session) -> Callable[..., User]:
    def make(email: str, role: Role = Role.LEARNER) -> User:
        return service.create_user(db, email=email, password=PASSWORD, role=role)

    return make


@pytest.fixture
def login_as(db: Session) -> Callable[[str], TestClient]:
    def login(email: str) -> TestClient:
        browser = TestClient(app, headers=CSRF)
        response = browser.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
        assert response.status_code == 200, response.text
        return browser

    return login


# Backtests


@pytest.fixture
def store() -> BarStore:
    return BarStore(get_settings().data_dir)


@pytest.fixture
def snapshot(db: Session, store: BarStore) -> DatasetSnapshot:
    return market_service.register(db, store, synthetic.market())[0]


@pytest.fixture
def ana(make_user: Callable[..., User], login_as: Callable[[str], TestClient]) -> TestClient:
    make_user("ana@example.com")
    return login_as("ana@example.com")
