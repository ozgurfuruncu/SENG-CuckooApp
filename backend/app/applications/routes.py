from datetime import UTC, datetime
from uuid import uuid4

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field
from sqlalchemy import insert, select, update

from ..foundation.problems import Problem, problem_spec
from ..identity.account import CITIES
from ..identity.routes import Creator, Taker
from ..tasks.model import (
    Task, TaskStatus, Version, as_utc, fetch_task, record_event, require_complete_profile, require_task_owner,
    require_version, task_from_row, tasks,
)
from .model import TaskApplication, application_count, read_applications, task_applications


router = APIRouter(tags=["Applications"], responses={
    400: problem_spec("Invalid request fields or input"),
    401: problem_spec("Authentication required or invalid"),
    403: problem_spec("User is not permitted to perform this operation"),
    404: problem_spec("Requested resource not found"),
    409: problem_spec("Domain conflict or invalid lifecycle transition"),
})


class ApplicationRequest(BaseModel):
    version: Version
    note: str = Field(default="", max_length=500, pattern=r"^[^\x00]*$")


class AssignmentRequest(BaseModel):
    applicationId: str = Field(pattern=r"^[^\x00]*$")


def find_application(connection, task_id, application_id):
    row = connection.execute(select(task_applications).where(
        task_applications.c.task_id == task_id,
        task_applications.c.id == application_id,
    )).one_or_none()
    if row is None:
        raise Problem(404, "APPLICATION_NOT_FOUND", "Application not found for this task")
    return row


def require_open(task) -> None:
    if task.status != TaskStatus.OPEN or task.budget_kurus is None or task.city not in CITIES or (
        task.requested_by is not None and as_utc(task.requested_by) <= datetime.now(UTC)
    ):
        raise Problem(409, "TASK_NOT_OPEN", "This task no longer accepts applications or assignments")


@router.post("/tasks/{taskId}/applications", operation_id="applyForTask", status_code=201)
def apply_for_task(request: Request, taskId: str, body: ApplicationRequest, actor: Taker) -> TaskApplication:
    require_complete_profile(actor)
    with request.app.state.database_engine.begin() as connection:
        task = fetch_task(connection, taskId, lock=True)
        if task.employer_id == actor.id:
            raise Problem(403, "FORBIDDEN", "You cannot apply to your own task")
        require_open(task)
        require_version(task, body.version)
        existing = connection.scalar(select(task_applications.c.id).where(
            task_applications.c.task_id == taskId,
            task_applications.c.worker_id == actor.id,
        ))
        if existing:
            raise Problem(409, "APPLICATION_ALREADY_EXISTS", "You have already applied to this task")
        application_id = uuid4().hex
        now = datetime.now(UTC)
        connection.execute(insert(task_applications).values(
            id=application_id, task_id=taskId, worker_id=actor.id, note=body.note.strip() or None, submitted_at=now,
        ))
        connection.execute(update(tasks).where(tasks.c.id == taskId).values(last_activity_at=now))
        return read_applications(connection, worker_id=actor.id, application_id=application_id)[0]


@router.get("/me/applications", operation_id="listMyApplications")
def my_applications(request: Request, actor: Taker) -> list[TaskApplication]:
    with request.app.state.database_engine.connect() as connection:
        return read_applications(connection, worker_id=actor.id)


@router.get("/tasks/{taskId}/applications", operation_id="listTaskApplications")
def list_task_applications(request: Request, taskId: str, actor: Creator) -> list[TaskApplication]:
    with request.app.state.database_engine.connect() as connection:
        require_task_owner(actor, fetch_task(connection, taskId))
        return read_applications(connection, task_id=taskId)


@router.post("/tasks/{taskId}/applications/{applicationId}/withdraw", operation_id="withdrawApplication")
def withdraw_application(request: Request, taskId: str, applicationId: str, actor: Taker) -> TaskApplication:
    with request.app.state.database_engine.begin() as connection:
        task = fetch_task(connection, taskId, lock=True)
        application = find_application(connection, taskId, applicationId)
        if actor.id != application.worker_id:
            raise Problem(403, "FORBIDDEN", "Only the applicant may withdraw")
        if task.status != TaskStatus.OPEN or application.withdrawn_at is not None:
            raise Problem(409, "APPLICATION_NOT_PENDING", "Only a pending application can be withdrawn")
        now = datetime.now(UTC)
        connection.execute(update(task_applications).where(task_applications.c.id == applicationId).values(withdrawn_at=now))
        connection.execute(update(tasks).where(tasks.c.id == taskId).values(last_activity_at=now))
        return read_applications(connection, worker_id=actor.id, application_id=applicationId)[0]


@router.post("/tasks/{taskId}/assignment", operation_id="assignTask")
def assign_task(request: Request, taskId: str, body: AssignmentRequest, actor: Creator) -> Task:
    with request.app.state.database_engine.begin() as connection:
        task = fetch_task(connection, taskId, lock=True)
        require_task_owner(actor, task)
        require_open(task)
        application = find_application(connection, taskId, body.applicationId)
        if application.withdrawn_at is not None or application.worker_id == actor.id:
            raise Problem(409, "APPLICATION_NOT_PENDING", "This applicant cannot be selected")
        record_event(connection, taskId, actor.id, "ASSIGNED")
        assigned = connection.execute(update(tasks).where(tasks.c.id == taskId).values(
            assigned_worker_id=application.worker_id, status=TaskStatus.ASSIGNED,
        ).returning(tasks)).one()
        return task_from_row(assigned, viewer_id=actor.id, detail=True, count=connection.scalar(application_count(taskId)))
