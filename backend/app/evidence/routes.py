from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import insert, select, update
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from ..foundation.problems import Problem, problem_spec
from ..identity.account import Profile, Role
from ..identity.routes import current_profile, require_role
from ..tasks.model import PaymentSimulationStatus, TaskStatus, fetch_task, tasks
from .media import MAX_NOTE_CHARS, MAX_PHOTOS, MIN_NOTE_CHARS, read_evidence_form, validate_photo
from .model import EvidencePhoto, EvidenceSubmission, evidence_photos, evidence_submissions, submission_from_row
from .retention import evidence_is_expired


router = APIRouter(tags=["Evidence"])
Principal = Annotated[Profile, Depends(current_profile)]
read_errors = {
    401: problem_spec("Authentication required or invalid"),
    403: problem_spec("User is not permitted to perform this operation"),
    404: problem_spec("Requested resource not found"),
}
private_headers = {"Cache-Control": "private, no-store"}
upload_request = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["photos", "notes", "permissionConfirmed"],
                    "properties": {
                        "photos": {
                            "type": "array",
                            "minItems": 1,
                            "maxItems": MAX_PHOTOS,
                            "items": {"type": "string", "format": "binary"},
                        },
                        "notes": {"type": "string", "minLength": MIN_NOTE_CHARS, "maxLength": MAX_NOTE_CHARS},
                        "permissionConfirmed": {"type": "boolean", "const": True},
                    },
                },
            },
        },
    },
}


def require_evidence_participant(task, actor: Profile) -> None:
    if (
        actor.role == Role.EMPLOYER and task.employer_id == actor.id
        or actor.role == Role.TASK_TAKER and task.assigned_worker_id == actor.id
    ):
        return
    raise Problem(403, "FORBIDDEN", "Only task participants can access evidence")


def require_upload_state(task, actor: Profile) -> None:
    if task.assigned_worker_id != actor.id:
        raise Problem(403, "FORBIDDEN", "Only the assigned task taker can upload evidence")
    if (
        task.status not in (TaskStatus.ASSIGNED, TaskStatus.REVISION_REQUESTED)
        or task.payment_simulation_status != PaymentSimulationStatus.HELD_SIMULATED
    ):
        raise Problem(409, "EVIDENCE_SUBMISSION_CONFLICT", "This task is not accepting evidence")


def check_upload_ready(engine, task_id: str, actor: Profile) -> None:
    with engine.connect() as connection:
        require_upload_state(fetch_task(connection, task_id), actor)


def record_evidence(engine, task_id: str, actor: Profile, notes: str, uploads: list[UploadFile]) -> EvidenceSubmission:
    evidence_id = uuid4().hex
    photos = [
        EvidencePhoto(id=uuid4().hex, mediaType=validate_photo(upload))
        for upload in uploads
    ]
    with engine.begin() as connection:
        require_upload_state(fetch_task(connection, task_id, lock=True), actor)
        submission = connection.execute(insert(evidence_submissions).values(
            id=evidence_id,
            task_id=task_id,
            worker_id=actor.id,
            notes=notes,
            permission_confirmed=True,
            submitted_at=datetime.now(UTC),
        ).returning(evidence_submissions)).one()
        for position, (photo, upload) in enumerate(zip(photos, uploads, strict=True), start=1):
            connection.execute(insert(evidence_photos).values(
                id=photo.id,
                evidence_id=evidence_id,
                position=position,
                media_type=photo.mediaType,
                content=upload.file.read(),
            ))
        connection.execute(update(tasks).where(tasks.c.id == task_id).values(status=TaskStatus.EVIDENCE_SUBMITTED))
    return submission_from_row(submission, photos)


@router.post(
    "/tasks/{taskId}/evidence",
    operation_id="submitTaskEvidence",
    summary="Assigned task taker uploads permitted task evidence",
    status_code=201,
    response_description="Evidence submission recorded",
    responses={
        **read_errors,
        400: problem_spec("Invalid evidence fields or files"),
        409: problem_spec("Task state or simulated hold does not allow submission"),
    },
    openapi_extra=upload_request,
)
async def submit_task_evidence(taskId: str, request: Request, response: Response, actor: Principal) -> EvidenceSubmission:
    require_role(actor, Role.TASK_TAKER)
    engine = request.app.state.database_engine
    await run_in_threadpool(check_upload_ready, engine, taskId, actor)
    async with read_evidence_form(request) as (notes, uploads):
        submission = await run_in_threadpool(record_evidence, engine, taskId, actor, notes, uploads)
    response.headers.update(private_headers)
    return submission


@router.get(
    "/tasks/{taskId}/evidence",
    operation_id="listTaskEvidence",
    summary="List evidence metadata for an authorized task participant",
    response_description="Authorized evidence metadata",
    responses=read_errors,
)
def list_task_evidence(taskId: str, request: Request, response: Response, actor: Principal) -> list[EvidenceSubmission]:
    with request.app.state.database_engine.connect() as connection:
        task = fetch_task(connection, taskId)
        require_evidence_participant(task, actor)
        response.headers.update(private_headers)
        if evidence_is_expired(task.terminal_at):
            return []
        metadata = select(
            evidence_submissions,
            evidence_photos.c.id.label("photo_id"),
            evidence_photos.c.media_type,
        ).join(evidence_photos, evidence_photos.c.evidence_id == evidence_submissions.c.id).where(
            evidence_submissions.c.task_id == taskId,
        ).order_by(
            evidence_submissions.c.submitted_at.desc(), evidence_submissions.c.id.desc(), evidence_photos.c.position,
        )
        submissions: dict[str, EvidenceSubmission] = {}
        for row in connection.execute(metadata):
            if row.id not in submissions:
                submissions[row.id] = submission_from_row(row, [])
            submissions[row.id].photos.append(EvidencePhoto(id=row.photo_id, mediaType=row.media_type))
        return list(submissions.values())


@router.get(
    "/tasks/{taskId}/evidence/{evidenceId}/photos/{photoId}",
    operation_id="getEvidencePhoto",
    summary="Get an evidence photo as an authorized task participant",
    response_class=Response,
    responses={
        **read_errors,
        200: {
            "description": "Private evidence photo",
            "content": {
                "image/jpeg": {"schema": {"type": "string", "format": "binary"}},
                "image/png": {"schema": {"type": "string", "format": "binary"}},
            },
        },
    },
)
def get_task_evidence_photo(taskId: str, evidenceId: str, photoId: str, request: Request, actor: Principal) -> Response:
    missing_photo = Problem(404, "EVIDENCE_PHOTO_NOT_FOUND", "Evidence photo not found")
    with request.app.state.database_engine.connect() as connection:
        task = fetch_task(connection, taskId)
        require_evidence_participant(task, actor)
        if evidence_is_expired(task.terminal_at):
            raise missing_photo
        photo = connection.execute(select(evidence_photos.c.media_type, evidence_photos.c.content).join(
            evidence_submissions, evidence_submissions.c.id == evidence_photos.c.evidence_id,
        ).where(
            evidence_submissions.c.task_id == taskId,
            evidence_submissions.c.id == evidenceId,
            evidence_photos.c.id == photoId,
        )).one_or_none()
    if photo is None:
        raise missing_photo
    return Response(
        content=photo.content,
        media_type=photo.media_type,
        headers={**private_headers, "X-Content-Type-Options": "nosniff"},
    )
