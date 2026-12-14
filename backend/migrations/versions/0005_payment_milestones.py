"""Milestone payments (ADR-003): payment ledger and renamed task payment status.

Existing rows are mapped to the new states. Funded tasks get ledger entries
backfilled from their compensation so stats stay consistent. A voided simulated
hold never moved money, so it maps to NOT_FUNDED.
"""

from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from uuid import uuid4

import sqlalchemy as sa
from alembic import op


revision = "0005_payment_milestones"
down_revision = "0004_private_evidence"
branch_labels = None
depends_on = None

UPGRADE_MAP = {
    "NOT_HELD": "NOT_FUNDED",
    "HELD_SIMULATED": "FIRST_HALF_RELEASED",
    "RELEASED_SIMULATED": "FULLY_RELEASED",
    "VOIDED_SIMULATED": "NOT_FUNDED",
}
DOWNGRADE_MAP = {
    "NOT_FUNDED": "NOT_HELD",
    "FIRST_HALF_RELEASED": "HELD_SIMULATED",
    "FULLY_RELEASED": "RELEASED_SIMULATED",
    "REMAINDER_REFUNDED": "VOIDED_SIMULATED",
}


def remap(column: str, mapping: dict[str, str]) -> None:
    for old, new in mapping.items():
        op.execute(sa.text(f"UPDATE tasks SET {column} = :new WHERE {column} = :old").bindparams(old=old, new=new))


def upgrade() -> None:
    entries = op.create_table(
        "payment_entries",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("task_id", sa.String(32), sa.ForeignKey("tasks.id"), nullable=False),
        sa.Column("milestone", sa.String(32), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("party_id", sa.String(32), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("amount_minor", sa.BigInteger(), nullable=False),
        sa.Column("provider", sa.String(32), nullable=False),
        sa.Column("provider_reference", sa.String(128)),
        sa.Column("idempotency_key", sa.String(80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("task_id", "milestone", name="uq_payment_entries_task_milestone"),
    )
    op.create_index("ix_payment_entries_task_id", "payment_entries", ["task_id"])
    with op.batch_alter_table("tasks") as batch:
        batch.alter_column(
            "payment_simulation_status", new_column_name="payment_status",
            existing_type=sa.String(32), existing_nullable=False,
        )
    remap("payment_status", UPGRADE_MAP)

    funded = op.get_bind().execute(sa.text(
        "SELECT id, employer_id, assigned_worker_id, proposed_compensation, payment_status FROM tasks "
        "WHERE payment_status IN ('FIRST_HALF_RELEASED', 'FULLY_RELEASED')",
    )).all()
    now = datetime.now(UTC)
    rows = []
    for task in funded:
        total = int((Decimal(str(task.proposed_compensation)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
        first = total // 2
        moves = [("FULL_CHARGE", "CHARGE", task.employer_id, total),
                 ("FIRST_HALF", "PAYOUT", task.assigned_worker_id, first)]
        if task.payment_status == "FULLY_RELEASED":
            moves.append(("SECOND_HALF", "PAYOUT", task.assigned_worker_id, total - first))
        rows.extend({
            "id": uuid4().hex, "task_id": task.id, "milestone": milestone, "kind": kind,
            "party_id": party, "amount_minor": amount, "provider": "SIMULATED",
            "provider_reference": "migrated-0005", "idempotency_key": f"{task.id}:{milestone}",
            "created_at": now,
        } for milestone, kind, party, amount in moves)
    if rows:
        op.bulk_insert(entries, rows)


def downgrade() -> None:
    remap("payment_status", DOWNGRADE_MAP)
    with op.batch_alter_table("tasks") as batch:
        batch.alter_column(
            "payment_status", new_column_name="payment_simulation_status",
            existing_type=sa.String(32), existing_nullable=False,
        )
    op.drop_index("ix_payment_entries_task_id", table_name="payment_entries")
    op.drop_table("payment_entries")
