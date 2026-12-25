from datetime import UTC, datetime

from pydantic import BaseModel
from sqlalchemy import Column, DateTime, MetaData, String, Table, and_, func, or_, select

from ..evidence.retention import RETENTION_PERIOD
from ..identity.account import identity_profiles
from ..tasks.model import ApplicationStatus, Task, TaskStatus, as_utc, private_data_expired, task_from_row, tasks


task_applications = Table(
    "task_applications",
    MetaData(),
    Column("id", String(32), primary_key=True),
    Column("task_id", String(32), nullable=False),
    Column("worker_id", String(32), nullable=False),
    Column("note", String(500)),
    Column("submitted_at", DateTime(timezone=True), nullable=False),
    Column("withdrawn_at", DateTime(timezone=True)),
)


class ApplicantProfile(BaseModel):
    operatingCity: str | None
    description: str
    occupation: str | None
    skills: list[str]
    preferredTaskTypes: list[str]


class TaskApplication(BaseModel):
    id: str
    taskId: str
    workerId: str
    submittedAt: datetime
    note: str | None
    status: ApplicationStatus
    workerName: str | None
    workerProfile: ApplicantProfile | None
    hasAvatar: bool
    task: Task | None


def application_count(task_id):
    return select(func.count()).select_from(task_applications).where(task_applications.c.task_id == task_id)


def avatar_relationship():
    """Shared eligibility predicate for avatar bytes and applicant projections."""
    task, app = tasks.c, task_applications.c
    return and_(
        app.withdrawn_at.is_(None),
        task.status.not_in((TaskStatus.CANCELLED, TaskStatus.EXPIRED)),
        or_(task.status == TaskStatus.OPEN, task.assigned_worker_id == app.worker_id),
        or_(task.terminal_at.is_(None), task.terminal_at > datetime.now(UTC) - RETENTION_PERIOD),
    )


def application_status(task, worker_id, withdrawn_at) -> ApplicationStatus | None:
    """Keep the authoritative selection on the task, including for existing applications."""
    if worker_id is None:
        return None
    if withdrawn_at is not None:
        return ApplicationStatus.WITHDRAWN
    if task.assigned_worker_id and task.assigned_worker_id != worker_id:
        return ApplicationStatus.REJECTED
    if task.status in (TaskStatus.CANCELLED, TaskStatus.EXPIRED):
        return ApplicationStatus.CANCELLED
    if task.assigned_worker_id == worker_id:
        return ApplicationStatus.ACCEPTED
    return ApplicationStatus.PENDING


def read_applications(connection, *, worker_id=None, task_id=None, application_id=None):
    """Scope to the viewer or to a task after the caller has checked ownership."""
    app = task_applications.c
    person = identity_profiles.c
    visible_profile = and_(app.worker_id == person.account_id, person.role == "TAKE")
    if worker_id is None:
        visible_profile = and_(visible_profile, avatar_relationship())
    query = select(
        tasks, app.id.label("application_id"), app.worker_id, app.submitted_at, app.withdrawn_at, app.note,
        person.first_name, person.last_name, person.has_avatar, person.account_id.label("visible_id"),
        person.operating_city, person.description.label("intro"), person.occupation, person.skills,
        person.preferred_task_types,
    ).join_from(tasks, task_applications, app.task_id == tasks.c.id).outerjoin(
        identity_profiles, visible_profile,
    )
    if worker_id is not None:
        query = query.where(app.worker_id == worker_id).order_by(app.submitted_at.desc(), app.id)
    elif task_id is not None:
        query = query.where(app.task_id == task_id).order_by(app.submitted_at, app.id)
    else:
        raise ValueError("Missing application visibility scope")
    if application_id is not None:
        query = query.where(app.id == application_id)

    applications = []
    for row in connection.execute(query):
        status = application_status(row, row.worker_id, row.withdrawn_at)
        name = " ".join(part for part in (row.first_name, row.last_name) if part)
        applications.append(TaskApplication(
            id=row.application_id, taskId=row.id, workerId=row.worker_id, submittedAt=as_utc(row.submitted_at),
            note=None if private_data_expired(row) else row.note, status=status, workerName=name or None,
            hasAvatar=bool(row.has_avatar),
            workerProfile=ApplicantProfile(
                operatingCity=row.operating_city, description=row.intro, occupation=row.occupation,
                skills=row.skills, preferredTaskTypes=row.preferred_task_types,
            ) if worker_id is None and row.visible_id else None,
            task=task_from_row(row, viewer_id=worker_id, application_status=status) if worker_id else None,
        ))
    return applications
