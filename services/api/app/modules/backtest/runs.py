"""Asking for a backtest, following it and reading what it did. Always one's own."""

import uuid
from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.backtest import metrics
from app.modules.backtest.engine import Reason, plain
from app.modules.backtest.models import ACTIVE, BacktestResult, BacktestRun, Status
from app.modules.backtest.schemas import (
    BacktestReport,
    Event,
    Failure,
    Headline,
    Holding,
    Move,
    OrderOut,
    OrderPage,
    Point,
    Reasoned,
    Rejection,
    RunBrief,
    RunDetail,
    RunExport,
    RunIn,
    RunRecord,
    TradeDetail,
    TradeOut,
    TradePage,
)
from app.modules.backtest.service import SCENARIOS
from app.modules.backtest.words import CLOSED_BY, MOVES, REASONS
from app.modules.market import service as market
from app.modules.market.models import DatasetSnapshot
from app.modules.strategy import service as strategies
from app.modules.strategy.describe import condition, usd
from app.modules.strategy.dsl import StrategyDefinition
from app.modules.strategy.models import StrategyVersion

MAX_ACTIVE = 3
MAX_RUNS = 200
NOTICE = "Un resultado pasado no demuestra que la estrategia vaya a funcionar."

Json = dict[str, Any]


def _mine(db: Session, user_id: uuid.UUID, key: uuid.UUID, *, locked: bool = False) -> BacktestRun:
    query = select(BacktestRun).where(BacktestRun.id == key, BacktestRun.user_id == user_id)
    found = db.scalars(query.with_for_update() if locked else query).first()
    if found is None:
        raise ApiError(404, "NOT_FOUND", "No existe ese backtest.")
    return found


def _definition(db: Session, run: BacktestRun) -> StrategyDefinition:
    version = db.get_one(StrategyVersion, (run.strategy_id, run.version))
    return StrategyDefinition.model_validate(version.definition)


def create(db: Session, user_id: uuid.UUID, request: RunIn) -> RunDetail:
    # Locks the strategy: two clicks at once cannot ask for the same thing twice.
    strategies.owned(db, user_id, request.strategy_id)
    version = db.get(StrategyVersion, (request.strategy_id, request.version))
    if version is None:
        raise ApiError(404, "NOT_FOUND", "No existe esa versión.")
    definition = StrategyDefinition.model_validate(version.definition)
    if reasons := strategies.blockers(db, definition):
        raise ApiError(409, "CANNOT_SIMULATE", " ".join(reasons))
    mine = select(func.count()).select_from(BacktestRun).where(BacktestRun.user_id == user_id)
    if (db.scalar(mine) or 0) >= MAX_RUNS:
        raise ApiError(
            409, "TOO_MANY_RUNS", f"Puedes guardar {MAX_RUNS} backtests. Borra alguno antes."
        )
    active = mine.where(BacktestRun.status.in_(ACTIVE))
    same = active.where(
        BacktestRun.strategy_id == request.strategy_id,
        BacktestRun.version == request.version,
        BacktestRun.scenario == request.scenario,
    )
    if db.scalar(same):
        raise ApiError(409, "ALREADY_RUNNING", "Ese mismo backtest ya está en marcha.")
    if (db.scalar(active) or 0) >= MAX_ACTIVE:
        raise ApiError(
            409, "TOO_MANY_ACTIVE", f"Ya tienes {MAX_ACTIVE} backtests en marcha. Espera a uno."
        )
    run = BacktestRun(
        user_id=user_id,
        strategy_id=request.strategy_id,
        version=request.version,
        scenario=request.scenario,
    )
    db.add(run)
    db.commit()
    return read(db, user_id, run.id)


def cancel(db: Session, user_id: uuid.UUID, key: uuid.UUID) -> RunDetail:
    run = _mine(db, user_id, key, locked=True)
    if run.status == Status.QUEUED.value:
        run.status, run.finished_at = Status.CANCELLED.value, datetime.now(UTC)
    elif run.status == Status.RUNNING.value:
        run.cancel_requested = True  # the worker sees it within a second
    db.commit()  # if it had already finished, there is nothing to cancel
    return read(db, user_id, key)


