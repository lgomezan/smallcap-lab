"""final test, nearby values, seen dates and experiment journal

Revision ID: 0012
Revises: 0011
"""

import sqlalchemy as sa

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None

CHECKS = {
    "known_part": "part IN ('in_sample', 'out_of_sample')",
    "final_test_changes_nothing": "part = 'in_sample' OR change_path IS NULL",
    "whole_change": "(change_path IS NULL) = (change_value IS NULL)",
}


def _freeze(table: str) -> None:
    op.execute(
        f"CREATE TRIGGER frozen BEFORE UPDATE ON {table} "
        "FOR EACH ROW EXECUTE FUNCTION reject_update()"
    )


def upgrade() -> None:
    op.add_column(
        "backtest_runs",
        sa.Column("part", sa.String(length=20), server_default="in_sample", nullable=False),
    )
    op.alter_column("backtest_runs", "part", server_default=None)
    op.add_column("backtest_runs", sa.Column("change_path", sa.String(length=60), nullable=True))
    op.add_column("backtest_runs", sa.Column("change_value", sa.String(length=40), nullable=True))
    for name, rule in CHECKS.items():
        op.create_check_constraint(op.f(f"ck_backtest_runs_{name}"), "backtest_runs", rule)
    op.create_table(
        "backtest_looks",
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("strategy_id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("source_id", sa.String(length=60), nullable=False),
        sa.Column("part", sa.String(length=20), nullable=False),
        sa.Column("start_on", sa.Date(), nullable=False),
        sa.Column("end_on", sa.Date(), nullable=False),
        sa.Column(
            "seen_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_backtest_looks_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("run_id", name=op.f("pk_backtest_looks")),
    )
    op.create_index(
        "ix_backtest_looks_user_id_source_id", "backtest_looks", ["user_id", "source_id"]
    )
    # What was already seen before this table existed.
    op.execute(
        "INSERT INTO backtest_looks "
        "(run_id, user_id, strategy_id, version, source_id, part, start_on, end_on, seen_at) "
        "SELECT r.id, r.user_id, r.strategy_id, r.version, s.source_id, 'in_sample', "
        "(b.manifest->>'start')::date, (b.manifest->>'end')::date, "
        "COALESCE(r.finished_at, r.created_at) "
        "FROM backtest_results b JOIN backtest_runs r ON r.id = b.run_id "
        "JOIN dataset_snapshots s ON s.id = (b.manifest->'dataset'->>'snapshot_id')::uuid"
    )
    _freeze("backtest_looks")
    op.create_table(
        "experiment_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("strategy_id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=True),
        sa.Column("observed", sa.Text(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("lesson", sa.Text(), nullable=False),
        sa.Column("next_test", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["strategy_id"],
            ["strategies.id"],
            name=op.f("fk_experiment_entries_strategy_id_strategies"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_experiment_entries")),
    )
    op.create_index(
        "ix_experiment_entries_strategy_id", "experiment_entries", ["strategy_id", "created_at"]
    )
    _freeze("experiment_entries")


def downgrade() -> None:
    """Forgets the journal, the seen dates, the final tests and the nearby values."""
    op.drop_table("experiment_entries")
    op.drop_table("backtest_looks")
    op.execute("DELETE FROM backtest_runs WHERE part = 'out_of_sample' OR change_path IS NOT NULL")
    for name in CHECKS:
        op.drop_constraint(op.f(f"ck_backtest_runs_{name}"), "backtest_runs", type_="check")
    for column in ("change_value", "change_path", "part"):
        op.drop_column("backtest_runs", column)
