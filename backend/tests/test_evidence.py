import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta
from io import BytesIO
from threading import Barrier
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import delete, event, select, text
from sqlalchemy.engine import Engine

from app.applications.model import task_applications
from app.evidence import retention
from app.evidence.model import evidence_photos, evidence_submissions, version_photos
from app.foundation.database import create_database_engine
from app.identity.account import accounts
from app.main import create_app
from app.tasks.model import tasks
from .test_applications import API, assert_problem, post_task, race, register
from .test_identity import BACKEND, add_profile, migrate_database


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
def assigned_task(tmp_path, monkeypatch, request):
    url = (os.environ.get("BOOTSTRAP_TEST_DATABASE_URL") if "expired_assignment" not in request.node.name else None) or f"sqlite:///{(tmp_path / 'evidence.db').as_posix()}"
    migrate_database(url, monkeypatch)
    database = create_database_engine(url)
    account_ids = []
    task_ids = []
    try:
        with TestClient(create_app(database), base_url="https://testserver", raise_server_exceptions=False) as client:
            owner_id, owner = register(client, "evidence-owner", "CREATE")
            account_ids.append(owner_id)
            worker_id, worker = register(client, "evidence-worker", "TAKE")
            account_ids.append(worker_id)
            outsider_id, outsider = register(client, "evidence-outsider", "TAKE")
            account_ids.append(outsider_id)
            task_id = post_task(client, owner)
            task_ids.append(task_id)
            unrelated_task_id = post_task(client, owner)
            task_ids.append(unrelated_task_id)
            path = f"{API}/tasks/{task_id}"
            applied = client.post(f"{path}/applications", headers=worker, json={"version": 1})
            other_application = client.post(f"{path}/applications", headers=outsider, json={"version": 1})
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
                connection.execute(delete(task_applications).where(task_applications.c.task_id.in_(task_ids)))
                connection.execute(delete(tasks).where(tasks.c.id.in_(task_ids)))
                connection.execute(delete(accounts).where(accounts.c.id.in_(account_ids)))
        finally:
            database.dispose()


def submit(task: EvidenceTask, photo_bytes, *, notes=NOTE, permission="true", count=1, headers=None,
           base=None, retained=()):
    fields = [("notes", (None, notes))]
    if base is not None:
        fields.append(("baseEvidenceId", (None, base)))
    fields.extend(("retainedPhotoIds", (None, photo_id)) for photo_id in retained)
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
    before = snapshot(task)

    assert_problem(submit(task, photo_bytes, headers={}), 401)
    assert_problem(submit(task, photo_bytes, headers=task.owner), 403)
    assert_problem(submit(task, photo_bytes, headers=task.outsider), 403)
    assert_problem(submit(task, photo_bytes, notes="x" * 9), 400)
    assert_problem(submit(task, photo_bytes, notes="x" * 2001), 400)
    assert_problem(submit(task, photo_bytes, count=0), 400)
    assert_problem(submit(task, photo_bytes, count=6), 400)
    assert_problem(submit(task, photo_bytes, base=uuid4().hex), 409)
    assert_problem(submit(task, photo_bytes, retained=[uuid4().hex]), 400)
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


def test_evidence_and_photo_reads_check_participants_and_identifier_binding(assigned_task, photo_bytes):
    task = assigned_task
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


