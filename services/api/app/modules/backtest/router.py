"""Private backtests. They run in the background; nothing here sends an order to a market."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Path, Query, Response

from app.core.errors import error_responses
from app.db.session import Db
from app.modules.backtest import runs
from app.modules.backtest.schemas import (
    OrderPage,
    RunBrief,
    RunDetail,
    RunExport,
    RunIn,
    TradeDetail,
    TradePage,
)
from app.modules.identity.deps import CurrentIdentity

router = APIRouter(prefix="/backtests", tags=["backtests"], responses=error_responses(401, 422))

Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0, le=1_000_000)]
Shown = Annotated[str | None, Query(max_length=30, pattern="^[a-z_]+$")]
Number = Annotated[int, Path(ge=1, le=1_000_000)]


@router.post("", status_code=201, responses=error_responses(403, 404, 409))
def start_backtest(body: RunIn, identity: CurrentIdentity, db: Db) -> RunDetail:
    return runs.create(db, identity.user.id, body)


@router.get("")
def list_backtests(
    identity: CurrentIdentity, db: Db, strategy_id: uuid.UUID | None = None
) -> list[RunBrief]:
    return runs.my_runs(db, identity.user.id, strategy_id)


@router.get("/{run_id}", responses=error_responses(404))
def read_backtest(run_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> RunDetail:
    """`report` exists only if it succeeded: a failure is never shown as zero trades."""
    return runs.read(db, identity.user.id, run_id)


@router.post("/{run_id}/cancel", responses=error_responses(403, 404))
def cancel_backtest(run_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> RunDetail:
    return runs.cancel(db, identity.user.id, run_id)


@router.delete("/{run_id}", status_code=204, responses=error_responses(403, 404))
def delete_backtest(run_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> None:
    runs.delete(db, identity.user.id, run_id)


@router.get("/{run_id}/orders", responses=error_responses(404, 409))
def list_backtest_orders(
    run_id: uuid.UUID,
    identity: CurrentIdentity,
    db: Db,
    show: Shown = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> OrderPage:
    return runs.orders(db, identity.user.id, run_id, show, limit, offset)


@router.get("/{run_id}/trades", responses=error_responses(404, 409))
def list_backtest_trades(
    run_id: uuid.UUID, identity: CurrentIdentity, db: Db, limit: Limit = 50, offset: Offset = 0
) -> TradePage:
    return runs.trades(db, identity.user.id, run_id, limit, offset)


@router.get("/{run_id}/trades/{number}", responses=error_responses(404, 409))
def read_backtest_trade(
    run_id: uuid.UUID, number: Number, identity: CurrentIdentity, db: Db
) -> TradeDetail:
    return runs.trade(db, identity.user.id, run_id, number)


@router.get("/{run_id}/export", responses=error_responses(404, 409))
def export_backtest(
    run_id: uuid.UUID, identity: CurrentIdentity, db: Db, response: Response
) -> RunExport:
    found = runs.export(db, identity.user.id, run_id)
    kind = "SINTETICO-DEMO-" if found.label else ""
    name = f"backtest-{kind}{str(run_id)[:8]}.json"
    response.headers["Content-Disposition"] = f'attachment; filename="{name}"'
    return found
