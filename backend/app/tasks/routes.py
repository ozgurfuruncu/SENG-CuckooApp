from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, insert, or_, select

from ..foundation.problems import Problem, problem_spec
from ..identity.account import Profile, Role
from ..identity.routes import bad_request, current_profile, require_role, unauthorized
from .model import (
    NewTask, PaymentSimulationStatus, Task, TaskCategory, TaskStatus,
    fetch_task, task_from_row, tasks,
)


router = APIRouter(tags=["Tasks"])
forbidden = problem_spec("User is not permitted to perform this operation")
not_found = problem_spec("Requested resource not found")
Principal = Annotated[Profile, Depends(current_profile)]


@router.post(
    "/tasks", operation_id="createTask", summary="Create a bounded vehicle photo-check task",
    status_code=201, response_description="Task created in OPEN state",
    responses={400: bad_request, 401: unauthorized, 403: forbidden},
)
def create_task(request: Request, body: NewTask, profile: Principal) -> Task:
    require_role(profile, Role.EMPLOYER)
    with request.app.state.database_engine.begin() as connection:
        row = connection.execute(insert(tasks).values(
            id=uuid4().hex,
            employer_id=profile.id,
            title=body.title,
            description=body.description,
            city=body.city.strip(),
            category=body.category,
            proposed_compensation=body.proposedCompensation,
            required_evidence=body.requiredEvidence,
            permission_confirmed=body.permissionConfirmed,
            requested_by=body.requestedBy.astimezone(UTC) if body.requestedBy else None,
            status=TaskStatus.OPEN,
            payment_simulation_status=PaymentSimulationStatus.NOT_HELD,
            created_at=datetime.now(UTC),
        ).returning(tasks)).one()
        return task_from_row(row)


@router.get(
    "/tasks", operation_id="listTasks", summary="Browse tasks by city and supported category",
    response_description="Filtered task collection", responses={400: bad_request, 401: unauthorized},
)
def list_tasks(
    request: Request, profile: Principal, city: str | None = None,
    category: TaskCategory | None = None, status: TaskStatus | None = None,
) -> list[Task]:
    if profile.role == Role.EMPLOYER:
        visibility = tasks.c.employer_id == profile.id
    else:
        visibility = or_(tasks.c.status == TaskStatus.OPEN, tasks.c.assigned_worker_id == profile.id)
    query = select(tasks).where(visibility)
    if city is not None:
        query = query.where(func.lower(tasks.c.city) == func.lower(city.strip()))
    if category is not None:
        query = query.where(tasks.c.category == category)
    if status is not None:
        query = query.where(tasks.c.status == status)
    with request.app.state.database_engine.connect() as connection:
        rows = connection.execute(query.order_by(tasks.c.created_at.desc(), tasks.c.id)).all()
    return [task_from_row(row) for row in rows]


@router.get(
    "/tasks/{taskId}", operation_id="getTask", summary="Get a task with role-appropriate information",
    response_description="Task retrieved", responses={401: unauthorized, 403: forbidden, 404: not_found},
)
def get_task(taskId: str, request: Request, profile: Principal) -> Task:
    with request.app.state.database_engine.connect() as connection:
        row = fetch_task(connection, taskId)
    if profile.role == Role.EMPLOYER:
        visible = row.employer_id == profile.id
    else:
        visible = row.status == TaskStatus.OPEN or row.assigned_worker_id == profile.id
    if not visible:
        raise Problem(403, "FORBIDDEN", "User is not permitted to perform this operation")
    return task_from_row(row)