def test_invalid_review_and_failed_resubmission_preserve_existing_evidence(assigned_task, photo_bytes):
    task = assigned_task
    created = submit(task, photo_bytes, notes="x" * 10)
    assert created.status_code == 201, created.text
    evidence_id = created.json()["id"]
    review_path = f"{task.path}/review"
    body = {"decision": "REQUEST_REVISION", "evidenceId": evidence_id}
    original = snapshot(task)
    assert_problem(task.client.post(review_path, headers=task.outsider, json={**body, "note": REASON}), 403)
    nonowner = add_profile(task.client, task.outsider, "CREATE")
    assert_problem(task.client.post(review_path, headers=nonowner, json={**body, "note": REASON}), 403, "FORBIDDEN")
    for invalid_reason in ("", "   ", "x" * 501):
        assert_problem(task.client.post(review_path, headers=task.owner, json={**body, "note": invalid_reason}), 400)
    assert_problem(task.client.post(review_path, headers=task.owner, json=body), 400)
    assert snapshot(task) == original

    revised = task.client.post(review_path, headers=task.owner, json={**body, "note": REASON})
    assert revised.status_code == 200, revised.text
    before = snapshot(task)
    assert before[0].status == "REVISION_REQUESTED"
    assert before[1][0].review_note == REASON
    assert_problem(submit(task, photo_bytes, notes="short"), 400)
    assert_problem(submit(task, photo_bytes), 409)
    assert_problem(submit(task, photo_bytes, base=uuid4().hex), 409)
    assert_problem(submit(task, photo_bytes, base=evidence_id, retained=[uuid4().hex]), 400)
    photo_id = created.json()["photos"][0]["id"]
    assert_problem(submit(task, photo_bytes, base=evidence_id, retained=[photo_id, photo_id]), 400)
    assert_problem(submit(task, photo_bytes, base=evidence_id, retained=[photo_id], count=5), 400)
    assert_problem(submit(task, photo_bytes, base=evidence_id, count=0), 400)
    assert snapshot(task) == before


def test_corrections_preserve_notes_and_reuse_only_current_photos(assigned_task, photo_bytes):
    task = assigned_task
    path = task.path + "/evidence"

    def request_changes(evidence):
        body = {"decision": "REQUEST_REVISION", "evidenceId": evidence["id"], "note": REASON}
        assert task.client.post(task.path + "/review", headers=task.owner, json=body).status_code == 200

    first = submit(task, photo_bytes, count=2).json()
    assert first["version"] == 1 and first["submissionId"] == first["id"]
    kept, removed = (p["id"] for p in first["photos"])
    request_changes(first)
    edit = dict(base=first["id"], retained=[kept], count=0, notes="Corrected delivery notes.")
    assert_problem(submit(task, photo_bytes, headers=task.outsider, **edit), 403)
    other = f"{API}/tasks/{task.unrelated_task_id}"
    application = task.client.post(other + "/applications", headers=task.worker, json={"version": 1})
    assert task.client.post(other + "/assignment", headers=task.owner,
                            json={"applicationId": application.json()["id"]}).status_code == 200
    foreign = task.client.post(other + "/evidence", headers=task.worker,
                               data={"notes": NOTE, "permissionConfirmed": "true"},
                               files={"photos": ("foreign.png", photo_bytes, "image/png")})
    foreign_photo = foreign.json()["photos"][0]["id"]
    assert_problem(submit(task, photo_bytes, base=first["id"], retained=[foreign_photo]), 400)
    changed = submit(task, photo_bytes, **edit)
    assert changed.status_code == 201, changed.text
    second = changed.json()
    assert second["photos"] == first["photos"][:1]
    assert len(snapshot(task)[2]) == 2
    assert_problem(submit(task, photo_bytes, **edit), 409)
    stale_review = {"evidenceId": first["id"], "decision": "APPROVE"}
    assert_problem(task.client.post(task.path + "/review", headers=task.owner, json=stale_review), 409)
    request_changes(second)
    assert_problem(submit(task, photo_bytes, **edit), 409)
    assert_problem(submit(task, photo_bytes, base=second["id"], retained=[removed]), 400)
    third = submit(task, photo_bytes, base=second["id"], retained=[kept], notes="One more view added.").json()
    assert third["photoCount"] == 2 and third["photos"][0]["id"] == kept
    assert len(snapshot(task)[2]) == 3
    for participant in (task.owner, task.worker):
        versions = task.client.get(path, headers=participant).json()
        assert [v["version"] for v in versions] == [3, 2, 1]
        assert {v["submissionId"] for v in versions} == {first["id"]}
        assert [v["notes"] for v in versions] == [third["notes"], second["notes"], first["notes"]]
        assert [v["revisionReason"] for v in versions] == [None, REASON, REASON]
        photo_path = f"{path}/{third['id']}/photos/"
        assert task.client.get(photo_path + kept, headers=participant).status_code == 200
        assert_problem(task.client.get(photo_path + removed, headers=participant), 404)

    approval = {"evidenceId": third["id"], "decision": "APPROVE"}
    assert task.client.post(task.path + "/review", headers=task.owner, json=approval).status_code == 200
    completed, _, photos = snapshot(task)
    retention.purge_expired_evidence(task.database, now=completed.terminal_at + timedelta(days=31))
    assert snapshot(task) == (completed, [], [])
    with task.database.connect() as db:
        assert not db.execute(select(version_photos).where(
            version_photos.c.photo_id.in_([row.id for row in photos]),
        )).all()


