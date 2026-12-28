"""market data: instruments, history known at each moment, frozen snapshots

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

# A correction is a new snapshot. Whole snapshots can be deleted, never rewritten.
FROZEN = (
    "dataset_snapshots",
    "snapshot_instruments",
    "symbol_history",
    "corporate_actions",
    "fundamental_facts",
    "float_observations",
    "quality_reports",
)


def upgrade() -> None:
    op.create_table(
        "data_sources",
        sa.Column("id", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("synthetic", sa.Boolean(), nullable=False),
        sa.Column("rights", sa.Text(), nullable=False),
        sa.Column("redistribution_allowed", sa.Boolean(), nullable=False),
        sa.Column("url", sa.String(length=500), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_data_sources")),
    )
    op.create_table(
        "dataset_snapshots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_id", sa.String(length=60), nullable=False),
        sa.Column("version", sa.String(length=40), nullable=False),
        sa.Column("checksum", sa.String(length=64), nullable=False),
        sa.Column("manifest", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("calendar_version", sa.String(length=40), nullable=False),
        sa.Column("first_session", sa.Date(), nullable=False),
        sa.Column("last_session", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('ready', 'blocked')", name=op.f("ck_dataset_snapshots_status_valid")
        ),
        sa.CheckConstraint(
            "first_session <= last_session", name=op.f("ck_dataset_snapshots_range_valid")
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["data_sources.id"],
            name=op.f("fk_dataset_snapshots_source_id_data_sources"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dataset_snapshots")),
        sa.UniqueConstraint("checksum", name=op.f("uq_dataset_snapshots_checksum")),
        sa.UniqueConstraint("source_id", "version", name="uq_dataset_snapshots_source_id_version"),
    )
    op.create_table(
        "instruments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_id", sa.String(length=60), nullable=False),
        sa.Column("external_id", sa.String(length=80), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["data_sources.id"], name=op.f("fk_instruments_source_id_data_sources")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_instruments")),
        sa.UniqueConstraint(
            "source_id", "external_id", name="uq_instruments_source_id_external_id"
        ),
    )
    op.create_table(
        "quality_reports",
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("rules_version", sa.String(length=10), nullable=False),
        sa.Column("blocked", sa.Boolean(), nullable=False),
        sa.Column("checks", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("coverage", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_id"],
            ["dataset_snapshots.id"],
            name=op.f("fk_quality_reports_snapshot_id_dataset_snapshots"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("snapshot_id", "rules_version", name=op.f("pk_quality_reports")),
    )
    op.create_table(
        "snapshot_instruments",
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("instrument_id", sa.Uuid(), nullable=False),
        sa.Column("instrument_type", sa.String(length=20), nullable=False),
        sa.Column("cik", sa.String(length=10), nullable=True),
        sa.CheckConstraint(
            "instrument_type IN ('common_stock', 'adr', 'etf')",
            name=op.f("ck_snapshot_instruments_type_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["instrument_id"],
            ["instruments.id"],
            name=op.f("fk_snapshot_instruments_instrument_id_instruments"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_id"],
            ["dataset_snapshots.id"],
            name=op.f("fk_snapshot_instruments_snapshot_id_dataset_snapshots"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "snapshot_id", "instrument_id", name=op.f("pk_snapshot_instruments")
        ),
    )
    op.create_table(
        "corporate_actions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("instrument_id", sa.Uuid(), nullable=False),
        sa.Column("action_type", sa.String(length=20), nullable=False),
        sa.Column("effective_on", sa.Date(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("shares_before", sa.Integer(), nullable=True),
        sa.Column("shares_after", sa.Integer(), nullable=True),
        sa.Column("amount", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("source_id", sa.String(length=60), nullable=False),
        sa.CheckConstraint(
            "(action_type = 'cash_dividend') = (amount IS NOT NULL)",
            name=op.f("ck_corporate_actions_dividend_has_amount"),
        ),
        sa.CheckConstraint(
            "(action_type = 'split') = (shares_before IS NOT NULL AND shares_after IS NOT NULL)",
            name=op.f("ck_corporate_actions_split_has_ratio"),
        ),
        sa.CheckConstraint(
            "action_type IN ('split', 'cash_dividend', 'delisting', 'suspension', 'resumption')",
            name=op.f("ck_corporate_actions_type_valid"),
        ),
        sa.CheckConstraint(
            "shares_before > 0 AND shares_after > 0",
            name=op.f("ck_corporate_actions_ratio_positive"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_id", "instrument_id"],
            ["snapshot_instruments.snapshot_id", "snapshot_instruments.instrument_id"],
            name=op.f("fk_corporate_actions_snapshot_id_snapshot_instruments"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["data_sources.id"],
            name=op.f("fk_corporate_actions_source_id_data_sources"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_corporate_actions")),
    )
    op.create_index(
        "ix_corporate_actions_snapshot_id_instrument_id",
        "corporate_actions",
        ["snapshot_id", "instrument_id"],
        unique=False,
    )
    op.create_table(
        "float_observations",
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("instrument_id", sa.Uuid(), nullable=False),
        sa.Column("observed_on", sa.Date(), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("shares", sa.BigInteger(), nullable=False),
        sa.Column("confidence", sa.String(length=10), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_id", sa.String(length=60), nullable=False),
        sa.CheckConstraint(
            "confidence IN ('high', 'medium', 'low')",
            name=op.f("ck_float_observations_confidence_valid"),
        ),
        sa.CheckConstraint("shares > 0", name=op.f("ck_float_observations_shares_positive")),
        sa.ForeignKeyConstraint(
            ["snapshot_id", "instrument_id"],
            ["snapshot_instruments.snapshot_id", "snapshot_instruments.instrument_id"],
            name=op.f("fk_float_observations_snapshot_id_snapshot_instruments"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["data_sources.id"],
            name=op.f("fk_float_observations_source_id_data_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "snapshot_id",
            "instrument_id",
            "observed_on",
            "available_at",
            name=op.f("pk_float_observations"),
        ),
    )
    op.create_table(
        "fundamental_facts",
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("instrument_id", sa.Uuid(), nullable=False),
        sa.Column("metric", sa.String(length=40), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("revision", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("value", sa.Numeric(precision=28, scale=4), nullable=False),
        sa.Column("unit", sa.String(length=10), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_id", sa.String(length=60), nullable=False),
        sa.CheckConstraint(
            "metric IN ('market_cap', 'shares_outstanding', 'revenue')",
            name=op.f("ck_fundamental_facts_metric_valid"),
        ),
        sa.CheckConstraint("revision >= 1", name=op.f("ck_fundamental_facts_revision_positive")),
        sa.ForeignKeyConstraint(
            ["snapshot_id", "instrument_id"],
            ["snapshot_instruments.snapshot_id", "snapshot_instruments.instrument_id"],
            name=op.f("fk_fundamental_facts_snapshot_id_snapshot_instruments"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["data_sources.id"],
            name=op.f("fk_fundamental_facts_source_id_data_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "snapshot_id",
            "instrument_id",
            "metric",
            "period_end",
            "revision",
            name=op.f("pk_fundamental_facts"),
        ),
    )
    op.create_table(
        "symbol_history",
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("instrument_id", sa.Uuid(), nullable=False),
        sa.Column("valid_from", sa.Date(), nullable=False),
        sa.Column("valid_to", sa.Date(), nullable=True),
        sa.Column("symbol", sa.String(length=20), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("exchange", sa.String(length=10), nullable=False),
        sa.Column("source_id", sa.String(length=60), nullable=False),
        sa.CheckConstraint(
            "exchange IN ('NASDAQ', 'NYSE')", name=op.f("ck_symbol_history_exchange_valid")
        ),
        sa.CheckConstraint(
            "valid_to IS NULL OR valid_to >= valid_from",
            name=op.f("ck_symbol_history_period_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_id", "instrument_id"],
            ["snapshot_instruments.snapshot_id", "snapshot_instruments.instrument_id"],
            name=op.f("fk_symbol_history_snapshot_id_snapshot_instruments"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["data_sources.id"],
            name=op.f("fk_symbol_history_source_id_data_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "snapshot_id", "instrument_id", "valid_from", name=op.f("pk_symbol_history")
        ),
    )
    op.create_index(
        "ix_symbol_history_snapshot_id_symbol",
        "symbol_history",
        ["snapshot_id", "symbol"],
        unique=False,
    )
    op.execute(
        "CREATE FUNCTION reject_update() RETURNS trigger LANGUAGE plpgsql AS "
        "$$ BEGIN RAISE EXCEPTION 'rows of % are frozen', TG_TABLE_NAME; END $$"
    )
    for table in FROZEN:
        op.execute(
            f"CREATE TRIGGER frozen BEFORE UPDATE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION reject_update()"
        )


def downgrade() -> None:
    """Market data do not exist in 0004. The price files stay on disk and are reused."""
    op.drop_index("ix_symbol_history_snapshot_id_symbol", table_name="symbol_history")
    op.drop_table("symbol_history")
    op.drop_table("fundamental_facts")
    op.drop_table("float_observations")
    op.drop_index("ix_corporate_actions_snapshot_id_instrument_id", table_name="corporate_actions")
    op.drop_table("corporate_actions")
    op.drop_table("snapshot_instruments")
    op.drop_table("quality_reports")
    op.drop_table("instruments")
    op.drop_table("dataset_snapshots")
    op.drop_table("data_sources")
    op.execute("DROP FUNCTION reject_update()")
