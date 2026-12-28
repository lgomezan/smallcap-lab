"""The rules in words. The summary and the differences between versions come from the same lines."""

import re
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ValidationError

from app.modules.strategy.dsl import (
    BarField,
    BarValue,
    Change,
    Condition,
    Delisting,
    Number,
    Op,
    Priority,
    Rolling,
    StrategyDefinition,
    StrategyRules,
    Summary,
)

FIELDS = {
    BarField.OPEN: "la apertura",
    BarField.HIGH: "el máximo",
    BarField.LOW: "el mínimo",
    BarField.CLOSE: "el cierre",
    BarField.VOLUME: "el volumen",
}
ROLLING = {
    BarField.OPEN: "las aperturas",
    BarField.HIGH: "los máximos",
    BarField.LOW: "los mínimos",
    BarField.CLOSE: "los cierres",
    BarField.VOLUME: "el volumen",
}
SUMMARIES = {
    Summary.MAX: "el valor más alto",
    Summary.MIN: "el valor más bajo",
    Summary.MEAN: "la media",
}
OPS = {
    Op.GT: "es mayor que",
    Op.GTE: "es mayor o igual que",
    Op.LT: "es menor que",
    Op.LTE: "es menor o igual que",
}
TYPES = {"common_stock": "acciones ordinarias", "adr": "ADR", "etf": "ETF"}
DELISTINGS = {
    Delisting.STOP: "el backtest se detiene",
    Delisting.NOTHING: "se supone que no se cobró nada",
    Delisting.LAST_PRICE: "se supone el último precio conocido",
}
PRIORITIES = {
    Priority.DOLLAR_VOLUME: "Primero la que más dinero negoció de media; si empatan, por "
    "identificador",
    Priority.INSTRUMENT_ID: "Por identificador de la empresa: un orden fijo, sin más significado",
}


class Line(BaseModel):
    section: str
    label: str
    text: str


class LineChange(BaseModel):
    section: str
    label: str
    before: str | None
    after: str | None


class Problem(BaseModel):
    path: str
    message: str


def number(value: Decimal) -> str:
    """1234567.5 as 1.234.567,5."""
    return f"{value.normalize():,f}".translate(str.maketrans(",.", ".,"))


def percent(value: Decimal) -> str:
    return f"{number(value * 100)} %"


def usd(value: Decimal) -> str:
    return f"{number(value)} USD"


def day(value: date) -> str:
    return f"{value.day:02d}/{value.month:02d}/{value.year}"


def sessions(count: int) -> str:
    return "1 sesión" if count == 1 else f"{count} sesiones"


def _operand(
    operand: BarValue | Rolling | Change | Number, left: BarValue | Rolling | Change
) -> str:
    match operand:
        case BarValue(field=field, sessions_ago=0):
            return FIELDS[field]
        case BarValue(field=field, sessions_ago=ago):
            return f"{FIELDS[field]} de hace {sessions(ago)}"
        case Change(sessions=count):
            return f"el cambio del cierre en {sessions(count)}"
        case Rolling():
            when = (
                f"las últimas {operand.sessions} sesiones, contando la del día"
                if operand.includes_today
                else f"las {operand.sessions} sesiones anteriores, sin contar la del día"
            )
            what = SUMMARIES[operand.summary]
            of = (
                "del volumen"
                if operand.field == BarField.VOLUME
                else f"de {ROLLING[operand.field]}"
            )
            base = f"{what} {of} en {when}"
            return base if operand.times == 1 else f"{number(operand.times)} veces {base}"
        case Number(value=value):
            if isinstance(left, Change):
                return percent(value)
            if left.field == BarField.VOLUME:
                return f"{number(value)} acciones"
            return usd(value)


def condition(rule: Condition) -> str:
    text = f"{_operand(rule.left, rule.left)} {OPS[rule.op]} {_operand(rule.right, rule.left)}"
    return text[0].upper() + text[1:]


