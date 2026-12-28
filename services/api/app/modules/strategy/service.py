"""Strategies: complete rules, reviewed by a person and kept as versions that do not change."""

import uuid
from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.market import service as market
from app.modules.market.calendar import sessions_between
from app.modules.market.models import QualityReport
from app.modules.market.quality import RULES_VERSION
from app.modules.research.models import ResearchCase
from app.modules.strategy import describe
from app.modules.strategy.describe import LineChange
from app.modules.strategy.dsl import Delisting, StrategyDefinition, digest, sessions_needed, to_json
from app.modules.strategy.models import Strategy, StrategyVersion
from app.modules.strategy.schemas import (
    Check,
    Origin,
    OriginOut,
    RecordedVersion,
    Review,
    ReviewIn,
    StrategyIn,
    StrategyOut,
    StrategyRecord,
    StrategySummary,
    StrategyVersionOut,
    VersionIn,
    VersionRef,
)
from app.modules.strategy.templates import TEMPLATES

MAX_STRATEGIES = 100
MAX_VERSIONS = 200


def blockers(db: Session, user_id: uuid.UUID, definition: StrategyDefinition) -> list[str]:
    """Why these rules cannot be simulated with their data."""
    return [c.message for c in _data_checks(db, user_id, definition) if c.level == "blocks"]


def _data_checks(db: Session, user_id: uuid.UUID, definition: StrategyDefinition) -> list[Check]:
    """Whether the data can answer these rules. Saving does not depend on it: the data change."""
    v = definition.validation
    try:
        snapshot, source = market.usable_snapshot(db, v.snapshot_id, user_id)
    except ApiError as error:
        return [Check(level="blocks", message=error.message)]
    found = []
    if v.start < snapshot.first_session or v.end > snapshot.last_session:
        found.append(
            Check(
                level="blocks",
                message=f"Estos datos van del {describe.day(snapshot.first_session)} al "
                f"{describe.day(snapshot.last_session)}, y las fechas se salen.",
            )
        )
    else:
        needed = sessions_needed(definition)
        before = len(sessions_between(snapshot.first_session, v.start)) - 1
        if before < needed:
            found.append(
                Check(
                    level="warning",
                    message=f"Las reglas miran {describe.sessions(needed)} atrás y antes del "
                    f"inicio solo hay {before}. Al principio no habrá señales.",
                )
            )
    report = db.get(QualityReport, (snapshot.id, RULES_VERSION))
    coverage: dict[str, Any] = report.coverage if report else {}
    if definition.universe.market_cap:
        known, total = coverage.get("with_market_cap", 0), coverage.get("instruments", 0)
        if not known:
            found.append(
                Check(
                    level="blocks",
                    message="Estos datos no tienen capitalización histórica. Quita ese filtro o "
                    "elige otros: no se usa la actual en su lugar.",
                )
            )
        elif known < total:
            found.append(
                Check(
                    level="warning",
                    message=f"Solo {known} de {total} empresas tienen capitalización histórica en "
                    "algún momento. Las demás quedarán fuera.",
                )
            )
    if not coverage.get("universe_complete"):
        found.append(
            Check(
                level="warning",
                message="No está demostrado que los datos incluyan las empresas que dejaron de "
                "cotizar. Cualquier resultado será solo exploratorio.",
            )
        )
    if source.synthetic:
        found.append(
            Check(
                level="warning",
                message="SINTÉTICO/DEMO: datos inventados. No dirán nada sobre el mercado real.",
            )
        )
    return found


def _rule_checks(definition: StrategyDefinition) -> list[Check]:
    d, found = definition, list[str]()
    if not d.exit.any:
        found.append("La única salida es el tiempo máximo: una caída no hace vender antes.")
    if d.sizing.position_fraction * d.portfolio.max_positions > 1:
        found.append(
            "Las posiciones a la vez suman más del 100 % del patrimonio. Cuando falte dinero, "
            "habrá compras que no se harán."
        )
    elif d.sizing.position_fraction * d.portfolio.max_positions > Decimal("0.95"):
        found.append(
            "Casi todo el dinero puede estar invertido. Si el precio sube al abrir y no alcanza, "
            "la compra se rechaza."
        )
    if d.sizing.position_fraction > Decimal("0.25"):
        found.append("Una sola empresa puede pesar más de la cuarta parte del patrimonio.")
    if not d.costs.commission_per_order and not d.costs.slippage_bps_base:
        found.append("Sin costes, el resultado será mejor de lo que habría sido posible.")
    if len(d.entry.all) + len(d.exit.any) > 6:
        found.append(
            "Con tantas condiciones es fácil describir el pasado en vez de encontrar algo que se "
            "repita."
        )
    if d.exit.delisting is Delisting.LAST_PRICE:
        found.append(
            "Si una empresa sale de bolsa sin que se sepa cuánto se cobró, supones el último "
            "precio. Suele ser optimista: compáralo con no cobrar nada."
        )
    if d.universe.liquidity is None:
        found.append(
            "Sin un mínimo de dinero negociado pueden entrar empresas que casi no se compran ni "
            "se venden."
        )
    return [Check(level="warning", message=message) for message in found]


