"""Approved curriculum map (PRD 4.1). Titles only: no lesson content exists until E1.2."""

from app.modules.learning.schemas import AcademyModule, Release

_PLAN: tuple[tuple[str, str, str, Release], ...] = (
    ("A01", "Qué es la bolsa", "Acción, ticker, sesión, precio y tipos de orden.", Release.E1),
    (
        "A02",
        "Anatomía de las Small Caps",
        "Capitalización, float, dilución y liquidez.",
        Release.E1,
    ),
    ("A03", "Leer un gráfico", "OHLC, velas, volumen, ajustes y splits.", Release.E1),
    ("A04", "Riesgo y sesgos", "Drawdown, tamaño de posición, gaps y disciplina.", Release.E1),
    ("A05", "Catalizadores", "Resultados, 8-K, emisiones, ofertas y fraude.", Release.E2),
    ("A06", "Indicadores y filtros", "Medias, volumen relativo, ATR y dollar volume.", Release.E2),
    ("A07", "Exploración histórica", "Buscar en el pasado sin conocer el futuro.", Release.E2),
    (
        "A08",
        "Metodología de investigación",
        "Hipótesis falsables, benchmark y casos negativos.",
        Release.E2,
    ),
    ("A09", "Estrategias objetivas", "Universo, señal, entrada, salida y posición.", Release.E3),
    (
        "A10",
        "Fundamentos de backtesting",
        "Look-ahead, supervivencia, ejecución y costes.",
        Release.E3,
    ),
    (
        "A11",
        "Estadística de resultados",
        "Expectancy, profit factor y tamaño de muestra.",
        Release.E3,
    ),
    ("A12", "Validación", "Fuera de muestra, sobreajuste y robustez.", Release.E3),
)

MODULES: tuple[AcademyModule, ...] = tuple(
    AcademyModule(code=code, title=title, summary=summary, planned_release=release, published=False)
    for code, title, summary, release in _PLAN
)
PUBLISHED_COUNT = sum(m.published for m in MODULES)