def delete(db: Session, user_id: uuid.UUID, key: uuid.UUID) -> None:
    db.delete(_mine(db, user_id, key))
    db.commit()


# Reading


def _blocked(db: Session, snapshot_id: str) -> str | None:
    """Blocking a dataset also closes the figures that came out of it."""
    try:
        market.usable_snapshot(db, uuid.UUID(snapshot_id))
    except ApiError as error:
        return error.message
    return None


def _brief(run: BacktestRun, title: str, headline: Headline | None) -> RunBrief:
    return RunBrief(
        id=run.id,
        strategy_id=run.strategy_id,
        version=run.version,
        title=title,
        scenario=SCENARIOS[run.scenario],
        status=Status(run.status),
        created_at=run.created_at,
        finished_at=run.finished_at,
        headline=headline,
    )


def _headline(equity: str, initial: Decimal, trades: int) -> Headline:
    net = Decimal(equity) - initial
    ratio = (net / initial).quantize(Decimal("0.000001"))
    return Headline(equity=equity, net=plain(net), ratio=plain(ratio), trades=trades)


def my_runs(db: Session, user_id: uuid.UUID, strategy_id: uuid.UUID | None) -> list[RunBrief]:
    """Without bringing the whole results: only the final figure of each."""
    query = (
        select(
            BacktestRun,
            StrategyVersion.definition,
            BacktestResult.outcome["equity"].astext,
            func.jsonb_array_length(BacktestResult.outcome["trades"]),
        )
        .join(
            StrategyVersion,
            (StrategyVersion.strategy_id == BacktestRun.strategy_id)
            & (StrategyVersion.number == BacktestRun.version),
        )
        .outerjoin(BacktestResult, BacktestResult.run_id == BacktestRun.id)
        .where(BacktestRun.user_id == user_id)
        .order_by(BacktestRun.created_at.desc(), BacktestRun.id)
    )
    if strategy_id:
        query = query.where(BacktestRun.strategy_id == strategy_id)
    blocked = dict[str, bool]()
    found = []
    for run, definition, equity, trades in db.execute(query):
        snapshot = definition["validation"]["snapshot_id"]
        if snapshot not in blocked:
            blocked[snapshot] = _blocked(db, snapshot) is not None
        headline = None
        if equity is not None and not blocked[snapshot]:
            initial = Decimal(str(definition["sizing"]["initial_cash"]))
            headline = _headline(equity, initial, trades)
        found.append(_brief(run, definition["metadata"]["title"], headline))
    return found


def _result(
    db: Session, user_id: uuid.UUID, key: uuid.UUID
) -> tuple[BacktestRun, BacktestResult, StrategyDefinition]:
    run = _mine(db, user_id, key)
    result = db.get(BacktestResult, key)
    if result is None:
        raise ApiError(409, "NO_RESULT", "Este backtest no tiene ningún resultado.")
    if reason := _blocked(db, result.manifest["dataset"]["snapshot_id"]):
        raise ApiError(409, "DATASET_BLOCKED", reason)
    return run, result, _definition(db, run)


def read(db: Session, user_id: uuid.UUID, key: uuid.UUID) -> RunDetail:
    run = _mine(db, user_id, key)
    definition = _definition(db, run)
    result = db.get(BacktestResult, key)
    unavailable = (
        _blocked(db, result.manifest["dataset"]["snapshot_id"]) if result is not None else None
    )
    report, headline = None, None
    initial = definition.sizing.initial_cash
    if result is not None and unavailable is None:
        report = _report(result, definition)
        headline = _headline(result.outcome["equity"], initial, len(result.outcome["trades"]))
    failure = None
    if run.error_code:
        failure = Failure(code=run.error_code, message=run.error_message or "")
    slippage = getattr(definition.costs, f"slippage_bps_{run.scenario}") / 10_000
    return RunDetail(
        **_brief(run, definition.metadata.title, headline).model_dump(),
        start=definition.validation.start,
        end=definition.validation.in_sample_end,
        initial_cash=plain(initial),
        slippage=plain(Decimal(slippage)),
        commission=plain(definition.costs.commission_per_order),
        started_at=run.started_at,
        sessions_done=run.sessions_done,
        sessions_total=run.sessions_total,
        cancel_requested=run.cancel_requested,
        failure=failure,
        unavailable=unavailable,
        report=report,
    )


