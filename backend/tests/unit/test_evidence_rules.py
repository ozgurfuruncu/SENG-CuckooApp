import asyncio
from datetime import UTC, datetime, timedelta
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import httpx
import pytest
from fastapi import Request
from PIL import Image
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql
from starlette.datastructures import Headers, UploadFile

from app.evidence import media
from app.evidence.retention import evidence_is_expired, purge_expired_evidence
from app.evidence.review import ReviewRequest, review_task_evidence
from app.foundation.problems import Problem
from app.tasks.model import TaskStatus


@pytest.mark.parametrize("fields", [
    {"decision": "APPROVE"},
    {"decision": "APPROVE", "evidenceId": ""},
    {"decision": "REQUEST_REVISION", "evidenceId": "evidence"},
    {"decision": "REQUEST_REVISION", "evidenceId": "evidence", "note": " \n  "},
    {"decision": "REQUEST_REVISION", "evidenceId": "evidence", "note": "x" * 501},
    {"decision": "OTHER", "evidenceId": "evidence"},
])
def test_review_requires_a_submission_and_a_bounded_revision_reason(fields):
    with pytest.raises(ValidationError):
        ReviewRequest.model_validate(fields)


def image_bytes(image_format: str) -> bytes:
    result = BytesIO()
    with Image.new("RGB", (4, 4), "green") as image:
        image.save(result, format=image_format)
    return result.getvalue()


@pytest.mark.parametrize("image_format, media_type", [("JPEG", "image/jpeg"), ("PNG", "image/png")])
def test_photo_validation_uses_decoded_media_and_leaves_bytes_readable(image_format, media_type):
    data = image_bytes(image_format)
    with BytesIO(data) as file:
        upload = UploadFile(file, headers=Headers({"content-type": "text/plain"}))
        assert media.validate_photo(upload) == media_type
        assert Image.open(file).size == (4, 4)


@pytest.mark.parametrize("data", [b"not an image", b"\x89PNG\r\n\x1a\nnot decoded"])
def test_claimed_photo_type_does_not_make_invalid_bytes_a_photo(data):
    with BytesIO(data) as file:
        upload = UploadFile(file, headers=Headers({"content-type": "image/png"}))
        with pytest.raises(Problem) as error:
            media.validate_photo(upload)
    assert (error.value.body.status, error.value.body.code) == (400, "INVALID_INPUT")


def multipart_request(note="Sufficient evidence notes", permission="true", *, content_length=None):
    outgoing = httpx.Request(
        "POST", "http://test.local/evidence",
        data={"notes": note, "permissionConfirmed": permission},
        files=[("photos", ("sample.png", image_bytes("PNG"), "image/png"))],
    )
    body = outgoing.read()
    if content_length is not None:
        outgoing.headers["content-length"] = content_length
    messages = iter([
        {"type": "http.request", "body": body[:100], "more_body": True},
        {"type": "http.request", "body": body[100:], "more_body": False},
    ])

    async def receive():
        return next(messages)

    headers = [(name.lower(), value) for name, value in outgoing.headers.raw]
    return Request({"type": "http", "headers": headers}, receive), len(body)


def test_valid_multipart_yields_files_and_closes_them_after_use():
    request, _ = multipart_request()

    async def parse():
        async with media.read_evidence_form(request) as (notes, uploads, base, retained):
            assert base is None and retained == []
            assert notes == "Sufficient evidence notes"
            assert len(uploads) == 1
            assert not uploads[0].file.closed
        assert uploads[0].file.closed

    asyncio.run(parse())


@pytest.mark.parametrize("note, permission", [("short", "true"), ("Sufficient evidence notes", "false")])
def test_multipart_requires_valid_notes_and_explicit_permission(note, permission):
    request, _ = multipart_request(note, permission)

    async def parse():
        async with media.read_evidence_form(request):
            pytest.fail("Invalid multipart fields were accepted")

    with pytest.raises(Problem) as error:
        asyncio.run(parse())
    assert (error.value.body.status, error.value.body.code) == (400, "INVALID_INPUT")


def test_multipart_bounds_stream_even_when_content_length_is_understated(monkeypatch):
    request, length = multipart_request(content_length="1")
    monkeypatch.setattr(media, "MAX_REQUEST_BYTES", length - 1)

    async def parse():
        async with media.read_evidence_form(request):
            pytest.fail("Oversized multipart stream was accepted")

    with pytest.raises(Problem) as error:
        asyncio.run(parse())
    assert (error.value.body.status, error.value.body.code) == (400, "INVALID_INPUT")


def test_evidence_expires_at_the_terminal_retention_deadline():
    now = datetime(2026, 12, 13, tzinfo=UTC)
    deadline = now - timedelta(days=30)
    assert not evidence_is_expired(None, now=now)
    assert not evidence_is_expired(deadline + timedelta(seconds=1), now=now)
    assert evidence_is_expired(deadline, now=now)
    assert evidence_is_expired(deadline.replace(tzinfo=None), now=now)


def test_retention_deletes_only_evidence_for_terminal_tasks_outside_the_retention_window():
    now = datetime(2026, 12, 13, tzinfo=UTC)
    connection = Mock()
    connection.execute.return_value.rowcount = 3
    engine = MagicMock()
    engine.begin.return_value.__enter__.return_value = connection
    assert purge_expired_evidence(engine, now=now) == 3
    engine.begin.assert_called_once_with()
    connection.execute.assert_called_once()
    deletion = connection.execute.call_args.args[0].compile()
    assert str(deletion).startswith("DELETE FROM evidence_submissions WHERE evidence_submissions.task_id IN")
    assert deletion.params["status_1"] == [TaskStatus.COMPLETED, TaskStatus.CANCELLED, TaskStatus.EXPIRED]
    assert deletion.params["terminal_at_1"] == now - timedelta(days=30)
