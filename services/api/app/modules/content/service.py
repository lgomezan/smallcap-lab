import uuid
from collections import defaultdict
from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, TypeAdapter
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError, FieldError
from app.modules.content.models import ContentItem, ContentVersion, KnowledgeSource
from app.modules.content.schemas import (
    Content,
    ItemCreate,
    ItemDetail,
    ItemSummary,
    Kind,
    LessonContent,
    LessonOut,
    LessonSummary,
    PersonContent,
    PlatformContent,
    ResourceOut,
    SourceIn,
    SourceOut,
    State,
    VersionInfo,
    VersionOut,
    missing_fields,
)

AnyContent = LessonContent | PlatformContent | PersonContent
_content: TypeAdapter[AnyContent] = TypeAdapter(Content)


def not_found() -> ApiError:
    return ApiError(404, "NOT_FOUND", "No se ha encontrado el recurso solicitado.")


# --- What learners see: published versions only ---------------------------------------------


def _published(db: Session, *where: Any) -> list[tuple[ContentItem, ContentVersion]]:
    rows = db.execute(
        select(ContentItem, ContentVersion)
        .join(ContentVersion, ContentVersion.item_id == ContentItem.id)
        .where(ContentVersion.state == State.PUBLISHED.value, *where)
        .order_by(ContentItem.module_code, ContentItem.position, ContentItem.slug)
    )
    return [(item, version) for item, version in rows]


def _summary(item: ContentItem, version: ContentVersion) -> LessonSummary:
    content = LessonContent.model_validate(version.content)
    return LessonSummary(
        slug=item.slug,
        module_code=item.module_code or "",
        title=content.title,
        summary=content.summary,
        minutes=content.minutes,
    )


def published_lessons(db: Session) -> list[LessonSummary]:
    """In reading order: module, then position."""
    return [_summary(*row) for row in _published(db, ContentItem.kind == Kind.LESSON.value)]


def _sources(db: Session, ids: Iterable[str]) -> list[SourceOut]:
    wanted = list(ids)
    found = {
        s.id: SourceOut.model_validate(s)
        for s in db.scalars(select(KnowledgeSource).where(KnowledgeSource.id.in_(wanted)))
    }
    return [found[i] for i in wanted if i in found]


def get_lesson(db: Session, slug: str, module_titles: dict[str, str]) -> LessonOut:
    rows = _published(db, ContentItem.kind == Kind.LESSON.value, ContentItem.slug == slug)
    if not rows:
        raise not_found()
    item, version = rows[0]
    content = LessonContent.model_validate(version.content)
    lessons = published_lessons(db)
    index = next(i for i, lesson in enumerate(lessons) if lesson.slug == slug)
    code = item.module_code or ""
    siblings = [lesson for lesson in lessons if lesson.module_code == code]
    assert version.published_at is not None  # noqa: S101 - guaranteed by a check constraint
    return LessonOut(
        slug=slug,
        module_code=code,
        module_title=module_titles[code],
        version=version.number,
        published_at=version.published_at,
        content=content,
        sources=_sources(db, content.source_ids),
        position=siblings.index(lessons[index]) + 1,
        module_lessons=siblings,
        previous=lessons[index - 1] if index else None,
        next=lessons[index + 1] if index + 1 < len(lessons) else None,
    )


def published_resources(db: Session, slug: str | None = None) -> list[ResourceOut]:
    where = [ContentItem.kind != Kind.LESSON.value]
    if slug is not None:
        where.append(ContentItem.slug == slug)
    lessons = {lesson.slug: lesson for lesson in published_lessons(db)}
    result = []
    for item, version in _published(db, *where):
        content = _content.validate_python(version.content)
        if isinstance(content, LessonContent) or version.published_at is None:
            continue
        result.append(
            ResourceOut(
                slug=item.slug,
                version=version.number,
                published_at=version.published_at,
                content=content,
                sources=_sources(db, content.source_ids),
                lessons=[lessons[s] for s in content.lesson_slugs if s in lessons],
            )
        )
    return result


