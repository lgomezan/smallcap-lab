"""Each learner's own progress and quiz attempts. Every query is filtered by user."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import case, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.modules.content.models import ContentItem, ContentVersion
from app.modules.content.schemas import Kind, LessonSummary, QuizContent
from app.modules.content.service import not_found, published, published_lessons
from app.modules.identity.models import User
from app.modules.learning import curriculum
from app.modules.learning.models import LessonProgress, QuizAttempt
from app.modules.learning.schemas import (
    AnswerReview,
    AttemptOut,
    AttemptSummary,
    LearningProgress,
    LessonProgressOut,
    LessonRecord,
    LessonStatus,
    ModuleProgress,
    NextAction,
    QuizOut,
    QuizQuestionOut,
    QuizStanding,
    QuizSubmission,
)

ATTEMPTS_PER_HOUR = 30
TITLES = {module.code: module.title for module in curriculum.PLAN}


# --- Lessons ---------------------------------------------------------------------------------


def _published_lesson(db: Session, slug: str) -> tuple[ContentItem, ContentVersion]:
    rows = published(db, ContentItem.kind == Kind.LESSON.value, ContentItem.slug == slug)
    if not rows:
        raise not_found()
    return rows[0]


def save_lesson(
    db: Session, user_id: uuid.UUID, slug: str, status: LessonStatus
) -> LessonProgressOut:
    item, version = _published_lesson(db, slug)
    now = datetime.now(UTC)
    completing = status is LessonStatus.COMPLETED
    values = {
        "status": status.value,
        "version": version.number,
        "updated_at": now,
        "completed_at": now if completing else None,
    }
    done = LessonProgress.status == LessonStatus.COMPLETED.value
    query = insert(LessonProgress).values(user_id=user_id, item_id=item.id, **values)
    # A lesson already completed keeps its original date, also when it is only opened again.
    query = query.on_conflict_do_update(
        index_elements=[LessonProgress.user_id, LessonProgress.item_id], set_=values, where=~done
    )
    db.execute(query)
    mine = (LessonProgress.user_id == user_id) & (LessonProgress.item_id == item.id)
    saved = db.scalars(select(LessonProgress.status).where(mine)).one()
    db.commit()
    return LessonProgressOut(slug=slug, status=LessonStatus(saved))


def reset_lesson(db: Session, user_id: uuid.UUID, slug: str) -> None:
    item, _ = _published_lesson(db, slug)
    db.execute(
        delete(LessonProgress).where(
            LessonProgress.user_id == user_id, LessonProgress.item_id == item.id
        )
    )
    db.commit()


def reset_all(db: Session, user_id: uuid.UUID) -> None:
    """Lessons and quiz results start again. Everything else the person has is kept."""
    # The same lock as when sending a quiz, so one being saved is not left behind.
    db.execute(select(User.id).where(User.id == user_id).with_for_update(key_share=True))
    db.execute(delete(LessonProgress).where(LessonProgress.user_id == user_id))
    db.execute(delete(QuizAttempt).where(QuizAttempt.user_id == user_id))
    db.commit()


# --- Quizzes ---------------------------------------------------------------------------------


def _quiz(db: Session, module_code: str) -> tuple[ContentVersion, QuizContent]:
    rows = published(
        db, ContentItem.kind == Kind.QUIZ.value, ContentItem.module_code == module_code
    )
    if not rows:
        raise not_found()
    version = rows[0][1]
    return version, QuizContent.model_validate(version.content)


def get_quiz(db: Session, module_code: str) -> QuizOut:
    version, quiz = _quiz(db, module_code)
    return QuizOut(
        module_code=module_code,
        module_title=TITLES[module_code],
        version=version.number,
        title=quiz.title,
        summary=quiz.summary,
        questions=[QuizQuestionOut(prompt=q.prompt, options=q.options) for q in quiz.questions],
    )


def submit_quiz(
    db: Session, user_id: uuid.UUID, module_code: str, body: QuizSubmission
) -> AttemptOut:
    version, quiz = _quiz(db, module_code)
    if version.number != body.version:
        raise ApiError(
            409, "VERSION_CHANGED", "El test ha cambiado mientras respondías. Recarga la página."
        )
    pairs = list(zip(quiz.questions, body.answers, strict=False))
    if len(body.answers) != len(quiz.questions) or any(a >= len(q.options) for q, a in pairs):
        raise ApiError(422, "INVALID_ANSWERS", "Responde a todas las preguntas del test.")

    now = datetime.now(UTC)
    # Locking the user's own row makes the limit hold for simultaneous requests too.
    db.execute(select(User.id).where(User.id == user_id).with_for_update(key_share=True))
    recent = db.scalar(
        select(func.count())
        .select_from(QuizAttempt)
        .where(QuizAttempt.user_id == user_id, QuizAttempt.created_at > now - timedelta(hours=1))
    )
    if (recent or 0) >= ATTEMPTS_PER_HOUR:
        raise ApiError(
            429,
            "TOO_MANY_ATTEMPTS",
            "Has enviado muchos tests en poco tiempo. Vuelve a probar dentro de una hora.",
            headers={"Retry-After": "3600"},
        )
    attempt = QuizAttempt(
        id=uuid.uuid4(),
        user_id=user_id,
        version_id=version.id,
        answers=body.answers,
        score=sum(q.correct == a for q, a in pairs),
        created_at=now,
    )
    db.add(attempt)
    db.commit()
    return get_attempt(db, user_id, attempt.id)


Row = tuple[QuizAttempt, ContentVersion, ContentItem]


def _attempts(db: Session, user_id: uuid.UUID) -> list[Row]:
    """Newest first."""
    rows = db.execute(
        select(QuizAttempt, ContentVersion, ContentItem)
        .join(ContentVersion, ContentVersion.id == QuizAttempt.version_id)
        .join(ContentItem, ContentItem.id == ContentVersion.item_id)
        .where(QuizAttempt.user_id == user_id)
        .order_by(QuizAttempt.created_at.desc())
    )
    return [(attempt, version, item) for attempt, version, item in rows]


def _summary(row: Row) -> AttemptSummary:
    attempt, version, item = row
    return AttemptSummary(
        id=attempt.id,
        module_code=item.module_code or "",
        title=version.content["title"],
        score=attempt.score,
        total=len(attempt.answers),
        created_at=attempt.created_at,
    )


def list_attempts(
    db: Session, user_id: uuid.UUID, module_code: str | None = None, limit: int = 50
) -> list[AttemptSummary]:
    rows = _attempts(db, user_id)
    return [_summary(r) for r in rows if module_code in (None, r[2].module_code)][:limit]


def get_attempt(db: Session, user_id: uuid.UUID, attempt_id: uuid.UUID) -> AttemptOut:
    row = next((r for r in _attempts(db, user_id) if r[0].id == attempt_id), None)
    if row is None:
        raise not_found()
    return _review(row, {lesson.slug: lesson for lesson in published_lessons(db)})


def export_attempts(db: Session, user_id: uuid.UUID) -> list[AttemptOut]:
    lessons = {lesson.slug: lesson for lesson in published_lessons(db)}
    return [_review(row, lessons) for row in _attempts(db, user_id)]


def export_lessons(db: Session, user_id: uuid.UUID) -> list[LessonRecord]:
    """Also lessons that are no longer published: the person did open them."""
    rows = db.execute(
        select(ContentItem.slug, ContentItem.module_code, LessonProgress)
        .join(LessonProgress, LessonProgress.item_id == ContentItem.id)
        .where(LessonProgress.user_id == user_id)
        .order_by(LessonProgress.updated_at)
    )
    return [
        LessonRecord(
            slug=slug,
            module_code=module_code or "",
            status=LessonStatus(row.status),
            version=row.version,
            updated_at=row.updated_at,
            completed_at=row.completed_at,
        )
        for slug, module_code, row in rows
    ]


def _review(row: Row, lessons: dict[str, LessonSummary]) -> AttemptOut:
    attempt, version, _ = row
    summary = _summary(row)
    questions = QuizContent.model_validate(version.content).questions
    return AttemptOut(
        **summary.model_dump(),
        module_title=TITLES[summary.module_code],
        version=version.number,
        answers=[
            AnswerReview(
                prompt=q.prompt,
                options=q.options,
                chosen=chosen,
                correct=q.correct,
                rationale=q.rationale,
                lesson=lessons.get(q.lesson_slug or ""),
            )
            for q, chosen in zip(questions, attempt.answers, strict=True)
        ],
    )


# --- Summary ---------------------------------------------------------------------------------


def _statuses(db: Session, user_id: uuid.UUID) -> dict[str, LessonStatus]:
    """Opened lessons; the most recently touched unfinished one goes first."""
    unfinished = case((LessonProgress.status == LessonStatus.IN_PROGRESS.value, 0), else_=1)
    rows = db.execute(
        select(ContentItem.slug, LessonProgress.status)
        .join(ContentItem, ContentItem.id == LessonProgress.item_id)
        .where(LessonProgress.user_id == user_id)
        .order_by(unfinished, LessonProgress.updated_at.desc())
    )
    return {slug: LessonStatus(status) for slug, status in rows}


def learning_progress(db: Session, user_id: uuid.UUID) -> LearningProgress:
    lessons = published_lessons(db)
    statuses = _statuses(db, user_id)
    attempts = _attempts(db, user_id)
    quizzes = {
        item.module_code: QuizContent.model_validate(version.content)
        for item, version in published(db, ContentItem.kind == Kind.QUIZ.value)
    }
    done = {slug for slug, status in statuses.items() if status is LessonStatus.COMPLETED}

    modules, to_review = [], set()
    for code in sorted({lesson.module_code for lesson in lessons}):
        slugs = [lesson.slug for lesson in lessons if lesson.module_code == code]
        standing = None
        if quiz := quizzes.get(code):
            mine = [(a, v) for a, v, item in attempts if item.module_code == code]
            last = mine[0][0] if mine else None
            standing = QuizStanding(
                title=quiz.title,
                questions=len(quiz.questions),
                attempts=len(mine),
                last_score=last.score if last else None,
                last_total=len(last.answers) if last else None,
            )
            if mine:
                attempt, version = mine[0]
                answered = QuizContent.model_validate(version.content).questions
                to_review |= {
                    q.lesson_slug
                    for q, chosen in zip(answered, attempt.answers, strict=True)
                    if q.correct != chosen
                }
        completed = sum(slug in done for slug in slugs)
        modules.append(
            ModuleProgress(
                code=code,
                title=TITLES[code],
                total_lessons=len(slugs),
                completed_lessons=completed,
                quiz=standing,
                completed=completed == len(slugs) and (standing is None or standing.attempts > 0),
            )
        )
    finished = sum(module.completed_lessons for module in modules)
    return LearningProgress(
        total_lessons=len(lessons),
        completed_lessons=finished,
        percent=finished * 100 // len(lessons) if lessons else 0,
        modules=modules,
        lessons=[
            LessonProgressOut(slug=x.slug, status=statuses.get(x.slug, LessonStatus.NOT_STARTED))
            for x in lessons
        ],
        review=[lesson for lesson in lessons if lesson.slug in to_review],
    )


def next_step(
    db: Session, user_id: uuid.UUID, progress: LearningProgress
) -> tuple[NextAction, LessonSummary | None, str | None]:
    """The unfinished lesson last opened, or the first pending step in reading order."""
    lessons = published_lessons(db)
    if not lessons:
        return NextAction.WAIT_FOR_CONTENT, None, None
    by_slug = {lesson.slug: lesson for lesson in lessons}
    status = {row.slug: row.status for row in progress.lessons}
    for slug, state in _statuses(db, user_id).items():
        if state is LessonStatus.IN_PROGRESS and slug in by_slug:
            return NextAction.CONTINUE_LEARNING, by_slug[slug], None
    for module in progress.modules:
        for lesson in lessons:
            pending = status[lesson.slug] is not LessonStatus.COMPLETED
            if lesson.module_code == module.code and pending:
                fresh = progress.completed_lessons == 0
                action = NextAction.START_LEARNING if fresh else NextAction.CONTINUE_LEARNING
                return action, lesson, None
        if not module.completed:
            return NextAction.TAKE_QUIZ, None, module.code
    return NextAction.ALL_DONE, None, None
