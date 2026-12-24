"""Private text threads keyed by the immutable assignment."""
import sqlalchemy as sa
from alembic import op

revision = "0008_threads"
down_revision = "0007_market"
branch_labels = depends_on = None


def upgrade():
    op.create_table(
        "task_messages",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("task_id", sa.String(32), sa.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sender_id", sa.String(32), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("body", sa.String(2000), nullable=False),
        sa.Column("client_id", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True)),
        sa.Column("report_reason", sa.String(500)),
        sa.UniqueConstraint("task_id", "sender_id", "client_id", name="uq_task_message_retry"),
        sa.CheckConstraint("length(trim(body)) between 1 and 2000", name="ck_task_message_text"),
    )
    op.create_index("ix_message_thread", "task_messages", ["task_id", "id"])


def downgrade():
    raise RuntimeError("Restore the pre-pilot snapshot, downgrading would destroy messages.")
