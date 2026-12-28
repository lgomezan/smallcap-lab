"""research: cases, notes and manual blocks of datasets

Revision ID: 0008
Revises: 0007
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def _moment(name: str, *, nullable: bool = False, now: bool = False) -> sa.Column[object]:
    default = sa.text("now()") if now else None
    return sa.Column(name, sa.DateTime(timezone=True), server_default=default, nullable=nullable)


def upgrade() -> None:
    op.create_table(
        "dataset_blocks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.String(length=300), nullable=False),
        sa.Column("blocked_by", sa.Uuid(), nullable=True),
        _moment("created_at", now=True),
        sa.Column("lifted_by", sa.Uuid(), nullable=True),
        _moment("lifted_at", nullable=True),
        sa.ForeignKeyConstraint(
            ["snapshot_id"],
            ["dataset_snapshots.id"],
            name=op.f("fk_dataset_blocks_snapshot_id_dataset_snapshots"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["blocked_by"],
            ["users.id"],
            name=op.f("fk_dataset_blocks_blocked_by_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["lifted_by"],
            ["users.id"],
            name=op.f("fk_dataset_blocks_lifted_by_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dataset_blocks")),
    )
    op.create_index(
        "uq_dataset_blocks_active",
        "dataset_blocks",
        ["snapshot_id"],
        unique=True,
        postgresql_where=sa.text("lifted_at IS NULL"),
    )
    op.create_table(
        "research_cases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("instrument_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=True),
        sa.Column("symbol", sa.String(length=20), nullable=False),
        _moment("started_as_of"),
        _moment("as_of"),
        _moment("created_at", now=True),
        sa.CheckConstraint(
            "as_of >= started_as_of", name=op.f("ck_research_cases_never_goes_back")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_research_cases_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_id"],
            ["dataset_snapshots.id"],
            name=op.f("fk_research_cases_snapshot_id_dataset_snapshots"),
        ),
        sa.ForeignKeyConstraint(
            ["instrument_id"],
            ["instruments.id"],
            name=op.f("fk_research_cases_instrument_id_instruments"),
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["screener_runs.id"],
            name=op.f("fk_research_cases_run_id_screener_runs"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_research_cases")),
    )
    op.create_index(
        "ix_research_cases_user_id_created_at", "research_cases", ["user_id", "created_at"]
    )
    op.create_table(
        "research_notes",
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("revision", sa.Integer(), autoincrement=False, nullable=False),
        _moment("as_of"),
        sa.Column("hypothesis", sa.Text(), nullable=False),
        sa.Column("against", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("observations", sa.Text(), nullable=False),
        _moment("created_at", now=True),
        sa.CheckConstraint("revision >= 1", name=op.f("ck_research_notes_revision_positive")),
        sa.ForeignKeyConstraint(
            ["case_id"],
            ["research_cases.id"],
            name=op.f("fk_research_notes_case_id_research_cases"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("case_id", "revision", name=op.f("pk_research_notes")),
    )
    op.execute(
        "CREATE TRIGGER frozen BEFORE UPDATE ON research_notes "
        "FOR EACH ROW EXECUTE FUNCTION reject_update()"
    )


def downgrade() -> None:
    """Forgets cases, notes and manual blocks. Searches and datasets stay."""
    op.drop_table("research_notes")
    op.drop_index("ix_research_cases_user_id_created_at", table_name="research_cases")
    op.drop_table("research_cases")
    op.drop_index("uq_dataset_blocks_active", table_name="dataset_blocks")
    op.drop_table("dataset_blocks")
