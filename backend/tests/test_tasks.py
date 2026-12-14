import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select

from app.foundation.database import create_database_engine
from app.identity.account import accounts
from app.main import create_app
from app.tasks.model import tasks
from tests.test_identity import assert_problem, client, database, migrate_database, signup


TASKS = "/api/v1/tasks"
VALID_TASK = {
    "title": "Permitted exterior photos",
    "description": "Photograph the vehicle exterior with the owner's permission.",
    "city": "Ankara",
    "category": "VEHICLE_PHOTO_CHECK",
    "proposedCompensation": 0,
    "requiredEvidence": "Exterior images and condition notes.",
    "permissionConfirmed": True,
}


def login_as(client, email, role, **fields):
    account = signup(email, role, **fields)
    registered = client.post("/api/v1/auth/register", json=account)
    assert registered.status_code == 201, registered.text
    login = client.post("/api/v1/auth/login", json={key: account[key] for key in ("email", "password")})
    assert login.status_code == 200, login.text
    return registered.json()["id"], {"Authorization": "Bearer " + login.json()["accessToken"]}


def test_task_uses_server_owned_fields_and_filters_visibility(client):
    owner, employer = login_as(client, "owner@example.com", "EMPLOYER")
    _, other_employer = login_as(client, "other@example.com", "EMPLOYER")
    _, worker = login_as(client, "taker@example.com", "TASK_TAKER", operatingCity="Ankara")
    response = client.post(TASKS, headers=employer, json={
        **VALID_TASK, "city": " Ankara ", "employerId": "wrong", "status": "COMPLETED",
        "assignedWorkerId": "wrong", "paymentSimulationStatus": "RELEASED_SIMULATED",
        "requestedBy": "2026-12-14T13:00:00+03:00",
    })
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["employerId"] == owner
    assert created["assignedWorkerId"] is None
    assert created["status"] == "OPEN"
    assert created["paymentSimulationStatus"] == "NOT_HELD"
    assert created["requestedBy"] == "2026-12-14T10:00:00Z"
    assert created["city"] == "Ankara"
    assert client.get(TASKS, headers=other_employer).json() == []
    assert client.get(TASKS, headers=worker, params={"city": " ankara ", "status": "OPEN"}).json() == [created]
    assert client.get(TASKS, headers=worker, params={"city": "Istanbul", "status": "OPEN"}).json() == []
    assert client.get(TASKS, headers=worker, params={"city": "Ankara", "status": "ASSIGNED"}).json() == []
    assert_problem(client.get(TASKS, headers=worker, params={"status": "draft"}), 400, "INVALID_INPUT")
    path = f"{TASKS}/{created['id']}"
    assert client.get(path, headers=worker).json() == created
    assert_problem(client.get(path, headers=other_employer), 403, "FORBIDDEN")
    assert_problem(client.get(f"{TASKS}/missing", headers=employer), 404, "TASK_NOT_FOUND")


@pytest.mark.parametrize("patch", [
    {"title": " " * 5}, {"description": " " * 20}, {"city": "  "}, {"requiredEvidence": " "},
    {"proposedCompensation": -1}, {"permissionConfirmed": False}, {"permissionConfirmed": 1},
    {"category": "MECHANICAL_INSPECTION"}, {"requestedBy": "2026-12-14T13:00+03:00"},
])
def test_invalid_creation_has_no_side_effects(client, database, patch):
    _, employer = login_as(client, "owner@example.com", "EMPLOYER")
    assert_problem(client.post(TASKS, headers=employer, json={**VALID_TASK, **patch}), 400, "INVALID_INPUT")
    with database.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(tasks)) == 0


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_task_taker_create_denial_writes_no_task_or_application(monkeypatch):
    from app.applications.model import task_applications

    url = os.environ["BOOTSTRAP_TEST_DATABASE_URL"]
    migrate_database(url, monkeypatch)
    engine = create_database_engine(url)
    email = f"us03-taker-{uuid4().hex}@example.com"
    try:
        with TestClient(create_app(engine)) as http:
            _, auth = login_as(http, email, "TASK_TAKER", operatingCity="Ankara")
            count_tasks = select(func.count()).select_from(tasks)
            count_applications = select(func.count()).select_from(task_applications)
            with engine.connect() as connection:
                before = (connection.scalar(count_tasks), connection.scalar(count_applications))
            assert_problem(http.post(TASKS, json=VALID_TASK, headers=auth), 403, "FORBIDDEN")
            with engine.connect() as connection:
                assert (connection.scalar(count_tasks), connection.scalar(count_applications)) == before
    finally:
        with engine.begin() as connection:
            connection.execute(delete(accounts).where(accounts.c.email == email))
        engine.dispose()
