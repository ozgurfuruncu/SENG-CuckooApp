"""ADR-004 retires financial operations without rewriting archived records."""

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.foundation.database import create_database_engine
from .test_applications import API, post_task, register
from .test_identity import BACKEND, client, database


def test_no_public_financial_routes_or_writes(client, database):
    _, owner = register(client, "owner")
    _, worker = register(client, "worker", "TAKE")
    path = f"{API}/tasks/{post_task(client, owner)}"
    application = client.post(path + "/applications", headers=worker, json={"version": 1}).json()
    assignment = client.post(path + "/assignment", headers=owner, json={"applicationId": application["id"]})
    assert assignment.status_code == 200
    assert client.post(path + "/payment", headers=owner).status_code == 404
    assert client.post(path + "/payment-simulation/hold", headers=owner).status_code == 404
    assert client.get(f"{API}/me/payment-stats", headers=owner).status_code == 404
    cancelled = client.post(path + "/cancel", headers=owner, json={"reason": "Closed"})
    assert cancelled.status_code == 200
    for task in (assignment.json(), cancelled.json()):
        assert task["budgetKurus"] == 10501
        assert {"proposedCompensation", "paymentStatus", "provider"}.isdisjoint(task)
    with database.connect() as db:
        assert db.scalar(text("SELECT count(*) FROM payment_entries")) == 0
        assert db.execute(text("SELECT proposed_compensation, payment_status FROM tasks")).one() == (None, None)


def test_upgrade_preserves_existing_simulated_entries_verbatim(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'archived.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(BACKEND / "alembic.ini"))
    command.upgrade(config, "0004_private_evidence")
    engine = create_database_engine(url)
    try:
        with engine.begin() as db:
            db.execute(text(
                "INSERT INTO accounts (id, email, password_hash, role) VALUES "
                "('emp', 'emp@example.com', 'x', 'EMPLOYER'), ('wrk', 'wrk@example.com', 'x', 'TASK_TAKER')"
            ))
            for task_id, status, payment, terminal in [
                ("t-held", "ASSIGNED", "HELD_SIMULATED", None),
                ("t-done", "COMPLETED", "RELEASED_SIMULATED", "2026-12-02"),
            ]:
                db.execute(text(
                    "INSERT INTO tasks (id, employer_id, assigned_worker_id, title, description, city, category, "
                    "proposed_compensation, required_evidence, permission_confirmed, status, "
                    "payment_simulation_status, created_at, terminal_at) VALUES (:id, 'emp', 'wrk', 'Title', "
                    "'Permitted photo task', 'Ankara', 'VEHICLE_PHOTO_CHECK', 100.01, 'Photos', 1, "
                    ":status, :payment, '2026-12-01', :terminal)"
                ), {"id": task_id, "status": status, "payment": payment, "terminal": terminal})
                db.execute(text(
                    "INSERT INTO task_applications (id, task_id, worker_id, submitted_at) "
                    "VALUES (:id, :id, 'wrk', '2026-12-01')"
                ), {"id": task_id})
        command.upgrade(config, "0005_payment_milestones")
        entries = text("SELECT * FROM payment_entries ORDER BY task_id, milestone")
        with engine.connect() as db:
            original = db.execute(entries).all()
            assert len(original) == 5
        command.upgrade(config, "head")
        with engine.connect() as db:
            assert db.execute(entries).all() == original
            assert db.execute(text(
                "SELECT id,status,assigned_worker_id,budget_kurus FROM tasks ORDER BY id"
            )).all() == [("t-done", "COMPLETED", "wrk", 10001), ("t-held", "ASSIGNED", "wrk", 10001)]
    finally:
        engine.dispose()
