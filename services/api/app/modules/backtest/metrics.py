"""What a result means, in figures. Each one says how it is worked out, or why there is none."""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal, localcontext
from statistics import median
from typing import Any, Literal

from pydantic import BaseModel

SMALL_SAMPLE = 30  # closed trades; below it, chance alone explains almost anything
A_YEAR = 252  # sessions

Unit = Literal["usd", "percent", "ratio", "count", "sessions"]


class ResultMetric(BaseModel):
    key: str
    label: str
    unit: Unit
    value: str | None
    formula: str
    reason: str | None = None  # why there is no value


class Fall(BaseModel):
    """The worst fall from an earlier maximum."""

    amount: str
    ratio: str
    peak_on: date
    lowest_on: date
    recovered_on: date | None
    sessions: int  # from the maximum until it was recovered, or until the end


class Report(BaseModel):
    metrics: list[ResultMetric]
    fall: Fall | None


def _text(value: Decimal | int, places: str = "0.000001") -> str:
    text = format(Decimal(value).quantize(Decimal(places)).normalize(), "f")
    return "0" if text == "-0" else text


def written(metric: ResultMetric) -> str:
    """For a file that a person reads."""
    if metric.value is None:
        return "N/A"
    value = Decimal(metric.value)
    if metric.unit == "percent":
        value *= 100
    if metric.unit not in ("count", "sessions"):
        value = value.quantize(Decimal("0.01"))
    unit = {"usd": " USD", "percent": " %"}.get(metric.unit, "")
    return f"{value:,f}".translate(str.maketrans(",.", ".,")) + unit


def worst_fall(sessions: Sequence[dict[str, Any]]) -> Fall | None:
    values = [Decimal(s["equity"]) for s in sessions]
    peak, worst, found = 0, Decimal(0), None
    for index, value in enumerate(values):
        if value > values[peak]:
            peak = index
        ratio = (values[peak] - value) / values[peak]
        if ratio > worst:
            worst, found = ratio, (peak, index)
    if found is None:
        return None
    top, low = found
    back = next((i for i in range(low, len(values)) if values[i] >= values[top]), None)
    return Fall(
        amount=_text(values[top] - values[low]),
        ratio=_text(worst),
        peak_on=sessions[top]["on"],
        lowest_on=sessions[low]["on"],
        recovered_on=sessions[back]["on"] if back is not None else None,
        sessions=(back if back is not None else len(values) - 1) - top,
    )


def report(outcome: dict[str, Any], initial: Decimal) -> Report:
    with localcontext(prec=40):
        return _report(outcome, initial)


