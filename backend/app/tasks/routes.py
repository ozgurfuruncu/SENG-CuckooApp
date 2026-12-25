from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import and_, delete, insert, or_, select, update

from ..applications.model import application_count, application_status, task_applications
from ..foundation.problems import Problem, problem_spec
from ..identity.account import CITIES, City, Profile
from ..identity.routes import Creator, Principal
from .model import (
    MAX_BUDGET, MIN_BUDGET, NewTask, Task, TaskCategory, TaskEvent, TaskStatus, TaskUpdate, as_utc,
    fetch_task, record_event, require_complete_profile, require_task_owner, require_version, task_events,
    task_from_row, tasks,
)


router = APIRouter(tags=["Tasks"], responses={
    400: problem_spec("Invalid request fields or input"),
    401: problem_spec("Authentication required or invalid"),
    403: problem_spec("User is not permitted to perform this operation"),
    404: problem_spec("Requested resource not found"),
    409: problem_spec("Domain conflict or invalid lifecycle transition"),
})
BudgetFilter = Annotated[int | None, Query(ge=MIN_BUDGET, le=MAX_BUDGET)]


@router.post("/tasks", operation_id="createTask", status_code=201)
def create_task(request: Request, body: NewTask, profile: Creator) -> Task:
    require_complete_profile(profile)
    now = datetime.now(UTC)
    with request.app.state.database_engine.begin() as connection:
        row = connection.execute(insert(tasks).values(
            **body.values(), id=uuid4().hex, employer_id=profile.id, status=TaskStatus.OPEN,
            created_at=now, last_activity_at=now, version=1,
        ).returning(tasks)).one()
        record_event(connection, row.id, profile.id, "CREATED")
        return task_from_row(row, viewer_id=profile.id, detail=True, count=0)


def visible_tasks(viewer_id):
    """Single query for the current reader's application and the owner's counts."""
    app = task_applications.alias("mine")
    count = application_count(tasks.c.id).correlate(tasks).scalar_subquery()
    return select(tasks, app.c.worker_id, app.c.withdrawn_at, count.label("app_count")).outerjoin(
        app, and_(app.c.task_id == tasks.c.id, app.c.worker_id == viewer_id),
    )


def listing(row, viewer_id, role, *, detail=False):
    return task_from_row(
        row, viewer_id=viewer_id, role=role, detail=detail, count=row.app_count,
        application_status=application_status(row, row.worker_id, row.withdrawn_at),
    )


@router.get("/tasks", operation_id="listTasks")
def list_tasks(
    request: Request, profile: Principal,
    scope: Literal["discover", "created", "assigned"] = "discover",
    city: City | None = None, category: TaskCategory | None = None, status: TaskStatus | None = None,
    minBudgetKurus: BudgetFilter = None, maxBudgetKurus: BudgetFilter = None,
    sort: Literal["newest", "deadline", "activity"] = "newest",
    limit: Annotated[int, Query(ge=1, le=100)] = 30, offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Task]:
    if minBudgetKurus is not None and maxBudgetKurus is not None and minBudgetKurus > maxBudgetKurus:
        raise Problem(400, "INVALID_INPUT", "Check the budget range")
    query = visible_tasks(profile.id)
    if scope == "created":
        query = query.where(tasks.c.employer_id == profile.id)
    elif scope == "assigned":
        query = query.where(tasks.c.assigned_worker_id == profile.id)
    else:
        query = query.where(
            tasks.c.status == TaskStatus.OPEN, tasks.c.employer_id != profile.id,
            tasks.c.city.in_(CITIES), tasks.c.budget_kurus.is_not(None),
            or_(tasks.c.requested_by.is_(None), tasks.c.requested_by > datetime.now(UTC)),
        )
    for field, value in ((tasks.c.city, city), (tasks.c.category, category), (tasks.c.status, status)):
        if value is not None:
            query = query.where(field == value)
    if minBudgetKurus is not None:
        query = query.where(tasks.c.budget_kurus >= minBudgetKurus)
    if maxBudgetKurus is not None:
        query = query.where(tasks.c.budget_kurus <= maxBudgetKurus)
    if sort == "activity":
        if scope != "created":
            raise Problem(400, "INVALID_INPUT", "Only owned tasks can be ordered by activity")
        query = query.order_by(tasks.c.last_activity_at.desc().nulls_last())
    elif sort == "deadline":
        query = query.order_by(tasks.c.requested_by.asc().nulls_last())
    query = query.order_by(tasks.c.created_at.desc(), tasks.c.id).limit(limit).offset(offset)
    with request.app.state.database_engine.connect() as connection:
        return [listing(row, profile.id, request.state.active_role) for row in connection.execute(query)]