def _report(result: BacktestResult, definition: StrategyDefinition) -> BacktestReport:
    outcome, manifest = result.outcome, result.manifest
    found = metrics.report(outcome, definition.sizing.initial_cash)
    orders = outcome["orders"]
    reasons = Counter(o["reason"] for o in orders if o["status"] == "rejected")
    return BacktestReport(
        label=manifest["label"],
        warnings=_warnings(manifest, outcome),
        initial_cash=plain(definition.sizing.initial_cash),
        final_equity=outcome["equity"],
        metrics=found.metrics,
        fall=found.fall,
        series=[Point.model_validate(s) for s in outcome["sessions"]],
        signals=len(orders),
        filled=sum(o["status"] == "filled" for o in orders),
        rejections=[
            Rejection(reason=reason, text=REASONS[Reason(reason)], orders=count)
            for reason, count in sorted(reasons.items(), key=lambda r: (-r[1], r[0]))
        ],
        holdings=_holdings(outcome),
        manifest=manifest,
        result_sha256=result.result_sha256,
    )


def _warnings(manifest: Json, outcome: Json) -> list[str]:
    """What makes the figures less credible than they look."""
    found = []
    if manifest["label"]:
        found.append("Los precios y las empresas son inventados. No dice nada del mercado real.")
    if manifest["exploratory_only"]:
        found.append(
            "Solo exploratorio: pueden faltar empresas que dejaron de cotizar, y eso mejora el "
            "resultado sin motivo."
        )
    found.append(
        "Es la parte de ajuste. Si cambias las reglas mirando estas cifras, dejan de ser una "
        "prueba."
    )
    closed = sum(t["closed_on"] is not None for t in outcome["trades"])
    if closed < metrics.SMALL_SAMPLE:
        found.append(
            f"Muestra pequeña: {closed} operaciones cerradas. Con menos de "
            f"{metrics.SMALL_SAMPLE}, el azar basta para explicar casi cualquier resultado."
        )
    if old := sum(bool(s["old_prices"]) for s in outcome["sessions"]):
        found.append(
            f"En {old} sesiones, alguna empresa en cartera no tenía precio y se valoró con el "
            "último conocido."
        )
    return found


def _holdings(outcome: Json) -> list[Holding]:
    symbols = {t["number"]: t["symbol"] for t in outcome["trades"]}
    return [Holding(symbol=symbols[p["trade"]], **p) for p in outcome["open"]]


def _order(order: Json, definition: StrategyDefinition) -> OrderOut:
    rules = definition.entry.all if order["side"] == "buy" else definition.exit.any
    why = [
        Reasoned(
            text="Llegó al tiempo máximo",
            left=f"{one['left']} sesiones",
            op=None,
            right=None,
        )
        if one["condition"] == "max_sessions"
        else Reasoned(
            text=condition(rules[one["condition"] - 1]),
            left=one["left"],
            op=one["op"],
            right=one["right"],
        )
        for one in order["why"]
    ]
    return OrderOut.model_validate(
        order
        | {
            "why": why,
            "events": [Event(on=e["on"], text=_event(e)) for e in order["events"]],
            "reason": REASONS[Reason(order["reason"])] if order["reason"] else None,
            "limited_by": REASONS[Reason(order["limited_by"])] if order["limited_by"] else None,
        }
    )


def _event(event: Json) -> str:
    match event["kind"]:
        case "split":
            return f"Un split la dejó en {event['quantity']} acciones"
        case "short_of":
            return f"Costaba {usd(Decimal(event['amount']))} al abrir, más de lo que había"
        case _:
            return f"No se pudo vender: {REASONS[Reason(event['reason'])]}. Se reintenta"


