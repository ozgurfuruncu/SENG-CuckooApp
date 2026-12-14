import re
from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field, field_validator
from sqlalchemy import Boolean, Column, DateTime, Float, MetaData, String, Table, Text, select

from ..foundation.problems import Problem
from ..identity.account import Profile, Role


date_time_pattern = re.compile(r"\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-]\d{2}:\d{2})")


class TaskCategory(StrEnum):
    VEHICLE_PHOTO_CHECK = "VEHICLE_PHOTO_CHECK"


class TaskStatus(StrEnum):
    OPEN = "OPEN"
    ASSIGNED = "ASSIGNED"
    EVIDENCE_SUBMITTED = "EVIDENCE_SUBMITTED"
    REVISION_REQUESTED = "REVISION_REQUESTED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class PaymentStatus(StrEnum):
    """Milestone payment state (ADR-003). The MVP provider moves no real money."""
    NOT_FUNDED = "NOT_FUNDED"
    FIRST_HALF_RELEASED = "FIRST_HALF_RELEASED"
    FULLY_RELEASED = "FULLY_RELEASED"
    REMAINDER_REFUNDED = "REMAINDER_REFUNDED"


class NewTask(BaseModel):
    title: str = Field(min_length=5, max_length=150, pattern=r"\S")
    description: str = Field(min_length=20, max_length=2000, pattern=r"\S")
    city: str = Field(pattern=r"\S")
    category: TaskCategory
    proposedCompensation: float = Field(ge=0, allow_inf_nan=False, strict=True)
    requiredEvidence: str = Field(max_length=1000, pattern=r"\S")
    permissionConfirmed: Literal[True]
    requestedBy: AwareDatetime | None = None

    @field_validator("permissionConfirmed", mode="before")
    @classmethod
    def confirmed_boolean(cls, value):
        if value is not True:
            raise ValueError("Permission confirmation must be true")
        return value

    @field_validator("requestedBy", mode="before")
    @classmethod
    def deadline_has_date_and_time(cls, value):
        if value is not None and not isinstance(value, datetime):
            if not isinstance(value, str) or date_time_pattern.fullmatch(value) is None:
                raise ValueError("Use a date and time with a time zone")
        return value


class Task(NewTask):
    id: str
    employerId: str
    assignedWorkerId: str | None = None
    status: TaskStatus
    paymentStatus: PaymentStatus
    createdAt: AwareDatetime


tasks = Table(
    "tasks", MetaData(),
    Column("id", String(32), primary_key=True),
    Column("employer_id", String(32), nullable=False),
    Column("assigned_worker_id", String(32)),
    Column("title", String(150), nullable=False),
    Column("description", Text, nullable=False),
    Column("city", Text, nullable=False),
    Column("category", String(32), nullable=False),
    Column("proposed_compensation", Float, nullable=False),
    Column("required_evidence", Text, nullable=False),
    Column("permission_confirmed", Boolean, nullable=False),
    Column("requested_by", DateTime(timezone=True)),
    Column("status", String(32), nullable=False),
    Column("payment_status", String(32), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("terminal_at", DateTime(timezone=True)),
)


def task_from_row(row) -> Task:
    return Task(
        id=row.id, employerId=row.employer_id, assignedWorkerId=row.assigned_worker_id,
        title=row.title, description=row.description, city=row.city, category=row.category,
        proposedCompensation=row.proposed_compensation, requiredEvidence=row.required_evidence,
        permissionConfirmed=row.permission_confirmed, status=row.status,
        paymentStatus=row.payment_status,
        requestedBy=as_utc(row.requested_by) if row.requested_by is not None else None,
        createdAt=as_utc(row.created_at),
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
    if profile.role != Role.EMPLOYER or profile.id != task.employer_id:
        raise Problem(403, "FORBIDDEN", "User is not permitted to perform this operation")
