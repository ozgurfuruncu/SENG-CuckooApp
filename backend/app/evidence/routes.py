from datetime import UTC, datetime
from uuid import uuid4

from fastapi import APIRouter, Request, Response
from sqlalchemy import and_, insert, select, update
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from ..foundation.problems import Problem, problem_spec
from ..identity.account import Profile
from ..identity.routes import Principal, Taker
from ..tasks.model import record_event, TaskStatus, fetch_task, tasks
from .media import MAX_NOTE_CHARS, MAX_PHOTOS, MIN_NOTE_CHARS, invalid_form, read_evidence_form, validate_photo
from .model import EvidencePhoto, EvidenceSubmission, evidence_photos, evidence_submissions, submission_from_row, version_photos
from .retention import evidence_is_expired


router = APIRouter(tags=["Evidence"])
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
                    "required": ["notes", "permissionConfirmed"],
                    "anyOf": [{"required": ["photos"]}, {"required": ["baseEvidenceId", "retainedPhotoIds"]}],
                    "properties": {
                        "baseEvidenceId": {"type": "string", "minLength": 1},
                        "retainedPhotoIds": {
                            "type": "array", "minItems": 1, "maxItems": MAX_PHOTOS,
                            "uniqueItems": True, "items": {"type": "string"},
                        },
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
        task.employer_id == actor.id
        or task.assigned_worker_id == actor.id
    ):
        return
    raise Problem(403, "FORBIDDEN", "Only task participants can access evidence")


def require_upload_state(task, actor: Profile) -> None:
    if task.assigned_worker_id != actor.id:
        raise Problem(403, "FORBIDDEN", "Only the assigned task taker can upload evidence")
    if (
        task.status not in (TaskStatus.ASSIGNED, TaskStatus.REVISION_REQUESTED)
    ):
        raise Problem(409, "EVIDENCE_SUBMISSION_CONFLICT", "This task is not accepting evidence")


def check_upload_ready(engine, task_id: str, actor: Profile) -> None:
    with engine.connect() as connection:
        require_upload_state(fetch_task(connection, task_id), actor)


def versions(task_id):
    original = evidence_submissions.alias("original")
    v = evidence_submissions.c
    return select(evidence_submissions, original.c.id.label("submission_id")).join(
        original, and_(original.c.task_id == v.task_id, original.c.worker_id == v.worker_id, original.c.version == 1),
    ).where(v.task_id == task_id)


def revision_base(connection, task, base_id: str | None):
    if task.status == TaskStatus.ASSIGNED and base_id is None:
        return None
    if task.status == TaskStatus.REVISION_REQUESTED and base_id:
        latest = connection.execute(versions(task.id).where(
            evidence_submissions.c.worker_id == task.assigned_worker_id,
        ).order_by(evidence_submissions.c.version.desc()).limit(1)).one_or_none()
        if latest and latest.id == base_id and latest.review_decision == "REQUEST_REVISION":
            return latest
    raise Problem(409, "EVIDENCE_SUBMISSION_CONFLICT", "Edit the latest revision request")


def retained_photos(connection, base_id: str | None, retained: list[str]) -> list[EvidencePhoto]:
    if not retained:
        return []
    links, photos = version_photos.c, evidence_photos.c
    allowed = dict(connection.execute(select(photos.id, photos.media_type).join(
        version_photos, links.photo_id == photos.id,
    ).where(links.evidence_id == base_id, photos.id.in_(retained))).all())
    if len(allowed) != len(retained):
        raise invalid_form()
    return [EvidencePhoto(id=photo_id, mediaType=allowed[photo_id]) for photo_id in retained]


def record_evidence(engine, task_id: str, actor: Profile, notes: str, uploads: list[UploadFile],
                    base_id: str | None, retained: list[str]) -> EvidenceSubmission:
    evidence_id = uuid4().hex
    added = [
        EvidencePhoto(id=uuid4().hex, mediaType=validate_photo(upload))
        for upload in uploads
    ]
    with engine.begin() as connection:
        task = fetch_task(connection, task_id, lock=True)
        require_upload_state(task, actor)
        base = revision_base(connection, task, base_id)
        photos = retained_photos(connection, base_id, retained) + added
        submission = connection.execute(insert(evidence_submissions).values(
            id=evidence_id,
            version=base.version + 1 if base else 1,
            task_id=task_id,
            worker_id=actor.id,
            notes=notes,
            permission_confirmed=True,
            submitted_at=datetime.now(UTC),
        ).returning(evidence_submissions)).one()
        for position, (photo, upload) in enumerate(zip(added, uploads, strict=True), start=1):
            connection.execute(insert(evidence_photos).values(
                id=photo.id,
                evidence_id=evidence_id,
                position=position,
                media_type=photo.mediaType,
                content=upload.file.read(),
            ))
        connection.execute(insert(version_photos), [
            dict(evidence_id=evidence_id, photo_id=photo.id, position=position)
            for position, photo in enumerate(photos, start=1)
        ])
        connection.execute(update(tasks).where(tasks.c.id == task_id).values(status=TaskStatus.EVIDENCE_SUBMITTED))
        record_event(connection, task_id, actor.id, TaskStatus.EVIDENCE_SUBMITTED)
    return submission_from_row(submission, photos, base.submission_id if base else evidence_id)


@router.post(
    "/tasks/{taskId}/evidence",
    operation_id="submitTaskEvidence",
    summary="Assigned task taker uploads permitted task evidence",
    status_code=201,
    response_description="Evidence submission recorded",
    responses={
        **read_errors,
        400: problem_spec("Invalid evidence fields or files"),
        409: problem_spec("Task state does not allow submission"),
    },
    openapi_extra=upload_request,
)
async def submit_task_evidence(taskId: str, request: Request, response: Response, actor: Taker) -> EvidenceSubmission:
    engine = request.app.state.database_engine
    await run_in_threadpool(check_upload_ready, engine, taskId, actor)
    async with read_evidence_form(request) as fields:
        submission = await run_in_threadpool(record_evidence, engine, taskId, actor, *fields)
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
        if task.status == TaskStatus.EXPIRED or evidence_is_expired(task.terminal_at):
            return []
        metadata = versions(taskId).add_columns(
            evidence_photos.c.id.label("photo_id"),
            evidence_photos.c.media_type,
        ).join(version_photos, version_photos.c.evidence_id == evidence_submissions.c.id).join(
            evidence_photos, version_photos.c.photo_id == evidence_photos.c.id,
        ).order_by(
            evidence_submissions.c.version.desc(), version_photos.c.position,
        )
        submissions: dict[str, EvidenceSubmission] = {}
        for row in connection.execute(metadata):
            if row.id not in submissions:
                submissions[row.id] = submission_from_row(row, [], row.submission_id)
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
        if task.status == TaskStatus.EXPIRED or evidence_is_expired(task.terminal_at):
            raise missing_photo
        photo = connection.execute(select(evidence_photos.c.media_type, evidence_photos.c.content).join(
            version_photos, version_photos.c.photo_id == evidence_photos.c.id,
        ).join(
            evidence_submissions, evidence_submissions.c.id == version_photos.c.evidence_id,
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
