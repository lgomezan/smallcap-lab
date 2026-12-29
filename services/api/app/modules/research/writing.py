"""The notes of a person as a text to keep, print or open in any editor."""

from collections.abc import Iterator, Sequence
from datetime import UTC, datetime

from app.modules.market.pit import market_date
from app.modules.research.schemas import CaseRecord, NoteOut


def _quoted(text: str) -> str:
    """What a person wrote cannot be mistaken for a heading of this file."""
    return "\n".join(f"> {line}".rstrip() for line in text.splitlines())


def _note(note: NoteOut) -> Iterator[str]:
    yield f"### Versión {note.revision}, viendo hasta el {market_date(note.as_of)}"
    yield f"Guardada el {note.created_at.astimezone(UTC):%Y-%m-%d %H:%M} UTC."
    parts = [
        ("Hipótesis", note.hypothesis),
        *((f"Escenario contrario {n}", text) for n, text in enumerate(note.against, 1)),
        ("Observaciones", note.observations),
    ]
    for label, text in parts:
        if text:
            yield f"**{label}**"
            yield _quoted(text)


def _case(case: CaseRecord) -> Iterator[str]:
    mark = f"{case.dataset.label} · " if case.dataset.label else ""
    yield f"## {mark}{case.symbol} · {' '.join(case.title.split())}"
    yield (
        f"Del {market_date(case.started_as_of)} al {market_date(case.as_of)}. "
        f"Datos: {case.dataset.source}, versión {case.dataset.version}."
    )
    if not case.notes:
        yield "Sin notas."
    for note in reversed(case.notes):  # as they were written, from the first to the last
        yield from _note(note)


def as_text(cases: Sequence[CaseRecord], now: datetime) -> str:
    blocks = ["# Notas de tu cuaderno", f"Descargadas el {now:%Y-%m-%d %H:%M} UTC."]
    if any(case.dataset.synthetic for case in cases):
        blocks.append(
            "**SINTÉTICO/DEMO:** en los casos con esa etiqueta, la empresa y los precios son "
            "inventados. No sirven para decidir ninguna inversión."
        )
    if not cases:
        blocks.append("Todavía no tienes ningún caso.")
    for case in cases:
        blocks.extend(_case(case))
    return "\n\n".join(blocks) + "\n"
