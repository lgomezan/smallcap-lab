import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Strategy(Base):
    """What its versions have in common: whose it is and where it came from."""

    __tablename__ = "strategies"
    __table_args__ = (Index("ix_strategies_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    origin: Mapped[str] = mapped_column(String(20))
    template_id: Mapped[str | None] = mapped_column(String(60))
    case_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("research_cases.id", ondelete="SET NULL")
    )
    copied_from: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("strategies.id", ondelete="SET NULL")
    )
    copied_version: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class StrategyVersion(Base):
    """The complete rules, reviewed by a person. A trigger rejects updates."""

    __tablename__ = "strategy_versions"
    __table_args__ = (CheckConstraint("number >= 1", name="number_positive"),)

    strategy_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("strategies.id", ondelete="CASCADE"), primary_key=True
    )
    number: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    definition: Mapped[dict[str, Any]] = mapped_column(JSONB)
    definition_sha256: Mapped[str] = mapped_column(String(64))
    reason: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
