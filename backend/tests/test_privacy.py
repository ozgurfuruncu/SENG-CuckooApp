"""Private media and diagnostic boundaries across a task's lifecycle."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, text, update
from sqlalchemy.exc import SQLAlchemyError

from app.evidence.model import evidence_submissions
from app.tasks.model import tasks
from .test_applications import API, assert_problem, post_task, register
from .test_identity import client, database
from .test_profile import AVATAR, photo_file


@pytest.mark.parametrize("terminal", ["CANCELLED", "EXPIRED", "COMPLETED"])
def test_avatar_read_and_listing_revoke_together(client, database, terminal):
    creator_id, owner = register(client, "owner")
    selected_id, selected = register(client, "selected", "TAKE")
    rejected_id, rejected = register(client, "rejected", "TAKE")
    details = {"description": "Local photographer", "skills": ["Night portraits"],
               "preferredTaskTypes": ["PRODUCT_PHOTO"], "occupation": "Fotoğrafçı"}
    assert client.patch(f"{API}/me", headers=selected, json=details).status_code == 200
    for headers in (owner, selected, rejected):
        assert client.put(AVATAR, files={"photo": photo_file()}, headers=headers).status_code == 200
    task_id = post_task(client, owner)
    path = f"{API}/tasks/{task_id}"
    applications = path + "/applications"
    chosen = client.post(applications, headers=selected, json={"version": 1}).json()
    assert chosen["workerProfile"] is None
    assert client.post(applications, headers=rejected, json={"version": 1}).status_code == 201

    def photo(subject, viewer):
        return client.get(f"{API}/profiles/{subject}/avatar", headers=viewer).status_code

    def listing():
        rows = client.get(applications, headers=owner).json()
        for row in rows:
            if not row["hasAvatar"]:
                assert row["workerProfile"] is None
            elif row["workerId"] == selected_id:
                assert row["workerProfile"] == {**details, "operatingCity": "Ankara"}
        return {row["workerId"]: row["hasAvatar"] for row in rows}

    assert listing() == {selected_id: True, rejected_id: True}
    assert photo(rejected_id, owner) == 200
    assert photo(creator_id, selected) == 403
    assigned = client.post(path + "/assignment", headers=owner, json={"applicationId": chosen["id"]})
    assert assigned.status_code == 200
    assert listing() == {selected_id: True, rejected_id: False}
    assert photo(rejected_id, owner) == 403
    assert photo(selected_id, owner) == photo(creator_id, selected) == 200
    inbox = f"{API}/me/conversations"
    for headers, peer in ((owner, selected_id), (selected, creator_id)):
        conversation, = client.get(inbox, headers=headers).json()
        assert conversation["peerId"] == peer and conversation["hasAvatar"]
        assert conversation["city"] == "Ankara" and conversation["budgetKurus"] == 10501
        assert conversation["category"] == "VEHICLE_PHOTO_CHECK" and conversation["status"] == "ASSIGNED"
        assert "email" not in conversation and "privateInstructions" not in conversation
    assert client.get(inbox, headers=rejected).json() == []

    def set_terminal(days):
        with database.begin() as db:
            db.execute(update(tasks).where(tasks.c.id == task_id).values(
                status=terminal, terminal_at=datetime.now(UTC) - timedelta(days=days),
            ))

    set_terminal(0)
    if terminal == "COMPLETED":
        assert listing()[selected_id] is True
        assert photo(selected_id, owner) == photo(creator_id, selected) == 200
        set_terminal(30)
    assert listing() == {selected_id: False, rejected_id: False}
    assert client.get(inbox, headers=owner).json() == []
    assert photo(selected_id, owner) == photo(creator_id, selected) == 403
    assert photo(selected_id, selected) == 200


def test_withdrawal_revokes_profile_even_if_visible_on_another_task(client):
    _, creator = register(client, "owner")
    _, applicant = register(client, "applicant", "TAKE")
    _, stranger = register(client, "stranger")
    first, other = [f"{API}/tasks/{post_task(client, creator)}/applications" for _ in range(2)]
    applied = client.post(first, headers=applicant, json={"version": 1}).json()
    client.post(other, headers=applicant, json={"version": 1})
    assert_problem(client.get(first, headers=stranger), 403)
    assert client.post(f"{first}/{applied['id']}/withdraw", headers=applicant).is_success
    assert client.get(first, headers=creator).json()[0]["workerProfile"] is None
    assert client.get(other, headers=creator).json()[0]["workerProfile"]["operatingCity"] == "Ankara"


def test_invalid_evidence_and_review_do_not_persist_private_data(client, database):
    _, owner = register(client, "owner")
    _, worker = register(client, "worker", "TAKE")
    task_id = post_task(client, owner)
    path = f"{API}/tasks/{task_id}"
    application = client.post(path + "/applications", headers=worker, json={"version": 1}).json()
    assert client.post(path + "/assignment", headers=owner, json={"applicationId": application["id"]}).status_code == 200
    evidence = path + "/evidence"

    def submit(note):
        return client.post(evidence, headers=worker, data={"notes": note, "permissionConfirmed": "true"},
                           files={"photos": photo_file()})

    malformed = client.post(evidence, headers={**worker, "Content-Type": "multipart/form-data; boundary=abc"},
                            content=b"broken")
    assert_problem(malformed, 400, "INVALID_INPUT")
    assert_problem(submit("Private note\x00here"), 400, "INVALID_INPUT")
    assert_problem(submit(" " + "A" * 2000), 400, "INVALID_INPUT")
    assert client.get(evidence, headers=owner).json() == []
    result = submit("  Synthetic photo description  ")
    assert result.status_code == 201
    assert result.json()["notes"] == "Synthetic photo description"
    request = {"decision": "REQUEST_REVISION", "evidenceId": result.json()["id"], "note": "Retake"}
    for bad in ({"note": "Private\x00note"}, {"evidenceId": "Invalid\x00id"}):
        assert_problem(client.post(path + "/review", headers=owner, json={**request, **bad}), 400, "INVALID_INPUT")
    with database.connect() as db:
        row = db.execute(select(evidence_submissions)).one()
        assert row.notes == "Synthetic photo description"
        assert row.review_decision is row.review_note is None
        assert db.scalar(select(tasks.c.status)) == "EVIDENCE_SUBMITTED"


def test_database_exceptions_omit_private_bind_parameters(database):
    with database.connect() as db, pytest.raises(SQLAlchemyError) as error:
        db.execute(text("SELECT :value FROM missing_table"), {"value": "private-message-fixture"})
    assert "private-message-fixture" not in str(error.value)