def _report(outcome: dict[str, Any], initial: Decimal) -> Report:
    sessions, trades = outcome["sessions"], outcome["trades"]
    equity = [Decimal(s["equity"]) for s in sessions]
    final, days = equity[-1], len(sessions)
    closed = [t for t in trades if t["closed_on"]]
    results = [Decimal(t["result"]) for t in closed]
    gains = sum((r for r in results if r > 0), Decimal(0))
    losses = -sum((r for r in results if r < 0), Decimal(0))
    won = sum(r > 0 for r in results)
    held = [int(t["sessions"]) for t in closed]
    commissions = sum((Decimal(t["commissions"]) for t in trades), Decimal(0))
    slippage = sum((Decimal(t["slippage"]) for t in trades), Decimal(0))
    dividends = sum((Decimal(t["dividends"]) for t in trades), Decimal(0))
    bought = sum((Decimal(t["paid"]) for t in trades), Decimal(0))
    invested = [(e - Decimal(s["cash"])) / e for s, e in zip(sessions, equity, strict=True) if e]
    fall = worst_fall(sessions)

    found = list[ResultMetric]()

    def add(
        key: str,
        label: str,
        unit: Unit,
        formula: str,
        value: Decimal | int | None,
        reason: str | None = None,
    ) -> None:
        found.append(
            ResultMetric(
                key=key,
                label=label,
                unit=unit,
                formula=formula,
                value=None if value is None else _text(value),
                reason=reason if value is None else None,
            )
        )

    none_closed = "No se cerró ninguna operación."

    def over(top: Decimal | int, bottom: Decimal | int) -> Decimal | None:
        return Decimal(top) / bottom if bottom else None

    add("net", "Resultado neto", "usd", "Patrimonio final − capital inicial.", final - initial)
    add(
        "return",
        "Rentabilidad del periodo",
        "percent",
        "Resultado neto ÷ capital inicial. No es anual.",
        (final - initial) / initial,
    )
    add(
        "drawdown",
        "Drawdown máximo",
        "percent",
        "(Máximo − mínimo posterior) ÷ máximo, con el patrimonio de cada cierre. La peor caída.",
        Decimal(fall.ratio) if fall else 0,
    )
    add("closed", "Operaciones cerradas", "count", "Compras que ya se vendieron.", len(closed))
    add(
        "open",
        "Operaciones abiertas",
        "count",
        "Siguen en cartera al final. No cuentan en los aciertos ni en la ganancia media.",
        len(trades) - len(closed),
    )
    add(
        "win_rate",
        "Porcentaje de aciertos",
        "percent",
        "Operaciones cerradas con ganancia neta ÷ operaciones cerradas.",
        over(won, len(closed)),
        none_closed,
    )
    add(
        "profit_factor",
        "Profit factor",
        "ratio",
        "Suma de ganancias ÷ suma de pérdidas, en operaciones cerradas.",
        over(gains, losses),
        "Ninguna operación cerrada perdió. No se puede dividir entre cero: no significa que sea "
        "infinito."
        if closed
        else none_closed,
    )
    add(
        "expectancy",
        "Resultado medio por operación",
        "usd",
        "Suma de resultados netos ÷ operaciones cerradas (expectancy).",
        over(sum(results, Decimal(0)), len(closed)),
        none_closed,
    )
    add(
        "average_gain",
        "Ganancia media",
        "usd",
        "Media de las operaciones cerradas que ganaron.",
        over(gains, won),
        "Ninguna operación cerrada ganó." if closed else none_closed,
    )
    lost = sum(r < 0 for r in results)
    add(
        "average_loss",
        "Pérdida media",
        "usd",
        "Media de las operaciones cerradas que perdieron.",
        over(-losses, lost),
        "Ninguna operación cerrada perdió." if closed else none_closed,
    )
    add(
        "best_share",
        "Peso de la mejor operación",
        "percent",
        "Mejor operación ÷ suma de ganancias. Si es alto, todo depende de una.",
        over(max(results, default=Decimal(0)), gains),
        "Ninguna operación cerrada ganó." if closed else none_closed,
    )
    add(
        "median_sessions",
        "Duración mediana",
        "sessions",
        "La operación cerrada del medio, ordenadas por duración. Cuenta el día de la compra.",
        Decimal(str(median(held))) if held else None,
        none_closed,
    )
    add(
        "longest",
        "Duración máxima",
        "sessions",
        "La operación cerrada más larga.",
        max(held) if held else None,
        none_closed,
    )
    add("commissions", "Comisiones", "usd", "Todas las órdenes ejecutadas.", commissions)
    add(
        "slippage",
        "Slippage",
        "usd",
        "Diferencia entre el precio de apertura y el pagado o cobrado, por las acciones.",
        slippage,
    )
    add("dividends", "Dividendos", "usd", "Cobrados. Ya están en el resultado.", dividends)
    add(
        "exposure",
        "Dinero invertido, de media",
        "percent",
        "Media de cada cierre: valor de la cartera ÷ patrimonio.",
        over(sum(invested, Decimal(0)), len(invested)),
        "No quedaba patrimonio.",
    )
    average = sum(equity, Decimal(0)) / days
    add(
        "turnover",
        "Rotación",
        "ratio",
        "Total de compras ÷ patrimonio medio. Cuanto más alta, más pesan los costes.",
        over(bought, average),
        "No quedaba patrimonio.",
    )
    first, last = (date.fromisoformat(sessions[i]["on"]) for i in (0, -1))
    yearly = None
    if days >= A_YEAR and final > 0:
        yearly = (final / initial) ** (Decimal("365.25") / (last - first).days) - 1
    add(
        "cagr",
        "Rentabilidad anual (CAGR)",
        "percent",
        "(Patrimonio final ÷ inicial) elevado a (365,25 ÷ días), menos 1.",
        yearly,
        f"Hace falta al menos un año ({A_YEAR} sesiones), y hay {days}."
        if days < A_YEAR
        else "No quedaba patrimonio.",
    )
    add(
        "sharpe",
        "Ratio de Sharpe",
        "ratio",
        "Rentabilidad media por encima de un interés sin riesgo ÷ su variación.",
        None,
        "No hay una fuente aprobada del interés sin riesgo, y suponerlo cambiaría la cifra.",
    )
    add(
        "benchmark",
        "Comparación con un índice",
        "percent",
        "Rentabilidad del periodo − la de un índice en las mismas fechas.",
        None,
        "Estos datos no incluyen ningún índice.",
    )
    add(
        "r_multiple",
        "Resultado medio en R",
        "ratio",
        "Resultado ÷ lo que se aceptó perder al comprar.",
        None,
        "Estas reglas no fijan una pérdida máxima por operación.",
    )
    return Report(metrics=found, fall=fall)
