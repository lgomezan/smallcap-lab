"""Loads fixtures/academy. Safe to repeat: it never overwrites what an editor has changed."""

import hashlib
import json
import tomllib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import REPO_ROOT
from app.modules.content.models import ContentItem, ContentVersion, KnowledgeSource
from app.modules.content.schemas import Content, SourceIn, State, TermContent, missing_fields
from app.modules.content.service import AnyContent

ACADEMY = REPO_ROOT / "fixtures" / "academy"
_content: TypeAdapter[AnyContent] = TypeAdapter(Content)


@dataclass
class SeedReport:
    created: int = 0
    updated: int = 0
    unchanged: int = 0
    kept: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class SeedItem:
    slug: str
    module_code: str | None
    position: int
    content: AnyContent


def read_sources(folder: Path = ACADEMY) -> dict[str, SourceIn]:
    data = tomllib.loads((folder / "sources.toml").read_text(encoding="utf-8"))
    return {key: SourceIn.model_validate(value) for key, value in data.items()}


def read_items(folder: Path = ACADEMY) -> list[SeedItem]:
    items = []
    for path in sorted(folder.glob("*/*.toml")):
        data: dict[str, Any] = tomllib.loads(path.read_text(encoding="utf-8"))
        slug = data.pop("slug")
        module_code, position = data.pop("module_code", None), data.pop("position")
        content = _content.validate_python(data)
        if missing := missing_fields(content):
            raise ValueError(f"{path.name}: missing {missing}")
        items.append(SeedItem(slug, module_code, position, content))
    glossary = tomllib.loads((folder / "glossary.toml").read_text(encoding="utf-8"))
    for position, (slug, data) in enumerate(glossary.items(), start=1):
        term = TermContent.model_validate(data)
        if missing := missing_fields(term):
            raise ValueError(f"glossary.toml, {slug}: missing {missing}")
        items.append(SeedItem(slug, None, position, term))
    return items


def seed(db: Session, folder: Path = ACADEMY) -> SeedReport:
    report = SeedReport()
    for key, body in read_sources(folder).items():
        source = db.get(KnowledgeSource, key)
        if source is None or source.origin == "seed":
            db.merge(KnowledgeSource(id=key, origin="seed", **body.model_dump()))
    db.flush()
    for item in read_items(folder):
        _seed_item(db, item, report)
    db.commit()
    return report


def _seed_item(db: Session, seeded: SeedItem, report: SeedReport) -> None:
    content = seeded.content.model_dump(mode="json")
    digest = hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()
    now = datetime.now(UTC)
    item = db.scalar(select(ContentItem).where(ContentItem.slug == seeded.slug).with_for_update())
    versions: list[ContentVersion] = []
    if item is None:
        item = ContentItem(
            kind=seeded.content.kind,
            slug=seeded.slug,
            module_code=seeded.module_code,
            position=seeded.position,
        )
        db.add(item)
        db.flush()
        report.created += 1
    else:
        query = select(ContentVersion).where(ContentVersion.item_id == item.id)
        versions = list(db.scalars(query.order_by(ContentVersion.number.desc())))
        if next((v.seed_hash for v in versions if v.seed_hash), None) == digest:
            report.unchanged += 1
            return
        latest = versions[0]
        if latest.seed_hash is None or latest.state != State.PUBLISHED.value:
            report.kept.append(seeded.slug)
            return
        latest.state = State.RETIRED.value
        db.flush()
        report.updated += 1
    db.add(
        ContentVersion(
            item_id=item.id,
            number=versions[0].number + 1 if versions else 1,
            state=State.PUBLISHED.value,
            content=content,
            seed_hash=digest,
            updated_at=now,
            published_at=now,
        )
    )
