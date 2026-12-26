import re
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import Boolean, Column, DateTime, Integer, MetaData, String, Table, Text, insert, select, update

from ..foundation.problems import Problem
from ..identity.account import CITIES, City, Profile


class TaskCategory(StrEnum):
    VEHICLE_PHOTO_CHECK = "VEHICLE_PHOTO_CHECK"
    STOREFRONT_PHOTO = "STOREFRONT_PHOTO"
    PRODUCT_PHOTO = "PRODUCT_PHOTO"


class TaskStatus(StrEnum):
    OPEN = "OPEN"
    ASSIGNED = "ASSIGNED"
    EVIDENCE_SUBMITTED = "EVIDENCE_SUBMITTED"
    REVISION_REQUESTED = "REVISION_REQUESTED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class ApplicationStatus(StrEnum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"
    CANCELLED = "CANCELLED"


MIN_BUDGET = 100
MAX_BUDGET = 10_000_000
Budget = Annotated[int, Field(ge=MIN_BUDGET, le=MAX_BUDGET, strict=True)]
Version = Annotated[int, Field(ge=1, strict=True)]


class NewTask(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, str_min_length=1)
    title: str = Field(min_length=5, max_length=150, pattern=r"\S")
    description: str = Field(min_length=20, max_length=2000, pattern=r"\S")
    city: City
    category: TaskCategory
    budgetKurus: Budget
    requiredEvidence: str = Field(max_length=1000, pattern=r"\S")
    permissionConfirmed: Literal[True]
    requestedBy: AwareDatetime | None = None
    privateInstructions: str | None = Field(default=None, min_length=0, max_length=1000)

    @field_validator("title", "description", "requiredEvidence", "privateInstructions")
    @classmethod
    def no_nul(cls, value):
        if value and "\x00" in value:
            raise ValueError("Invalid character")
        return value

    @field_validator("permissionConfirmed", mode="before")
    @classmethod
    def confirmed_boolean(cls, value):
        if value is not True:
            raise ValueError("Permission confirmation must be true")
        return value

    @field_validator("requestedBy", mode="before")
    @classmethod
    def check_timestamp(cls, value):
        if value is not None and not isinstance(value, datetime) and (
            not isinstance(value, str) or not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-]\d{2}:\d{2})", value,
            )
        ):
            raise ValueError("Use a date and time with a time zone")
        return value

    @field_validator("requestedBy")
    @classmethod
    def future_deadline(cls, value):
        if value is not None and value <= datetime.now(UTC):
            raise ValueError("Choose a future deadline")
        return value

    def values(self) -> dict:
        return dict(
            title=self.title, description=self.description, city=self.city, category=self.category,
            budget_kurus=self.budgetKurus, required_evidence=self.requiredEvidence,
            permission_confirmed=self.permissionConfirmed, private_instructions=self.privateInstructions or None,
            requested_by=self.requestedBy.astimezone(UTC) if self.requestedBy else None,
        )


class TaskUpdate(NewTask):
    version: Version


class Task(BaseModel):
    """Reads must also represent old cities, elapsed dates and unknown legacy budgets."""
    id: str
    employerId: str
    assignedWorkerId: str | None
    title: str
    description: str
    city: str
    category: TaskCategory
    budgetKurus: Budget | None
    requiredEvidence: str
    permissionConfirmed: Literal[True]
    requestedBy: AwareDatetime | None
    status: TaskStatus
    createdAt: AwareDatetime
    version: Version
    privateInstructions: str | None
    cancellationReason: str | None
    applicationCount: int | None
    applicationStatus: ApplicationStatus | None
    inactivityWarning: bool
    canViewThread: bool


class TaskEvent(BaseModel):
    id: str
    taskId: str
    actorId: str | None
    action: str
    occurredAt: AwareDatetime


