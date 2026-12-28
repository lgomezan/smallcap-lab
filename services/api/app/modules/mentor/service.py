"""Answers from published content only. Without a verifiable AI answer it shows the passages."""

import logging
import math
import re
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError
from app.modules.content.models import ContentItem, ContentVersion
from app.modules.content.schemas import Kind, State
from app.modules.content.service import fold, not_found, published, sources_by_id
from app.modules.mentor.models import MentorCitation, MentorExchange, MentorUsage
from app.modules.mentor.provider import (
    MAX_OUTPUT_TOKENS,
    NO_EVIDENCE,
    MentorModel,
    ProviderError,
    Reply,
)
from app.modules.mentor.retrieval import Passage, load_passages, search
from app.modules.mentor.schemas import (
    ChatRequest,
    CitationOut,
    ExchangeOut,
    Fallback,
    MentorContext,
    MentorOverview,
    Outcome,
    Segment,
)

logger = logging.getLogger("scl.mentor")

QUESTIONS_PER_HOUR = 30
REFERENCES_SHOWN = 3
HISTORY_SHOWN = 30
_LOCK = 1_404_001  # one transaction at a time checks the limits and reserves money

_PRIVATE = [
    (re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"), "[correo]"),
    (re.compile(r"(?i)\b(contraseña|password|clave|token|api[ _-]?key)\s*[:=]\s*\S+"), "[clave]"),
    (re.compile(r"\b(?=[\w-]*\d)(?=[\w-]*[A-Za-z])[\w-]{20,}"), "[clave]"),
    (re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,}(?: ?[A-Z0-9]{1,4})?\b"), "[número]"),
    (re.compile(r"\+?\d(?:[ .-]?\d){8,}"), "[número]"),
]


def redact(question: str) -> str:
    """Removes what looks like personal data or a secret before saving or sending the question."""
    for pattern, label in _PRIVATE:
        question = pattern.sub(label, question)
    return question


# --- Checking the AI answer ------------------------------------------------------------------


def _numbers(value: str) -> set[str]:
    return {re.sub(r"[.,\s]", "", n) for n in re.findall(r"\d+(?:[.,]\d+)*", value)}


def verified(reply: Reply, question: str, passages: list[Passage]) -> bool:
    """Complete, cited, without links and without a single figure that is not in the passages."""
    whole = "".join(segment for segment, _ in reply.segments)
    cited = [index for _, indexes in reply.segments for index in indexes]
    known = _numbers(" ".join([question, *(p.text for p in passages)]))
    return (
        reply.finished
        and bool(cited)
        and all(0 <= index < len(passages) for index in cited)
        and not re.search(r"(?i)https?:|www\.|\]\(", whole)
        and _numbers(whole) <= known
    )


# --- Limits and spend ------------------------------------------------------------------------


def _cost(settings: Settings, input_tokens: int, output_tokens: int) -> int:
    """In millionths of a dollar, rounded up. Dollars per million tokens is that same unit."""
    return math.ceil(
        input_tokens * settings.mentor_input_usd_per_mtok
        + output_tokens * settings.mentor_output_usd_per_mtok
    )


def _reserve(
    db: Session, settings: Settings, user_id: uuid.UUID, model: MentorModel | None, ceiling: int
) -> tuple[MentorUsage, Fallback | None]:
    """Records the question and, if the AI can be used, books the most that it could cost."""
    now = datetime.now(UTC)
    db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _LOCK})
    mine = MentorUsage.user_id == user_id
    recent = db.scalar(
        select(func.count()).where(mine, MentorUsage.created_at > now - timedelta(hours=1))
    )
    if (recent or 0) >= QUESTIONS_PER_HOUR:
        raise ApiError(
            429,
            "TOO_MANY_QUESTIONS",
            "Has hecho muchas preguntas en poco tiempo. Vuelve a probar dentro de una hora.",
            headers={"Retry-After": "3600"},
        )
    fallback = None
    if model is None:
        fallback = Fallback.NOT_CONFIGURED
    elif ceiling:
        today = db.scalar(
            select(func.count()).where(
                mine,
                MentorUsage.model.is_not(None),
                MentorUsage.created_at > now - timedelta(days=1),
            )
        )
        month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        spent = db.scalar(
            select(func.coalesce(func.sum(MentorUsage.cost_microusd), 0)).where(
                MentorUsage.created_at >= month
            )
        )
        if (today or 0) >= settings.mentor_daily_ai_answers_per_user:
            fallback = Fallback.DAILY_LIMIT
        elif int(spent or 0) + ceiling > settings.mentor_monthly_budget_usd * 1_000_000:
            fallback = Fallback.BUDGET
    paid = model is not None and ceiling > 0 and fallback is None
    usage = MentorUsage(
        id=uuid.uuid4(),
        user_id=user_id,
        model=model.name if model and paid else None,
        cost_microusd=ceiling if paid else 0,
        created_at=now,
    )
    db.add(usage)
    db.commit()  # also releases the lock and the connection while the model answers
    return usage, fallback


