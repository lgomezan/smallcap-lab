"""Finds published passages that support a question. No embeddings and no external service.

Quizzes and exercise solutions are left out on purpose: the mentor must not give them away.
"""

import math
import re
import uuid
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.modules.content.models import ContentItem, ContentVersion
from app.modules.content.schemas import (
    Kind,
    LessonContent,
    PersonContent,
    PlatformContent,
    TermContent,
)
from app.modules.content.service import fold, published

SEARCHED = [Kind.LESSON, Kind.TERM, Kind.PLATFORM, Kind.PERSON]
MAX_PASSAGES = 5
MAX_PER_ITEM = 2
MAX_CHARS = 1400
MIN_COVERAGE = 0.6  # share of the question, by weight, that the passages must contain
MIN_RELATIVE_SCORE = 0.35

_STOPWORDS = frozenset(
    """a al algo algun alguna algunas alguno algunos ante antes aqui asi aun aunque cada como con
    cual cuales cualquier cuando cuanta cuantas cuanto cuantos de del desde donde dos e el
    ella ellas ellos en entonces entre era eres es esa esas ese eso esos esta estan estar
    estas este esto estos estoy fue ha hace hacer hacen hacia han has hasta hay he la las le
    les lo los mas me mi mis mucho muy nada ni no nos o os otra otras otro otros para pero
    poco por porque puede pueden puedo pues que quien quiere quiero se sea segun ser si sin
    sobre solo son soy su sus tambien tan tanto te tener tengo ti tiene tienen toda todas todo
    todos tu tus u un una unas uno unos usa usar va vale van vez y ya yo the of and is what
    ayuda ayudame calcula calculan calcular calculo concepto cosa cuentame define definicion
    di diferencia diferencian dime ejemplo ejemplos entender entiendo explica explicame
    explicar funciona funcionan gracias hola importa importante leccion llama ocurre ocurrir
    palabra palabras pasa pasar persona poner pon pregunta principal quisiera relaciona
    relacion resume resumen resumeme saber sencillas sencillo significa significan sirve
    sirven sucede termino tipo tipos ven ver vs""".split()  # noqa: SIM905 - a list of 200 quoted words is harder to read
)

# Nothing published can say what a price will do, even if it shares words with the question.
_FORECAST = re.compile(
    r"\b(?:(?:va|van|vaya|vayan) a (?:subir|bajar|caer|dispararse)|(?:subira|bajara|caera)n?)\b"
)


@dataclass(frozen=True)
class Passage:
    version_id: uuid.UUID
    kind: Kind
    slug: str
    title: str
    section: str
    text: str
    names: str


def _stem(word: str) -> str:
    """Joins singular and plural, masculine and feminine, and "recuperar" and "recuperarme"."""
    word = re.sub(r"(?<=[aei]r)(me|te|se|lo|la|los|las|nos)$", "", word)
    if len(word) > 4 and word.endswith("es") and word[-3] not in "aeiou":
        word = word[:-2]
    elif len(word) > 3 and word.endswith("s"):
        word = word[:-1]
    return word[:-1] if len(word) > 4 and word[-1] in "aeo" else word


def words(text: str) -> list[str]:
    # The SEC's forms keep their letter: "8-K" and "8K" are the same word.
    joined = re.sub(r"\b(\d{1,2})-([kq])\b", r"\1\2", fold(text))
    found = re.findall(r"[a-z0-9]{2,}", joined)
    return [_stem(word) for word in found if word not in _STOPWORDS]


def _split(text: str) -> Iterator[str]:
    """Whole paragraphs, grouped up to the maximum size."""
    group = ""
    for paragraph in re.split(r"\n\s*\n", text.strip()):
        if group and len(group) + len(paragraph) > MAX_CHARS:
            yield group
            group = ""
        group = f"{group}\n\n{paragraph}".strip()
    if group:
        yield group


