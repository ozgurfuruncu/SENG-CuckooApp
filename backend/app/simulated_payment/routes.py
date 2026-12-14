from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import update

from ..foundation.problems import Problem, problem_spec
from ..identity.account import Profile, Role
from ..identity.routes import current_profile, require_role
from ..tasks.model import PaymentSimulationStatus, TaskStatus, fetch_task, require_task_owner, tasks


router = APIRouter(tags=["Tasks"])


class PaymentSimulation(BaseModel):
    taskId: str
    status: PaymentSimulationStatus
    disclaimer: Literal["No real money is moved."] = "No real money is moved."


@router.post(
    "/tasks/{taskId}/payment-simulation/hold",
    operation_id="simulatePaymentHold",
    summary="Employer records simulated payment hold for assigned task",
    response_description="Simulated hold recorded",
    responses={
        401: problem_spec("Authentication required or invalid"),
        403: problem_spec("User is not permitted to perform this operation"),
        404: problem_spec("Requested resource not found"),
        409: problem_spec("Domain conflict or invalid lifecycle transition"),
    },
)
def simulate_payment_hold(
    request: Request, taskId: str, actor: Annotated[Profile, Depends(current_profile)],
) -> PaymentSimulation:
    require_role(actor, Role.EMPLOYER)
    with request.app.state.database_engine.begin() as connection:
        task = fetch_task(connection, taskId, lock=True)
        require_task_owner(actor, task)
        if task.status != TaskStatus.ASSIGNED or task.payment_simulation_status != PaymentSimulationStatus.NOT_HELD:
            raise Problem(409, "PAYMENT_HOLD_CONFLICT", "A simulated hold requires an assigned task without a hold")
        connection.execute(update(tasks).where(tasks.c.id == taskId).values(
            payment_simulation_status=PaymentSimulationStatus.HELD_SIMULATED,
        ))
    return PaymentSimulation(taskId=taskId, status=PaymentSimulationStatus.HELD_SIMULATED)
