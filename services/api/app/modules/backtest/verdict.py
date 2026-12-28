"""What may be said about a strategy with the evidence there is. It never says that it wins.

Pure, and on purpose it has no level for good news: the best one is that nothing was found against.
"""

from collections.abc import Sequence
from decimal import Decimal
from typing import Literal

from app.modules.backtest.metrics import SMALL_SAMPLE
from app.modules.backtest.models import ACTIVE
from app.modules.backtest.schemas import (
    ComparedRun,
    CostRow,
    Credibility,
    FinalTest,
    Finding,
    Sensitivity,
)

State = Literal["ok", "warning", "pending"]
Level = Literal["closed", "demo", "exploratory", "unfinished", "weak", "no_objections"]

HALF = Decimal("0.5")

LEVELS: dict[Level, tuple[str, str]] = {
    "closed": (
        "Sin conclusión",
        "Los datos no permiten simular estas reglas, o se han bloqueado. Ninguna cifra es de fiar.",
    ),
    "demo": (
        "Ejercicio con datos inventados",
        "Sirve para aprender el método. No permite concluir nada sobre el mercado, salga lo que "
        "salga.",
    ),
    "exploratory": (
        "Solo exploratorio",
        "A los datos les falta historia, y eso suele mejorar el resultado sin motivo. No sirve "
        "para decidir.",
    ),
    "unfinished": ("Comprobación incompleta", "Todavía faltan pruebas de la lista."),
    "weak": ("Evidencia débil", "Alguna comprobación ha salido mal. Lee cuáles antes de seguir."),
    "no_objections": (
        "Sin objeciones automáticas",
        "Las comprobaciones no han encontrado nada en contra. Eso no demuestra que las reglas "
        "vayan a funcionar.",
    ),
}


def value(done: ComparedRun | None, key: str) -> Decimal | None:
    if done is None or done.metrics is None:
        return None
    found = next((m.value for m in done.metrics if m.key == key), None)
    return None if found is None else Decimal(found)


def judge(
    *,
    blocked: bool,
    synthetic: bool,
    universe_complete: bool,
    caps: tuple[int, int] | None,
    costs: Sequence[CostRow],
    sensitivity: Sequence[Sensitivity],
    final: FinalTest,
) -> Credibility:
    """`caps`: companies with a known historical size, and all of them, if the rules use it."""
    base = next((row.done for row in costs if row.scenario == "base"), None)
    checks = [
        _check(
            "real",
            "Datos reales",
            not synthetic,
            "Los precios y las empresas son inventados."
            if synthetic
            else "Vienen de un proveedor.",
        ),
        _check(
            "universe",
            "Empresas que dejaron de cotizar",
            universe_complete,
            "La fuente dice incluirlas."
            if universe_complete
            else "No está demostrado que los datos las incluyan todas.",
        ),
    ]
    known = caps is None or caps[0] == caps[1]
    if caps:
        checks.append(
            _check(
                "point_in_time",
                "Capitalización conocida en su fecha",
                known,
                f"La tienen {caps[0]} de {caps[1]} empresas. Las demás quedan fuera.",
            )
        )
    checks += [
        *_sample(base),
        _costs(costs),
        _sensitivity(base, sensitivity),
        _final(final),
    ]
    states = {check.state for check in checks}
    level: Level
    if blocked:
        level = "closed"
    elif synthetic:
        level = "demo"
    elif not universe_complete or not known:
        level = "exploratory"
    elif "pending" in states:
        level = "unfinished"
    elif "warning" in states:
        level = "weak"
    else:
        level = "no_objections"
    title, text = LEVELS[level]
    return Credibility(level=level, title=title, text=text, checks=checks)


def _check(key: str, label: str, good: bool | None, text: str) -> Finding:
    """None: it has not been tried yet."""
    state: State = "pending" if good is None else "ok" if good else "warning"
    return Finding(key=key, label=label, state=state, text=text)


def _sample(base: ComparedRun | None) -> list[Finding]:
    closed, best = value(base, "closed"), value(base, "best_share")
    if closed is None:
        text = "Falta el backtest de ajuste con los costes base."
        return [_check("sample", "Número de operaciones", None, text)]
    found = [
        _check(
            "sample",
            "Número de operaciones",
            closed >= SMALL_SAMPLE,
            f"{closed} cerradas en el ajuste. Con menos de {SMALL_SAMPLE}, el azar basta para "
            "explicar casi cualquier resultado.",
        )
    ]
    if best is not None:
        found.append(
            _check(
                "one_trade",
                "Reparto de las ganancias",
                best <= HALF,
                f"La mejor operación suma el {round(best * 100)} % de las ganancias.",
            )
        )
    return found


def _costs(rows: Sequence[CostRow]) -> Finding:
    label = "Costes más altos"
    nets = [value(row.done, "net") for row in rows]
    if any(net is None for net in nets):
        return _check("costs", label, None, "Falta algún backtest con los tres costes.")
    stress = next(net for row, net in zip(rows, nets, strict=True) if row.scenario == "stress")
    good = stress is not None and stress > 0
    text = "Con los costes de estrés " + ("sigue ganando." if good else "no gana.")
    return _check("costs", label, good, text)


def _sensitivity(base: ComparedRun | None, tried: Sequence[Sensitivity]) -> Finding:
    label = "Números parecidos"
    done = [
        one
        for one in tried
        if any(not p.original for p in one.points)
        and all(p.original or (p.done and p.done.run.status not in ACTIVE) for p in one.points)
    ]
    net = value(base, "net")
    if not done or net is None:
        text = "Falta mover un poco algún número de las reglas."
        return _check("sensitivity", label, None, text)
    points = [p for one in done for p in one.points if not p.original]
    worse = sum((value(p.done, "net") or Decimal(0)) <= 0 for p in points)
    text = f"{len(points) - worse} de {len(points)} valores cercanos ganan en el ajuste."
    return _check("sensitivity", label, net > 0 and not worse, text)


def _final(final: FinalTest) -> Finding:
    label = "Prueba final"
    base = next((d for d in final.done if d.run.scenario == "base"), None)
    net = value(base, "net")
    if net is None:
        return _check("final", label, None, "Falta la prueba final con los costes base.")
    closed = value(base, "closed") or 0
    problems = [*final.notices]
    if net <= 0:
        problems.append("No gana.")
    if closed < SMALL_SAMPLE:
        problems.append(f"Solo tiene {closed} operaciones cerradas.")
    return _check(
        "final",
        label,
        not problems,
        " ".join(problems) or "Gana, y es la primera vez que se usan esas fechas.",
    )
