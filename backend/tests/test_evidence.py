import os
from dataclasses import dataclass
from datetime import datetime, timedelta
from io import BytesIO
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import delete, event, select
from sqlalchemy.engine import Engine

from app.applications.model import task_applications
from app.evidence import retention
from app.evidence.model import evidence_photos, evidence_submissions
from app.foundation.database import create_database_engine
from app.identity.account import accounts
from app.main import create_app
from app.payments.ledger import payment_entries
from app.tasks.model import tasks
from .test_applications import API, assert_problem, post_task, race, register
from .test_identity import migrate_database


NOTE = "Synthetic exterior inspection details."
REASON = "Please include the rear exterior."


@dataclass
class EvidenceTask:
    client: TestClient
    database: Engine
    task_id: str
    owner: dict[str, str]
    worker: dict[str, str]
    outsider: dict[str, str]
    unrelated_task_id: str

    @property
    def path(self) -> str:
        return f"{API}/tasks/{self.task_id}"


@pytest.fixture
def photo_bytes() -> bytes:
    with BytesIO() as output, Image.new("RGB", (2, 2), (34, 51, 68)) as image:
        image.save(output, format="PNG")
        return output.getvalue()


@pytest.fixture
def assigned_task(tmp_path, monkeypatch):
    url = os.environ.get("BOOTSTRAP_TEST_DATABASE_URL") or f"sqlite:///{(tmp_path / 'evidence.db').as_posix()}"
    migrate_database(url, monkeypatch)
    database = create_database_engine(url)
    account_ids = []
    task_ids = []
    try:
        with TestClient(create_app(database), raise_server_exceptions=False) as client:
            owner_id, owner = register(client, "evidence-owner", "EMPLOYER")
            account_ids.append(owner_id)
            worker_id, worker = register(client, "evidence-worker", "TASK_TAKER", "Ankara")
            account_ids.append(worker_id)
            outsider_id, outsider = register(client, "evidence-outsider", "TASK_TAKER", "Ankara")
            account_ids.append(outsider_id)
            task_id = post_task(client, owner)
            task_ids.append(task_id)
            unrelated_task_id = post_task(client, owner)
            task_ids.append(unrelated_task_id)
            path = f"{API}/tasks/{task_id}"
            applied = client.post(f"{path}/applications", headers=worker, json={})
            other_application = client.post(f"{path}/applications", headers=outsider, json={})
            assert applied.status_code == other_application.status_code == 201
            selection = {"applicationId": applied.json()["id"]}
            assigned = client.post(f"{path}/assignment", headers=owner, json=selection)
            assert assigned.status_code == 200, assigned.text
            yield EvidenceTask(client, database, task_id, owner, worker, outsider, unrelated_task_id)
    finally:
        try:
            with database.begin() as connection:
                evidence_ids = select(evidence_submissions.c.id).where(evidence_submissions.c.task_id.in_(task_ids))
                connection.execute(delete(evidence_photos).where(evidence_photos.c.evidence_id.in_(evidence_ids)))
                connection.execute(delete(evidence_submissions).where(evidence_submissions.c.task_id.in_(task_ids)))
                connection.execute(delete(payment_entries).where(payment_entries.c.task_id.in_(task_ids)))
                connection.execute(delete(task_applications).where(task_applications.c.task_id.in_(task_ids)))
                connection.execute(delete(tasks).where(tasks.c.id.in_(task_ids)))
                connection.execute(delete(accounts).where(accounts.c.id.in_(account_ids)))
        finally:
            database.dispose()


@pytest.fixture
def held_task(assigned_task):
    response = assigned_task.client.post(
        f"{assigned_task.path}/payment", headers=assigned_task.owner,
    )
    assert response.status_code == 200, response.text
    return assigned_task


def submit(task: EvidenceTask, photo_bytes, *, notes=NOTE, permission="true", count=1, headers=None):
    fields = [("notes", (None, notes))]
    if permission is not None:
        fields.append(("permissionConfirmed", (None, permission)))
    fields.extend(("photos", (f"evidence-{index}.png", photo_bytes, "image/png")) for index in range(count))
    return task.client.post(
        f"{task.path}/evidence", headers=task.worker if headers is None else headers, files=fields,
    )


def snapshot(task: EvidenceTask):
    with task.database.connect() as connection:
        current = connection.execute(select(tasks).where(tasks.c.id == task.task_id)).one()
        evidence = connection.execute(
            select(evidence_submissions)
            .where(evidence_submissions.c.task_id == task.task_id)
            .order_by(evidence_submissions.c.id),
        ).all()
        media = connection.execute(
            select(evidence_photos)
            .where(evidence_photos.c.evidence_id.in_([row.id for row in evidence]))
            .order_by(evidence_photos.c.id),
        ).all()
    return current, evidence, media


