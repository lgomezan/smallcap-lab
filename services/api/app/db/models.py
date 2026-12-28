"""Imports every model module so Alembic sees the full metadata."""

from app.db.base import Base
from app.modules.backtest.models import BacktestResult, BacktestRun, JournalEntry, Look
from app.modules.content.models import ContentItem, ContentVersion, KnowledgeSource
from app.modules.identity.models import AuthAttempt, User, UserSession
from app.modules.ingest.models import IngestionRun, RawCapture, SecFiling
from app.modules.learning.models import LearnerProfile, LessonProgress, QuizAttempt
from app.modules.market.models import (
    CorporateAction,
    DataLicence,
    DatasetBlock,
    DatasetSnapshot,
    DataSource,
    FloatObservation,
    FundamentalFact,
    Instrument,
    QualityReport,
    SnapshotInstrument,
    SymbolHistory,
)
from app.modules.mentor.models import MentorCitation, MentorExchange, MentorUsage
from app.modules.research.models import ResearchCase, ResearchNote
from app.modules.screener.models import ScreenerRun
from app.modules.strategy.models import Strategy, StrategyVersion

__all__ = [
    "AuthAttempt",
    "BacktestResult",
    "BacktestRun",
    "Base",
    "ContentItem",
    "ContentVersion",
    "CorporateAction",
    "DataLicence",
    "DataSource",
    "DatasetBlock",
    "DatasetSnapshot",
    "FloatObservation",
    "FundamentalFact",
    "IngestionRun",
    "Instrument",
    "JournalEntry",
    "KnowledgeSource",
    "LearnerProfile",
    "LessonProgress",
    "Look",
    "MentorCitation",
    "MentorExchange",
    "MentorUsage",
    "QualityReport",
    "QuizAttempt",
    "RawCapture",
    "ResearchCase",
    "ResearchNote",
    "ScreenerRun",
    "SecFiling",
    "SnapshotInstrument",
    "Strategy",
    "StrategyVersion",
    "SymbolHistory",
    "User",
    "UserSession",
]
