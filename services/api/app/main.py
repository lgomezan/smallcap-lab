from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.routing import APIRoute

from app import __version__
from app.core.config import get_settings
from app.core.errors import install_error_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.db.session import get_engine
from app.modules.account.router import router as account_router
from app.modules.backtest.router import router as backtest_router
from app.modules.backtest.worker import Worker
from app.modules.content.router import admin_router as content_admin_router
from app.modules.content.router import router as content_router
from app.modules.identity.cleaner import Cleaner
from app.modules.identity.router import router as identity_router
from app.modules.ingest.router import admin_router as ingest_admin_router
from app.modules.ingest.router import router as ingest_router
from app.modules.learning.router import router as learning_router
from app.modules.market.bars import BarStore
from app.modules.market.router import admin_router as market_admin_router
from app.modules.market.router import router as market_router
from app.modules.mentor.router import router as mentor_router
from app.modules.research.router import router as research_router
from app.modules.screener.router import router as screener_router
from app.modules.strategy.router import router as strategy_router
from app.modules.system.router import health_router
from app.modules.system.router import router as system_router


def _operation_id(route: APIRoute) -> str:
    return route.name


@asynccontextmanager
async def _in_the_background(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    tasks: list[Worker | Cleaner] = [Cleaner(get_engine(), settings)]
    if settings.backtest_worker:
        tasks.append(Worker(get_engine(), BarStore(settings.data_dir)))
    for task in tasks:
        task.start()
    yield
    for task in tasks:
        task.stop()


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()
    public_docs = settings.env != "production"
    app = FastAPI(
        title="SmallCap Lab API",
        version=__version__,
        openapi_url="/openapi.json" if public_docs else None,
        docs_url="/docs" if public_docs else None,
        redoc_url=None,
        generate_unique_id_function=_operation_id,
        lifespan=_in_the_background,
    )
    install_error_handlers(app)
    app.add_middleware(
        RequestContextMiddleware,
        allowed_origins=settings.allowed_origins,
        proxy_secret=settings.proxy_secret.get_secret_value(),
    )
    app.include_router(health_router)
    for router in (
        system_router,
        identity_router,
        learning_router,
        content_router,
        content_admin_router,
        mentor_router,
        market_router,
        market_admin_router,
        screener_router,
        research_router,
        strategy_router,
        backtest_router,
        ingest_router,
        ingest_admin_router,
        account_router,
    ):
        app.include_router(router, prefix="/api/v1")
    return app


app = create_app()
