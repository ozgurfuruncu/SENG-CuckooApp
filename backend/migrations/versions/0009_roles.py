"""Scope the active marketplace role to each browser session."""

import sqlalchemy as sa
from alembic import op

revision = "0009_roles"
down_revision = "0008_threads"
branch_labels = depends_on = None


def upgrade():
    op.add_column("auth_sessions", sa.Column("active_role", sa.String(6)))
    # Preserve issued credentials and expiry. Future sessions always require an explicit role.
    op.execute("""
        UPDATE auth_sessions SET active_role = CASE
            WHEN account_id IN (SELECT id FROM accounts WHERE preference = 'CREATE') THEN 'CREATE'
            ELSE 'TAKE'
        END
    """)
    with op.batch_alter_table("auth_sessions") as batch:
        batch.alter_column("active_role", existing_type=sa.String(6), nullable=False)
        batch.create_check_constraint("ck_session_role", "active_role IN ('CREATE','TAKE')")


def downgrade():
    raise RuntimeError("Restore the pre-role snapshot to avoid removing active session restrictions.")
