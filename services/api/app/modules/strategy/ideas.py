"""An idea written in Spanish, split into rules, doubts and what the application does not do.

Fixed patterns, no AI. Nothing vague becomes a rule by itself: it comes back as a question with
exact options, and the person adds what they choose.
"""

import re
import unicodedata
from collections.abc import Callable
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, TypeAdapter

from app.modules.strategy import describe
from app.modules.strategy.dsl import MAX_SESSIONS, Condition

Target = Literal["entry", "exit"]


class Proposal(BaseModel):
    """A condition, a time limit or a minimum price: one of the three."""

    text: str
    target: Target
    condition: Condition | None = None
    max_sessions: int | None = None
    minimum_close: Decimal | None = None


class Understood(BaseModel):
    quote: str
    proposal: Proposal


class Doubt(BaseModel):
    quote: str
    question: str
    options: list[Proposal]


class Refused(BaseModel):
    quote: str
    reason: str


class IdeaOut(BaseModel):
    understood: list[Understood]
    doubts: list[Doubt]
    refused: list[Refused]


_condition: TypeAdapter[Condition] = TypeAdapter(Condition)
CLOSE = {"kind": "bar", "field": "close", "sessions_ago": 0}
VOLUME = {"kind": "bar", "field": "volume", "sessions_ago": 0}


def _rolling(
    summary: str, field: str, sessions: int, today: bool, times: Any = 1
) -> dict[str, Any]:
    return {
        "kind": "rolling",
        "summary": summary,
        "field": field,
        "sessions": sessions,
        "includes_today": today,
        "times": times,
    }


def _rule(target: Target, left: Any, op: str, right: Any) -> Proposal:
    rule = _condition.validate_python({"left": left, "op": op, "right": right})
    return Proposal(text=describe.condition(rule), target=target, condition=rule)


def _breakout(n: int) -> Proposal:
    return _rule("entry", CLOSE, "gt", _rolling("max", "high", n, False))


def _volume(times: Any, n: int) -> Proposal:
    return _rule("entry", VOLUME, "gte", _rolling("mean", "volume", n, False, times))


def _average(target: Target, op: str, n: int) -> Proposal:
    return _rule(target, CLOSE, op, _rolling("mean", "close", n, True))


def _change(target: Target, op: str, n: int, ratio: str) -> Proposal:
    left = {"kind": "change", "sessions": n}
    return _rule(target, left, op, {"kind": "number", "value": ratio})


def _limit(n: int) -> Proposal:
    text = f"Vender como máximo {describe.sessions(n)} después de comprar"
    return Proposal(text=text, target="exit", max_sessions=n)


def _decimal(text: str) -> Decimal:
    return Decimal(text.replace(",", "."))


LAST = r"(?:de )?(?:las |los )?(?:ultim[ao]s )?(\d{1,4}) (?:sesiones|dias)"
MEAN = rf"(?:media|promedio)(?: movil)? {LAST}"
ENTRY = re.compile(r"\b(?:compr\w+|entr(?:ar|o|ada))\b")
EXIT = re.compile(r"\b(?:sal(?:ir|go|ida)|vend(?:er|o)|venta|cerrar|cierro|mantener|mantengo)\b")