def rules(definition: StrategyRules) -> list[Line]:
    d, lines = definition, list[Line]()

    def add(section: str, label: str, text: str) -> None:
        lines.append(Line(section=section, label=label, text=text))

    add("Idea", "Nombre", d.metadata.title)
    add("Idea", "Hipótesis", d.metadata.hypothesis)
    add("Idea", "Se descarta si", d.metadata.refuted_if)

    u = d.universe
    add("Universo", "Bolsas", " y ".join(u.exchanges))
    add("Universo", "Instrumentos", ", ".join(TYPES[t] for t in u.instrument_types))
    add(
        "Universo",
        "Cierre mínimo",
        f"{usd(u.minimum_close)}, sin ajustar" if u.minimum_close else "Sin límite",
    )
    if cap := u.market_cap:
        low = f"desde {usd(cap.minimum)}" if cap.minimum else ""
        high = f"hasta {usd(cap.maximum)}" if cap.maximum else ""
        text = " ".join(filter(None, [low, high]))
        text += ". Solo la publicada hasta ese día; si no se conocía, la empresa queda fuera"
        add("Universo", "Capitalización", text[0].upper() + text[1:])
    else:
        add("Universo", "Capitalización", "Sin límite")
    add(
        "Universo",
        "Dinero negociado",
        f"Media de al menos {usd(u.liquidity.minimum_dollar_volume)} en las "
        f"{u.liquidity.sessions} sesiones anteriores"
        if u.liquidity
        else "Sin límite",
    )

    add("Entrada", "Cuándo se decide", "Con la sesión cerrada, y solo con lo sabido hasta entonces")
    add(
        "Entrada",
        "Precios de varios días",
        "Ajustados por los splits ya en vigor ese día. Los dividendos no se descuentan",
    )
    for index, rule in enumerate(d.entry.all, 1):
        add("Entrada", f"Condición {index}", condition(rule))
    add("Entrada", "Cuándo se compra", "En la apertura de la sesión siguiente")
    add("Entrada", "Si no hay precio", "La compra se cancela")

    for index, rule in enumerate(d.exit.any, 1):
        add("Salida", f"Condición {index}", condition(rule))
    add("Salida", "Tiempo máximo", f"{sessions(d.exit.max_sessions)}, contando la de la compra")
    add("Salida", "Cuándo se vende", "En la apertura siguiente a la primera que se cumpla")
    add("Salida", "Si no hay precio", "Se vuelve a intentar en la sesión siguiente")
    add(
        "Salida",
        "Si la excluyen de bolsa",
        f"Se cobra lo anunciado. Si no se sabe, {DELISTINGS[d.exit.delisting]}",
    )

    s, p = d.sizing, d.portfolio
    add("Tamaño", "Capital inicial", usd(s.initial_cash))
    add("Tamaño", "Máximo por posición", f"{percent(s.position_fraction)} del patrimonio")
    if s.risk:
        add(
            "Tamaño",
            "Ajuste por volatilidad",
            f"Que una caída de {number(s.risk.atr_times)} ATR de {s.risk.atr_sessions} sesiones "
            f"suponga el {percent(s.risk.fraction)} del patrimonio. No limita la pérdida real",
        )
    else:
        add("Tamaño", "Ajuste por volatilidad", "No")
    add("Tamaño", "Posiciones a la vez", f"{p.max_positions} como máximo")
    add(
        "Tamaño",
        "Límite por volumen",
        f"{percent(p.volume_fraction)} del volumen medio de las últimas "
        f"{p.volume_sessions} sesiones conocidas",
    )
    add("Tamaño", "Si hay más señales que sitio", PRIORITIES[p.priority])
    add("Tamaño", "Dinero prestado y ventas en corto", "No")

    c = d.costs
    add("Costes", "Comisión", f"{usd(c.commission_per_order)} por orden")
    for label, value in (
        ("optimista", c.slippage_bps_optimistic),
        ("base", c.slippage_bps_base),
        ("de estrés", c.slippage_bps_stress),
    ):
        add("Costes", f"Slippage {label}", f"{percent(value / 10_000)} en contra en cada orden")

    if isinstance(d, StrategyDefinition):
        v = d.validation
        add("Periodo", "Datos", f"Conjunto {str(v.snapshot_id)[:8]}")
        add("Periodo", "Para ajustar", f"Del {day(v.start)} al {day(v.in_sample_end)}")
        add("Periodo", "Prueba final", f"Del {day(v.out_of_sample_start)} al {day(v.end)}")
    return lines


def changes(before: StrategyDefinition, after: StrategyDefinition) -> list[LineChange]:
    old = {(line.section, line.label): line.text for line in rules(before)}
    new = {(line.section, line.label): line.text for line in rules(after)}
    # The full identifier: two datasets can start with the same characters.
    data = ("Periodo", "Datos")
    if before.validation.snapshot_id != after.validation.snapshot_id and old[data] == new[data]:
        old[data], new[data] = str(before.validation.snapshot_id), str(after.validation.snapshot_id)
    order = list(new) + [k for k in old if k not in new]
    sections = list(dict.fromkeys(section for section, _ in order))
    return [
        LineChange(section=k[0], label=k[1], before=old.get(k), after=new.get(k))
        for k in sorted(order, key=lambda k: sections.index(k[0]))
        if old.get(k) != new.get(k)
    ]


_MESSAGES = {
    "missing": "Falta por definir.",
    "extra_forbidden": "Esta regla no existe en la aplicación.",
    "literal_error": "No se admite. En la aplicación esta regla es fija.",
    "enum": "No es una de las opciones.",
    "union_tag_invalid": "Ese tipo de medida no existe.",
    "union_tag_not_found": "Falta elegir la medida.",
    "too_short": "Falta al menos una.",
    "too_long": "Hay demasiadas.",
    "string_too_short": "Falta por escribir.",
    "string_too_long": "El texto es demasiado largo.",
    "greater_than": "Debe ser mayor que {gt}.",
    "greater_than_equal": "Debe ser {ge} como mínimo.",
    "less_than": "Debe ser menor que {lt}.",
    "less_than_equal": "Debe ser {le} como máximo.",
    "decimal_max_places": "Tiene demasiados decimales.",
}
LIMITS = {"gt", "ge", "lt", "le"}
_OURS = {
    "same_operand",
    "different_units",
    "no_limits",
    "reversed",
    "cost_order",
    "date_order",
}


def _limit(value: object) -> str:
    """Pydantic gives dates as text, and some decimals as `Decimal('0.1')`."""
    text = re.sub(r"^Decimal\('(.+)'\)$", r"\1", str(value))
    try:
        return day(date.fromisoformat(text)) if "-" in text[1:] else number(Decimal(text))
    except (ValueError, ArithmeticError):
        return text


def problems(error: ValidationError) -> list[Problem]:
    """Never with what was sent: only where it is and what is wrong."""
    found = []
    for e in error.errors(include_url=False, include_input=False):
        kind, limits = e["type"], {k: _limit(v) for k, v in e.get("ctx", {}).items() if k in LIMITS}
        # A null number is a field left empty, not a wrong type.
        message = (
            e["msg"] if kind in _OURS else _MESSAGES.get(kind, "Falta, o no es un valor válido.")
        )
        found.append(Problem(path=".".join(map(str, e["loc"])), message=message.format_map(limits)))
    return found