# --- Asking ----------------------------------------------------------------------------------


def ask(
    db: Session,
    settings: Settings,
    user_id: uuid.UUID,
    body: ChatRequest,
    model: MentorModel | None,
) -> ExchangeOut:
    question = redact(body.question)
    corpus = load_passages(db)
    if body.about and not any(p.slug == body.about for p in corpus):
        raise not_found()
    passages = search(corpus, question, body.about)

    ceiling = 0
    if model and passages:
        ceiling = _cost(settings, model.max_input_tokens(question, passages), MAX_OUTPUT_TOKENS)
    usage, fallback = _reserve(db, settings, user_id, model, ceiling)

    exchange = MentorExchange(
        id=uuid.uuid4(),
        user_id=user_id,
        question=question,
        outcome=(Outcome.REFERENCES if passages else Outcome.NO_EVIDENCE).value,
        segments=[],
        created_at=usage.created_at,
    )
    # Without a written answer, one passage per item: enough to choose what to open.
    shown = list({p.slug: p for p in reversed(passages)}.values())[::-1][:REFERENCES_SHOWN]

    if model and usage.model:
        reply = None
        try:
            reply = model.answer(question, passages, body.level)
        except ProviderError as error:
            logger.warning("mentor_provider_failed", extra={"reason": error.reason})
            fallback = Fallback.PROVIDER_ERROR
            if not error.may_be_billed:
                usage.cost_microusd = 0
        if reply:
            usage.input_tokens, usage.output_tokens = reply.input_tokens, reply.output_tokens
            usage.cost_microusd = _cost(settings, reply.input_tokens, reply.output_tokens)
            exchange.model = usage.model
            if reply.finished and NO_EVIDENCE in "".join(t for t, _ in reply.segments):
                exchange.outcome, shown = Outcome.NO_EVIDENCE.value, []
            elif verified(reply, question, passages):
                used = sorted({i for _, indexes in reply.segments for i in indexes})
                shown = [passages[i] for i in used]
                exchange.outcome = Outcome.ANSWERED.value
                exchange.segments = [
                    {"text": t, "citations": [used.index(i) + 1 for i in indexes]}
                    for t, indexes in reply.segments
                ]
            else:
                logger.warning("mentor_answer_discarded", extra={"reason": "unverified"})
                fallback = Fallback.UNVERIFIED

    # Without evidence there is nothing to show, with or without AI.
    if exchange.outcome == Outcome.REFERENCES.value and fallback:
        exchange.fallback = fallback.value
    db.add(exchange)
    db.flush()
    db.add_all(
        MentorCitation(
            exchange_id=exchange.id,
            position=position,
            version_id=passage.version_id,
            section=passage.section,
            excerpt=passage.text,
        )
        for position, passage in enumerate(shown, start=1)
    )
    db.commit()
    return _read(db, [exchange])[0]


