"""Deletes on time what was only kept for a while: old sessions and sign-in attempts."""

import logging
import threading

from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.modules.identity.service import forget_expired

logger = logging.getLogger("scl.identity")

EVERY_SECONDS = 3600.0


class Cleaner:
    """When the program starts and then every hour. Doing it twice at once does no harm."""

    def __init__(self, engine: Engine, settings: Settings) -> None:
        self._engine, self._settings = engine, settings
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="cleaner", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=10)

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                with Session(self._engine) as db:
                    forget_expired(db, self._settings)
            except SQLAlchemyError:
                logger.warning("expired_data_not_deleted")
            self._stop.wait(EVERY_SECONDS)