def test_upload_rejections_preserve_task_and_leave_no_evidence(assigned_task, photo_bytes):
    task = assigned_task
    original = snapshot(task)
    assert_problem(submit(task, photo_bytes), 409, "EVIDENCE_SUBMISSION_CONFLICT")
    assert snapshot(task) == original
    held = task.client.post(f"{task.path}/payment", headers=task.owner)
    assert held.status_code == 200, held.text
    before = snapshot(task)

    assert_problem(submit(task, photo_bytes, headers={}), 401)
    assert_problem(submit(task, photo_bytes, headers=task.owner), 403)
    assert_problem(submit(task, photo_bytes, headers=task.outsider), 403)
    assert_problem(submit(task, photo_bytes, notes="x" * 9), 400)
    assert_problem(submit(task, photo_bytes, notes="x" * 2001), 400)
    assert_problem(submit(task, photo_bytes, count=0), 400)
    assert_problem(submit(task, photo_bytes, count=6), 400)
    assert_problem(submit(task, photo_bytes, permission=None), 400)
    assert_problem(submit(task, photo_bytes, permission="false"), 400)
    assert_problem(submit(task, photo_bytes[:16]), 400)
    malformed = task.client.post(
        f"{task.path}/evidence", content=b"--mismatched\r\n",
        headers={**task.worker, "Content-Type": "multipart/form-data; boundary=expected"},
    )
    assert_problem(malformed, 400)
    with BytesIO() as oversized, Image.new("RGB", (2048, 2048)) as image:
        image.save(oversized, format="PNG", compress_level=0)
        assert oversized.tell() > 10 * 1024 * 1024
        assert_problem(submit(task, oversized.getvalue()), 400)
    assert snapshot(task) == before


def test_evidence_and_photo_reads_check_participants_and_identifier_binding(held_task, photo_bytes):
    task = held_task
    created = submit(task, photo_bytes, notes="x" * 2000, count=5)
    assert created.status_code == 201, created.text
    evidence = created.json()
    assert evidence["photoCount"] == 5
    assert len({item["id"] for item in evidence["photos"]}) == 5
    assert evidence["revisionReason"] is None
    metadata_path = f"{task.path}/evidence"
    photo = evidence["photos"][0]
    assert photo["mediaType"] == "image/png"
    photo_path = f"{metadata_path}/{evidence['id']}/photos/{photo['id']}"
    for path in (metadata_path, photo_path):
        assert_problem(task.client.get(path), 401)
        denied = task.client.get(path, headers=task.outsider)
        assert_problem(denied, 403)
        assert all(value not in denied.text for value in (evidence["id"], photo["id"], evidence["notes"]))

    for participant in (task.owner, task.worker):
        readback = task.client.get(metadata_path, headers=participant)
        assert readback.status_code == 200 and readback.json() == [evidence]
        content = task.client.get(photo_path, headers=participant)
        assert content.status_code == 200
        assert content.headers["content-type"] == "image/png"
        assert "no-store" in content.headers["cache-control"]
        assert content.headers["x-content-type-options"] == "nosniff"
        with Image.open(BytesIO(content.content)) as decoded:
            assert decoded.convert("RGB").getpixel((0, 0)) == (34, 51, 68)
    cross_task_path = f"{API}/tasks/{task.unrelated_task_id}/evidence/{evidence['id']}/photos/{photo['id']}"
    assert_problem(task.client.get(cross_task_path, headers=task.owner), 404)
    wrong_submission = f"{metadata_path}/{uuid4().hex}/photos/{photo['id']}"
    assert_problem(task.client.get(wrong_submission, headers=task.owner), 404)
    current, submissions, photos = snapshot(task)
    assert current.status == "EVIDENCE_SUBMITTED"
    assert len(submissions) == 1 and submissions[0].permission_confirmed is True
    assert len(photos) == 5
    assert_problem(submit(task, photo_bytes), 409, "EVIDENCE_SUBMISSION_CONFLICT")
    assert snapshot(task) == (current, submissions, photos)


