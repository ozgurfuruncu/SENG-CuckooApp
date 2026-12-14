"""Append-only payment ledger and the milestone money movements (ADR-003)."""

from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel
from sqlalchemy import BigInteger, Column, DateTime, MetaData, String, Table, UniqueConstraint, func, select

from ..foundation.problems import Problem
from ..tasks.model import PaymentStatus
from .provider import PaymentProvider, PaymentProviderError


DISCLAIMER = "No real money is moved."


class EntryKind(StrEnum):
    CHARGE = "CHARGE"
    PAYOUT = "PAYOUT"
    REFUND = "REFUND"


class Milestone(StrEnum):
    FULL_CHARGE = "FULL_CHARGE"
    FIRST_HALF = "FIRST_HALF"
    SECOND_HALF = "SECOND_HALF"
    REMAINDER_REFUND = "REMAINDER_REFUND"


payment_entries = Table(
    "payment_entries", MetaData(),
    Column("id", String(32), primary_key=True),
    Column("task_id", String(32), nullable=False),
    Column("milestone", String(32), nullable=False),
    Column("kind", String(16), nullable=False),
    Column("party_id", String(32), nullable=False),
    Column("amount_minor", BigInteger, nullable=False),
    Column("provider", String(32), nullable=False),
    Column("provider_reference", String(128)),
    Column("idempotency_key", String(80), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    UniqueConstraint("task_id", "milestone", name="uq_payment_entries_task_milestone"),
)


class TaskPayment(BaseModel):
    taskId: str
    status: PaymentStatus
    provider: Literal["SIMULATED"] = "SIMULATED"
    totalAmount: float
    releasedToTaker: float
    heldAmount: float
    refundedToEmployer: float
    disclaimer: Literal["No real money is moved."] = DISCLAIMER


def to_minor(amount: float) -> int:
    return int((Decimal(str(amount)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def to_major(amount_minor: int) -> float:
    return float(Decimal(amount_minor) / 100)


def split_halves(total_minor: int) -> tuple[int, int]:
    """The first half rounds down; the second half takes the remainder."""
    first = total_minor // 2
    return first, total_minor - first


def _move(connection, provider: PaymentProvider, *, task_id: str, milestone: Milestone,
          kind: EntryKind, party_id: str, amount_minor: int) -> None:
    key = f"{task_id}:{milestone}"
    reference = None
    if amount_minor > 0:
        call = {
            EntryKind.CHARGE: lambda: provider.charge(payer_id=party_id, amount_minor=amount_minor, idempotency_key=key),
            EntryKind.PAYOUT: lambda: provider.payout(payee_id=party_id, amount_minor=amount_minor, idempotency_key=key),
            EntryKind.REFUND: lambda: provider.refund(payee_id=party_id, amount_minor=amount_minor, idempotency_key=key),
        }[kind]
        try:
            reference = call()
        except PaymentProviderError as error:
            # Raising inside the caller's transaction rolls back every earlier write.
            raise Problem(502, "PAYMENT_PROVIDER_ERROR", "The payment provider could not complete the request") from error
    connection.execute(payment_entries.insert().values(
        id=uuid4().hex, task_id=task_id, milestone=milestone, kind=kind, party_id=party_id,
        amount_minor=amount_minor, provider=provider.name, provider_reference=reference,
        idempotency_key=key, created_at=datetime.now(UTC),
    ))


def fund_and_release_first_half(connection, provider: PaymentProvider, task) -> None:
    total = to_minor(task.proposed_compensation)
    first, _second = split_halves(total)
    _move(connection, provider, task_id=task.id, milestone=Milestone.FULL_CHARGE,
          kind=EntryKind.CHARGE, party_id=task.employer_id, amount_minor=total)
    _move(connection, provider, task_id=task.id, milestone=Milestone.FIRST_HALF,
          kind=EntryKind.PAYOUT, party_id=task.assigned_worker_id, amount_minor=first)


def release_second_half(connection, provider: PaymentProvider, task) -> None:
    _first, second = split_halves(to_minor(task.proposed_compensation))
    _move(connection, provider, task_id=task.id, milestone=Milestone.SECOND_HALF,
          kind=EntryKind.PAYOUT, party_id=task.assigned_worker_id, amount_minor=second)


def ledger_totals(connection, task_ids) -> dict[EntryKind, int]:
    rows = connection.execute(
        select(payment_entries.c.kind, func.coalesce(func.sum(payment_entries.c.amount_minor), 0))
        .where(payment_entries.c.task_id.in_(task_ids))
        .group_by(payment_entries.c.kind),
    ).all()
    totals = {kind: 0 for kind in EntryKind}
    totals.update({EntryKind(kind): int(amount) for kind, amount in rows})
    return totals


def task_payment(connection, task_id: str, status: PaymentStatus) -> TaskPayment:
    totals = ledger_totals(connection, [task_id])
    held = totals[EntryKind.CHARGE] - totals[EntryKind.PAYOUT] - totals[EntryKind.REFUND]
    return TaskPayment(
        taskId=task_id, status=status,
        totalAmount=to_major(totals[EntryKind.CHARGE]),
        releasedToTaker=to_major(totals[EntryKind.PAYOUT]),
        heldAmount=to_major(held),
        refundedToEmployer=to_major(totals[EntryKind.REFUND]),
    )
