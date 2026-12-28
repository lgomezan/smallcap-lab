"""Putting several results side by side, without naming a winner, and the file that proves them."""

import csv
import io
import uuid
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.backtest import journal, looks, metrics, nearby, runs
from app.modules.backtest.engine import ENGINE_VERSION, plain
from app.modules.backtest.models import BacktestResult, BacktestRun, Part, Status
from app.modules.backtest.schemas import (
    Audit,
    AuditedRun,
    AuditedVersion,
    ComparedRun,
    Comparison,
    CostRow,
    DatasetUsed,
    Failure,
    FinalTest,
    Robustness,
    RuleDifferences,
    RunBrief,
    Sensitivity,
    SensitivityPoint,
)
from app.modules.backtest.service import SCENARIOS, period
from app.modules.backtest.verdict import judge
from app.modules.market import service as market
from app.modules.strategy import service as strategies
from app.modules.strategy.describe import changes, day, rules
from app.modules.strategy.dsl import StrategyDefinition, digest, to_json

LABEL = "SINTETICO/DEMO"
PARTS = {Part.IN_SAMPLE: "ajuste", Part.OUT_OF_SAMPLE: "prueba final"}

ASSUMPTIONS = [
    "Decide con la sesión cerrada y ejecuta en la apertura de la siguiente.",
    "Solo compra, con dinero propio y acciones enteras.",
    "El slippage es un porcentaje fijo en contra en cada orden. Es un supuesto, no una medida.",
    "La comisión es una cantidad fija por orden.",
    "Una orden no puede superar una parte del volumen reciente.",
    "Los precios de varios días se ajustan solo por los splits ya en vigor.",
    "Las posiciones abiertas al final se valoran al cierre, sin venderlas.",
]
LIMITATIONS = [
    "Con precios diarios no se sabe qué pasó dentro de la sesión: no hay stops intradía.",
    "No se mide cuánto movería el precio una orden propia.",
    "No incluye impuestos, cambio de divisa ni intereses del dinero sin invertir.",
    "No se compara con ningún índice y no hay ratio de Sharpe: faltan esos datos.",
    "Los valores cercanos solo se prueban de uno en uno y en la parte de ajuste.",
    "La aplicación solo sabe qué fechas has visto en ella, no lo que hayas mirado en otro sitio.",
]


class _Found:
    """The runs of a version, each with its result if there is one that can be used."""

    def __init__(self, db: Session, user_id: uuid.UUID, briefs: Sequence[RunBrief]) -> None:
        keys = [brief.id for brief in briefs]
        query = select(BacktestResult).where(BacktestResult.run_id.in_(keys))
        self.results = {result.run_id: result for result in db.scalars(query)}
        query_runs = select(BacktestRun).where(BacktestRun.id.in_(keys))
        rows = {run.id: run for run in db.scalars(query_runs)}
        self.runs = rows
        self.done = [self._compared(db, brief, rows[brief.id]) for brief in briefs]

    def _compared(self, db: Session, brief: RunBrief, run: BacktestRun) -> ComparedRun:
        definition = runs.definition_of(db, run)
        start, end = period(definition, brief.part)
        result = self.results.get(run.id) if brief.headline else None
        initial = definition.sizing.initial_cash
        used = result.manifest["dataset"] if result else None
        return ComparedRun(
            run=brief,
            start=start,
            end=end,
            initial_cash=plain(initial),
            metrics=metrics.report(result.outcome, initial).metrics if result else None,
            dataset=DatasetUsed(**{k: used[k] for k in DatasetUsed.model_fields}) if used else None,
            result_sha256=result.result_sha256 if result else None,
        )


def _best_known(found: Sequence[ComparedRun]) -> ComparedRun | None:
    """The last one with a result; without any, the last one asked for."""
    return next((d for d in found if d.metrics), found[0] if found else None)


def robustness(db: Session, user_id: uuid.UUID, strategy_id: uuid.UUID, version: int) -> Robustness:
    definition = runs.version_of(db, user_id, strategy_id, version)
    briefs = runs.my_runs(db, user_id, strategy_id, version)
    return _robustness(
        db, user_id, strategy_id, version, definition, _Found(db, user_id, briefs).done
    )


