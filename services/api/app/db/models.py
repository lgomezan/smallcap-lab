"""Imports every model module so Alembic sees the full metadata."""

from app.db.base import Base
from app.modules.identity.models import AuthAttempt, User, UserSession
from app.modules.learning.models import LearnerProfile

__all__ = ["AuthAttempt", "Base", "LearnerProfile", "User", "UserSession"]
