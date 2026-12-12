from datetime import datetime

from pydantic import BaseModel
from sqlalchemy import Column, DateTime, MetaData, String, Table

from ..tasks.model import as_utc


task_applications = Table(
    "task_applications",
    MetaData(),
    Column("id", String(32), primary_key=True),
    Column("task_id", String(32), nullable=False),
    Column("worker_id", String(32), nullable=False),
    Column("note", String(500)),
    Column("submitted_at", DateTime(timezone=True), nullable=False),
)


class TaskApplication(BaseModel):
    id: str
    taskId: str
    workerId: str
    submittedAt: datetime
    note: str | None = None


def application_from_row(row) -> TaskApplication:
    return TaskApplication(
        id=row.id,
        taskId=row.task_id,
        workerId=row.worker_id,
        note=row.note,
        submittedAt=as_utc(row.submitted_at),
    )
