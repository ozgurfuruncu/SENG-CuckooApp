import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.applications.model import task_applications
from app.foundation.database import create_database_engine
from app.identity.account import accounts
from app.main import create_app
from app.payments.ledger import payment_entries
from app.tasks.model import tasks
from .test_identity import client, database, migrate_database


API = "/api/v1"
PASSWORD = "application-test-password"
MISSING_ID = "0" * 32


def register(client, group, role, city=None):
    email = f"{group}-{uuid4().hex}@example.com"
    credentials = {"email": email, "password": PASSWORD}
    registered = client.post(f"{API}/auth/register", json={
        **credentials, "role": role, "operatingCity": city,
    })
    assert registered.status_code == 201, registered.text
    login = client.post(f"{API}/auth/login", json=credentials)
    assert login.status_code == 200, login.text
    return registered.json()["id"], {"Authorization": f"Bearer {login.json()['accessToken']}"}


def post_task(client, headers):
    response = client.post(f"{API}/tasks", headers=headers, json={
        "title": "Permitted exterior photos",
        "description": "Photograph the vehicle exterior with the owner's permission.",
        "city": "Ankara",
        "category": "VEHICLE_PHOTO_CHECK",
        "proposedCompensation": 0,
        "requiredEvidence": "Front and rear photos",
        "permissionConfirmed": True,
    })
    assert response.status_code == 201, response.text
    return response.json()["id"]


def assert_problem(response, status, code=None):
    assert response.status_code == status, response.text
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["status"] == status
    if code is not None:
        assert response.json()["code"] == code


def test_application_identity_and_city_are_resolved_on_the_server(client, database):
    _, employer = register(client, "employer", "EMPLOYER")
    worker_id, worker = register(client, "worker", "TASK_TAKER", "Izmir")
    _, no_city = register(client, "cityless", "TASK_TAKER", "Ankara")
    cleared = client.patch(f"{API}/me", headers=no_city, json={"operatingCity": None})
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["operatingCity"] is None
    task_id = post_task(client, employer)
    path = f"{API}/tasks/{task_id}/applications"

    assert_problem(client.post(path, json={}), 401)
    assert_problem(client.post(path, headers=employer, json={}), 403)
    assert_problem(client.post(path, headers=no_city, json={}), 400, "OPERATING_CITY_REQUIRED")
    assert_problem(client.post(path, headers=worker, json={"note": None}), 400)
    assert_problem(client.post(path, headers=worker, json={"note": "a" * 501}), 400)
    assert_problem(client.post(f"{API}/tasks/{MISSING_ID}/applications", headers=worker, json={}), 404)
    with database.connect() as connection:
        assert connection.execute(select(task_applications)).all() == []

    response = client.post(path, headers=worker, json={"note": "Available today", "workerId": "ignored"})
    assert response.status_code == 201, response.text
    application = response.json()
    assert application["workerId"] == worker_id
    assert application["taskId"] == task_id
    assert_problem(client.post(path, headers=worker, json={"note": "Replacement"}), 409, "APPLICATION_ALREADY_EXISTS")
    with database.connect() as connection:
        row = connection.execute(select(task_applications)).one()
    assert (row.id, row.task_id, row.worker_id, row.note) == (application["id"], task_id, worker_id, "Available today")
    assert client.get(path, headers=employer).json() == [application]


