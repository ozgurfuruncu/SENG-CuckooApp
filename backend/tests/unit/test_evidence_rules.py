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
from app.identity.account import Profile, Role
from app.tasks.model import PaymentStatus, TaskStatus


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


@pytest.fixture
def review_context():
    owner = Profile(id="employer", role=Role.EMPLOYER, selfDeclared=True)
    task = SimpleNamespace(
        id="task",
        employer_id=owner.id,
        assigned_worker_id="worker",
        title="Exterior photo check",
        description="Capture the front and rear of the vehicle.",
        city="Ankara",
        category="VEHICLE_PHOTO_CHECK",
        proposed_compensation=150.01,
        required_evidence="Two photos",
        permission_confirmed=True,
        requested_by=None,
        status=TaskStatus.EVIDENCE_SUBMITTED,
        payment_status=PaymentStatus.FIRST_HALF_RELEASED,
        created_at=datetime(2026, 12, 13, tzinfo=UTC),
        terminal_at=None,
    )
    connection = Mock()
    connection.execute.return_value.one_or_none.return_value = task
    connection.scalar.return_value = "evidence"
    transaction = MagicMock()
    transaction.__enter__.return_value = connection
    engine = Mock()
    engine.begin.return_value = transaction
    provider = Mock()
    provider.name = "SIMULATED"
    provider.payout.return_value = "sim_reference"
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(
        database_engine=engine, payment_provider=provider,
    )))
    return SimpleNamespace(
        owner=owner, task=task, connection=connection, transaction=transaction, request=request,
        provider=provider,
    )


@pytest.mark.parametrize("values, status, code", [
    ({"employer_id": "another-employer"}, 403, "FORBIDDEN"),
    ({"status": TaskStatus.ASSIGNED}, 409, "EVIDENCE_REVIEW_CONFLICT"),
    ({"status": TaskStatus.REVISION_REQUESTED}, 409, "EVIDENCE_REVIEW_CONFLICT"),
    ({"payment_status": PaymentStatus.NOT_FUNDED}, 409, "EVIDENCE_REVIEW_CONFLICT"),
    ({"payment_status": PaymentStatus.FULLY_RELEASED}, 409, "EVIDENCE_REVIEW_CONFLICT"),
])
def test_ineligible_reviews_do_not_attempt_evidence_or_task_update(review_context, values, status, code):
    context = review_context
    vars(context.task).update(values)
    with pytest.raises(Problem) as error:
        review_task_evidence(
            context.request, context.task.id,
            ReviewRequest(decision="APPROVE", evidenceId="evidence"), context.owner,
        )
    assert (error.value.body.status, error.value.body.code) == (status, code)
    context.connection.execute.assert_called_once()
    assert context.connection.execute.call_args.args[0].is_select
    context.connection.scalar.assert_not_called()
    assert context.provider.method_calls == []


def test_stale_evidence_id_does_not_trigger_a_task_update(review_context):
    context = review_context
    context.connection.scalar.return_value = None
    with pytest.raises(Problem) as error:
        review_task_evidence(
            context.request, context.task.id,
            ReviewRequest(decision="APPROVE", evidenceId="older-evidence"), context.owner,
        )
    assert (error.value.body.status, error.value.body.code) == (409, "EVIDENCE_REVIEW_CONFLICT")
    evidence_update = context.connection.scalar.call_args.args[0].compile()
    assert evidence_update.params["id_1"] == "older-evidence"
    assert evidence_update.params["task_id_1"] == context.task.id
    assert "review_decision IS NULL" in str(evidence_update)
    context.connection.execute.assert_called_once()
    assert context.connection.execute.call_args.args[0].is_select
    assert context.provider.method_calls == []


@pytest.mark.parametrize("decision, note, status, payment_status", [
    ("REQUEST_REVISION", "  Please photograph the rear.  ", TaskStatus.REVISION_REQUESTED, PaymentStatus.FIRST_HALF_RELEASED),
    ("APPROVE", "", TaskStatus.COMPLETED, PaymentStatus.FULLY_RELEASED),
])
def test_review_writes_the_bound_evidence_and_task_in_one_transaction(review_context, decision, note, status, payment_status):
    context = review_context
    updated = SimpleNamespace(**(vars(context.task) | {"status": status, "payment_status": payment_status}))
    context.connection.execute.return_value.one.return_value = updated
    task = review_task_evidence(
        context.request, context.task.id,
        ReviewRequest(decision=decision, evidenceId="evidence", note=note), context.owner,
    )

    assert task.status == status
    assert task.paymentStatus == payment_status
    if decision == "APPROVE":
        read, evidence_write, ledger_write, task_write = context.connection.method_calls
        # 150.01 TRY: the first half (75.00) was paid at funding; approval pays the remaining 75.01.
        context.provider.payout.assert_called_once_with(
            payee_id="worker", amount_minor=7501, idempotency_key="task:SECOND_HALF",
        )
        ledger_params = ledger_write.args[0].compile().params
        assert (ledger_params["milestone"], ledger_params["kind"], ledger_params["amount_minor"]) == (
            "SECOND_HALF", "PAYOUT", 7501,
        )
        assert ledger_params["provider_reference"] == "sim_reference"
    else:
        read, evidence_write, task_write = context.connection.method_calls
        assert context.provider.method_calls == []
    assert "FOR UPDATE" in str(read.args[0].compile(dialect=postgresql.dialect()))
    evidence_params = evidence_write.args[0].compile().params
    assert evidence_params["review_decision"] == decision
    assert evidence_params["review_note"] == (note.strip() or None)
    assert evidence_params["reviewer_id"] == context.owner.id
    assert evidence_params["id_1"] == "evidence"
    assert evidence_params["task_id_1"] == context.task.id
    task_params = task_write.args[0].compile().params
    assert task_params["status"] == status
    if decision == "APPROVE":
        assert task_params["payment_status"] == payment_status
        assert task_params["terminal_at"] == evidence_params["reviewed_at"]
    else:
        assert "payment_status" not in task_params
        assert "terminal_at" not in task_params
    context.transaction.__exit__.assert_called_once_with(None, None, None)


def test_failed_task_update_exits_the_transaction_with_the_original_error(review_context):
    context = review_context
    selected = Mock()
    selected.one_or_none.return_value = context.task
    failure = RuntimeError("task update failed")
    context.connection.execute.side_effect = [selected, failure]
    with pytest.raises(RuntimeError) as error:
        review_task_evidence(
            context.request, context.task.id,
            ReviewRequest(decision="APPROVE", evidenceId="evidence"), context.owner,
        )
    context.connection.scalar.assert_called_once()
    assert error.value is failure
    exception_type, exception, _ = context.transaction.__exit__.call_args.args
    assert exception_type is RuntimeError
    assert exception is failure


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
        assert file.read() == data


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
        async with media.read_evidence_form(request) as (notes, uploads):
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
    assert deletion.params["status_1"] == [TaskStatus.COMPLETED, TaskStatus.CANCELLED]
    assert deletion.params["terminal_at_1"] == now - timedelta(days=30)