def checks(db: Session, user_id: uuid.UUID, definition: StrategyDefinition) -> list[Check]:
    return [*_data_checks(db, user_id, definition), *_rule_checks(definition)]


def review(db: Session, user_id: uuid.UUID, request: ReviewIn) -> Review:
    """Nothing is saved. It is what the person reads before saying that they have reviewed it."""
    base = (
        _version(db, _mine(db, user_id, request.against.strategy_id).id, request.against.version)
        if request.against
        else None
    )
    try:
        definition = StrategyDefinition.model_validate(request.definition)
    except ValidationError as error:
        return Review(
            problems=describe.problems(error), lines=[], checks=[], changes=None, sha256=None
        )
    return Review(
        problems=[],
        lines=describe.rules(definition),
        checks=checks(db, user_id, definition),
        changes=describe.changes(_definition(base), definition) if base else None,
        sha256=digest(definition),
    )


def _definition(row: StrategyVersion) -> StrategyDefinition:
    return StrategyDefinition.model_validate(row.definition)


def _mine(db: Session, user_id: uuid.UUID, key: uuid.UUID, *, locked: bool = False) -> Strategy:
    query = select(Strategy).where(Strategy.id == key, Strategy.user_id == user_id)
    found = db.scalars(query.with_for_update() if locked else query).first()
    if found is None:
        raise ApiError(404, "NOT_FOUND", "No existe esa estrategia.")
    return found


def owned(db: Session, user_id: uuid.UUID, key: uuid.UUID) -> Strategy:
    """The person's own strategy, locked until the end of the transaction."""
    return _mine(db, user_id, key, locked=True)


def _version(db: Session, key: uuid.UUID, number: int) -> StrategyVersion:
    found = db.get(StrategyVersion, (key, number))
    if found is None:
        raise ApiError(404, "NOT_FOUND", "No existe esa versión.")
    return found


def read_definition(
    db: Session, user_id: uuid.UUID, key: uuid.UUID, number: int
) -> StrategyDefinition:
    return _definition(_version(db, _mine(db, user_id, key).id, number))


def _versions(db: Session, key: uuid.UUID) -> Sequence[StrategyVersion]:
    query = select(StrategyVersion).where(StrategyVersion.strategy_id == key)
    return db.scalars(query.order_by(StrategyVersion.number.desc())).all()


def _check_origin(db: Session, user_id: uuid.UUID, origin: Origin) -> None:
    if origin.template_id and origin.template_id not in {t.id for t in TEMPLATES}:
        raise ApiError(404, "NOT_FOUND", "No existe esa plantilla.")
    if origin.case_id:
        case = db.get(ResearchCase, origin.case_id)
        if case is None or case.user_id != user_id:
            raise ApiError(404, "NOT_FOUND", "No existe ese caso.")
    if origin.copied_from and origin.copied_version:
        _version(db, _mine(db, user_id, origin.copied_from).id, origin.copied_version)


def _add(
    db: Session, key: uuid.UUID, number: int, definition: StrategyDefinition, reason: str
) -> None:
    db.add(
        StrategyVersion(
            strategy_id=key,
            number=number,
            definition=to_json(definition),
            definition_sha256=digest(definition),
            reason=reason,
        )
    )


def create(db: Session, user_id: uuid.UUID, request: StrategyIn) -> StrategyOut:
    count = db.scalar(select(func.count()).select_from(Strategy).where(Strategy.user_id == user_id))
    if (count or 0) >= MAX_STRATEGIES:
        raise ApiError(
            409,
            "TOO_MANY_STRATEGIES",
            f"Puedes tener {MAX_STRATEGIES} estrategias. Borra alguna antes.",
        )
    _check_origin(db, user_id, request.origin)
    origin = request.origin.model_dump()
    strategy = Strategy(user_id=user_id, origin=origin.pop("kind"), **origin)
    db.add(strategy)
    db.flush()
    _add(db, strategy.id, 1, request.definition, "Primera versión")
    db.commit()
    return read(db, user_id, strategy.id)


