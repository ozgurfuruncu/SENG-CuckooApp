"""Cut over to a budget-only marketplace without rewriting simulated history."""

from decimal import Decimal

import sqlalchemy as sa
from alembic import op


revision = "0007_market"
down_revision = "0006_identity"
branch_labels = None
depends_on = None

CITIES = ("Ankara", "İstanbul", "İzmir", "Bursa", "Antalya")


def legacy_budget(amount):
    value = Decimal(str(amount)) * 100
    if value.is_finite() and 100 <= value <= 10_000_000 and value == value.to_integral_value():
        return int(value)
    return None


def upgrade() -> None:
    # Preserve old float and simulated state for audit only. New tasks never write either.
    with op.batch_alter_table("tasks") as batch:
        batch.alter_column("proposed_compensation", existing_type=sa.Float(), nullable=True)
        batch.alter_column("payment_status", existing_type=sa.String(32), nullable=True)
        batch.add_column(sa.Column("budget_kurus", sa.Integer()))
        batch.add_column(sa.Column("private_instructions", sa.String(1000)))
        batch.add_column(sa.Column("cancellation_reason", sa.String(500)))
        batch.add_column(sa.Column("version", sa.Integer(), nullable=False, server_default="1"))
        batch.add_column(sa.Column("last_activity_at", sa.DateTime(timezone=True)))

    db = op.get_bind()
    table = sa.Table("tasks", sa.MetaData(), autoload_with=db)
    for row in db.execute(sa.select(table)).mappings().all():
        canonical = next((c for c in CITIES if c.casefold().replace("\u0307", "") ==
                          row["city"].strip().casefold().replace("\u0307", "")), row["city"])
        db.execute(table.update().where(table.c.id == row["id"]).values(
            budget_kurus=legacy_budget(row["proposed_compensation"]), city=canonical,
        ))

    # Include the most recent actual work, even for tasks created long ago.
    db.execute(sa.text("""
        UPDATE tasks SET last_activity_at = COALESCE(terminal_at, (
            SELECT MAX(activity) FROM (
                SELECT task_id, submitted_at AS activity FROM task_applications
                UNION ALL SELECT task_id, submitted_at FROM evidence_submissions
                UNION ALL SELECT task_id, reviewed_at FROM evidence_submissions
                UNION ALL SELECT task_id, created_at FROM payment_entries
            ) AS activity_log WHERE activity_log.task_id = tasks.id
        ), created_at)
    """))
    with op.batch_alter_table("tasks") as batch:
        batch.alter_column("last_activity_at", existing_type=sa.DateTime(timezone=True), nullable=False)
        batch.create_check_constraint("ck_task_budget_range", "budget_kurus BETWEEN 100 AND 10000000")
        batch.create_check_constraint("ck_task_budget_present", "budget_kurus IS NOT NULL OR proposed_compensation IS NOT NULL")
        if db.dialect.name == "sqlite":
            batch.create_check_constraint("ck_task_budget_integer", "budget_kurus IS NULL OR typeof(budget_kurus) = 'integer'")
        batch.create_check_constraint("ck_task_city", f"city IN {CITIES!r} OR proposed_compensation IS NOT NULL")
        batch.create_check_constraint("ck_task_version", "version > 0")
        batch.create_check_constraint("ck_task_category", "category IN ('VEHICLE_PHOTO_CHECK','STOREFRONT_PHOTO','PRODUCT_PHOTO')")
        batch.create_check_constraint("ck_task_permission", "permission_confirmed")
        batch.create_check_constraint("ck_task_distinct_participants", "assigned_worker_id <> employer_id")
        batch.create_check_constraint("ck_task_assignment", """
            (status = 'OPEN' AND assigned_worker_id IS NULL)
            OR (status IN ('ASSIGNED','EVIDENCE_SUBMITTED','REVISION_REQUESTED','COMPLETED')
                AND assigned_worker_id IS NOT NULL)
            OR status IN ('CANCELLED','EXPIRED')
        """)
        batch.create_check_constraint("ck_task_terminal", """
            (status IN ('COMPLETED','CANCELLED','EXPIRED')) = (terminal_at IS NOT NULL)
        """)
    op.add_column("task_applications", sa.Column("withdrawn_at", sa.DateTime(timezone=True)))
    op.create_index("ix_me_applications", "task_applications", ["worker_id", "submitted_at"])
    op.create_index("ix_market", "tasks", ["status", "city", "category", "budget_kurus"])
    op.create_index("ix_created_tasks", "tasks", ["employer_id", "created_at"])
    op.create_index("ix_assigned_tasks", "tasks", ["assigned_worker_id", "created_at"])
    op.create_index("ix_task_activity", "tasks", ["last_activity_at"])
    op.create_table(
        "task_events",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("task_id", sa.String(32), sa.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("actor_id", sa.String(32), sa.ForeignKey("accounts.id")),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_task_timeline", "task_events", ["task_id", "occurred_at"])


def downgrade() -> None:
    raise RuntimeError("Restore the pre-pilot snapshot and images as specified in ADR-004.")