def test_invalid_review_and_failed_resubmission_preserve_existing_evidence(held_task, photo_bytes):
    task = held_task
    created = submit(task, photo_bytes, notes="x" * 10)
    assert created.status_code == 201, created.text
    evidence_id = created.json()["id"]
    review_path = f"{task.path}/review"
    body = {"decision": "REQUEST_REVISION", "evidenceId": evidence_id}
    original = snapshot(task)
    assert_problem(task.client.post(review_path, headers=task.outsider, json={**body, "note": REASON}), 403)
    for invalid_reason in ("", "   ", "x" * 501):
        assert_problem(task.client.post(review_path, headers=task.owner, json={**body, "note": invalid_reason}), 400)
    assert_problem(task.client.post(review_path, headers=task.owner, json=body), 400)
    assert snapshot(task) == original

    revised = task.client.post(review_path, headers=task.owner, json={**body, "note": REASON})
    assert revised.status_code == 200, revised.text
    before = snapshot(task)
    assert before[0].status == "REVISION_REQUESTED"
    assert before[0].payment_status == "FIRST_HALF_RELEASED"
    assert before[1][0].review_note == REASON
    assert_problem(submit(task, photo_bytes, notes="short"), 400)
    assert snapshot(task) == before


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_postgresql_competing_reviews_commit_one_decision(held_task, photo_bytes):
    task = held_task
    assert task.database.dialect.name == "postgresql"
    created = submit(task, photo_bytes)
    assert created.status_code == 201, created.text
    decision = {"evidenceId": created.json()["id"]}
    accepted, rejected = race(task.client, f"{task.path}/review", task.owner, [
        {**decision, "decision": "APPROVE"},
        {**decision, "decision": "REQUEST_REVISION", "note": REASON},
    ])
    assert accepted.status_code == 200, accepted.text
    assert_problem(rejected, 409, "EVIDENCE_REVIEW_CONFLICT")
    current, submissions, photos = snapshot(task)
    assert len(submissions) == len(photos) == 1
    expected = {
        "APPROVE": ("COMPLETED", "FULLY_RELEASED"),
        "REQUEST_REVISION": ("REVISION_REQUESTED", "FIRST_HALF_RELEASED"),
    }[submissions[0].review_decision]
    assert (current.status, current.payment_status) == expected
    assert (accepted.json()["status"], accepted.json()["paymentStatus"]) == expected


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_postgresql_approval_rolls_back_if_persistence_fails(held_task, photo_bytes):
    task = held_task
    assert task.database.dialect.name == "postgresql"
    created = submit(task, photo_bytes)
    assert created.status_code == 201, created.text
    before = snapshot(task)
    attempted_review = []

    def interrupt_review(_connection, _cursor, statement, _parameters, context, _executemany):
        if context.isupdate and "UPDATE evidence_submissions" in statement:
            attempted_review.append(True)
            raise RuntimeError("synthetic persistence failure")

    event.listen(task.database, "after_cursor_execute", interrupt_review)
    try:
        failed = task.client.post(f"{task.path}/review", headers=task.owner, json={
            "decision": "APPROVE", "evidenceId": created.json()["id"],
        })
    finally:
        event.remove(task.database, "after_cursor_execute", interrupt_review)
    assert attempted_review == [True] and failed.status_code == 500
    assert snapshot(task) == before
    retry = task.client.post(f"{task.path}/review", headers=task.owner, json={
        "decision": "APPROVE", "evidenceId": created.json()["id"],
    })
    assert retry.status_code == 200, retry.text
    state = retry.json()
    assert (state["status"], state["paymentStatus"]) == ("COMPLETED", "FULLY_RELEASED")


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_postgresql_evidence_expires_at_cutoff_and_purges_photos(held_task, photo_bytes, monkeypatch):
    task = held_task
    assert task.database.dialect.name == "postgresql"
    created = submit(task, photo_bytes)
    assert created.status_code == 201, created.text
    evidence = created.json()
    approved = task.client.post(f"{task.path}/review", headers=task.owner, json={
        "decision": "APPROVE", "evidenceId": evidence["id"],
    })
    assert approved.status_code == 200, approved.text
    completed, submissions, photos = snapshot(task)
    assert len(submissions) == len(photos) == 1
    assert completed.terminal_at is not None
    expires_at = completed.terminal_at + timedelta(days=30)
    test_time = expires_at - timedelta(microseconds=1)

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return test_time.astimezone(tz) if tz is not None else test_time.replace(tzinfo=None)

    monkeypatch.setattr(retention, "datetime", FrozenDatetime)
    metadata_path = f"{task.path}/evidence"
    photo_path = f"{metadata_path}/{evidence['id']}/photos/{evidence['photos'][0]['id']}"
    assert task.client.get(metadata_path, headers=task.owner).json() == [evidence]
    assert task.client.get(photo_path, headers=task.worker).status_code == 200
    retention.purge_expired_evidence(task.database, now=test_time)
    assert snapshot(task) == (completed, submissions, photos)

    test_time = expires_at
    hidden = task.client.get(metadata_path, headers=task.owner)
    assert hidden.status_code == 200 and hidden.json() == []
    assert_problem(task.client.get(photo_path, headers=task.worker), 404)
    assert snapshot(task) == (completed, submissions, photos)
    assert retention.purge_expired_evidence(task.database, now=test_time) >= 1
    assert snapshot(task) == (completed, [], [])
    with task.database.connect() as connection:
        photo_ids = [row.id for row in photos]
        assert connection.scalars(select(evidence_photos.c.id).where(evidence_photos.c.id.in_(photo_ids))).all() == []
    assert (completed.status, completed.payment_status) == ("COMPLETED", "FULLY_RELEASED")
