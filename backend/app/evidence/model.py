from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field, computed_field
from sqlalchemy import Boolean, Column, DateTime, Integer, LargeBinary, MetaData, String, Table, Text

from ..tasks.model import as_utc


PhotoMediaType = Literal["image/jpeg", "image/png"]

evidence_submissions = Table(
    "evidence_submissions",
    MetaData(),
    Column("id", String(32), primary_key=True),
    Column("task_id", String(32), nullable=False),
    Column("worker_id", String(32), nullable=False),
    Column("version", Integer(), nullable=False),
    Column("notes", Text, nullable=False),
    Column("permission_confirmed", Boolean, nullable=False),
    Column("submitted_at", DateTime(timezone=True), nullable=False),
    Column("review_decision", String(20)),
    Column("review_note", String(500)),
    Column("reviewed_at", DateTime(timezone=True)),
    Column("reviewer_id", String(32)),
)

evidence_photos = Table(
    "evidence_photos",
    MetaData(),
    Column("id", String(32), primary_key=True),
    Column("evidence_id", String(32), nullable=False),
    Column("position", Integer, nullable=False),
    Column("media_type", String(10), nullable=False),
    Column("content", LargeBinary(), nullable=False),
)


version_photos = Table(
    "evidence_version_photos",
    MetaData(),
    Column("evidence_id", String(32), primary_key=True),
    Column("photo_id", String(32), primary_key=True),
    Column("position", Integer(), nullable=False),
)


class EvidencePhoto(BaseModel):
    id: str
    mediaType: PhotoMediaType


class EvidenceSubmission(BaseModel):
    id: str
    submissionId: str
    version: int = Field(ge=1)
    taskId: str
    workerId: str
    notes: str
    photos: list[EvidencePhoto]
    submittedAt: AwareDatetime
    revisionReason: str | None

    @computed_field
    @property
    def photoCount(self) -> int:
        return len(self.photos)


def submission_from_row(row, photos: list[EvidencePhoto], submission_id: str) -> EvidenceSubmission:
    return EvidenceSubmission(
        id=row.id,
        submissionId=submission_id,
        version=row.version,
        taskId=row.task_id,
        workerId=row.worker_id,
        notes=row.notes,
        photos=photos,
        submittedAt=as_utc(row.submitted_at),
        revisionReason=row.review_note if row.review_decision == "REQUEST_REVISION" else None,
    )
