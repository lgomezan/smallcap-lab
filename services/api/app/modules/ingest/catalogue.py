"""The sources the product knows, what each one covers and what is missing to use it.

The comparison behind these entries, with its evidence, is in docs/PROVEEDORES_DE_DATOS.md.
"""

from datetime import date
from enum import StrEnum

from pydantic import BaseModel

from app.core.config import Settings
from app.modules.ingest import sec, simulated


class State(StrEnum):
    READY = "ready"
    NEEDS_SETUP = "needs_setup"
    NOT_CONNECTED = "not_connected"  # evaluated, but nothing in the code talks to it


class Cover(StrEnum):
    YES = "yes"
    PARTIAL = "partial"
    NO = "no"


class SourceCard(BaseModel):
    id: str
    name: str
    synthetic: bool
    state: State
    blockers: list[str]
    url: str | None
    checked_on: date
    cost: str
    rights: str
    redistribution_allowed: bool
    delisted: Cover
    raw_prices: Cover
    corporate_actions: Cover
    publication_time: Cover
    historical_market_cap: Cover
    historical_float: Cover
    limits: list[str]


_CHECKED = date(2026, 12, 28)


def cards(settings: Settings) -> list[SourceCard]:
    contact = bool(settings.sec_contact)
    return [
        SourceCard(
            id=simulated.FEED.id,
            name=simulated.FEED.name,
            synthetic=True,
            state=State.READY,
            blockers=[],
            url=None,
            checked_on=_CHECKED,
            cost="Gratis",
            rights=simulated.FEED.rights,
            redistribution_allowed=True,
            delisted=Cover.YES,
            raw_prices=Cover.YES,
            corporate_actions=Cover.YES,
            publication_time=Cover.YES,
            historical_market_cap=Cover.PARTIAL,
            historical_float=Cover.PARTIAL,
            limits=["SINTÉTICO/DEMO: datos inventados para probar la ingesta."],
        ),
        SourceCard(
            id=sec.ADAPTER,
            name="SEC EDGAR",
            synthetic=False,
            state=State.READY if contact else State.NEEDS_SETUP,
            blockers=[] if contact else ["Falta un contacto para la SEC (SCL_SEC_CONTACT)."],
            url="https://www.sec.gov/search-filings/edgar-application-programming-interfaces",
            checked_on=_CHECKED,
            cost="Gratis",
            rights="Información pública de la SEC: se puede copiar y distribuir citando la fuente.",
            redistribution_allowed=True,
            delisted=Cover.PARTIAL,
            raw_prices=Cover.NO,
            corporate_actions=Cover.NO,
            publication_time=Cover.PARTIAL,
            historical_market_cap=Cover.NO,
            historical_float=Cover.NO,
            limits=[
                "Solo documentos presentados a la SEC: no hay precios.",
                "La hora de aceptación es ambigua: se usa siempre la lectura más tardía.",
                "No se muestran borradores ni cartas con la SEC: no consta cuándo se publicaron.",
            ],
        ),
        SourceCard(
            id="sharadar",
            name="Sharadar (plan personal)",
            synthetic=False,
            state=State.NOT_CONNECTED,
            blockers=[
                "Hay que contratar y pagar una suscripción.",
                "Hay que aceptar una licencia personal que impide enseñar los datos a terceros.",
                "Hay que programar y probar su adaptador con una clave propia.",
            ],
            url="https://sharadar.com/subscribe",
            checked_on=_CHECKED,
            cost="Desde 9 USD al mes (precios, 5 años) o 29 USD con fundamentales",
            rights="Uso personal y no profesional. Prohíbe compartir los datos.",
            redistribution_allowed=False,
            delisted=Cover.YES,
            raw_prices=Cover.PARTIAL,
            corporate_actions=Cover.YES,
            publication_time=Cover.PARTIAL,
            historical_market_cap=Cover.YES,
            historical_float=Cover.NO,
            limits=[
                "Lo que se indica es lo que declara el proveedor: nadie lo ha comprobado aquí.",
                "Solo el cierre viene sin ajustar; apertura, máximo y mínimo hay que calcularlos.",
                "Los fundamentales llevan fecha de presentación, sin hora.",
            ],
        ),
    ]
