"""Persist self-declared profiles, tasks and applications."""

import sqlalchemy as sa
from alembic import op


revision = "0003_profiles_tasks"
down_revision = "0002_identity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("accounts", sa.Column("occupation", sa.String(100)))
    op.add_column("accounts", sa.Column("skills", sa.JSON(), server_default="[]", nullable=False))
    op.create_table(
        "tasks",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("employer_id", sa.String(32), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("assigned_worker_id", sa.String(32), sa.ForeignKey("accounts.id")),
        sa.Column("title", sa.String(150), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("city", sa.Text(), nullable=False),
        sa.Column("category", sa.String(32), nullable=False),
        sa.Column("proposed_compensation", sa.Float(), nullable=False),
        sa.Column("required_evidence", sa.Text(), nullable=False),
        sa.Column("permission_confirmed", sa.Boolean(), nullable=False),
        sa.Column("requested_by", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("payment_simulation_status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "task_applications",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("task_id", sa.String(32), sa.ForeignKey("tasks.id"), nullable=False),
        sa.Column("worker_id", sa.String(32), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("note", sa.String(500)),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("task_id", "worker_id", name="uq_task_applications_task_worker"),
    )


def downgrade() -> None:
    op.drop_table("task_applications")
    op.drop_table("tasks")
    op.drop_column("accounts", "skills")
    op.drop_column("accounts", "occupation")
