"""Persist accounts for registration and sign-in."""

import sqlalchemy as sa
from alembic import op


revision = "0002_identity"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "accounts",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.String(10), nullable=False),
        sa.Column("operating_city", sa.String(100)),
        sa.UniqueConstraint("email", name="uq_accounts_email"),
        sa.CheckConstraint("role IN ('EMPLOYER', 'TASK_TAKER')", name="ck_accounts_role"),
    )


def downgrade() -> None:
    op.drop_table("accounts")
