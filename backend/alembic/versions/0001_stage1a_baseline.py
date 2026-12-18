"""Stage 1A baseline

Revision ID: 0001_stage1a
Revises:
"""

from alembic import op

revision = "0001_stage1a"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS app")


def downgrade() -> None:
    op.execute("DROP SCHEMA IF EXISTS app CASCADE")