def _robustness(
    db: Session,
    user_id: uuid.UUID,
    strategy_id: uuid.UUID,
    version: int,
    definition: StrategyDefinition,
    done: Sequence[ComparedRun],
) -> Robustness:
    adjusted = [d for d in done if d.run.part is Part.IN_SAMPLE and not d.run.change]
    costs = [
        CostRow(
            scenario=scenario,
            slippage=plain(getattr(definition.costs, f"slippage_bps_{scenario}") / 10_000),
            done=_best_known([d for d in adjusted if d.run.scenario == scenario]),
        )
        for scenario in SCENARIOS.values()
    ]
    original = next(row.done for row in costs if row.scenario == "base")
    sensitivity = _sensitivity(definition, done, original)
    final = _final_test(db, user_id, strategy_id, version, definition, done)
    blockers = strategies.blockers(db, user_id, definition)
    synthetic, complete, caps = _data(db, user_id, definition, usable=not blockers)
    return Robustness(
        label=LABEL if synthetic else None,
        strategy_id=strategy_id,
        version=version,
        title=definition.metadata.title,
        refuted_if=definition.metadata.refuted_if,
        blockers=blockers,
        verdict=judge(
            blocked=bool(blockers),
            synthetic=synthetic,
            universe_complete=complete,
            caps=caps,
            costs=costs,
            sensitivity=sensitivity,
            final=final,
        ),
        costs=costs,
        final_test=final,
        sensitivity=sensitivity,
    )


def _data(
    db: Session, user_id: uuid.UUID, definition: StrategyDefinition, *, usable: bool
) -> tuple[bool, bool, tuple[int, int] | None]:
    if not usable:
        return False, False, None
    snapshot, source = market.usable_snapshot(db, definition.validation.snapshot_id, user_id)
    coverage = market.coverage(db, snapshot)
    caps = None
    if definition.universe.market_cap:
        caps = coverage.get("with_market_cap", 0), coverage.get("instruments", 0)
    return source.synthetic, market.universe_complete(db, snapshot), caps


def _sensitivity(
    definition: StrategyDefinition, done: Sequence[ComparedRun], original: ComparedRun | None
) -> list[Sensitivity]:
    tried: dict[tuple[str, str], list[ComparedRun]] = {}
    for one in done:
        if one.run.change:
            tried.setdefault((one.run.change.path, one.run.change.value), []).append(one)
    found = []
    for parameter in nearby.parameters(definition):
        points = [
            SensitivityPoint(
                value=value,
                original=False,
                done=_best_known(tried.get((parameter.path, value), [])),
            )
            for value in parameter.nearby
        ]
        points.append(SensitivityPoint(value=parameter.value, original=True, done=original))
        points.sort(key=lambda p: Decimal(p.value))
        found.append(Sensitivity(parameter=parameter, points=points))
    return found


def _final_test(
    db: Session,
    user_id: uuid.UUID,
    strategy_id: uuid.UUID,
    version: int,
    definition: StrategyDefinition,
    done: Sequence[ComparedRun],
) -> FinalTest:
    final = [d for d in done if d.run.part is Part.OUT_OF_SAMPLE]
    dates = period(definition, Part.OUT_OF_SAMPLE)
    reason = runs.not_ready(db, user_id, strategy_id, version, SCENARIOS["base"])
    opened = [d for d in final if d.run.status is Status.SUCCEEDED]
    if opened:
        # As they were the first time: what was seen later does not spoil what was seen before.
        notices = looks.notices_of(db, db.get_one(BacktestRun, opened[-1].run.id))
    else:
        try:
            snapshot, _ = market.usable_snapshot(db, definition.validation.snapshot_id, user_id)
            own = (strategy_id, version)
            now = datetime.now(UTC)
            notices = looks.notices(db, user_id, own, snapshot.source_id, dates, now)
        except ApiError:
            notices = []
    return FinalTest(
        start=dates[0],
        end=dates[1],
        ready=reason is None,
        reason=reason,
        notices=notices,
        done=[
            best
            for scenario in SCENARIOS.values()
            if (best := _best_known([d for d in final if d.run.scenario == scenario]))
        ],
    )


# Comparing


def compare(db: Session, user_id: uuid.UUID, keys: Sequence[uuid.UUID]) -> Comparison:
    keys = list(dict.fromkeys(keys))
    if len(keys) < 2:
        raise ApiError(422, "TOO_FEW", "Elige al menos dos backtests distintos.")
    briefs = [runs.brief(db, user_id, key) for key in keys]
    found = _Found(db, user_id, briefs)
    if any(d.metrics is None for d in found.done):
        raise ApiError(409, "NO_RESULT", "Alguno de esos backtests no tiene un resultado.")
    definitions = [runs.definition_of(db, found.runs[key]) for key in keys]
    manifests = [found.results[key].manifest for key in keys]
    label = LABEL if any(m["label"] for m in manifests) else None
    return Comparison(
        label=label,
        warnings=_differences(found.done, definitions, [m["engine"] for m in manifests], label),
        runs=found.done,
        differences=[
            RuleDifferences(run_id=key, changes=changes(definitions[0], other))
            for key, other in zip(keys[1:], definitions[1:], strict=True)
        ],
    )