def _sections(content: object) -> Iterator[tuple[str, str]]:
    if isinstance(content, LessonContent):
        heading = "Introducción"
        for part in re.split(r"^(?=#+ )", content.body, flags=re.MULTILINE):
            if match := re.match(r"#+ (.+)\n?", part):
                heading, part = match.group(1).strip(), part[match.end() :]
            for text in _split(part):
                yield heading, text
        for name, text in (("Ejemplo", content.example), ("Error frecuente", content.mistake)):
            for part in _split(text):
                yield name, part
        yield "Ideas clave", "\n".join(f"- {line}" for line in content.takeaways)
    elif isinstance(content, TermContent):
        yield "Definición", f"{content.summary}\n\n{content.advanced}"
        details = [content.formula, content.example, content.risk_note]
        yield "Ejemplo y precauciones", "\n\n".join(text for text in details if text)
    elif isinstance(content, PlatformContent | PersonContent):
        yield "Resumen", content.summary
        yield "En Small Caps", content.small_caps
        yield "Limitaciones", "\n".join(f"- {line}" for line in content.limitations)


_MODELS: dict[Kind, type[LessonContent | TermContent | PlatformContent | PersonContent]] = {
    Kind.LESSON: LessonContent,
    Kind.TERM: TermContent,
    Kind.PLATFORM: PlatformContent,
    Kind.PERSON: PersonContent,
}


def load_passages(db: Session) -> list[Passage]:
    return [
        passage
        for item, version in published(db, ContentItem.kind.in_([k.value for k in SEARCHED]))
        for passage in _passages(item, version)
    ]


def _passages(item: ContentItem, version: ContentVersion) -> Iterator[Passage]:
    kind = Kind(item.kind)
    content = _MODELS[kind].model_validate(version.content)
    aliases = content.aliases if isinstance(content, TermContent) else []
    for section, text in _sections(content):
        if text.strip():
            yield Passage(
                version_id=version.id,
                kind=kind,
                slug=item.slug,
                title=content.title,
                section=section,
                text=text,
                names=" ".join([content.title, *aliases]),
            )


def search(passages: list[Passage], question: str, about: str | None = None) -> list[Passage]:
    """The best passages, or none when together they do not cover what is being asked.

    `about` is what the learner is reading: it adds words to the search, but it never counts
    as evidence for words of the question that the content does not contain.
    """
    if _FORECAST.search(fold(question)):
        return []
    context = next((p for p in passages if p.slug == about), None)
    asked = set(words(question))
    if not asked and context:
        asked = set(words(context.title))
    if not asked or not passages:
        return []

    # Names weigh more than text: a question about a term should find its own entry first.
    bags = [Counter(words(p.text)) + Counter(words(p.names) * 3) for p in passages]
    lengths = [bag.total() for bag in bags]
    average = sum(lengths) / len(lengths)
    present = Counter(word for bag in bags for word in bag)

    def weight(word: str) -> float:
        seen = present[word]
        return math.log(1 + (len(bags) - seen + 0.5) / (seen + 0.5))

    query = {word: 1.0 for word in asked}
    if context:
        for word in words(context.title):
            query.setdefault(word, 0.5)

    scores = []
    for index, bag in enumerate(bags):
        norm = 1.2 * (0.25 + 0.75 * lengths[index] / average)
        score = sum(
            share * weight(word) * bag[word] * 2.2 / (bag[word] + norm)
            for word, share in query.items()
        )
        scores.append((score, index))
    scores.sort(key=lambda row: (-row[0], row[1]))

    chosen: list[int] = []
    per_item: Counter[str] = Counter()
    for score, index in scores:
        if len(chosen) == MAX_PASSAGES or score <= scores[0][0] * MIN_RELATIVE_SCORE:
            break
        if per_item[passages[index].slug] < MAX_PER_ITEM:
            per_item[passages[index].slug] += 1
            chosen.append(index)

    # "How is it different from X?" also needs what the learner is reading.
    if context and context.slug not in per_item:
        own = next(i for i, p in enumerate(passages) if p.slug == about)
        chosen = [own, *chosen[: MAX_PASSAGES - 1]]

    covered = {word for word in asked if any(bags[index][word] for index in chosen)}
    total = sum(weight(word) for word in asked)
    if sum(weight(word) for word in covered) < total * MIN_COVERAGE:
        return []
    # Best item first, and its own passages in reading order.
    order = list(dict.fromkeys(passages[index].slug for index in chosen))
    chosen.sort(key=lambda index: (order.index(passages[index].slug), index))
    return [passages[index] for index in chosen]