def test_assignment_and_funding_are_owner_only_and_reject_invalid_state_without_writes(client, database):
    _, owner = register(client, "owner", "EMPLOYER")
    _, unrelated = register(client, "unrelated", "EMPLOYER")
    worker_id, worker = register(client, "worker", "TASK_TAKER", "Ankara")
    _, other_worker = register(client, "other-worker", "TASK_TAKER", "Ankara")
    task_id, second_task = (post_task(client, owner) for _ in range(2))
    path = f"{API}/tasks/{task_id}"
    fund = f"{path}/payment"
    application = client.post(f"{path}/applications", headers=worker, json={})
    assert application.status_code == 201, application.text
    application_id = application.json()["id"]

    assert_problem(client.get(f"{path}/applications", headers=worker), 403)
    assert_problem(client.get(f"{path}/applications", headers=unrelated), 403)
    selection = {"applicationId": application_id}
    assert_problem(client.post(f"{path}/assignment", headers=worker, json=selection), 403)
    assert_problem(client.post(f"{path}/assignment", headers=unrelated, json=selection), 403)
    assert_problem(client.post(f"{path}/assignment", headers=owner, json={}), 400)
    assert_problem(client.post(f"{API}/tasks/{second_task}/assignment", headers=owner, json=selection), 404, "APPLICATION_NOT_FOUND")
    assert_problem(client.post(fund, headers=owner), 409, "PAYMENT_FUNDING_CONFLICT")
    with database.connect() as connection:
        row = connection.execute(select(tasks).where(tasks.c.id == task_id)).one()
    assert (row.status, row.assigned_worker_id, row.payment_status) == ("OPEN", None, "NOT_FUNDED")

    assignment = client.post(f"{path}/assignment", headers=owner, json=selection)
    assert assignment.status_code == 200, assignment.text
    assert (assignment.json()["status"], assignment.json()["assignedWorkerId"]) == ("ASSIGNED", worker_id)
    assert_problem(client.post(f"{path}/assignment", headers=owner, json=selection), 409)
    assert_problem(client.post(f"{path}/applications", headers=other_worker, json={}), 409)
    assert_problem(client.post(fund, headers=worker), 403)
    assert_problem(client.post(fund, headers=unrelated), 403)
    assert_problem(client.post(f"{API}/tasks/{MISSING_ID}/payment", headers=owner), 404)
    funded = client.post(fund, headers=owner)
    assert funded.status_code == 200, funded.text
    assert funded.json() == {
        "taskId": task_id, "status": "FIRST_HALF_RELEASED", "provider": "SIMULATED",
        "totalAmount": 0.0, "releasedToTaker": 0.0, "heldAmount": 0.0, "refundedToEmployer": 0.0,
        "disclaimer": "No real money is moved.",
    }
    assert_problem(client.post(fund, headers=owner), 409, "PAYMENT_FUNDING_CONFLICT")
    with database.connect() as connection:
        row = connection.execute(select(tasks).where(tasks.c.id == task_id)).one()
        applications = connection.execute(select(task_applications.c.id)).scalars().all()
    assert (row.status, row.assigned_worker_id, row.payment_status) == ("ASSIGNED", worker_id, "FIRST_HALF_RELEASED")
    assert applications == [application_id]


def race(client, path, headers, bodies):
    ready = Barrier(2, timeout=10)

    def submit(body):
        ready.wait()
        return client.post(path, headers=headers, json=body)

    with ThreadPoolExecutor(max_workers=2) as executor:
        return sorted(executor.map(submit, bodies), key=lambda response: response.status_code)


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_postgresql_races_persist_one_application_assignment_and_funding(monkeypatch):
    url = os.environ["BOOTSTRAP_TEST_DATABASE_URL"]
    migrate_database(url, monkeypatch)
    engine = create_database_engine(url)
    account_ids = []
    task_id = None
    try:
        assert engine.dialect.name == "postgresql"
        with TestClient(create_app(engine)) as client:
            owner_id, owner = register(client, "race-owner", "EMPLOYER")
            account_ids.append(owner_id)
            first_id, first = register(client, "race-first", "TASK_TAKER", "Ankara")
            account_ids.append(first_id)
            second_id, second = register(client, "race-second", "TASK_TAKER", "Ankara")
            account_ids.append(second_id)
            task_id = post_task(client, owner)
            path = f"{API}/tasks/{task_id}"
            application_path = f"{path}/applications"
            created, duplicate = race(client, application_path, first, [{"note": "first"}, {"note": "second"}])
            assert created.status_code == 201, created.text
            assert_problem(duplicate, 409, "APPLICATION_ALREADY_EXISTS")
            second_application = client.post(application_path, headers=second, json={})
            assert second_application.status_code == 201, second_application.text
            applications = [created.json(), second_application.json()]

            assigned, rejected = race(
                client, f"{path}/assignment", owner, [{"applicationId": row["id"]} for row in applications],
            )
            assert assigned.status_code == 200, assigned.text
            assert_problem(rejected, 409, "TASK_NOT_OPEN")
            held, repeat = race(client, f"{path}/payment", owner, [None, None])
            assert held.status_code == 200, held.text
            assert_problem(repeat, 409, "PAYMENT_FUNDING_CONFLICT")

        with engine.connect() as connection:
            row = connection.execute(select(tasks).where(tasks.c.id == task_id)).one()
            rows = connection.execute(select(task_applications).where(task_applications.c.task_id == task_id)).all()
        assert (row.status, row.assigned_worker_id, row.payment_status) == (
            "ASSIGNED", assigned.json()["assignedWorkerId"], "FIRST_HALF_RELEASED",
        )
        assert {(row.id, row.worker_id, row.note) for row in rows} == {
            (app["id"], app["workerId"], app["note"]) for app in applications
        }
    finally:
        try:
            with engine.begin() as connection:
                if task_id is not None:
                    connection.execute(delete(payment_entries).where(payment_entries.c.task_id == task_id))
                    connection.execute(delete(task_applications).where(task_applications.c.task_id == task_id))
                    connection.execute(delete(tasks).where(tasks.c.id == task_id))
                if account_ids:
                    connection.execute(delete(accounts).where(accounts.c.id.in_(account_ids)))
        finally:
            engine.dispose()
