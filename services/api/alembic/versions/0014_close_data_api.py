"""close the automatic web interface that Supabase puts over the tables

Supabase serves the tables of this schema to two roles, "anon" and "authenticated". This program
never uses them: only the API talks to the database. Elsewhere those roles do not exist and
nothing changes.

Revision ID: 0014
Revises: 0013
"""

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None

CLOSE = """
DO $$
DECLARE visitor text;
BEGIN
  FOR visitor IN SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated') LOOP
    EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA public FROM %I', visitor);
    EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM %I', visitor);
    EXECUTE format(
      'ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM %I', visitor);
    EXECUTE format(
      'ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON SEQUENCES FROM %I', visitor);
  END LOOP;
END $$
"""


def upgrade() -> None:
    op.execute(CLOSE)


def downgrade() -> None:
    """Opening it again would never be right."""
