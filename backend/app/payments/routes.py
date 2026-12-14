"""Payment operations (ADR-003). The MVP provider is simulated: no real money is moved."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import func, select, update

from ..foundation.problems import Problem, problem_spec
from ..identity.account import Profile, Role
from ..identity.routes import current_profile, require_role
from ..tasks.model import PaymentStatus, TaskStatus, fetch_task, require_task_owner, tasks
from .ledger import DISCLAIMER, EntryKind, TaskPayment, fund_and_release_first_half, ledger_totals, task_payment, to_major


router = APIRouter(tags=["Payments"])
Principal = Annotated[Profile, Depends(current_profile)]


class PaymentStatusCounts(BaseModel):
    NOT_FUNDED: int = 0
    FIRST_HALF_RELEASED: int = 0
    FULLY_RELEASED: int = 0
    REMAINDER_REFUNDED: int = 0


class EmployerPaymentStats(BaseModel):
    totalFunded: float
    releasedToTakers: float
    currentlyHeld: float
    refundedToEmployer: float
    tasksByPaymentStatus: PaymentStatusCounts
    disclaimer: Literal["No real money is moved."] = DISCLAIMER


@router.post(
    "/tasks/{taskId}/payment",
    operation_id="fundTaskPayment",
    summary="Employer funds the full price and releases the first half to the taker",
    response_description="Task funded and first half released",
    responses={
        401: problem_spec("Authentication required or invalid"),
        403: problem_spec("User is not permitted to perform this operation"),
        404: problem_spec("Requested resource not found"),
        409: problem_spec("Domain conflict or invalid lifecycle transition"),
        502: problem_spec("Payment provider failed; no state was changed"),
    },
)
def fund_task_payment(request: Request, taskId: str, actor: Principal) -> TaskPayment:
    require_role(actor, Role.EMPLOYER)
    provider = request.app.state.payment_provider
    with request.app.state.database_engine.begin() as connection:
        task = fetch_task(connection, taskId, lock=True)
        require_task_owner(actor, task)
        if task.status != TaskStatus.ASSIGNED or task.payment_status != PaymentStatus.NOT_FUNDED:
            raise Problem(409, "PAYMENT_FUNDING_CONFLICT", "Funding requires an assigned task that is not funded yet")
        fund_and_release_first_half(connection, provider, task)
        connection.execute(update(tasks).where(tasks.c.id == taskId).values(
            payment_status=PaymentStatus.FIRST_HALF_RELEASED,
        ))
        return task_payment(connection, taskId, PaymentStatus.FIRST_HALF_RELEASED)


@router.get(
    "/me/payment-stats",
    operation_id="getEmployerPaymentStats",
    summary="Get payment totals for the authenticated employer's own tasks",
    response_description="Employer payment stats",
    responses={
        401: problem_spec("Authentication required or invalid"),
        403: problem_spec("User is not permitted to perform this operation"),
    },
)
def get_employer_payment_stats(request: Request, actor: Principal) -> EmployerPaymentStats:
    require_role(actor, Role.EMPLOYER)
    owned = select(tasks.c.id).where(tasks.c.employer_id == actor.id)
    with request.app.state.database_engine.connect() as connection:
        totals = ledger_totals(connection, owned)
        counts = connection.execute(
            select(tasks.c.payment_status, func.count())
            .where(tasks.c.employer_id == actor.id)
            .group_by(tasks.c.payment_status),
        ).all()
    held = totals[EntryKind.CHARGE] - totals[EntryKind.PAYOUT] - totals[EntryKind.REFUND]
    return EmployerPaymentStats(
        totalFunded=to_major(totals[EntryKind.CHARGE]),
        releasedToTakers=to_major(totals[EntryKind.PAYOUT]),
        currentlyHeld=to_major(held),
        refundedToEmployer=to_major(totals[EntryKind.REFUND]),
        tasksByPaymentStatus=PaymentStatusCounts(**{status: count for status, count in counts}),
    )
