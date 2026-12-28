"""The simulator from the console, for the administrator of the computer."""

import uuid
from collections import Counter
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.backtest import service
from app.modules.backtest.engine import Reason
from app.modules.market.bars import BarStore
from app.modules.strategy.describe import number, usd
from app.modules.strategy.dsl import StrategyDefinition
from app.modules.strategy.models import StrategyVersion

SCENARIOS: dict[str, service.Scenario] = {
    "optimistic": "optimistic",
    "base": "base",
    "stress": "stress",
}

REASONS = {
    Reason.NO_SLOT: "sin sitio en la cartera",
    Reason.NOT_ENOUGH_CASH: "sin dinero suficiente",
    Reason.TOO_EXPENSIVE: "una acción ya supera el máximo por posición",
    Reason.TOO_VOLATILE: "demasiado volátil para el riesgo elegido",
    Reason.TOO_ILLIQUID: "volumen demasiado bajo",
    Reason.VOLUME_UNKNOWN: "volumen desconocido",
    Reason.VOLATILITY_UNKNOWN: "volatilidad desconocida",
    Reason.NO_PRICE: "nadie negoció ese día",
    Reason.SUSPENDED: "suspendida",
    Reason.DELISTED: "excluida de la bolsa",
    Reason.NOTHING_LEFT: "sin acciones tras un split inverso",
    Reason.END_OF_PERIOD: "fin del periodo",
}


def simulate(
    db: Session, store: BarStore, key: uuid.UUID, version: int | None, costs: str
) -> tuple[list[str], dict[str, Any]]:
    query = select(StrategyVersion).where(StrategyVersion.strategy_id == key)
    if version is not None:
        query = query.where(StrategyVersion.number == version)
    row = db.scalars(query.order_by(StrategyVersion.number.desc()).limit(1)).first()
    if row is None:
        raise ApiError(404, "NOT_FOUND", "No existe esa estrategia o esa versión.")
    definition = StrategyDefinition.model_validate(row.definition)
    run = service.simulate(db, store, definition, SCENARIOS[costs])
    manifest, outcome = run.manifest, run.outcome
    filled = sum(o["status"] == "filled" for o in outcome["orders"])
    reasons = Counter(o["reason"] for o in outcome["orders"] if o["status"] == "rejected")
    closed = sum(t["closed_on"] is not None for t in outcome["trades"])
    lines = []
    if manifest["label"]:
        lines.append("SINTÉTICO/DEMO: datos inventados. No dice nada sobre el mercado real.")
    if manifest["exploratory_only"]:
        lines.append("SOLO EXPLORATORIO: pueden faltar empresas que dejaron de cotizar.")
    lines += [
        f"{definition.metadata.title}, versión {row.number}. Del {manifest['start']} al "
        f"{manifest['end']}, costes: {costs}.",
        f"  Órdenes ejecutadas: {filled}. No ejecutadas: {sum(reasons.values())}"
        + (f" ({_counted(reasons)})." if reasons else "."),
        f"  Operaciones cerradas: {closed}. Abiertas al final: {len(outcome['open'])}.",
        f"  Capital inicial: {usd(definition.sizing.initial_cash)}. Patrimonio final: "
        f"{usd(Decimal(outcome['equity']).quantize(Decimal('0.01')))}.",
        f"  Huella del resultado: {run.result_sha256}",
        "Un resultado pasado no demuestra que la estrategia vaya a funcionar.",
    ]
    detail = {"result_sha256": run.result_sha256, "manifest": manifest, "outcome": outcome}
    return lines, detail


def _counted(reasons: Counter[str]) -> str:
    return ", ".join(
        f"{REASONS[Reason(name)]}: {number(Decimal(n))}" for name, n in sorted(reasons.items())
    )
