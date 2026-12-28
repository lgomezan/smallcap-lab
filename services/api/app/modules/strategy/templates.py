"""Examples to learn how to write rules. Nobody has shown that they make money."""

from decimal import Decimal
from typing import Any

from pydantic import BaseModel

from app.modules.strategy.dsl import SCHEMA_VERSION, StrategyRules


class Template(BaseModel):
    id: str
    limitations: list[str]
    rules: StrategyRules


def _rolling(summary: str, field: str, sessions: int, today: bool, times: str = "1") -> Any:
    return {
        "kind": "rolling",
        "summary": summary,
        "field": field,
        "sessions": sessions,
        "includes_today": today,
        "times": times,
    }


def _rule(field: str, op: str, right: Any) -> Any:
    left = {"kind": "bar", "field": field, "sessions_ago": 0}
    return {"left": left, "op": op, "right": right}


def _template(
    key: str, metadata: dict[str, str], entry: list[Any], leave: list[Any], limit: int, *text: str
) -> Template:
    rules = {
        "schema_version": SCHEMA_VERSION,
        "bar": "1d",
        "decided": "after_close",
        "metadata": metadata,
        "universe": {
            "exchanges": ["NASDAQ", "NYSE"],
            "instrument_types": ["common_stock"],
            "minimum_close": 2,
            "market_cap": {"minimum": 50_000_000, "maximum": 2_000_000_000},
            "liquidity": {"minimum_dollar_volume": 2_000_000, "sessions": 20},
        },
        "entry": {"all": entry, "fill": "next_open", "without_price": "cancel"},
        "exit": {
            "any": leave,
            "max_sessions": limit,
            "fill": "next_open",
            "without_price": "retry_next_session",
            "delisting": "announced_amount_or_nothing",
        },
        "sizing": {
            "initial_cash": 10_000,
            "position_fraction": Decimal("0.1"),
            "risk": {"fraction": Decimal("0.01"), "atr_sessions": 14, "atr_times": 2},
        },
        "portfolio": {
            "max_positions": 3,
            "volume_fraction": Decimal("0.01"),
            "volume_sessions": 20,
            "priority": "dollar_volume",
            "short_selling": False,
            "margin": False,
        },
        "costs": {
            "commission_per_order": 1,
            "slippage_bps_optimistic": 10,
            "slippage_bps_base": 30,
            "slippage_bps_stress": 100,
        },
    }
    return Template(id=key, limitations=list(text), rules=StrategyRules.model_validate(rules))


TEMPLATES = [
    _template(
        "daily_momentum_breakout_v1",
        {
            "title": "Ruptura diaria con volumen",
            "hypothesis": "Después de cerrar por encima del máximo de 20 sesiones con el doble de "
            "volumen, el precio tiende a seguir subiendo unos días.",
            "refuted_if": "En la prueba final, el resultado neto no mejora el de no hacer nada, o "
            "depende de una o dos operaciones.",
        },
        [
            _rule("close", "gt", _rolling("max", "high", 20, False)),
            _rule("volume", "gte", _rolling("mean", "volume", 20, False, "2")),
        ],
        [_rule("close", "lt", _rolling("mean", "close", 10, True))],
        15,
        "Muchas rupturas fallan, y la apertura siguiente puede ser mucho más cara que el cierre.",
        "Una subida con mucho volumen puede ser una promoción o venir antes de una ampliación.",
        "Los costes son supuestos: en empresas pequeñas pueden ser bastante mayores.",
    ),
    _template(
        "trend_pullback_v1",
        {
            "title": "Retroceso dentro de una tendencia",
            "hypothesis": "Cuando una empresa que cotiza por encima de su media de 50 sesiones "
            "marca un mínimo de 5 sesiones, tiende a recuperarse en los días siguientes.",
            "refuted_if": "En la prueba final, las caídas que siguen se comen las recuperaciones "
            "una vez restados los costes.",
        },
        [
            _rule("close", "gt", _rolling("mean", "close", 50, True)),
            _rule("close", "lt", _rolling("min", "low", 5, False)),
        ],
        [_rule("close", "gt", _rolling("mean", "close", 10, True))],
        10,
        "Compra mientras cae: una mala noticia y un descanso se ven igual en el precio.",
        "Suele acertar a menudo y perder mucho cuando falla: el porcentaje de aciertos engaña.",
        "Los costes son supuestos: en empresas pequeñas pueden ser bastante mayores.",
    ),
]
