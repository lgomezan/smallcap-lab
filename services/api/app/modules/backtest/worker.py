"""Takes one queued run at a time and works it out, outside the web request that asked for it.

The result and the success are written together: until then, and after any failure, there is none.
Several workers may run at once, in one process or in many: PostgreSQL shares out the queue.
"""

import logging
import threading
import time
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine, or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.backtest import looks, service
from app.modules.backtest.models import BacktestResult, BacktestRun, Part, Status
from app.modules.backtest.runs import definition_of
from app.modules.backtest.service import SCENARIOS
from app.modules.market.bars import BarStore

logger = logging.getLogger("scl.backtest")

LOST_AFTER = timedelta(minutes=2)  # without a sign of life
MAX_ATTEMPTS = 2
REPORT_EVERY = 0.5  # seconds


class Interrupted(Exception):
    """The person cancelled it, or another worker has it now."""


class Stopping(Exception):
    """The program is closing. The run goes back to the queue."""


def _claim(db: Session, now: datetime) -> tuple[uuid.UUID, int] | None:
    """The run and its attempt. Zero if there is nothing left to work out in it."""
    waiting = BacktestRun.status == Status.QUEUED.value
    lost = (BacktestRun.status == Status.RUNNING.value) & (
        BacktestRun.heartbeat_at < now - LOST_AFTER
    )
    query = select(BacktestRun).where(or_(waiting, lost)).order_by(BacktestRun.created_at)
    run = db.scalars(query.limit(1).with_for_update(skip_locked=True)).first()
    if run is None:
        return None
    if run.cancel_requested:
        _end(run, Status.CANCELLED, now)
    elif run.attempts >= MAX_ATTEMPTS:
        _end(run, Status.FAILED, now)
        run.error_code = "WORKER_LOST"
        run.error_message = (
            f"Se interrumpió {MAX_ATTEMPTS} veces antes de terminar. Puedes volver a intentarlo."
        )
    else:
        run.status, run.attempts = Status.RUNNING.value, run.attempts + 1
        run.started_at = run.heartbeat_at = now
        run.sessions_done, run.sessions_total = 0, None
    claimed = run.id, run.attempts if run.status == Status.RUNNING.value else 0
    db.commit()
    return claimed


def _end(run: BacktestRun, status: Status, now: datetime) -> None:
    run.status, run.finished_at = status.value, now


def _held(db: Session, key: uuid.UUID, attempt: int) -> BacktestRun:
    """Locked, and only if it is still ours: another worker may have thought us lost."""
    run = db.scalars(select(BacktestRun).where(BacktestRun.id == key).with_for_update()).first()
    if run is None or run.status != Status.RUNNING.value or run.attempts != attempt:
        db.rollback()
        raise Interrupted
    return run


def work_once(engine: Engine, store: BarStore, stop: threading.Event | None = None) -> bool:
    """Whether there was anything to do."""
    with Session(engine) as db:
        claimed = _claim(db, datetime.now(UTC))
    if claimed is None:
        return False
    key, attempt = claimed
    if not attempt:
        return True
    reported = float("-inf")

    def progress(done: int, total: int) -> None:
        nonlocal reported
        if stop and stop.is_set():
            raise Stopping
        if time.monotonic() - reported < REPORT_EVERY and done < total:
            return
        reported = time.monotonic()
        with Session(engine) as db:
            run = _held(db, key, attempt)
            if run.cancel_requested:
                raise Interrupted
            run.sessions_done, run.sessions_total = done, total
            run.heartbeat_at = datetime.now(UTC)
            db.commit()

    result, code, message = None, None, None
    status = Status.SUCCEEDED
    try:
        with Session(engine) as db:
            run = db.get(BacktestRun, key)
            if run is None:
                return True  # deleted in the meantime
            result = service.simulate(
                db,
                store,
                run.user_id,
                definition_of(db, run),
                SCENARIOS[run.scenario],
                progress,
                Part(run.part),
                {"path": run.change_path, "value": run.change_value} if run.change_path else None,
            )
    except Interrupted:
        status = Status.CANCELLED
    except Stopping:
        status = Status.QUEUED
    except ApiError as error:
        status, code, message = Status.FAILED, error.code, error.message
    except Exception:
        logger.exception("backtest failed", extra={"run_id": str(key)})
        status, code = Status.FAILED, "INTERNAL"
        message = "Ha fallado el programa, no tus reglas. No hay ningún resultado."
    _finish(engine, key, attempt, status, result, code, message)
    return True


def _finish(
    engine: Engine,
    key: uuid.UUID,
    attempt: int,
    status: Status,
    result: service.Run | None,
    code: str | None,
    message: str | None,
) -> None:
    with Session(engine) as db:
        try:
            run = _held(db, key, attempt)
        except Interrupted:
            return  # deleted, or in other hands
        if run.cancel_requested and status is not Status.FAILED:
            status = Status.CANCELLED
        if status is Status.QUEUED:
            run.status, run.attempts = status.value, run.attempts - 1
        else:
            _end(run, status, datetime.now(UTC))
            run.error_code, run.error_message = code, message
            if status is Status.SUCCEEDED and result:
                run.sessions_done = run.sessions_total or run.sessions_done
                db.add(
                    BacktestResult(
                        run_id=key,
                        manifest=result.manifest,
                        outcome=result.outcome,
                        result_sha256=result.result_sha256,
                    )
                )
                looks.record(db, run, result.manifest)
        db.commit()


class Worker:
    """A thread beside the web server. Enough for one computer and daily prices."""

    def __init__(self, engine: Engine, store: BarStore, pause: float = 1.0) -> None:
        self._engine, self._store, self._pause = engine, store, pause
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="backtests", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=10)

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                if work_once(self._engine, self._store, self._stop):
                    continue
            except SQLAlchemyError:
                logger.warning("the queue of backtests cannot be read")
            self._stop.wait(self._pause)
