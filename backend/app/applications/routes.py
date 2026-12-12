from datetime import datetime, timezone
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import insert, select, update
from sqlalchemy.exc import IntegrityError

from ..foundation.problems import Problem, problem_spec
from ..identity.account import Profile, Role
from ..identity.routes import current_profile, require_role
from ..tasks.model import Task, TaskStatus, fetch_task, require_task_owner, task_from_row, tasks
from .model import TaskApplication, application_from_row, task_applications


router = APIRouter(tags=["Applications"])
Principal = Annotated[Profile, Depends(current_profile)]
application_errors = {
    401: problem_spec("Authentication required or invalid"),
    403: problem_spec("User is not permitted to perform this operation"),
    404: problem_spec("Requested resource not found"),
}
mutation_errors = {
    **application_errors,
    400: problem_spec("Invalid request fields or input"),
    409: problem_spec("Domain conflict or invalid lifecycle transition"),
}


class ApplicationRequest(BaseModel):
    note: str = Field(default="", max_length=500)


class AssignmentRequest(BaseModel):
    applicationId: str


def duplicate_application() -> Problem:
    return Problem(409, "APPLICATION_ALREADY_EXISTS", "You have already applied to this task")


@router.post(
    "/tasks/{taskId}/applications",
    operation_id="applyForTask",
    summary="Submit an application to an open task",
    status_code=201,
    response_description="Application created",
    responses=mutation_errors,
)
def apply_for_task(request: Request, taskId: str, body: ApplicationRequest, actor: Principal) -> TaskApplication:
    require_role(actor, Role.TASK_TAKER)
    if not (actor.operatingCity or "").strip():
        raise Problem(400, "OPERATING_CITY_REQUIRED", "Declare an operating city before applying")
    engine = request.app.state.database_engine
    existing = select(task_applications.c.id).where(
        task_applications.c.task_id == taskId,
        task_applications.c.worker_id == actor.id,
    )
    try:
        with engine.begin() as connection:
            task = fetch_task(connection, taskId, lock=True)
            if task.employer_id == actor.id:
                raise Problem(403, "FORBIDDEN", "You cannot apply to your own task")
            if task.status != TaskStatus.OPEN:
                raise Problem(409, "TASK_NOT_OPEN", "This task no longer accepts applications")
            if connection.scalar(existing) is not None:
                raise duplicate_application()
            application = connection.execute(insert(task_applications).values(
                id=uuid4().hex,
                task_id=taskId,
                worker_id=actor.id,
                note=body.model_dump(exclude_unset=True).get("note"),
                submitted_at=datetime.now(timezone.utc),
            ).returning(task_applications)).one()
    except IntegrityError as exc:
        # The constraint remains authoritative if another writer bypasses the task lock.
        with engine.connect() as connection:
            if connection.scalar(existing) is None:
                raise
        raise duplicate_application() from exc
    return application_from_row(application)


@router.get(
    "/tasks/{taskId}/applications",
    operation_id="listTaskApplications",
    summary="List applicants for a task (employer only)",
    response_description="Applications visible to the task employer",
    responses=application_errors,
)
def list_task_applications(request: Request, taskId: str, actor: Principal) -> list[TaskApplication]:
    require_role(actor, Role.EMPLOYER)
    with request.app.state.database_engine.connect() as connection:
        task = fetch_task(connection, taskId)
        require_task_owner(actor, task)
        applications = connection.execute(select(task_applications).where(
            task_applications.c.task_id == taskId,
        ).order_by(task_applications.c.submitted_at, task_applications.c.id))
        return [application_from_row(row) for row in applications]


@router.post(
    "/tasks/{taskId}/assignment",
    operation_id="assignTask",
    summary="Employer selects exactly one applicant",
    response_description="Task becomes ASSIGNED",
    responses=mutation_errors,
)
def assign_task(request: Request, taskId: str, body: AssignmentRequest, actor: Principal) -> Task:
    require_role(actor, Role.EMPLOYER)
    with request.app.state.database_engine.begin() as connection:
        task = fetch_task(connection, taskId, lock=True)
        require_task_owner(actor, task)
        if task.status != TaskStatus.OPEN:
            raise Problem(409, "TASK_NOT_OPEN", "Only open tasks can be assigned")
        worker_id = connection.scalar(select(task_applications.c.worker_id).where(
            task_applications.c.task_id == taskId,
            task_applications.c.id == body.applicationId,
        ))
        if worker_id is None:
            raise Problem(404, "APPLICATION_NOT_FOUND", "Application not found for this task")
        assigned = connection.execute(update(tasks).where(tasks.c.id == taskId).values(
            assigned_worker_id=worker_id,
            status=TaskStatus.ASSIGNED,
        ).returning(tasks)).one()
    return task_from_row(assigned)
