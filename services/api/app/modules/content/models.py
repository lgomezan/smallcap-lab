import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class KnowledgeSource(Base):
    """A page that a person can open to check what the Academy says."""

    __tablename__ = "knowledge_sources"
    __table_args__ = (
        CheckConstraint("starts_with(url, 'https://')", name="url_https"),
        CheckConstraint("origin IN ('seed', 'editor')", name="origin_valid"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    publisher: Mapped[str] = mapped_column(String(120))
    url: Mapped[str] = mapped_column(String(500))
    published_on: Mapped[date | None]
    checked_on: Mapped[date]
    language: Mapped[str] = mapped_column(String(5))
    level: Mapped[str] = mapped_column(String(20))
    topic: Mapped[str] = mapped_column(String(80))
    small_cap_note: Mapped[str] = mapped_column(Text)
    rights: Mapped[str] = mapped_column(Text)
    origin: Mapped[str] = mapped_column(String(10))


class ContentItem(Base):
    """Stable identity of a lesson or reference card; its text lives in ContentVersion."""

    __tablename__ = "content_items"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('lesson', 'platform', 'person', 'term', 'quiz')", name="kind_valid"
        ),
        CheckConstraint(
            "(kind IN ('lesson', 'quiz')) = (module_code IS NOT NULL)", name="module_when_needed"
        ),
        Index(
            "uq_content_items_one_quiz_per_module",
            "module_code",
            unique=True,
            postgresql_where=text("kind = 'quiz'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    kind: Mapped[str] = mapped_column(String(20))
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    module_code: Mapped[str | None] = mapped_column(String(3))
    position: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class ContentVersion(Base):
    """Only drafts change. A published version is kept as it was, even once replaced."""

    __tablename__ = "content_versions"
    __table_args__ = (
        UniqueConstraint("item_id", "number", name="uq_content_versions_item_id_number"),
        CheckConstraint("state IN ('draft', 'published', 'retired')", name="state_valid"),
        CheckConstraint("(state = 'draft') = (published_at IS NULL)", name="published_at_set"),
        # At most one draft and one published version per item, guaranteed by the database.
        Index(
            "uq_content_versions_one_draft",
            "item_id",
            unique=True,
            postgresql_where=text("state = 'draft'"),
        ),
        Index(
            "uq_content_versions_one_published",
            "item_id",
            unique=True,
            postgresql_where=text("state = 'published'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("content_items.id", ondelete="CASCADE"))
    number: Mapped[int]
    state: Mapped[str] = mapped_column(String(20))
    content: Mapped[dict[str, Any]] = mapped_column(JSONB)
    author_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    seed_hash: Mapped[str | None] = mapped_column(String(64))
    updated_at: Mapped[datetime]
    published_at: Mapped[datetime | None]
