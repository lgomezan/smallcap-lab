"""Private backtests. They run in the background; nothing here sends an order to a market."""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Path, Query, Response

from app.core.errors import error_responses
from app.db.session import Db
from app.modules.backtest import journal, lab, runs
from app.modules.backtest.schemas import (
    Audit,
    Comparison,
    EntryIn,
    EntryOut,
    OrderPage,
    Robustness,
    RunBrief,
    RunDetail,
    RunExport,
    RunIn,
    SensitivityIn,
    TradeDetail,
    TradePage,
)
from app.modules.identity.deps import CurrentIdentity

router = APIRouter(prefix="/backtests", tags=["backtests"], responses=error_responses(401, 422))

Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0, le=1_000_000)]
Shown = Annotated[str | None, Query(max_length=30, pattern="^[a-z_]+$")]
Version = Annotated[int, Query(ge=1, le=1_000_000)]
Several = Annotated[list[uuid.UUID], Query(min_length=2, max_length=4)]
Number = Annotated[int, Path(ge=1, le=1_000_000)]


@router.post("", status_code=201, responses=error_responses(403, 404, 409))
def start_backtest(body: RunIn, identity: CurrentIdentity, db: Db) -> RunDetail:
    return runs.create(db, identity.user.id, body)


@router.get("")
def list_backtests(
    identity: CurrentIdentity, db: Db, strategy_id: uuid.UUID | None = None
) -> list[RunBrief]:
    return runs.my_runs(db, identity.user.id, strategy_id)


def _download(response: Response, name: str) -> None:
    response.headers["Content-Disposition"] = f'attachment; filename="{name}"'


def _kind(label: str | None) -> str:
    return "SINTETICO-DEMO-" if label else ""


@router.post("/sensitivity", status_code=201, responses=error_responses(403, 404, 409))
def try_nearby_values(body: SensitivityIn, identity: CurrentIdentity, db: Db) -> list[RunBrief]:
    """Never in the final test, and without choosing any of them."""
    return runs.nearby_runs(db, identity.user.id, body)


@router.get("/robustness", responses=error_responses(404))
def read_robustness(
    strategy_id: uuid.UUID, version: Version, identity: CurrentIdentity, db: Db
) -> Robustness:
    return lab.robustness(db, identity.user.id, strategy_id, version)


@router.get("/compare", responses=error_responses(404, 409))
def compare_backtests(run: Several, identity: CurrentIdentity, db: Db) -> Comparison:
    """In the order they are asked for. No winner is named."""
    return lab.compare(db, identity.user.id, run)


CSV: dict[int | str, dict[str, Any]] = {200: {"content": {"text/csv": {}}}}
MARKDOWN: dict[int | str, dict[str, Any]] = {200: {"content": {"text/markdown": {}}}}


@router.get(
    "/compare/export.csv", response_class=Response, responses=CSV | error_responses(404, 409)
)
def export_comparison(run: Several, identity: CurrentIdentity, db: Db) -> Response:
    found = lab.compare(db, identity.user.id, run)
    response = Response("\ufeff" + lab.compare_csv(found), media_type="text/csv; charset=utf-8")
    _download(response, f"comparacion-{_kind(found.label)}{str(run[0])[:8]}.csv")
    return response


@router.get("/audit", responses=error_responses(404, 409))
def export_audit(
    strategy_id: uuid.UUID, version: Version, identity: CurrentIdentity, db: Db, response: Response
) -> Audit:
    found = lab.audit(db, identity.user.id, strategy_id, version)
    _download(response, f"auditoria-{_kind(found.label)}{str(strategy_id)[:8]}-v{version}.json")
    return found


@router.get(
    "/audit/report.md", response_class=Response, responses=MARKDOWN | error_responses(404, 409)
)
def export_report(
    strategy_id: uuid.UUID, version: Version, identity: CurrentIdentity, db: Db
) -> Response:
    found = lab.audit(db, identity.user.id, strategy_id, version)
    definition = runs.version_of(db, identity.user.id, strategy_id, version)
    text = lab.report(found, definition)
    response = Response(text, media_type="text/markdown; charset=utf-8")
    _download(response, f"informe-{_kind(found.label)}{str(strategy_id)[:8]}-v{version}.md")
    return response


@router.get("/journal", responses=error_responses(404))
def read_journal(strategy_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> list[EntryOut]:
    return journal.entries(db, identity.user.id, strategy_id)


@router.post("/journal", status_code=201, responses=error_responses(403, 404, 409))
def write_in_journal(body: EntryIn, identity: CurrentIdentity, db: Db) -> EntryOut:
    """Entries are neither edited nor deleted one by one."""
    return journal.add(db, identity.user.id, body)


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


@router.get("/{run_id}/export", responses=error_responses(403, 404, 409))
def export_backtest(
    run_id: uuid.UUID, identity: CurrentIdentity, db: Db, response: Response
) -> RunExport:
    found = runs.export(db, identity.user.id, run_id)
    _download(response, f"backtest-{_kind(found.label)}{str(run_id)[:8]}.json")
    return found