def add_version(db: Session, user_id: uuid.UUID, key: uuid.UUID, request: VersionIn) -> StrategyOut:
    strategy = _mine(db, user_id, key, locked=True)  # two tabs cannot write the same version
    last = _versions(db, key)[0]
    if request.base_version != last.number:
        raise ApiError(
            409,
            "STRATEGY_CHANGED",
            "Hay una versión más nueva de esta estrategia. Ábrela antes de cambiarla.",
        )
    if digest(request.definition) == last.definition_sha256:
        raise ApiError(409, "NOTHING_CHANGED", "No has cambiado ninguna regla.")
    if last.number >= MAX_VERSIONS:
        raise ApiError(
            409,
            "TOO_MANY_VERSIONS",
            f"Una estrategia guarda {MAX_VERSIONS} versiones. Duplícala para seguir.",
        )
    _add(db, strategy.id, last.number + 1, request.definition, request.reason)
    db.commit()
    return read(db, user_id, key)


def _summary(strategy: Strategy, last: StrategyVersion) -> StrategySummary:
    metadata = last.definition["metadata"]
    return StrategySummary(
        id=strategy.id,
        title=metadata["title"],
        hypothesis=metadata["hypothesis"],
        created_at=strategy.created_at,
        updated_at=last.created_at,
        versions=last.number,
    )


def my_strategies(db: Session, user_id: uuid.UUID) -> list[StrategySummary]:
    rows = db.execute(
        select(Strategy, StrategyVersion)
        .join(StrategyVersion, StrategyVersion.strategy_id == Strategy.id)
        .where(Strategy.user_id == user_id)
        .ext(distinct_on(Strategy.id))
        .order_by(Strategy.id, StrategyVersion.number.desc())
    )
    found = [_summary(*row) for row in rows]
    return sorted(found, key=lambda s: (s.updated_at, s.id), reverse=True)


def _ref(row: StrategyVersion) -> VersionRef:
    return VersionRef(
        number=row.number,
        created_at=row.created_at,
        reason=row.reason,
        sha256=row.definition_sha256,
    )


def _full(db: Session, user_id: uuid.UUID, row: StrategyVersion) -> StrategyVersionOut:
    definition = _definition(row)
    return StrategyVersionOut(
        **_ref(row).model_dump(),
        definition=definition,
        lines=describe.rules(definition),
        checks=checks(db, user_id, definition),
    )


def _origin(strategy: Strategy) -> OriginOut:
    return OriginOut(
        kind=strategy.origin,
        template_id=strategy.template_id,
        case_id=strategy.case_id,
        copied_from=strategy.copied_from,
        copied_version=strategy.copied_version,
    )


def read(db: Session, user_id: uuid.UUID, key: uuid.UUID) -> StrategyOut:
    strategy = _mine(db, user_id, key)
    versions = _versions(db, key)
    return StrategyOut(
        **_summary(strategy, versions[0]).model_dump(),
        origin=_origin(strategy),
        history=[_ref(row) for row in versions],
        version=_full(db, user_id, versions[0]),
    )


def read_version(
    db: Session, user_id: uuid.UUID, key: uuid.UUID, number: int
) -> StrategyVersionOut:
    return _full(db, user_id, _version(db, _mine(db, user_id, key).id, number))


def compare(
    db: Session, user_id: uuid.UUID, key: uuid.UUID, before: int, after: int
) -> list[LineChange]:
    mine = _mine(db, user_id, key).id
    old, new = _version(db, mine, before), _version(db, mine, after)
    return describe.changes(_definition(old), _definition(new))


def delete(db: Session, user_id: uuid.UUID, key: uuid.UUID) -> None:
    db.delete(_mine(db, user_id, key))
    db.commit()


def export(db: Session, user_id: uuid.UUID) -> list[StrategyRecord]:
    query = select(Strategy).where(Strategy.user_id == user_id).order_by(Strategy.created_at)
    return [
        StrategyRecord(
            id=one.id,
            created_at=one.created_at,
            origin=_origin(one),
            versions=[
                RecordedVersion(**_ref(row).model_dump(), definition=row.definition)
                for row in _versions(db, one.id)
            ],
        )
        for one in db.scalars(query)
    ]