def list_sources(db: Session) -> list[SourceOut]:
    rows = db.scalars(select(KnowledgeSource).order_by(KnowledgeSource.topic, KnowledgeSource.id))
    return [SourceOut.model_validate(row) for row in rows]


def cited_sources(db: Session) -> list[SourceOut]:
    """Sources behind something published; a source used only by a draft stays private."""
    cited = {i for _, version in _published(db) for i in version.content["source_ids"]}
    return [source for source in list_sources(db) if source.id in cited]


# --- Editorial administration ---------------------------------------------------------------


def _info(version: ContentVersion) -> VersionInfo:
    return VersionInfo(
        number=version.number,
        state=State(version.state),
        updated_at=version.updated_at,
        published_at=version.published_at,
        from_seed=version.seed_hash is not None,
    )


def _version_out(version: ContentVersion) -> VersionOut:
    content = _content.validate_python(version.content)
    return VersionOut(
        **_info(version).model_dump(), content=content, missing=missing_fields(content)
    )


def _item_summary(item: ContentItem, versions: list[ContentVersion]) -> ItemSummary:
    numbers = {version.state: version.number for version in versions if version.state != "retired"}
    return ItemSummary(
        id=item.id,
        kind=Kind(item.kind),
        slug=item.slug,
        module_code=item.module_code,
        title=versions[0].content["title"],
        published_version=numbers.get(State.PUBLISHED.value),
        draft_version=numbers.get(State.DRAFT.value),
    )


def list_items(db: Session) -> list[ItemSummary]:
    versions: dict[uuid.UUID, list[ContentVersion]] = defaultdict(list)
    for version in db.scalars(select(ContentVersion).order_by(ContentVersion.number.desc())):
        versions[version.item_id].append(version)
    items = db.scalars(
        select(ContentItem).order_by(
            ContentItem.module_code, ContentItem.kind, ContentItem.position, ContentItem.slug
        )
    )
    return [_item_summary(item, versions[item.id]) for item in items]


def _load(
    db: Session, item_id: uuid.UUID, *, lock: bool = False
) -> tuple[ContentItem, list[ContentVersion]]:
    """The item and its versions, newest first. Every change locks the item row first."""
    query = select(ContentItem).where(ContentItem.id == item_id)
    item = db.scalar(query.with_for_update() if lock else query)
    if item is None:
        raise not_found()
    versions = db.scalars(
        select(ContentVersion)
        .where(ContentVersion.item_id == item_id)
        .order_by(ContentVersion.number.desc())
    )
    return item, list(versions)


def get_item(db: Session, item_id: uuid.UUID) -> ItemDetail:
    item, versions = _load(db, item_id)
    return ItemDetail(
        **_item_summary(item, versions).model_dump(),
        latest=_version_out(versions[0]),
        versions=[_info(v) for v in versions],
    )


def get_version(db: Session, item_id: uuid.UUID, number: int) -> VersionOut:
    for version in _load(db, item_id)[1]:
        if version.number == number:
            return _version_out(version)
    raise not_found()


def _check_references(db: Session, content: AnyContent) -> None:
    unknown = set(content.source_ids) - set(db.scalars(select(KnowledgeSource.id)))
    if unknown:
        raise ApiError(
            422, "UNKNOWN_SOURCE", f"Estas fuentes no existen: {', '.join(sorted(unknown))}."
        )
    if not isinstance(content, LessonContent):
        slugs = select(ContentItem.slug).where(ContentItem.kind == Kind.LESSON.value)
        missing = set(content.lesson_slugs) - set(db.scalars(slugs))
        if missing:
            raise ApiError(
                422, "UNKNOWN_LESSON", f"Estas lecciones no existen: {', '.join(sorted(missing))}."
            )


def _dump(content: BaseModel) -> dict[str, Any]:
    return content.model_dump(mode="json")


def next_position(db: Session, module_code: str | None) -> int:
    last = db.scalar(
        select(func.max(ContentItem.position)).where(ContentItem.module_code == module_code)
        if module_code
        else select(func.max(ContentItem.position)).where(ContentItem.module_code.is_(None))
    )
    return (last or 0) + 1