@pytest.mark.parametrize("final_time, decision", [
    ("2026-12-03", None), ("2026-12-02", "APPROVE"), ("2026-12-01", None),
])
def test_upgrade_preserves_evidence_chain_and_original_photos(tmp_path, monkeypatch, photo_bytes, final_time, decision):
    url = f"sqlite:///{(tmp_path / 'history.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(BACKEND / "alembic.ini"))
    command.upgrade(config, "0011_shared")
    engine = create_database_engine(url)
    try:
        with engine.begin() as db:
            db.execute(text("""
                INSERT INTO accounts (id, email, password_hash, preference) VALUES
                ('owner', 'owner@example.com', 'test', 'CREATE'), ('worker', 'worker@example.com', 'test', 'TAKE')
            """))
            db.execute(text("""
                INSERT INTO tasks (id, employer_id, assigned_worker_id, title, description, city, category,
                                   required_evidence, permission_confirmed, status, created_at, last_activity_at, budget_kurus)
                VALUES ('task', 'owner', 'worker', 'Title', 'Photo task', 'Ankara', 'PRODUCT_PHOTO',
                        'Photos', 1, 'EVIDENCE_SUBMITTED', '2026-12-01', '2026-12-03', 75000)
            """))
            db.execute(text("""
                INSERT INTO evidence_submissions (id, task_id, worker_id, notes, permission_confirmed,
                                                   submitted_at, review_decision, review_note)
                VALUES ('a', 'task', 'worker', 'Updated notes', 1, :final_time, :decision, NULL),
                       ('b', 'task', 'worker', 'First notes', 1, '2026-12-02', 'REQUEST_REVISION', 'Retake')
            """), {"final_time": final_time, "decision": decision})
            db.execute(text("""
                INSERT INTO evidence_photos (id, evidence_id, position, media_type, content)
                VALUES ('p1', 'b', 1, 'image/png', :photo), ('p2', 'a', 1, 'image/png', :photo)
            """), {"photo": photo_bytes})
        command.upgrade(config, "head")
        with engine.connect() as db:
            from app.evidence.routes import versions
            history = db.execute(versions("task").order_by(evidence_submissions.c.version)).all()
            assert [(v.id, v.version, v.submission_id) for v in history] == [("b", 1, "b"), ("a", 2, "b")]
            assert history[0].review_note == "Retake"
            assert history[1].review_decision == decision
            assert set(db.execute(select(version_photos)).all()) == {("b", "p1", 1), ("a", "p2", 1)}
            assert db.scalars(select(evidence_photos.c.content)).all() == [photo_bytes, photo_bytes]
    finally:
        engine.dispose()


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_postgresql_concurrent_corrections_share_one_version_slot(assigned_task, photo_bytes):
    task = assigned_task
    first = submit(task, photo_bytes).json()
    decision = {"decision": "REQUEST_REVISION", "evidenceId": first["id"], "note": REASON}
    assert task.client.post(task.path + "/review", headers=task.owner, json=decision).status_code == 200
    ready = Barrier(2)

    def correct(notes):
        ready.wait(timeout=10)
        return submit(task, photo_bytes, notes=notes, count=0, base=first["id"], retained=[first["photos"][0]["id"]])

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(correct, ["First corrected notes.", "Second corrected notes."]))
    accepted, rejected = sorted(results, key=lambda r: r.status_code)
    assert accepted.status_code == 201 and accepted.json()["version"] == 2
    assert_problem(rejected, 409, "EVIDENCE_SUBMISSION_CONFLICT")
    _, versions, photos = snapshot(task)
    assert len(versions) == 2 and len(photos) == 1


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_postgresql_competing_reviews_commit_one_decision(assigned_task, photo_bytes):
    task = assigned_task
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
        "APPROVE": "COMPLETED",
        "REQUEST_REVISION": "REVISION_REQUESTED",
    }[submissions[0].review_decision]
    assert current.status == expected
    assert accepted.json()["status"] == expected


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_postgresql_approval_rolls_back_if_persistence_fails(assigned_task, photo_bytes):
    task = assigned_task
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
    assert state["status"] == "COMPLETED"


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_postgresql_evidence_expires_at_cutoff_and_purges_photos(assigned_task, photo_bytes, monkeypatch):
    task = assigned_task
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
    assert completed.status == "COMPLETED"


