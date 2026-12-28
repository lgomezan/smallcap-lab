"""From a frozen dataset and a reviewed strategy to a result that can be repeated.

Nothing is stored here: the worker does it. What cannot be simulated honestly stops, without a
partial result.
"""

import uuid
from dataclasses import dataclass
from datetime import date
from typing import Any, Literal

from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.backtest import engine
from app.modules.backtest.models import Part
from app.modules.backtest.rules import RulesPolicy
from app.modules.backtest.tape import Listing, Tape, Unsupported
from app.modules.market import service as market
from app.modules.market.bars import BarStore
from app.modules.market.calendar import sessions_between
from app.modules.market.dataset import BarRow, checksum
from app.modules.market.models import DatasetSnapshot, DataSource
from app.modules.strategy import service as strategies
from app.modules.strategy.describe import day as written
from app.modules.strategy.dsl import StrategyDefinition, digest, sessions_needed

Scenario = Literal["optimistic", "base", "stress"]
SCENARIOS: dict[str, Scenario] = {
    "optimistic": "optimistic",
    "base": "base",
    "stress": "stress",
}

_WHY = {
    "late_action": "{symbol} tuvo un split o un dividendo el {day} que se conoció después. No se "
    "sabe qué precio veía el mercado.",
    "several_actions": "{symbol} tuvo varios cambios el {day}, y el orden altera el resultado.",
    "unknown_amount": "{symbol} dejó de cotizar con acciones en cartera ({day}), y los datos no "
    "dicen cuánto recibieron sus accionistas. En la salida de la estrategia puedes elegir qué "
    "suponer.",
}


@dataclass(frozen=True)
class Run:
    manifest: dict[str, Any]
    outcome: dict[str, Any]
    result_sha256: str


def period(definition: StrategyDefinition, part: Part) -> tuple[date, date]:
    dates = definition.validation
    if part is Part.IN_SAMPLE:
        return dates.start, dates.in_sample_end
    return dates.out_of_sample_start, dates.end


def simulate(
    db: Session,
    store: BarStore,
    user_id: uuid.UUID,
    definition: StrategyDefinition,
    scenario: Scenario,
    progress: engine.Progress | None = None,
    part: Part = Part.IN_SAMPLE,
    change: dict[str, Any] | None = None,
) -> Run:
    """One of the two parts. While adjusting, the final test is not even read."""
    if reasons := strategies.blockers(db, user_id, definition):
        raise ApiError(409, "CANNOT_SIMULATE", " ".join(reasons))
    snapshot, source = market.usable_snapshot(db, definition.validation.snapshot_id, user_id)
    start, end = period(definition, part)
    tape = load(db, store, snapshot, end)
    inside = [i for i, day in enumerate(tape.days) if start <= day <= end]
    if len(inside) < 2:
        raise ApiError(409, "CANNOT_SIMULATE", "Entre esas fechas no hay dos sesiones de bolsa.")
    costs = engine.Costs(
        commission=definition.costs.commission_per_order,
        slippage=getattr(definition.costs, f"slippage_bps_{scenario}") / 10_000,
    )
    manifest = _manifest(db, snapshot, source, definition, scenario, part, start, end)
    if change:
        manifest["change"] = change
    try:
        outcome = engine.run(
            tape,
            inside[0],
            inside[-1],
            definition.sizing.initial_cash,
            costs,
            RulesPolicy(definition, costs),
            progress,
            definition.exit.delisting,
        )
    except Unsupported as stop:
        reason = _WHY[stop.code].format(symbol=stop.symbol, day=written(stop.day))
        raise ApiError(409, "SIMULATION_STOPPED", f"El backtest se ha detenido. {reason}") from None
    return Run(manifest, outcome, checksum({"manifest": manifest, "outcome": outcome}))


def load(db: Session, store: BarStore, snapshot: DatasetSnapshot, end: date) -> Tape:
    """Nothing after `end` is even read. The tape guards what is in between."""
    sessions = sessions_between(snapshot.first_session, end)
    as_of = sessions[-1].closes_at
    bars: dict[Any, list[BarRow]] = {}
    for bar in market.read_bars(store, snapshot, None, snapshot.first_session, end, as_of):
        bars.setdefault(bar.instrument_id, []).append(bar)
    return Tape(
        sessions,
        [
            Listing(
                id=member.instrument.id,
                instrument_type=member.instrument.instrument_type,
                symbols=member.symbols,
                actions=member.actions,
                market_caps=member.market_caps,
                bars=bars.get(member.instrument.id, []),
            )
            for member in market.members(db, snapshot)
        ],
    )


def _manifest(
    db: Session,
    snapshot: DatasetSnapshot,
    source: DataSource,
    definition: StrategyDefinition,
    scenario: Scenario,
    part: Part,
    start: date,
    end: date,
) -> dict[str, Any]:
    """Everything that decides the result. The same manifest always gives the same outcome."""
    complete = market.universe_complete(db, snapshot)
    return {
        "engine": engine.ENGINE_VERSION,
        "strategy_sha256": digest(definition),
        "dataset": {
            "snapshot_id": str(snapshot.id),
            "source": source.name,
            "version": snapshot.version,
            "checksum": snapshot.checksum,
            "synthetic": source.synthetic,
            "universe_complete": complete,
        },
        "label": "SINTETICO/DEMO" if source.synthetic else None,
        "exploratory_only": not complete,
        "calendar": snapshot.calendar_version,
        "time_zone": "America/New_York",
        "part": part.value,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "sessions_needed": sessions_needed(definition),
        "scenario": scenario,
        "random_seed": None,  # nothing is random
    }