def create_item(db: Session, body: ItemCreate, author_id: uuid.UUID) -> ItemDetail:
    if (body.content.kind == Kind.LESSON.value) != (body.module_code is not None):
        raise ApiError(422, "MODULE_MISMATCH", "Solo las lecciones pertenecen a un módulo.")
    _check_references(db, body.content)
    item = ContentItem(
        id=uuid.uuid4(),
        kind=body.content.kind,
        slug=body.slug,
        module_code=body.module_code,
        position=next_position(db, body.module_code),
    )
    db.add(item)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise ApiError(409, "SLUG_TAKEN", "Ya existe contenido con esa dirección.") from None
    db.add(
        ContentVersion(
            item_id=item.id,
            number=1,
            state=State.DRAFT.value,
            content=_dump(body.content),
            author_id=author_id,
            updated_at=datetime.now(UTC),
        )
    )
    db.commit()
    return get_item(db, item.id)


def save_draft(
    db: Session, item_id: uuid.UUID, content: AnyContent, author_id: uuid.UUID
) -> ItemDetail:
    """Updates the draft, or opens a new version if the latest one was already published."""
    item, versions = _load(db, item_id, lock=True)
    if content.kind != item.kind:
        raise ApiError(422, "KIND_MISMATCH", "El tipo de contenido no se puede cambiar.")
    _check_references(db, content)
    draft = versions[0]
    if draft.state != State.DRAFT.value:
        draft = ContentVersion(
            item_id=item_id, number=versions[0].number + 1, state=State.DRAFT.value
        )
        db.add(draft)
    draft.content = _dump(content)
    draft.author_id = author_id
    draft.updated_at = datetime.now(UTC)
    db.commit()
    return get_item(db, item_id)


def discard_draft(db: Session, item_id: uuid.UUID) -> None:
    """Deletes the draft; an item that was never published disappears with it."""
    item, versions = _load(db, item_id, lock=True)
    if versions[0].state != State.DRAFT.value:
        raise ApiError(409, "NO_DRAFT", "No hay ningún borrador que descartar.")
    db.delete(versions[0] if len(versions) > 1 else item)
    db.commit()


def publish(db: Session, item_id: uuid.UUID, number: int) -> ItemDetail:
    _, versions = _load(db, item_id, lock=True)
    draft = versions[0]
    if draft.state != State.DRAFT.value or draft.number != number:
        raise ApiError(
            409, "VERSION_CHANGED", "Esa versión ya no es el borrador actual. Recarga la página."
        )
    missing = missing_fields(_content.validate_python(draft.content))
    if missing:
        raise ApiError(
            422,
            "CONTENT_INCOMPLETE",
            "Faltan apartados por completar antes de publicar.",
            fields=[FieldError(field=name, code="missing") for name in missing],
        )
    now = datetime.now(UTC)
    _retire(versions)
    db.flush()  # the previous version must stop being the published one first
    draft.state = State.PUBLISHED.value
    draft.published_at = draft.updated_at = now
    db.commit()
    return get_item(db, item_id)


def _retire(versions: list[ContentVersion]) -> bool:
    current = [v for v in versions if v.state == State.PUBLISHED.value]
    for version in current:
        version.state = State.RETIRED.value
    return bool(current)


def unpublish(db: Session, item_id: uuid.UUID, number: int) -> ItemDetail:
    _, versions = _load(db, item_id, lock=True)
    if not any(v.number == number and v.state == State.PUBLISHED.value for v in versions):
        raise ApiError(
            409, "VERSION_CHANGED", "Esa versión ya no está publicada. Recarga la página."
        )
    _retire(versions)
    db.commit()
    return get_item(db, item_id)


def save_source(db: Session, source_id: str, body: SourceIn) -> SourceOut:
    source = db.get(KnowledgeSource, source_id) or KnowledgeSource(id=source_id)
    for name, value in body.model_dump().items():
        setattr(source, name, value)
    source.origin = "editor"
    db.add(source)
    db.commit()
    return SourceOut.model_validate(source)
