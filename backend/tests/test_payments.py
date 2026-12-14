"""ADR-003 milestone payments: full funding at assignment, half now, half on approval."""

from io import BytesIO

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select, text

from app.foundation.database import create_database_engine
from app.main import create_app
from app.payments.ledger import payment_entries, split_halves, to_minor
from app.payments.provider import PaymentProviderError
from app.tasks.model import tasks
from .test_applications import API, MISSING_ID, assert_problem, register
from .test_identity import BACKEND, migrate_database


NOTE = "Synthetic exterior inspection details."


class RecordingProvider:
    """Stands in for a real provider: records calls and can fail on demand."""

    name = "SIMULATED"

    def __init__(self):
        self.calls = []
        self.fail_on = set()

    def _call(self, operation, party, amount_minor, idempotency_key):
        if operation in self.fail_on:
            raise PaymentProviderError(f"{operation} declined")
        self.calls.append((operation, party, amount_minor, idempotency_key))
        return f"ref-{len(self.calls)}"

    def charge(self, *, payer_id, amount_minor, idempotency_key):
        return self._call("charge", payer_id, amount_minor, idempotency_key)

    def payout(self, *, payee_id, amount_minor, idempotency_key):
        return self._call("payout", payee_id, amount_minor, idempotency_key)

    def refund(self, *, payee_id, amount_minor, idempotency_key):
        return self._call("refund", payee_id, amount_minor, idempotency_key)