def _differences(
    done: Sequence[ComparedRun],
    definitions: Sequence[StrategyDefinition],
    engines: Sequence[str],
    label: str | None,
) -> list[str]:
    """Everything, apart from the rules, that could explain a different figure."""
    found = []
    if label:
        found.append("Los precios y las empresas son inventados. No dice nada del mercado real.")
    unlike = [
        name
        for name, values in (
            ("los datos", [d.dataset.checksum if d.dataset else "" for d in done]),
            ("las fechas", [(d.start, d.end) for d in done]),
            (
                "los costes",
                [_costs(d.run.scenario, s) for d, s in zip(done, definitions, strict=True)],
            ),
            ("el capital inicial", [d.initial_cash for d in done]),
            ("el universo de empresas", [s.universe.model_dump_json() for s in definitions]),
            ("la versión del motor", list(engines)),
        )
        if len(set(values)) > 1
    ]
    if unlike:
        text = unlike[0] if len(unlike) == 1 else f"{', '.join(unlike[:-1])} y {unlike[-1]}"
        found.append(
            f"No se comparan en igualdad: cambian {text}. La diferencia puede venir de ahí y no "
            "de las reglas."
        )
    found.append(
        "Quedarse con el que más gana de varios intentos favorece al que tuvo suerte. Compruébalo "
        "con fechas que no hayas usado."
    )
    return found


def _costs(scenario: str, definition: StrategyDefinition) -> tuple[Decimal, Decimal]:
    costs = definition.costs
    return costs.commission_per_order, getattr(costs, f"slippage_bps_{scenario}")


def compare_csv(comparison: Comparison) -> str:
    """Every row says what it is and with which data: a table loses its title easily."""
    text = io.StringIO()
    csv.writer(text, lineterminator="\r\n").writerows(_table(comparison))
    return text.getvalue()


def _table(comparison: Comparison) -> Iterator[list[str]]:
    names = [m.key for m in comparison.runs[0].metrics or []]
    yield [
        "etiqueta", "estrategia", "version", "variante", "parte", "costes", "desde", "hasta",
        "capital_usd", "fuente", "version_datos", "huella_datos", "huella_resultado", *names,
        "avisos",
    ]  # fmt: skip
    for one in comparison.runs:
        run, used = one.run, one.dataset
        yield [
            comparison.label or "",
            safe(run.title),
            str(run.version),
            safe(run.change.text) if run.change else "",
            PARTS[run.part],
            run.scenario,
            one.start.isoformat(),
            one.end.isoformat(),
            one.initial_cash,
            safe(used.source) if used else "",
            used.version if used else "",
            used.checksum if used else "",
            one.result_sha256 or "",
            *(m.value if m.value is not None else "N/A" for m in one.metrics or []),
            " ".join(comparison.warnings),
        ]


def safe(text: str) -> str:
    """A spreadsheet would run a name that starts like a formula."""
    return f"'{text}" if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


# The file to check it all


def audit(db: Session, user_id: uuid.UUID, strategy_id: uuid.UUID, version: int) -> Audit:
    definition = runs.version_of(db, user_id, strategy_id, version)
    found = _Found(db, user_id, runs.my_runs(db, user_id, strategy_id, version))
    lab = _robustness(db, user_id, strategy_id, version, definition, found.done)
    if lab.blockers:
        raise ApiError(409, "CANNOT_SIMULATE", " ".join(lab.blockers))
    snapshot, source = market.usable_snapshot(db, definition.validation.snapshot_id, user_id)
    audited = []
    for one in reversed(found.done):
        run = found.runs[one.run.id]
        result = found.results.get(run.id)
        audited.append(
            AuditedRun(
                done=one,
                failure=Failure(code=run.error_code, message=run.error_message or "")
                if run.error_code
                else None,
                manifest=result.manifest if result else None,
            )
        )
    return Audit(
        label=lab.label,
        notice=runs.NOTICE,
        generated_at=datetime.now(UTC),
        title=lab.title,
        version=version,
        strategy_sha256=digest(definition),
        strategy=to_json(definition),
        versions=[
            AuditedVersion(**ref.model_dump())
            for ref in reversed(strategies.read(db, user_id, strategy_id).history)
        ],
        engine=ENGINE_VERSION,
        dataset={
            "source": source.name,
            "version": snapshot.version,
            "checksum": snapshot.checksum,
            "synthetic": source.synthetic,
            "calendar": snapshot.calendar_version,
            "coverage": market.coverage(db, snapshot),
        },
        verdict=lab.verdict,
        assumptions=ASSUMPTIONS,
        limitations=LIMITATIONS,
        seen=looks.seen(db, user_id, strategy_id),
        final_test=lab.final_test,
        runs=audited,
        journal=list(reversed(journal.entries(db, user_id, strategy_id))),
    )