def _trade(trade: Json) -> TradeOut:
    ratio = None
    if trade["result"] is not None:
        exact = Decimal(trade["result"]) / Decimal(trade["paid"])
        ratio = plain(exact.quantize(Decimal("0.000001")))
    closed_by = CLOSED_BY[trade["closed_by"]] if trade["closed_by"] else None
    return TradeOut.model_validate(trade | {"ratio": ratio, "closed_by": closed_by})


def orders(
    db: Session, user_id: uuid.UUID, key: uuid.UUID, reason: str | None, limit: int, offset: int
) -> OrderPage:
    """`reason`: "filled", or why it was not filled."""
    _, result, definition = _result(db, user_id, key)
    found = [o for o in result.outcome["orders"] if reason in (None, o["reason"] or o["status"])]
    return OrderPage(
        label=result.manifest["label"],
        total=len(found),
        items=[_order(o, definition) for o in found[offset : offset + limit]],
    )


def trades(db: Session, user_id: uuid.UUID, key: uuid.UUID, limit: int, offset: int) -> TradePage:
    _, result, _ = _result(db, user_id, key)
    found = result.outcome["trades"]
    return TradePage(
        label=result.manifest["label"],
        total=len(found),
        items=[_trade(t) for t in found[offset : offset + limit]],
    )


def trade(db: Session, user_id: uuid.UUID, key: uuid.UUID, number: int) -> TradeDetail:
    _, result, definition = _result(db, user_id, key)
    outcome = result.outcome
    if number > len(outcome["trades"]):
        raise ApiError(404, "NOT_FOUND", "No existe esa operación.")
    found = outcome["trades"][number - 1]
    by_number = {o["number"]: o for o in outcome["orders"]}
    # A sale that was never filled is also part of the story of an open position.
    sale = found["sold_by"] or next(
        (o["number"] for o in outcome["orders"] if o["side"] == "sell" and o["trade"] == number),
        None,
    )
    return TradeDetail(
        label=result.manifest["label"],
        trade=_trade(found),
        total=len(outcome["trades"]),
        buy=_order(by_number[found["bought_by"]], definition),
        sell=_order(by_number[sale], definition) if sale else None,
        moves=[
            Move(text=MOVES[m["kind"]], **{k: m[k] for k in Move.model_fields if k != "text"})
            for m in outcome["ledger"]
            if m["trade"] == number
        ],
        holding=next((h for h in _holdings(outcome) if h.trade == number), None),
        source_id=db.get_one(
            DatasetSnapshot, uuid.UUID(result.manifest["dataset"]["snapshot_id"])
        ).source_id,
    )


def export(db: Session, user_id: uuid.UUID, key: uuid.UUID) -> RunExport:
    run, result, definition = _result(db, user_id, key)
    report = _report(result, definition)
    version = db.get_one(StrategyVersion, (run.strategy_id, run.version))
    trades_count = len(result.outcome["trades"])
    headline = _headline(report.final_equity, definition.sizing.initial_cash, trades_count)
    return RunExport(
        label=report.label,
        notice=NOTICE,
        warnings=report.warnings,
        run=_brief(run, definition.metadata.title, headline),
        strategy=version.definition,
        manifest=result.manifest,
        result_sha256=result.result_sha256,
        metrics=report.metrics,
        fall=report.fall,
        outcome=result.outcome,
    )


def records(db: Session, user_id: uuid.UUID) -> list[RunRecord]:
    query = (
        select(BacktestRun, BacktestResult.result_sha256)
        .outerjoin(BacktestResult, BacktestResult.run_id == BacktestRun.id)
        .where(BacktestRun.user_id == user_id)
        .order_by(BacktestRun.created_at)
    )
    names = [name for name in RunRecord.model_fields if name != "result_sha256"]
    return [
        RunRecord(**{name: getattr(run, name) for name in names}, result_sha256=sha256)
        for run, sha256 in db.execute(query)
    ]
