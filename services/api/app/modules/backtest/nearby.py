"""The numbers of a strategy that can be moved a little, to see how much a result depends on them.

Pure. The values are fixed steps on both sides, never a search: nothing here looks for the best.
"""

from collections.abc import Iterator
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ValidationError

from app.modules.strategy.describe import condition, number
from app.modules.strategy.dsl import (
    BarValue,
    Change,
    Condition,
    Number,
    Rolling,
    StrategyDefinition,
    to_json,
)

STEPS = (Decimal("-0.2"), Decimal("-0.1"), Decimal("0.1"), Decimal("0.2"))


class Parameter(BaseModel):
    path: str
    label: str
    value: str
    nearby: list[str]


def _numbers(rule: Condition, path: str, label: str) -> Iterator[tuple[str, str, Decimal | int]]:
    for side, operand in (("left", rule.left), ("right", rule.right)):
        where = f"{path}.{side}"
        match operand:
            case BarValue(sessions_ago=ago) if ago:
                yield f"{where}.sessions_ago", f"{label}: sesiones atrás", ago
            case Rolling(sessions=sessions, times=times):
                yield f"{where}.sessions", f"{label}: sesiones", sessions
                if times != 1:
                    yield f"{where}.times", f"{label}: veces", times
            case Change(sessions=sessions):
                yield f"{where}.sessions", f"{label}: sesiones", sessions
            case Number(value=value) if value:
                yield f"{where}.value", f"{label}: límite", value


def _all(definition: StrategyDefinition) -> Iterator[tuple[str, str, Decimal | int]]:
    for section, name, rules in (
        ("entry.all", "Entrada", definition.entry.all),
        ("exit.any", "Salida", definition.exit.any),
    ):
        for index, rule in enumerate(rules):
            label = f"{name}, condición {index + 1} ({condition(rule)})"
            yield from _numbers(rule, f"{section}.{index}", label)
    yield "exit.max_sessions", "Salida, tiempo máximo: sesiones", definition.exit.max_sessions


def _around(value: Decimal | int) -> list[str]:
    if isinstance(value, int):
        step = max(1, round(value * 0.1))
        return [str(value + step * n) for n in (-2, -1, 1, 2)]
    return [
        format((value * (1 + step)).quantize(Decimal("0.000001")).normalize(), "f")
        for step in (STEPS if value > 0 else reversed(STEPS))
    ]


def parameters(definition: StrategyDefinition) -> list[Parameter]:
    found = []
    for path, label, value in _all(definition):
        nearby = [near for near in _around(value) if _with(definition, path, near)]
        if nearby:
            found.append(Parameter(path=path, label=label, value=str(value), nearby=nearby))
    return found


def _with(definition: StrategyDefinition, path: str, value: str) -> StrategyDefinition | None:
    """None if those rules would not be valid: 0 sessions, for instance."""
    rules = to_json(definition)
    *steps, last = path.split(".")
    place: Any = rules
    for step in steps:
        place = place[int(step)] if isinstance(place, list) else place[step]
    place[last] = value
    try:
        return StrategyDefinition.model_validate(rules)
    except ValidationError:
        return None


def changed(definition: StrategyDefinition, path: str, value: str) -> StrategyDefinition:
    """Only a number that the strategy already has, and only to one of its nearby values."""
    known = next((p for p in parameters(definition) if p.path == path), None)
    found = _with(definition, path, value) if known and value in known.nearby else None
    if found is None:
        raise ValueError("not a nearby value")
    return found


def described(path: str, value: str, definition: StrategyDefinition) -> str:
    known = next((p for p in parameters(definition) if p.path == path), None)
    label = known.label if known else path
    return f"{label}: {number(Decimal(value))}"