CLEAR: list[tuple[re.Pattern[str], Callable[[re.Match[str], Target], Proposal]]] = [
    (
        re.compile(rf"volumen.{{0,40}}?(\d+(?:[.,]\d+)?) veces.{{0,20}}?{MEAN}"),
        lambda m, _: _volume(_decimal(m[1]), int(m[2])),
    ),
    (re.compile(rf"\bmaximos? {LAST}"), lambda m, _: _breakout(int(m[1]))),
    (
        re.compile(rf"(?:por encima de|supere?|sobre) (?:su |la )?{MEAN}"),
        lambda m, target: _average(target, "gt", int(m[1])),
    ),
    (
        re.compile(rf"(?:por debajo de|pierd[ae]|bajo) (?:su |la )?{MEAN}"),
        lambda m, target: _average(target, "lt", int(m[1])),
    ),
    (
        re.compile(
            r"(?:precio|cierre|cotice|coticen).{0,20}?(?:mas de|mayor de|mayor que|superior a|"
            r"por encima de|minimo de) (\d+(?:[.,]\d+)?) ?(?:dolares|usd|\$)"
        ),
        lambda m, _: Proposal(
            text=f"Cierre mínimo de {describe.usd(_decimal(m[1]))}",
            target="entry",
            minimum_close=_decimal(m[1]),
        ),
    ),
]
HOLD = re.compile(r"\b(\d{1,4}) (?:sesiones|dias)\b")

VAGUE: list[tuple[re.Pattern[str], str, Callable[[Target], list[Proposal]]]] = [
    (
        re.compile(
            r"(?:gran|mucho|alto|fuerte|buen) volumen|"
            r"volumen (?:muy )?(?:alto|anormal|inusual|fuerte|elevado|grande)"
        ),
        "¿Cuánto volumen, comparado con qué?",
        lambda _: [_volume(2, 20), _volume(3, 20), _volume(2, 50)],
    ),
    (
        re.compile(r"\b(?:rompe\w*|ruptura\w*)\b"),
        "¿Qué nivel tiene que superar?",
        lambda _: [_breakout(20), _breakout(50), _breakout(250)],
    ),
    (
        re.compile(
            r"sub[ae]n? (?:mucho|con fuerza|fuerte)|fuertes? subidas?|se dispar[ae]n?|"
            r"despeg\w+"
        ),
        "¿Cuánto tiene que subir y en cuántas sesiones?",
        lambda t: [_change(t, "gte", 5, "0.1"), _change(t, "gte", 20, "0.2")],
    ),
    (
        re.compile(r"ca(?:e|en|iga) (?:mucho|con fuerza)|fuertes? caidas?|pierd[ae] fuerza"),
        "¿Cuánto tiene que caer y en cuántas sesiones?",
        lambda t: [_change(t, "lte", 5, "-0.1"), _average(t, "lt", 10)],
    ),
    (
        re.compile(r"\bconsolid\w+|\blateral\w*|en rango"),
        "¿Qué es consolidar? Una forma es que haya cambiado poco.",
        lambda t: [_change(t, "lte", 20, "0.05"), _change(t, "lte", 10, "0.03")],
    ),
    (
        re.compile(r"tendencia (?:alcista|positiva)|accion(?:es)? fuertes?"),
        "¿Cómo se mide la tendencia?",
        lambda t: [_average(t, "gt", 50), _average(t, "gt", 200)],
    ),
]

REFUSED: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\b(?:en corto|ventas? en corto|ponerse corto|cortos|short)\b"),
        "Aquí solo se compra: no hay ventas en corto.",
    ),
    (
        re.compile(r"\bapalanca\w+|\bcon margen\b|dinero prestado"),
        "No se usa dinero prestado.",
    ),
    (
        re.compile(r"\bpre-?market\b|\bpremercado\b|\bpreapertura\b|\bafter ?hours\b"),
        "Solo hay sesión normal: ni antes de la apertura ni después del cierre.",
    ),
    (re.compile(r"\bopciones\b|\bcalls?\b|\bputs?\b"), "No se trabaja con opciones."),
    (
        re.compile(r"\bminutos?\b|\bintradia\b|\bscalping\b"),
        "Solo hay un precio de apertura, máximo, mínimo y cierre por sesión.",
    ),
    (
        re.compile(r"\bstops?(?:[- ]?loss)?\b"),
        "Con datos diarios no se sabe si el precio tocó antes el stop o el objetivo. "
        "Usa una salida al cierre.",
    ),
    (
        re.compile(
            r"(?:al|en el) (?:mismo )?cierre (?:del|de ese|del mismo) (?:mismo )?dia|mismo cierre"
        ),
        "Con el cierre ya visto no se puede comprar a ese cierre: se compra en la apertura "
        "siguiente.",
    ),
    (
        re.compile(r"\bnoticias?\b|\brumor\w*|\bredes sociales\b|\btwitter\b"),
        "No hay datos de noticias ni de redes sociales.",
    ),
    (
        re.compile(r"\bbrokers?\b|\bdinero real\b|\bordenes? reales?\b"),
        "Esta aplicación no envía órdenes ni se conecta a ningún bróker.",
    ),
    (
        re.compile(r"\bbarat[ao]s?\b|\binfravalorad[ao]s?\b|\bbuenas? empresas?\b"),
        "No hay una medida exacta de eso entre las disponibles.",
    ),
]


