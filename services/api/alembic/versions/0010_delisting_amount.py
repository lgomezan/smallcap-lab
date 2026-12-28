"""a delisting may say what its shareholders were paid

Revision ID: 0010
Revises: 0009
"""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

TABLE = "corporate_actions"


def upgrade() -> None:
    op.drop_constraint(op.f("ck_corporate_actions_dividend_has_amount"), TABLE)
    op.create_check_constraint(
        op.f("ck_corporate_actions_amount_where_it_applies"),
        TABLE,
        "CASE action_type WHEN 'cash_dividend' THEN amount IS NOT NULL "
        "WHEN 'delisting' THEN true ELSE amount IS NULL END",
    )
    op.create_check_constraint(
        op.f("ck_corporate_actions_amount_not_negative"), TABLE, "amount >= 0"
    )


def downgrade() -> None:
    """Fails if any delisting has an amount: forgetting it would change the frozen dataset."""
    op.drop_constraint(op.f("ck_corporate_actions_amount_not_negative"), TABLE)
    op.drop_constraint(op.f("ck_corporate_actions_amount_where_it_applies"), TABLE)
    op.create_check_constraint(
        op.f("ck_corporate_actions_dividend_has_amount"),
        TABLE,
        "(action_type = 'cash_dividend') = (amount IS NOT NULL)",
    )
