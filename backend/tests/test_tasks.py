"""PIL-2 published terms, discovery, management and migration safeguards."""

from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import IntegrityError

from app.foundation.database import create_database_engine
from app.identity.account import accounts
from app.tasks.model import task_events, tasks
from .test_applications import API, VALID_TASK, assert_problem, post_task, register
from .test_identity import BACKEND, add_profile, client, database, switch_role


TASKS = f"{API}/tasks"


def test_task_uses_server_owned_fields_and_combined_filters(client):
    owner, creator = register(client, "owner", "CREATE")
    _, reader = register(client, "other", "CREATE")
    deadline = (datetime.now(UTC) + timedelta(days=10)).isoformat()
    task_id = post_task(
        client, creator, city="İzmir", employerId="wrong", status="COMPLETED", category="STOREFRONT_PHOTO",
        assignedWorkerId="wrong", paymentStatus="FULLY_RELEASED", requestedBy=deadline, budgetKurus=100,
    )
    post_task(client, creator, category="PRODUCT_PHOTO", budgetKurus=10_000_000)
    post_task(client, creator, city="İzmir", category="STOREFRONT_PHOTO", budgetKurus=101)
    response = client.get(f"{TASKS}/{task_id}", headers=reader)
    assert response.status_code == 200, response.text
    created = response.json()
    assert created["employerId"] == owner
    assert created["assignedWorkerId"] is None and created["applicationCount"] is None
    assert created["status"] == "OPEN" and created["version"] == 1
    assert created["privateInstructions"] is None
    assert {"paymentStatus", "proposedCompensation"}.isdisjoint(created)
    assert client.get(TASKS, headers=creator).json() == []
    assert client.get(f"{TASKS}?scope=created", headers=reader).json() == []
    assert len(client.get(f"{TASKS}?scope=created", headers=creator).json()) == 3
    filters = {
        "status": "OPEN", "category": "STOREFRONT_PHOTO", "city": "İzmir",
        "minBudgetKurus": 100, "maxBudgetKurus": 100,
    }
    assert client.get(TASKS, headers=reader, params=filters).json() == [created]
    assert client.get(TASKS, headers=reader, params={**filters, "city": "Antalya"}).json() == []
    assert client.get(f"{TASKS}?sort=deadline&limit=1", headers=reader).json() == [created]
    assert len(client.get(f"{TASKS}?sort=deadline&limit=5&offset=1", headers=reader).json()) == 2
    for invalid in ("minBudgetKurus=200&maxBudgetKurus=199", "city=London", "limit=0", "status=draft", "scope=all"):
        assert_problem(client.get(f"{TASKS}?{invalid}", headers=reader), 400, "INVALID_INPUT")


def test_creator_activity_order_does_not_change_discovery_or_retention(client, database):
    _, owner = register(client, "creator")
    _, worker = register(client, "worker", "TAKE")
    first = post_task(client, owner)
    second = post_task(client, owner)
    assert client.post(f"{TASKS}/{first}/applications", headers=worker, json={"version": 1}).status_code == 201

    def activity_dates():
        with database.connect() as db:
            return dict(db.execute(select(tasks.c.id, tasks.c.last_activity_at)).all())

    before = activity_dates()
    created = f"{TASKS}?scope=created&sort=activity"
    for offset, task_id in enumerate([first, second]):
        result = client.get(f"{created}&limit=1&offset={offset}", headers=owner)
        assert [t["id"] for t in result.json()] == [task_id]
    assert client.get(created, headers=worker).json() == []
    assert [t["id"] for t in client.get(TASKS, headers=worker).json()] == [second, first]
    for query in ("sort=activity", "scope=assigned&sort=activity", "scope=created&sort=invalid"):
        assert_problem(client.get(f"{TASKS}?{query}", headers=worker), 400, "INVALID_INPUT")
    assert before == activity_dates()
    with database.begin() as db:
        db.execute(update(tasks).values(last_activity_at=before[first]))
    assert [t["id"] for t in client.get(created, headers=owner).json()] == [second, first]


def test_deadline_removes_unrelated_viewers_before_expiry_job(client, database):
    _, creator = register(client, "owner")
    _, applicant = register(client, "applicant", "TAKE")
    _, reader = register(client, "reader")
    task_id = post_task(client, creator, privateInstructions="Private directions")
    path = f"{TASKS}/{task_id}"
    assert client.post(f"{path}/applications", headers=applicant, json={"version": 1}).status_code == 201
    with database.begin() as db:
        db.execute(update(tasks).where(tasks.c.id == task_id).values(requested_by=datetime.now(UTC)))
    assert client.get(TASKS, headers=reader).json() == []
    assert_problem(client.get(path, headers=reader), 403, "FORBIDDEN")
    assert client.get(path, headers=creator).json()["privateInstructions"] == "Private directions"
    assert client.get(path, headers=applicant).json()["privateInstructions"] is None