@pytest.fixture()
def database(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'payments.db').as_posix()}"
    migrate_database(url, monkeypatch)
    engine = create_database_engine(url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def provider():
    return RecordingProvider()


@pytest.fixture()
def client(database, provider):
    with TestClient(create_app(database, payment_provider=provider), raise_server_exceptions=False) as test_client:
        yield test_client


def png() -> bytes:
    with BytesIO() as output, Image.new("RGB", (2, 2), (34, 51, 68)) as image:
        image.save(output, format="PNG")
        return output.getvalue()


def assigned_task(client, owner, worker, compensation):
    created = client.post(f"{API}/tasks", headers=owner, json={
        "title": "Permitted exterior photos",
        "description": "Photograph the vehicle exterior with the owner's permission.",
        "city": "Ankara", "category": "VEHICLE_PHOTO_CHECK",
        "proposedCompensation": compensation, "requiredEvidence": "Front and rear photos",
        "permissionConfirmed": True,
    })
    assert created.status_code == 201, created.text
    assert created.json()["paymentStatus"] == "NOT_FUNDED"
    task_id = created.json()["id"]
    applied = client.post(f"{API}/tasks/{task_id}/applications", headers=worker, json={})
    assert applied.status_code == 201, applied.text
    assigned = client.post(f"{API}/tasks/{task_id}/assignment", headers=owner, json={"applicationId": applied.json()["id"]})
    assert assigned.status_code == 200, assigned.text
    assert assigned.json()["paymentStatus"] == "NOT_FUNDED"
    return task_id


def submit_evidence(client, task_id, worker):
    return client.post(f"{API}/tasks/{task_id}/evidence", headers=worker, files=[
        ("notes", (None, NOTE)), ("permissionConfirmed", (None, "true")),
        ("photos", ("front.png", png(), "image/png")),
    ])


def ledger(database, task_id):
    with database.connect() as connection:
        rows = connection.execute(
            select(payment_entries).where(payment_entries.c.task_id == task_id).order_by(payment_entries.c.created_at),
        ).all()
    return [(row.milestone, row.kind, row.party_id, row.amount_minor, row.provider_reference) for row in rows]


def payment_status(database, task_id):
    with database.connect() as connection:
        return connection.execute(select(tasks.c.payment_status).where(tasks.c.id == task_id)).scalar_one()


@pytest.mark.parametrize("total, halves", [(15001, (7500, 7501)), (15000, (7500, 7500)), (1, (0, 1)), (0, (0, 0))])
def test_halves_always_add_up_to_the_total(total, halves):
    assert split_halves(total) == halves


@pytest.mark.parametrize("amount, minor", [(150.01, 15001), (0.1 + 0.2, 30), (19.99, 1999), (0, 0)])
def test_amounts_convert_to_kurus_without_float_drift(amount, minor):
    assert to_minor(amount) == minor


def test_funding_charges_the_full_price_and_pays_the_first_half(client, database, provider):
    owner_id, owner = register(client, "owner", "EMPLOYER")
    worker_id, worker = register(client, "worker", "TASK_TAKER", "Ankara")
    task_id = assigned_task(client, owner, worker, 150.01)

    funded = client.post(f"{API}/tasks/{task_id}/payment", headers=owner)
    assert funded.status_code == 200, funded.text
    assert funded.json() == {
        "taskId": task_id, "status": "FIRST_HALF_RELEASED", "provider": "SIMULATED",
        "totalAmount": 150.01, "releasedToTaker": 75.0, "heldAmount": 75.01, "refundedToEmployer": 0.0,
        "disclaimer": "No real money is moved.",
    }
    assert provider.calls == [
        ("charge", owner_id, 15001, f"{task_id}:FULL_CHARGE"),
        ("payout", worker_id, 7500, f"{task_id}:FIRST_HALF"),
    ]
    assert ledger(database, task_id) == [
        ("FULL_CHARGE", "CHARGE", owner_id, 15001, "ref-1"),
        ("FIRST_HALF", "PAYOUT", worker_id, 7500, "ref-2"),
    ]
    task = client.get(f"{API}/tasks/{task_id}", headers=owner).json()
    assert (task["status"], task["paymentStatus"]) == ("ASSIGNED", "FIRST_HALF_RELEASED")
    assert_problem(client.post(f"{API}/tasks/{task_id}/payment", headers=owner), 409, "PAYMENT_FUNDING_CONFLICT")
    assert len(provider.calls) == 2


def test_funding_is_rejected_for_wrong_actors_and_states_without_moving_money(client, database, provider):
    _, owner = register(client, "owner", "EMPLOYER")
    _, other_owner = register(client, "other-owner", "EMPLOYER")
    _, worker = register(client, "worker", "TASK_TAKER", "Ankara")
    open_task = client.post(f"{API}/tasks", headers=owner, json={
        "title": "Permitted exterior photos",
        "description": "Photograph the vehicle exterior with the owner's permission.",
        "city": "Ankara", "category": "VEHICLE_PHOTO_CHECK", "proposedCompensation": 80,
        "requiredEvidence": "Front and rear photos", "permissionConfirmed": True,
    }).json()["id"]
    task_id = assigned_task(client, owner, worker, 80)

    assert_problem(client.post(f"{API}/tasks/{task_id}/payment"), 401)
    assert_problem(client.post(f"{API}/tasks/{task_id}/payment", headers=worker), 403)
    assert_problem(client.post(f"{API}/tasks/{task_id}/payment", headers=other_owner), 403)
    assert_problem(client.post(f"{API}/tasks/{MISSING_ID}/payment", headers=owner), 404)
    assert_problem(client.post(f"{API}/tasks/{open_task}/payment", headers=owner), 409, "PAYMENT_FUNDING_CONFLICT")
    assert provider.calls == []
    assert ledger(database, task_id) == ledger(database, open_task) == []
    assert payment_status(database, task_id) == payment_status(database, open_task) == "NOT_FUNDED"


def test_evidence_requires_funding_and_approval_pays_the_held_second_half(client, database, provider):
    owner_id, owner = register(client, "owner", "EMPLOYER")
    worker_id, worker = register(client, "worker", "TASK_TAKER", "Ankara")
    task_id = assigned_task(client, owner, worker, 150.01)
    assert_problem(submit_evidence(client, task_id, worker), 409, "EVIDENCE_SUBMISSION_CONFLICT")
    assert client.post(f"{API}/tasks/{task_id}/payment", headers=owner).status_code == 200

    first = submit_evidence(client, task_id, worker)
    assert first.status_code == 201, first.text
    revised = client.post(f"{API}/tasks/{task_id}/review", headers=owner, json={
        "decision": "REQUEST_REVISION", "evidenceId": first.json()["id"], "note": "Include the rear.",
    })
    assert (revised.json()["status"], revised.json()["paymentStatus"]) == ("REVISION_REQUESTED", "FIRST_HALF_RELEASED")
    assert len(provider.calls) == 2

    second = submit_evidence(client, task_id, worker)
    assert second.status_code == 201, second.text
    approved = client.post(f"{API}/tasks/{task_id}/review", headers=owner, json={
        "decision": "APPROVE", "evidenceId": second.json()["id"],
    })
    assert approved.status_code == 200, approved.text
    assert (approved.json()["status"], approved.json()["paymentStatus"]) == ("COMPLETED", "FULLY_RELEASED")
    assert provider.calls[-1] == ("payout", worker_id, 7501, f"{task_id}:SECOND_HALF")
    assert [entry[:4] for entry in ledger(database, task_id)] == [
        ("FULL_CHARGE", "CHARGE", owner_id, 15001),
        ("FIRST_HALF", "PAYOUT", worker_id, 7500),
        ("SECOND_HALF", "PAYOUT", worker_id, 7501),
    ]


def test_provider_failure_during_funding_changes_nothing(client, database, provider):
    _, owner = register(client, "owner", "EMPLOYER")
    _, worker = register(client, "worker", "TASK_TAKER", "Ankara")
    task_id = assigned_task(client, owner, worker, 40)
    provider.fail_on = {"payout"}

    assert_problem(client.post(f"{API}/tasks/{task_id}/payment", headers=owner), 502, "PAYMENT_PROVIDER_ERROR")
    assert ledger(database, task_id) == []
    assert payment_status(database, task_id) == "NOT_FUNDED"

    provider.fail_on = set()
    assert client.post(f"{API}/tasks/{task_id}/payment", headers=owner).status_code == 200


def test_provider_failure_during_approval_keeps_the_task_reviewable(client, database, provider):
    _, owner = register(client, "owner", "EMPLOYER")
    _, worker = register(client, "worker", "TASK_TAKER", "Ankara")
    task_id = assigned_task(client, owner, worker, 40)
    assert client.post(f"{API}/tasks/{task_id}/payment", headers=owner).status_code == 200
    evidence_id = submit_evidence(client, task_id, worker).json()["id"]
    approval = {"decision": "APPROVE", "evidenceId": evidence_id}
    provider.fail_on = {"payout"}

    assert_problem(client.post(f"{API}/tasks/{task_id}/review", headers=owner, json=approval), 502, "PAYMENT_PROVIDER_ERROR")
    task = client.get(f"{API}/tasks/{task_id}", headers=owner).json()
    assert (task["status"], task["paymentStatus"]) == ("EVIDENCE_SUBMITTED", "FIRST_HALF_RELEASED")
    assert [entry[0] for entry in ledger(database, task_id)] == ["FULL_CHARGE", "FIRST_HALF"]

    provider.fail_on = set()
    retried = client.post(f"{API}/tasks/{task_id}/review", headers=owner, json=approval)
    assert retried.json()["paymentStatus"] == "FULLY_RELEASED"


def test_employer_stats_cover_only_the_callers_own_tasks(client):
    _, owner = register(client, "owner", "EMPLOYER")
    _, other_owner = register(client, "other-owner", "EMPLOYER")
    _, worker = register(client, "worker", "TASK_TAKER", "Ankara")
    completed = assigned_task(client, owner, worker, 100)
    in_progress = assigned_task(client, owner, worker, 51)
    assigned_task(client, owner, worker, 30)
    foreign = assigned_task(client, other_owner, worker, 999)
    for task_id, headers in [(completed, owner), (in_progress, owner), (foreign, other_owner)]:
        assert client.post(f"{API}/tasks/{task_id}/payment", headers=headers).status_code == 200
    evidence_id = submit_evidence(client, completed, worker).json()["id"]
    assert client.post(f"{API}/tasks/{completed}/review", headers=owner, json={
        "decision": "APPROVE", "evidenceId": evidence_id,
    }).status_code == 200

    stats = client.get(f"{API}/me/payment-stats", headers=owner)
    assert stats.status_code == 200, stats.text
    assert stats.json() == {
        "totalFunded": 151.0, "releasedToTakers": 125.5, "currentlyHeld": 25.5, "refundedToEmployer": 0.0,
        "tasksByPaymentStatus": {
            "NOT_FUNDED": 1, "FIRST_HALF_RELEASED": 1, "FULLY_RELEASED": 1, "REMAINDER_REFUNDED": 0,
        },
        "disclaimer": "No real money is moved.",
    }


def test_new_employer_stats_are_zero_and_takers_cannot_read_stats(client):
    _, owner = register(client, "owner", "EMPLOYER")
    _, worker = register(client, "worker", "TASK_TAKER", "Ankara")
    assert client.get(f"{API}/me/payment-stats", headers=owner).json()["tasksByPaymentStatus"] == {
        "NOT_FUNDED": 0, "FIRST_HALF_RELEASED": 0, "FULLY_RELEASED": 0, "REMAINDER_REFUNDED": 0,
    }
    assert_problem(client.get(f"{API}/me/payment-stats", headers=worker), 403)
    assert_problem(client.get(f"{API}/me/payment-stats"), 401)


def test_migration_maps_existing_payment_states_and_backfills_the_ledger(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'migration.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(BACKEND / "alembic.ini"))
    command.upgrade(config, "0004_private_evidence")
    engine = create_database_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(text(
                "INSERT INTO accounts (id, email, password_hash, role) VALUES "
                "('emp', 'emp@example.com', 'x', 'EMPLOYER'), ('wrk', 'wrk@example.com', 'x', 'TASK_TAKER')",
            ))
            for task_id, status, payment in [
                ("t-open", "OPEN", "NOT_HELD"), ("t-held", "ASSIGNED", "HELD_SIMULATED"),
                ("t-done", "COMPLETED", "RELEASED_SIMULATED"), ("t-void", "CANCELLED", "VOIDED_SIMULATED"),
            ]:
                connection.execute(text(
                    "INSERT INTO tasks (id, employer_id, assigned_worker_id, title, description, city, category, "
                    "proposed_compensation, required_evidence, permission_confirmed, status, "
                    "payment_simulation_status, created_at) VALUES (:id, 'emp', 'wrk', 'Title', 'Description', "
                    "'Ankara', 'VEHICLE_PHOTO_CHECK', 100.01, 'Photos', 1, :status, :payment, '2026-12-01')",
                ), {"id": task_id, "status": status, "payment": payment})

        command.upgrade(config, "head")
        with engine.connect() as connection:
            statuses = dict(connection.execute(text("SELECT id, payment_status FROM tasks")).all())
            entries = connection.execute(text(
                "SELECT task_id, milestone, amount_minor FROM payment_entries ORDER BY task_id, amount_minor DESC",
            )).all()
        assert statuses == {
            "t-open": "NOT_FUNDED", "t-held": "FIRST_HALF_RELEASED",
            "t-done": "FULLY_RELEASED", "t-void": "NOT_FUNDED",
        }
        assert [tuple(row) for row in entries] == [
            ("t-done", "FULL_CHARGE", 10001), ("t-done", "SECOND_HALF", 5001), ("t-done", "FIRST_HALF", 5000),
            ("t-held", "FULL_CHARGE", 10001), ("t-held", "FIRST_HALF", 5000),
        ]

        command.downgrade(config, "0004_private_evidence")
        with engine.connect() as connection:
            statuses = dict(connection.execute(text("SELECT id, payment_simulation_status FROM tasks")).all())
        assert statuses == {
            "t-open": "NOT_HELD", "t-held": "HELD_SIMULATED",
            "t-done": "RELEASED_SIMULATED", "t-void": "NOT_HELD",
        }
    finally:
        engine.dispose()
