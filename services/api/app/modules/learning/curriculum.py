"""Approved curriculum map (PRD 4.1). A module is published once it has a published lesson."""

from collections import Counter
from dataclasses import dataclass

from app.modules.learning.schemas import AcademyModule, Release


@dataclass(frozen=True)
class Module:
    code: str
    title: str
    summary: str
    release: Release


PLAN: tuple[Module, ...] = (
    Module(
        "A01", "Qué es la bolsa", "Acción, ticker, sesión, precio y tipos de orden.", Release.E1
    ),
    Module(
        "A02",
        "Anatomía de las Small Caps",
        "Capitalización, float, dilución y liquidez.",
        Release.E1,
    ),
    Module("A03", "Leer un gráfico", "OHLC, velas, volumen, ajustes y splits.", Release.E1),
    Module(
        "A04", "Riesgo y sesgos", "Drawdown, tamaño de posición, gaps y disciplina.", Release.E1
    ),
    Module("A05", "Catalizadores", "Resultados, 8-K, emisiones, ofertas y fraude.", Release.E2),
    Module(
        "A06", "Indicadores y filtros", "Medias, volumen relativo, ATR y dollar volume.", Release.E2
    ),
    Module(
        "A07", "Exploración histórica", "Buscar en el pasado sin conocer el futuro.", Release.E2
    ),
    Module(
        "A08",
        "Metodología de investigación",
        "Hipótesis falsables, benchmark y casos negativos.",
        Release.E2,
    ),
    Module(
        "A09", "Estrategias objetivas", "Universo, señal, entrada, salida y posición.", Release.E3
    ),
    Module(
        "A10",
        "Fundamentos de backtesting",
        "Look-ahead, supervivencia, ejecución y costes.",
        Release.E3,
    ),
    Module(
        "A11",
        "Estadística de resultados",
        "Expectancy, profit factor y tamaño de muestra.",
        Release.E3,
    ),
    Module("A12", "Validación", "Fuera de muestra, sobreajuste y robustez.", Release.E3),
)


def suggested_before(code: str) -> str | None:
    """A recommendation, never a lock (PRD 4.2)."""
    codes = [module.code for module in PLAN]
    index = codes.index(code)
    return codes[index - 1] if index else None


def academy_modules(lesson_codes: list[str]) -> list[AcademyModule]:
    counts = Counter(lesson_codes)
    return [
        AcademyModule(
            code=m.code,
            title=m.title,
            summary=m.summary,
            planned_release=m.release,
            lessons=counts[m.code],
            published=counts[m.code] > 0,
        )
        for m in PLAN
    ]