# --- Reading ---------------------------------------------------------------------------------


def _read(db: Session, exchanges: list[MentorExchange]) -> list[ExchangeOut]:
    rows = db.execute(
        select(MentorCitation, ContentVersion, ContentItem)
        .join(ContentVersion, ContentVersion.id == MentorCitation.version_id)
        .join(ContentItem, ContentItem.id == ContentVersion.item_id)
        .where(MentorCitation.exchange_id.in_([e.id for e in exchanges]))
        .order_by(MentorCitation.position)
    )
    cited: dict[uuid.UUID, list[tuple[MentorCitation, ContentVersion, ContentItem]]] = {}
    for citation, version, item in rows:
        cited.setdefault(citation.exchange_id, []).append((citation, version, item))
    sources = sources_by_id(db)
    quizzes = {i.module_code for i, _ in published(db, ContentItem.kind == Kind.QUIZ.value)}

    result = []
    for exchange in exchanges:
        mine = cited.get(exchange.id, [])
        source_ids = dict.fromkeys(s for _, v, _ in mine for s in v.content["source_ids"])
        result.append(
            ExchangeOut(
                id=exchange.id,
                question=exchange.question,
                outcome=Outcome(exchange.outcome),
                fallback=Fallback(exchange.fallback) if exchange.fallback else None,
                segments=[Segment.model_validate(s) for s in exchange.segments],
                citations=[
                    CitationOut(
                        position=citation.position,
                        kind=Kind(item.kind),
                        slug=item.slug,
                        module_code=item.module_code,
                        title=version.content["title"],
                        section=citation.section,
                        excerpt=citation.excerpt,
                        version=version.number,
                        current=version.state == State.PUBLISHED.value,
                    )
                    for citation, version, item in mine
                ],
                sources=[sources[s] for s in source_ids if s in sources],
                quiz_modules=sorted(
                    {
                        i.module_code
                        for _, _, i in mine
                        if i.module_code in quizzes and i.module_code
                    }
                ),
                created_at=exchange.created_at,
            )
        )
    return result


def history(
    db: Session, user_id: uuid.UUID, limit: int | None = HISTORY_SHOWN
) -> list[ExchangeOut]:
    """Newest first."""
    rows = db.scalars(
        select(MentorExchange)
        .where(MentorExchange.user_id == user_id)
        .order_by(MentorExchange.created_at.desc())
        .limit(limit)
    )
    return _read(db, list(rows))


def delete_history(db: Session, user_id: uuid.UUID) -> None:
    db.execute(delete(MentorExchange).where(MentorExchange.user_id == user_id))
    db.commit()


_STARTERS = ["float", "capitalizacion-bursatil", "dilucion", "spread"]


def overview(db: Session, model: MentorModel | None, about: str | None) -> MentorOverview:
    """Suggests only questions about terms that the published glossary can answer."""
    rows = published(db, ContentItem.kind.in_([Kind.LESSON.value, Kind.TERM.value]))
    found = next(((i, v) for i, v in rows if i.slug == about), None)
    if about and not found:
        raise not_found()
    terms = {i.slug: v.content for i, v in rows if i.kind == Kind.TERM.value}
    slugs = [slug for slug in _STARTERS if slug in terms]
    if found:
        item, version = found
        if item.kind == Kind.TERM.value:
            related = [item.slug, *version.content["related_slugs"]]
        else:
            related = sorted(
                (s for s, term in terms.items() if item.slug in term["lesson_slugs"]),
                key=lambda s: fold(terms[s]["title"]),
            )
        slugs = [slug for slug in related if slug in terms]
    return MentorOverview(
        ai_enabled=model is not None,
        about=(
            MentorContext(
                slug=found[0].slug, kind=Kind(found[0].kind), title=found[1].content["title"]
            )
            if found
            else None
        ),
        suggestions=[f"¿Qué significa «{terms[slug]['title']}»?" for slug in slugs[:4]],
    )