tasks = Table(
    "tasks", MetaData(),
    Column("id", String(32), primary_key=True),
    Column("employer_id", String(32), nullable=False),
    Column("assigned_worker_id", String(32)),
    Column("title", String(150), nullable=False),
    Column("description", Text, nullable=False),
    Column("city", Text, nullable=False),
    Column("category", String(32), nullable=False),
    Column("budget_kurus", Integer),
    Column("required_evidence", Text, nullable=False),
    Column("permission_confirmed", Boolean, nullable=False),
    Column("requested_by", DateTime(timezone=True)),
    Column("status", String(32), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("terminal_at", DateTime(timezone=True)),
    Column("last_activity_at", DateTime(timezone=True), nullable=False),
    Column("version", Integer, nullable=False),
    Column("private_instructions", String(1000)),
    Column("cancellation_reason", String(500)),
)

task_events = Table(
    "task_events", MetaData(),
    Column("id", String(32), primary_key=True),
    Column("task_id", String(32), nullable=False),
    Column("actor_id", String(32)),
    Column("action", String(32), nullable=False),
    Column("occurred_at", DateTime(timezone=True), nullable=False),
)


def private_data_expired(row):
    return row.terminal_at is not None and as_utc(row.terminal_at) <= datetime.now(UTC) - timedelta(days=30)


def task_from_row(row, *, viewer_id=None, role=None, detail=False, application_status=None, count=None) -> Task:
    participant = viewer_id is not None and viewer_id in (row.employer_id, row.assigned_worker_id)
    participating_role = "CREATE" if viewer_id == row.employer_id else "TAKE"
    retained = not private_data_expired(row)
    private = retained and detail and participant and row.status not in (TaskStatus.CANCELLED, TaskStatus.EXPIRED)
    can_see_reason = retained and (participant or application_status == ApplicationStatus.CANCELLED)
    return Task(
        id=row.id, employerId=row.employer_id, assignedWorkerId=row.assigned_worker_id if participant else None,
        title=row.title, description=row.description, city=row.city, category=row.category,
        budgetKurus=row.budget_kurus, requiredEvidence=row.required_evidence,
        permissionConfirmed=row.permission_confirmed, status=row.status,
        requestedBy=as_utc(row.requested_by) if row.requested_by is not None else None,
        createdAt=as_utc(row.created_at), version=row.version,
        privateInstructions=row.private_instructions if private else None,
        cancellationReason=row.cancellation_reason if can_see_reason else None,
        applicationCount=count if viewer_id == row.employer_id else None,
        applicationStatus=application_status,
        canViewThread=bool(participant and retained and row.assigned_worker_id
                           and (role is None or role == participating_role)
                           and row.status not in (TaskStatus.CANCELLED, TaskStatus.EXPIRED)),
        inactivityWarning=row.terminal_at is None and as_utc(row.last_activity_at) <= datetime.now(UTC) - timedelta(days=60),
    )


def as_utc(value: datetime) -> datetime:
    # SQLite drops tzinfo in local tests. PostgreSQL preserves the offset.
    return value.astimezone(UTC) if value.tzinfo is not None else value.replace(tzinfo=UTC)


def fetch_task(connection, task_id: str, *, lock: bool = False):
    query = select(tasks).where(tasks.c.id == task_id)
    if lock:
        query = query.with_for_update()
    row = connection.execute(query).one_or_none()
    if row is None:
        raise Problem(404, "TASK_NOT_FOUND", "Task not found")
    return row


def require_task_owner(profile: Profile, task) -> None:
    if profile.id != task.employer_id:
        raise Problem(403, "FORBIDDEN", "Only the task owner can perform this operation")


def require_complete_profile(profile: Profile) -> None:
    if not profile.firstName or not profile.lastName or profile.operatingCity not in CITIES:
        raise Problem(400, "PROFILE_INCOMPLETE", "Complete your profile before publishing or applying")


def require_version(task, version: int) -> None:
    if task.version != version:
        raise Problem(409, "TASK_CHANGED", "Review the latest task details first")


def record_event(connection, task_id: str, actor_id: str | None, action: str) -> None:
    now = datetime.now(UTC)
    connection.execute(insert(task_events).values(
        id=uuid4().hex, task_id=task_id, actor_id=actor_id, action=action, occurred_at=now,
    ))
    connection.execute(update(tasks).where(tasks.c.id == task_id).values(last_activity_at=now))