def test_invalid_creation_has_no_side_effects(client, database):
    _, owner = register(client, "owner")
    patches = [
        {"title": " " * 5}, {"description": " " * 20}, {"city": "İzmit"}, {"requiredEvidence": " "},
        {"permissionConfirmed": False}, {"permissionConfirmed": 1}, {"category": "MECHANICAL_INSPECTION"},
        {"requestedBy": "2099-12-14T13:00+03:00"}, {"requestedBy": "2020-01-01T00:00:00Z"},
        {"privateInstructions": "x" * 1001}, {"title": "invalid\x00character"},
        *({"budgetKurus": amount} for amount in (-1, 0, 99, 100.5, 10_000_001, True, "100", "NaN", None)),
    ]
    for patch in patches:
        assert_problem(client.post(TASKS, headers=owner, json={**VALID_TASK, **patch}), 400, "INVALID_INPUT")
    with database.connect() as db:
        assert db.scalar(select(func.count()).select_from(tasks)) == 0
        assert db.scalar(select(func.count()).select_from(task_events)) == 0


def test_owner_versioned_edit_and_deletion(client, database):
    _, owner = register(client, "owner")
    _, other = register(client, "other")
    path = f"{TASKS}/{post_task(client, owner)}"
    edit = {**VALID_TASK, "version": 1, "budgetKurus": 9999}
    assert_problem(client.patch(path, headers=other, json=edit), 403)
    assert_problem(client.delete(path + "?version=1", headers=other), 403)
    assert_problem(client.post(path + "/cancel", headers=other, json={"reason": "Closed"}), 403)
    assert_problem(client.post(path + "/cancel", headers=owner, json={"reason": "  "}), 400)
    assert_problem(client.patch(path, headers=owner, json={**edit, "budgetKurus": -1}), 400)
    updated = client.patch(path, headers=owner, json=edit).json()
    assert updated["budgetKurus"] == 9999 and updated["version"] == 2
    other = add_profile(client, other, "TAKE")
    assert_problem(client.post(path + "/applications", headers=other, json={"version": 1}), 409, "TASK_CHANGED")
    assert_problem(client.patch(path, headers=owner, json=edit), 409, "TASK_CHANGED")
    assert_problem(client.delete(path + "?version=1", headers=owner), 409, "TASK_CHANGED")
    assert len(client.get(path + "/history", headers=owner).json()) == 2
    assert client.delete(path + "?version=2", headers=owner).status_code == 204
    assert_problem(client.get(path, headers=owner), 404, "TASK_NOT_FOUND")
    with database.connect() as db:
        assert db.scalar(select(func.count()).select_from(task_events)) == 0


def test_legacy_incomplete_profile_and_direct_database_checks(client, database):
    owner_id, owner = register(client, "owner")
    viewer_id, viewer = register(client, "viewer")
    viewer = add_profile(client, viewer, "TAKE")
    viewer = switch_role(client, viewer, "CREATE")
    path = f"{TASKS}/{post_task(client, owner)}"
    with database.begin() as db:
        db.execute(update(accounts).where(accounts.c.id == viewer_id).values(operating_city=None))
        db.execute(update(tasks).values(last_activity_at=datetime.now(UTC) - timedelta(days=61)))
    assert client.get(path, headers=owner).json()["inactivityWarning"]
    assert_problem(client.post(TASKS, headers=viewer, json=VALID_TASK), 400, "PROFILE_INCOMPLETE")
    viewer = switch_role(client, viewer, "TAKE")
    assert_problem(client.post(path + "/applications", headers=viewer, json={"version": 1}), 400, "PROFILE_INCOMPLETE")
    for patch in (
        {"budget_kurus": 0}, {"budget_kurus": None}, {"budget_kurus": 10_000_001},
        {"status": "COMPLETED"}, {"city": "London"}, {"status": "ASSIGNED", "assigned_worker_id": owner_id},
        {"permission_confirmed": False}, {"status": "EXPIRED"},
    ):
        with pytest.raises(IntegrityError), database.begin() as db:
            db.execute(update(tasks).values(**patch))
    assert client.get(path, headers=owner).json()["applicationCount"] == 0


def test_upgrade_preserves_unknown_legacy_budgets_without_rounding(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'legacy.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(BACKEND / "alembic.ini"))
    command.upgrade(config, "0005_payment_milestones")
    engine = create_database_engine(url)
    try:
        with engine.begin() as db:
            db.execute(text(
                "INSERT INTO accounts (id, email, password_hash, role) VALUES "
                "('emp', 'owner@example.com', 'x', 'EMPLOYER')"
            ))
            for task_id, price in (("valid", 100.01), ("zero", 0), ("precise", 100.005)):
                db.execute(text(
                    "INSERT INTO tasks (id, employer_id, title, description, city, category, "
                    "proposed_compensation, required_evidence, permission_confirmed, status, "
                    "payment_status, created_at) VALUES (:id, 'emp', 'Title', 'Description of a photo task', "
                    "'Istanbul', 'VEHICLE_PHOTO_CHECK', :price, 'Photos', 1, 'OPEN', 'NOT_FUNDED', '2026-12-01')"
                ), {"id": task_id, "price": price})
        command.upgrade(config, "head")
        with engine.connect() as db:
            rows = db.execute(select(tasks)).all()
            assert {row.id: row.budget_kurus for row in rows} == {"valid": 10001, "zero": None, "precise": None}
            assert all(row.city == "İstanbul" and row.last_activity_at == row.created_at for row in rows)
            assert db.scalar(text("SELECT proposed_compensation FROM tasks WHERE id = 'precise'")) == 100.005
    finally:
        engine.dispose()
