"""Imports every model module so Alembic sees the full metadata."""

from app.db.base import Base
from app.modules.content.models import ContentItem, ContentVersion, KnowledgeSource
from app.modules.identity.models import AuthAttempt, User, UserSession
from app.modules.learning.models import LearnerProfile, LessonProgress, QuizAttempt
from app.modules.mentor.models import MentorCitation, MentorExchange, MentorUsage

__all__ = [
    "AuthAttempt",
    "Base",
    "ContentItem",
    "ContentVersion",
    "KnowledgeSource",
    "LearnerProfile",
    "LessonProgress",
    "MentorCitation",
    "MentorExchange",
    "MentorUsage",
    "QuizAttempt",
    "User",
    "UserSession",
]