STATES = {"ok": "Bien", "warning": "Atención", "pending": "Pendiente"}
STATUSES = {
    Status.QUEUED: "en cola",
    Status.RUNNING: "en marcha",
    Status.SUCCEEDED: "terminado",
    Status.FAILED: "sin resultado",
    Status.CANCELLED: "cancelado",
}
COSTS = {"optimistic": "optimistas", "base": "base", "stress": "de estrés"}


def report(found: Audit, definition: StrategyDefinition) -> str:
    """The same audit, to be read by a person."""
    mark = "SINTÉTICO/DEMO · " if found.label else ""
    lines = [
        f"# {mark}Informe de «{_flat(found.title)}», versión {found.version}",
        "",
        f"**{found.verdict.title}.** {found.verdict.text}",
        "",
        found.notice,
        "",
        "## Comprobaciones",
        "",
        *(f"- **{c.label}: {STATES[c.state].lower()}.** {c.text}" for c in found.verdict.checks),
        "",
        "## Reglas",
        "",
        *(
            f"- **{line.section}, {line.label.lower()}:** {_flat(line.text)}"
            for line in rules(definition)
        ),
        "",
        "## Backtests",
        "",
        "Resultados que has visto con cualquier versión, incluidos los que borraste: "
        f"{found.seen.in_sample} de ajuste y {found.seen.out_of_sample} de prueba final.",
        "",
        "| Parte | Costes | Variante | Fechas | Estado | Resultado neto | Caída máxima | "
        "Operaciones | Profit factor |",
        "|---|---|---|---|---|---|---|---|---|",
        *(_row(one) for one in found.runs),
        "",
        "## Diario",
        "",
        *(_entries(found) or ["Sin entradas."]),
        "",
        "## Supuestos",
        "",
        *(f"- {text}" for text in found.assumptions),
        "",
        "## Límites",
        "",
        *(f"- {text}" for text in found.limitations),
        "",
        "## Para repetirlo",
        "",
        f"- Datos: {found.dataset['source']}, versión {found.dataset['version']}",
        f"- Huella de los datos: `{found.dataset['checksum']}`",
        f"- Huella de las reglas: `{found.strategy_sha256}`",
        f"- Motor: {found.engine}. Calendario: {found.dataset['calendar']}. Sin azar",
        *(
            f"- Huella del resultado ({PARTS[one.done.run.part]}, "
            f"{COSTS[one.done.run.scenario]}{', variante' if one.done.run.change else ''}): "
            f"`{one.done.result_sha256}`"
            for one in found.runs
            if one.done.result_sha256
        ),
        "",
        f"Generado el {day(found.generated_at.date())} (UTC). {mark.replace(' · ', '')}".rstrip(),
        "",
    ]
    return "\n".join(lines)


def _flat(text: str) -> str:
    """What a person wrote cannot start a heading or break a table."""
    return " ".join(text.split()).replace("|", "\\|")


def _row(one: AuditedRun) -> str:
    run = one.done.run
    values = {m.key: m for m in one.done.metrics or []}
    cells = [
        PARTS[run.part],
        COSTS[run.scenario],
        _flat(run.change.text) if run.change else "No",
        f"{day(one.done.start)} a {day(one.done.end)}",
        STATUSES[run.status] + (f": {_flat(one.failure.message)}" if one.failure else ""),
        *(
            metrics.written(values[key]) if key in values else "Sin cifras"
            for key in ("net", "drawdown", "closed", "profit_factor")
        ),
    ]
    return f"| {' | '.join(cells)} |"


def _entries(found: Audit) -> list[str]:
    return [
        text
        for entry in found.journal
        for text in (
            f"### {day(entry.created_at.date())}, versión {entry.version}",
            "",
            *([f"- **Resultado:** {_flat(entry.observed)}"] if entry.observed else []),
            f"- **Qué quería saber:** {_flat(entry.reason)}",
            f"- **Qué he aprendido:** {_flat(entry.lesson)}",
            f"- **Siguiente prueba:** {_flat(entry.next_test)}",
            "",
        )
    ]