def test_thread_assignment_unread_and_revocation(assigned_task):
    t = assigned_task
    send = t.path + "/messages"
    inbox = API + "/me/conversations"
    body = {"text": "Meet at the entrance", "clientId": "draft1"}
    assert t.client.get(inbox, headers=t.outsider).json() == []
    assert_problem(t.client.post(send, headers=t.outsider, json=body), 403)
    assert_problem(t.client.get(send, headers=t.outsider), 403)
    assert t.client.get(send, headers=t.owner).json() == []
    created = t.client.post(send, headers=t.owner, json=body)
    assert created.status_code == 201, created.text
    assert t.client.post(send, headers=t.owner, json=body).json() == created.json()
    assert_problem(t.client.post(send, headers=t.owner, json={**body, "text": "different"}), 409)
    assert t.client.get(inbox, headers=t.worker).json()[0]["unread"] == 1
    mid = created.json()["id"]
    assert t.client.get(send, headers=t.worker).json() == [created.json()]
    assert t.client.get(send + f"?before={mid}", headers=t.worker).json() == []
    assert t.client.post(send + "/read", headers=t.worker, json={"through": mid}).status_code == 204
    assert t.client.get(inbox, headers=t.worker).json()[0]["unread"] == 0
    report = send + f"/{mid}/report"
    assert t.client.post(report, headers=t.worker, json={"reason": "test"}).status_code == 204
    assert_problem(t.client.post(report, headers=t.owner, json={"reason": "test"}), 404)
    assert t.client.post(t.path+"/cancel", headers=t.owner, json={"reason":"Closed"}).status_code == 200
    assert_problem(t.client.get(send, headers=t.worker), 404)
    assert_problem(t.client.post(send, headers=t.owner, json=body), 404)
    assert t.client.get(inbox, headers=t.worker).json() == []


def test_expired_assignment_is_closed_and_purged(assigned_task, photo_bytes):
    from app.applications.conversations import messages
    from datetime import UTC
    t = assigned_task
    now = datetime.now(UTC)
    assert submit(t, photo_bytes).status_code == 201
    t.client.post(t.path + "/messages", headers=t.owner, json={"text":"test","clientId":"x"})
    retention.maintain_private_data(t.database, now=now+timedelta(days=91))
    assert snapshot(t)[0].status == "EXPIRED"
    retention.maintain_private_data(t.database, now=now+timedelta(days=122))
    current, evidence, photos = snapshot(t)
    assert current.private_instructions is None and not evidence and not photos
    with t.database.connect() as db:
        assert not db.execute(select(messages).where(messages.c.task_id == t.task_id)).all()
