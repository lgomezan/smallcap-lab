import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.core.errors import error_responses
from app.db.session import Db
from app.modules.content import service
from app.modules.content.schemas import (
    SLUG,
    CourseOut,
    DraftUpdate,
    GlossaryPage,
    ItemCreate,
    ItemDetail,
    ItemSummary,
    LessonOut,
    ModuleCode,
    ResourceLibrary,
    ResourceOut,
    SourceIn,
    SourceOut,
    TermOut,
    VersionOut,
    VersionRef,
)
from app.modules.identity.deps import CurrentIdentity, require_role
from app.modules.identity.models import Role
from app.modules.learning import curriculum

router = APIRouter(tags=["academy"])
SlugPath = Annotated[str, Path(pattern=SLUG, max_length=80)]


@router.get("/courses/{module_code}", responses=error_responses(401, 404, 422))
def get_course(module_code: ModuleCode, identity: CurrentIdentity, db: Db) -> CourseOut:
    module = next(m for m in curriculum.PLAN if m.code == module_code)
    lessons = [x for x in service.published_lessons(db) if x.module_code == module_code]
    if not lessons:
        raise service.not_found()
    return CourseOut(
        code=module.code,
        title=module.title,
        summary=module.summary,
        suggested_before=curriculum.suggested_before(module_code),
        lessons=lessons,
    )


@router.get("/lessons/{slug}", responses=error_responses(401, 404, 422))
def get_lesson(slug: SlugPath, identity: CurrentIdentity, db: Db) -> LessonOut:
    return service.get_lesson(db, slug, {m.code: m.title for m in curriculum.PLAN})


@router.get("/glossary", tags=["glossary"], responses=error_responses(401, 422))
def search_glossary(
    identity: CurrentIdentity,
    db: Db,
    q: Annotated[str, Query(max_length=80)] = "",
    limit: Annotated[int, Query(ge=1, le=200)] = 200,
    offset: Annotated[int, Query(ge=0, le=10_000)] = 0,
) -> GlossaryPage:
    found = service.search_glossary(db, q)
    return GlossaryPage(items=found[offset : offset + limit], total=len(found))


@router.get("/glossary/{slug}", tags=["glossary"], responses=error_responses(401, 404, 422))
def get_term(slug: SlugPath, identity: CurrentIdentity, db: Db) -> TermOut:
    return service.get_term(db, slug)


@router.get("/academy/resources", responses=error_responses(401))
def list_resources(identity: CurrentIdentity, db: Db) -> ResourceLibrary:
    return ResourceLibrary(
        resources=service.published_resources(db), sources=service.cited_sources(db)
    )


@router.get("/academy/resources/{slug}", responses=error_responses(401, 404, 422))
def get_resource(slug: SlugPath, identity: CurrentIdentity, db: Db) -> ResourceOut:
    found = service.published_resources(db, slug)
    if not found:
        raise service.not_found()
    return found[0]


admin_router = APIRouter(
    prefix="/admin", tags=["admin"], dependencies=[Depends(require_role(Role.ADMIN))]
)


@admin_router.get("/content", responses=error_responses(401, 403))
def list_content(db: Db) -> list[ItemSummary]:
    return service.list_items(db)


@admin_router.post("/content", status_code=201, responses=error_responses(401, 403, 409, 422))
def create_content(body: ItemCreate, identity: CurrentIdentity, db: Db) -> ItemDetail:
    return service.create_item(db, body, identity.user.id)


@admin_router.get("/content/{item_id}", responses=error_responses(401, 403, 404, 422))
def get_content(item_id: uuid.UUID, db: Db) -> ItemDetail:
    return service.get_item(db, item_id)


@admin_router.get(
    "/content/{item_id}/versions/{number}", responses=error_responses(401, 403, 404, 422)
)
def get_content_version(item_id: uuid.UUID, number: int, db: Db) -> VersionOut:
    return service.get_version(db, item_id, number)


@admin_router.put("/content/{item_id}/draft", responses=error_responses(401, 403, 404, 422))
def save_draft(
    item_id: uuid.UUID, body: DraftUpdate, identity: CurrentIdentity, db: Db
) -> ItemDetail:
    return service.save_draft(db, item_id, body.content, identity.user.id)


@admin_router.delete(
    "/content/{item_id}/draft", status_code=204, responses=error_responses(401, 403, 404, 409, 422)
)
def discard_draft(item_id: uuid.UUID, db: Db) -> None:
    service.discard_draft(db, item_id)


@admin_router.post("/content/{item_id}/publish", responses=error_responses(401, 403, 404, 409, 422))
def publish_content(item_id: uuid.UUID, body: VersionRef, db: Db) -> ItemDetail:
    return service.publish(db, item_id, body.version)


@admin_router.post(
    "/content/{item_id}/unpublish", responses=error_responses(401, 403, 404, 409, 422)
)
def unpublish_content(item_id: uuid.UUID, body: VersionRef, db: Db) -> ItemDetail:
    return service.unpublish(db, item_id, body.version)


@admin_router.get("/sources", responses=error_responses(401, 403))
def list_all_sources(db: Db) -> list[SourceOut]:
    return service.list_sources(db)


@admin_router.put("/sources/{source_id}", responses=error_responses(401, 403, 422))
def save_source(source_id: SlugPath, body: SourceIn, db: Db) -> SourceOut:
    return service.save_source(db, source_id, body)
