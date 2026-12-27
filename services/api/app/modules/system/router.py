from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text

from app import __version__
from app.core.errors import error_responses
from app.db.session import Db
from app.modules.identity.deps import AppSettings

health_router = APIRouter(tags=["system"])
router = APIRouter(tags=["system"])


class Health(BaseModel):
    status: Literal["ok"] = "ok"


class Meta(BaseModel):
    version: str
    registration_enabled: bool
    market_data: Literal["not_connected"]


@health_router.get("/health")
def health() -> Health:
    """Liveness only; does not touch the database."""
    return Health()


@health_router.get("/health/ready", responses=error_responses(503))
def ready(db: Db) -> Health:
    db.execute(text("SELECT 1"))
    return Health()


@router.get("/meta")
def meta(settings: AppSettings) -> Meta:
    return Meta(
        version=__version__,
        registration_enabled=settings.registration_enabled,
        market_data="not_connected",
    )
