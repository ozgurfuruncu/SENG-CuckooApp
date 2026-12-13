"""Store private evidence and reviews for the Sprint 3 task journey."""

import sqlalchemy as sa
from alembic import op


revision = "0004_private_evidence"
down_revision = "0003_profiles_tasks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("terminal_at", sa.DateTime(timezone=True)))
    op.create_index("ix_tasks_terminal_at", "tasks", ["terminal_at"])
    op.create_table(
        "evidence_submissions",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("task_id", sa.String(32), sa.ForeignKey("tasks.id"), nullable=False),
        sa.Column("worker_id", sa.String(32), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("permission_confirmed", sa.Boolean(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("review_decision", sa.String(20)),
        sa.Column("review_note", sa.String(500)),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("reviewer_id", sa.String(32), sa.ForeignKey("accounts.id")),
    )
    op.create_index("ix_evidence_submissions_task_id", "evidence_submissions", ["task_id"])
    unreviewed = sa.text("review_decision IS NULL")
    op.create_index(
        "uq_unreviewed_evidence_per_task", "evidence_submissions", ["task_id"],
        unique=True, postgresql_where=unreviewed, sqlite_where=unreviewed,
    )
    op.create_table(
        "evidence_photos",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "evidence_id", sa.String(32),
            sa.ForeignKey("evidence_submissions.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("media_type", sa.String(10), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.UniqueConstraint("evidence_id", "position", name="uq_evidence_photo_position"),
    )


def downgrade() -> None:
    op.drop_table("evidence_photos")
    op.drop_table("evidence_submissions")
    op.drop_index("ix_tasks_terminal_at", table_name="tasks")
    op.drop_column("tasks", "terminal_at")