@router.get("/tasks/{taskId}", operation_id="getTask")
def get_task(taskId: str, request: Request, profile: Principal) -> Task:
    with request.app.state.database_engine.connect() as connection:
        row = connection.execute(visible_tasks(profile.id).where(tasks.c.id == taskId)).one_or_none()
    if row is None:
        raise Problem(404, "TASK_NOT_FOUND", "Task not found")
    # Discovery closes at the deadline. Keep existing application links valid
    # while the expiry job has yet to close the task.
    past_deadline = row.requested_by is not None and as_utc(row.requested_by) <= datetime.now(UTC)
    if profile.id not in (row.employer_id, row.assigned_worker_id) and (
        row.status != TaskStatus.OPEN or row.city not in CITIES or row.budget_kurus is None
        or (past_deadline and row.worker_id is None)
    ):
        raise Problem(403, "FORBIDDEN", "This task is not available")
    return listing(row, profile.id, request.state.active_role, detail=True)


def require_editable(connection, task_id: str, profile: Profile, version: int):
    task = fetch_task(connection, task_id, lock=True)
    require_task_owner(profile, task)
    require_version(task, version)
    if task.status != TaskStatus.OPEN or connection.scalar(application_count(task_id)):
        raise Problem(409, "TASK_LOCKED", "Only open tasks without application history can be edited or deleted")
    return task


@router.patch("/tasks/{taskId}", operation_id="updateTask")
def update_task(taskId: str, request: Request, body: TaskUpdate, profile: Creator) -> Task:
    with request.app.state.database_engine.begin() as connection:
        task = require_editable(connection, taskId, profile, body.version)
        require_complete_profile(profile)
        record_event(connection, taskId, profile.id, "UPDATED")
        row = connection.execute(update(tasks).where(tasks.c.id == taskId).values(
            **body.values(), version=task.version + 1,
        ).returning(tasks)).one()
        return task_from_row(row, viewer_id=profile.id, detail=True, count=0)


@router.delete("/tasks/{taskId}", operation_id="deleteTask", status_code=204)
def delete_task(taskId: str, request: Request, profile: Creator, version: Annotated[int, Query(ge=1)]) -> Response:
    with request.app.state.database_engine.begin() as connection:
        require_editable(connection, taskId, profile, version)
        connection.execute(delete(task_events).where(task_events.c.task_id == taskId))
        connection.execute(delete(tasks).where(tasks.c.id == taskId))
    return Response(status_code=204)


class Cancellation(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    reason: str = Field(min_length=1, max_length=500, pattern=r"^[^\x00]+$")


@router.post("/tasks/{taskId}/cancel", operation_id="cancelTask")
def cancel_task(taskId: str, request: Request, profile: Creator, body: Cancellation) -> Task:
    with request.app.state.database_engine.begin() as connection:
        task = fetch_task(connection, taskId, lock=True)
        require_task_owner(profile, task)
        if task.status not in (TaskStatus.OPEN, TaskStatus.ASSIGNED):
            raise Problem(409, "TASK_CANCELLATION_CONFLICT", "This task cannot be cancelled")
        record_event(connection, taskId, profile.id, "CANCELLED")
        row = connection.execute(update(tasks).where(tasks.c.id == taskId).values(
            status=TaskStatus.CANCELLED, terminal_at=datetime.now(UTC), cancellation_reason=body.reason,
        ).returning(tasks)).one()
        return task_from_row(row, viewer_id=profile.id, count=connection.scalar(application_count(taskId)))


@router.get("/tasks/{taskId}/history", operation_id="getTaskHistory")
def task_history(taskId: str, request: Request, profile: Principal) -> list[TaskEvent]:
    with request.app.state.database_engine.connect() as connection:
        task = fetch_task(connection, taskId)
        if profile.id not in (task.employer_id, task.assigned_worker_id):
            raise Problem(403, "FORBIDDEN", "Task history is for participants only")
        events = connection.execute(select(task_events).where(task_events.c.task_id == taskId).order_by(
            task_events.c.occurred_at, task_events.c.id,
        ))
        return [TaskEvent(
            id=row.id, taskId=row.task_id, actorId=row.actor_id, action=row.action, occurredAt=as_utc(row.occurred_at),
        ) for row in events]