def _flat(text: str) -> str:
    """Lower case without accents and with the same length, so that positions still match."""
    return "".join(
        base if len(base := unicodedata.normalize("NFD", c)[0].lower()) == 1 else c for c in text
    )


def _clauses(flat: str) -> list[tuple[int, int]]:
    """Not at the comma of 2,5."""
    ends = [m.start() for m in re.finditer(r"[.;,](?!\d)|\n", flat)] + [len(flat)]
    return list(zip([0, *(e + 1 for e in ends)], ends, strict=False))


def read(text: str) -> IdeaOut:
    text = unicodedata.normalize("NFC", text)
    flat = _flat(text)
    out = IdeaOut(understood=[], doubts=[], refused=[])
    seen = set[str]()
    selling = False  # «vendo si…, o a las 15 sesiones» goes on after the comma

    for start, end in _clauses(flat):
        clause = flat[start:end]

        def quote(match: re.Match[str], start: int = start) -> str:
            return text[start + match.start() : start + match.end()]

        def erase(match: re.Match[str], clause: str) -> str:
            return clause[: match.start()] + "·" * len(match[0]) + clause[match.end() :]

        carried = selling and flat[start - 1] == "," and not ENTRY.search(clause)
        found = EXIT.search(clause)
        since = 0 if carried else found.end() if found else None
        selling = since is not None
        for pattern, reason in REFUSED:
            while match := pattern.search(clause):
                out.refused.append(Refused(quote=quote(match), reason=reason))
                clause = erase(match, clause)

        def target(match: re.Match[str], since: int | None = since) -> Target:
            return "exit" if since is not None and since <= match.start() else "entry"

        def keep(match: re.Match[str], build: Callable[[], Proposal]) -> None:
            try:
                proposal = build()
            except ValueError:
                reason = f"Los plazos van de 2 a {MAX_SESSIONS} sesiones y los múltiplos hasta 100."
                out.refused.append(Refused(quote=quote(match), reason=reason))
                return
            if proposal.text + proposal.target not in seen:
                seen.add(proposal.text + proposal.target)
                out.understood.append(Understood(quote=quote(match), proposal=proposal))

        for pattern, build in CLEAR:
            while match := pattern.search(clause):
                keep(match, lambda m=match, b=build: b(m, target(m)))  # type: ignore[misc]
                clause = erase(match, clause)
        if since is not None and (match := HOLD.search(clause, since)):
            count = int(match[1])
            if 1 <= count <= MAX_SESSIONS:
                keep(match, lambda n=count: _limit(n))  # type: ignore[misc]
            clause = erase(match, clause)

        for pattern, question, options in VAGUE:
            if (match := pattern.search(clause)) and question not in seen:
                # «Ruptura del máximo de 20 sesiones» has already said which level.
                if "nivel" in question and any(
                    u.proposal.condition
                    and u.proposal.condition.right.kind == "rolling"
                    and u.proposal.condition.right.summary == "max"
                    for u in out.understood
                ):
                    continue
                seen.add(question)
                out.doubts.append(
                    Doubt(quote=quote(match), question=question, options=options(target(match)))
                )
    return out
