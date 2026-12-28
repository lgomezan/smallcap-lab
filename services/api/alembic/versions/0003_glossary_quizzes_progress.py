"""glossary, quizzes and progress

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint(op.f("ck_content_items_kind_valid"), "content_items", type_="check")
    op.drop_constraint(op.f("ck_content_items_module_for_lessons"), "content_items", type_="check")
    op.create_check_constraint(
        op.f("ck_content_items_kind_valid"),
        "content_items",
        "kind IN ('lesson', 'platform', 'person', 'term', 'quiz')",
    )
    op.create_check_constraint(
        op.f("ck_content_items_module_when_needed"),
        "content_items",
        "(kind IN ('lesson', 'quiz')) = (module_code IS NOT NULL)",
    )
    op.create_index(
        "uq_content_items_one_quiz_per_module",
        "content_items",
        ["module_code"],
        unique=True,
        postgresql_where=sa.text("kind = 'quiz'"),
    )
    op.create_table(
        "lesson_progress",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(status = 'completed') = (completed_at IS NOT NULL)",
            name=op.f("ck_lesson_progress_completed_at"),
        ),
        sa.CheckConstraint(
            "status IN ('in_progress', 'completed')", name=op.f("ck_lesson_progress_status_valid")
        ),
        sa.ForeignKeyConstraint(
            ["item_id"],
            ["content_items.id"],
            name=op.f("fk_lesson_progress_item_id_content_items"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_lesson_progress_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "item_id", name=op.f("pk_lesson_progress")),
    )
    op.create_table(
        "quiz_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=False),
        sa.Column("answers", postgresql.ARRAY(sa.Integer()), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "score BETWEEN 0 AND cardinality(answers)", name=op.f("ck_quiz_attempts_score_range")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_quiz_attempts_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["version_id"],
            ["content_versions.id"],
            name=op.f("fk_quiz_attempts_version_id_content_versions"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quiz_attempts")),
    )
    op.create_index(
        "ix_quiz_attempts_user_id_created_at", "quiz_attempts", ["user_id", "created_at"]
    )


def downgrade() -> None:
    """Glossary, quizzes, progress and attempts do not exist in 0002, so they are deleted."""
    op.drop_table("quiz_attempts")
    op.drop_table("lesson_progress")
    op.drop_index("uq_content_items_one_quiz_per_module", table_name="content_items")
    op.execute("DELETE FROM content_items WHERE kind IN ('term', 'quiz')")
    op.drop_constraint(op.f("ck_content_items_module_when_needed"), "content_items", type_="check")
    op.drop_constraint(op.f("ck_content_items_kind_valid"), "content_items", type_="check")
    op.create_check_constraint(
        op.f("ck_content_items_kind_valid"),
        "content_items",
        "kind IN ('lesson', 'platform', 'person')",
    )
    op.create_check_constraint(
        op.f("ck_content_items_module_for_lessons"),
        "content_items",
        "(kind = 'lesson') = (module_code IS NOT NULL)",
    )
