"""PIL-3 application ownership, selection, cancellation and PostgreSQL races."""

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
from app.tasks.model import tasks
from .test_identity import client, database, migrate_database, register as register_account


API = "/api/v1"
MISSING_ID = "0" * 32
VALID_TASK = {
    "title": "Permitted exterior photos",
    "description": "Photograph the vehicle exterior with the owner's permission.",
    "city": "Ankara",
    "category": "VEHICLE_PHOTO_CHECK",
    "budgetKurus": 10501,
    "requiredEvidence": "Front and rear photos",
    "permissionConfirmed": True,
    "privateInstructions": "Meet in the north entrance",
}


def register(client, group, role="CREATE", city="Ankara"):
    profile, headers = register_account(
        client, f"{group}-{uuid4().hex}@example.com", activeRole=role, operatingCity=city,
    )
    client.cookies.clear()
    return profile["id"], headers


def post_task(client, headers, **fields):
    response = client.post(f"{API}/tasks", headers=headers, json={**VALID_TASK, **fields})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def assert_problem(response, status, code=None):
    assert response.status_code == status, response.text
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["status"] == status
    if code is not None:
        assert response.json()["code"] == code


def test_application_privacy_and_assignment(client, database):
    _, owner = register(client, "owner")
    worker_id, worker = register(client, "worker", "TAKE", "İzmir")
    _, other = register(client, "other", "TAKE")
    _, nonowner = register(client, "nonowner")
    task_id = post_task(client, owner)
    path = f"{API}/tasks/{task_id}"
    apply = f"{path}/applications"
    mine = f"{API}/me/applications"
    assert_problem(client.post(apply, json={"version": 1}), 401)
    assert_problem(client.post(apply, headers=owner, json={"version": 1}), 403)
    for invalid in ({"version": 1, "note": "a" * 501}, {}, {"version": True}):
        assert_problem(client.post(apply, headers=worker, json=invalid), 400)
    assert_problem(client.post(apply, headers=worker, json={"version": 2}), 409)
    with database.connect() as db:
        assert db.execute(select(task_applications)).all() == []

    application = client.post(apply, headers=worker, json={"version": 1, "note": "Available", "workerId": "fake"}).json()
    assert application["workerId"] == worker_id
    assert application["status"] == "PENDING"
    assert application["task"]["privateInstructions"] is None
    assert client.get(mine, headers=worker).json() == [application]
    assert client.get(mine, headers=other).json() == []
    assert client.get(path, headers=worker).json()["applicationStatus"] == "PENDING"
    assert client.get(path, headers=owner).json()["applicationCount"] == 1
    assert_problem(client.post(apply, headers=worker, json={"version": 1}), 409, "APPLICATION_ALREADY_EXISTS")
    assert client.post(apply, headers=other, json={"version": 1}).status_code == 201
    assert_problem(client.get(apply, headers=worker), 403)
    assert_problem(client.get(apply, headers=nonowner), 403, "FORBIDDEN")
    assert_problem(client.get(f"{path}/history", headers=worker), 403)
    applicants = client.get(apply, headers=owner).json()
    assert len(applicants) == 2
    assert applicants[0]["workerName"] == "Ada Kaya"
    assert applicants[0]["task"] is None and "email" not in applicants[0]
    selection = {"applicationId": application["id"]}
    assert_problem(client.post(f"{path}/assignment", headers=other, json=selection), 403)
    assert_problem(client.post(f"{path}/assignment", headers=nonowner, json=selection), 403, "FORBIDDEN")
    unrelated = post_task(client, owner)
    assert_problem(client.post(f"{API}/tasks/{unrelated}/assignment", headers=owner, json=selection), 404)
    assert client.get(path, headers=owner).json()["status"] == "OPEN"

    assigned = client.post(f"{path}/assignment", headers=owner, json=selection)
    assert assigned.json()["assignedWorkerId"] == worker_id
    assert_problem(client.post(f"{path}/assignment", headers=owner, json=selection), 409)
    assert_problem(client.post(f"{apply}/{application['id']}/withdraw", headers=worker), 409)
    accepted = client.get(mine, headers=worker).json()[0]
    rejected = client.get(mine, headers=other).json()[0]
    assert (accepted["status"], rejected["status"]) == ("ACCEPTED", "REJECTED")
    assert accepted["task"]["privateInstructions"] is None
    assert rejected["task"]["assignedWorkerId"] is None and rejected["task"]["privateInstructions"] is None
    assert_problem(client.get(path, headers=other), 403)
    assert_problem(client.get(f"{path}/history", headers=other), 403)
    assert client.get(path, headers=worker).json()["privateInstructions"] == VALID_TASK["privateInstructions"]
    assert client.get(f"{API}/tasks?scope=assigned", headers=worker).json()[0]["privateInstructions"] is None
    assert client.get(f"{API}/tasks?scope=assigned", headers=other).json() == []
    assert client.get(f"{API}/tasks?scope=discover&status=ASSIGNED", headers=other).json() == []

    reason = {"reason": "Venue closed"}
    assert_problem(client.post(f"{path}/cancel", headers=worker, json=reason), 403)
    assert_problem(client.post(f"{path}/cancel", headers=nonowner, json=reason), 403, "FORBIDDEN")
    cancelled = client.post(f"{path}/cancel", headers=owner, json=reason).json()
    assert cancelled["status"] == "CANCELLED" and cancelled["privateInstructions"] is None
    assert_problem(client.post(f"{path}/cancel", headers=owner, json=reason), 409)
    assert client.get(mine, headers=worker).json()[0]["status"] == "CANCELLED"
    assert client.get(mine, headers=other).json()[0]["status"] == "REJECTED"
    assert client.get(path, headers=worker).json()["cancellationReason"] == reason["reason"]
    events = client.get(f"{path}/history", headers=worker).json()
    assert [event["action"] for event in events] == ["CREATED", "ASSIGNED", "CANCELLED"]
    assert all(set(event) <= {"id", "taskId", "actorId", "action", "occurredAt"} for event in events)


def test_withdrawal_is_owned_final_and_preserves_original_task(client):
    _, owner = register(client, "owner")
    _, worker = register(client, "worker", "TAKE")
    _, stranger = register(client, "stranger", "TAKE")
    path = f"{API}/tasks/{post_task(client, owner)}"
    apply = f"{path}/applications"
    app_id = client.post(apply, headers=worker, json={"version": 1}).json()["id"]
    withdraw = f"{apply}/{app_id}/withdraw"
    assert_problem(client.post(withdraw, headers=owner), 403)
    assert_problem(client.post(withdraw, headers=stranger), 403, "FORBIDDEN")
    assert client.post(withdraw, headers=worker).json()["status"] == "WITHDRAWN"
    assert_problem(client.post(withdraw, headers=worker), 409)
    assert_problem(client.post(apply, headers=worker, json={"version": 1}), 409)
    assert_problem(client.post(f"{path}/assignment", headers=owner, json={"applicationId": app_id}), 409)
    assert_problem(client.delete(path + "?version=1", headers=owner), 409)
    assert_problem(client.patch(path, headers=owner, json={**VALID_TASK, "version": 1}), 409)
    assert client.post(f"{path}/cancel", headers=owner, json={"reason": "Closed"}).status_code == 200
    assert client.get(f"{API}/me/applications", headers=worker).json()[0]["status"] == "WITHDRAWN"


def race(client, path, headers, bodies):
    ready = Barrier(2, timeout=10)

    def submit(body):
        ready.wait()
        return client.post(path, headers=headers, json=body)

    with ThreadPoolExecutor(max_workers=2) as executor:
        return sorted(executor.map(submit, bodies), key=lambda response: response.status_code)


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_postgresql_serializes_edit_apply_and_assignment(monkeypatch):
    url = os.environ["BOOTSTRAP_TEST_DATABASE_URL"]
    migrate_database(url, monkeypatch)
    engine = create_database_engine(url)
    account_ids = []
    task_id = None
    try:
        assert engine.dialect.name == "postgresql"
        with TestClient(create_app(engine), base_url="https://testserver") as http:
            owner_id, owner = register(http, "race-owner")
            account_ids.append(owner_id)
            first_id, first = register(http, "race-first", "TAKE")
            account_ids.append(first_id)
            second_id, second = register(http, "race-second", "TAKE")
            account_ids.append(second_id)
            task_id = post_task(http, owner)
            path = f"{API}/tasks/{task_id}"
            ready = Barrier(2, timeout=10)

            def edit(price):
                ready.wait()
                return http.patch(path, headers=owner, json={**VALID_TASK, "version": 1, "budgetKurus": price})

            with ThreadPoolExecutor(max_workers=2) as pool:
                assert sorted(r.status_code for r in pool.map(edit, [200, 300])) == [200, 409]

            apply = f"{path}/applications"
            created, duplicate = race(http, apply, first, [{"version": 2}, {"version": 2}])
            assert created.status_code == 201, created.text
            assert_problem(duplicate, 409, "APPLICATION_ALREADY_EXISTS")
            other = http.post(apply, headers=second, json={"version": 2})
            assigned, rejected = race(
                http, f"{path}/assignment", owner, [{"applicationId": r.json()["id"]} for r in (created, other)],
            )
            assert assigned.status_code == 200, assigned.text
            assert_problem(rejected, 409, "TASK_NOT_OPEN")
            statuses = [row["status"] for row in http.get(apply, headers=owner).json()]
            assert sorted(statuses) == ["ACCEPTED", "REJECTED"]
    finally:
        with engine.begin() as connection:
            if task_id:
                connection.execute(delete(task_applications).where(task_applications.c.task_id == task_id))
                connection.execute(delete(tasks).where(tasks.c.id == task_id))
            connection.execute(delete(accounts).where(accounts.c.id.in_(account_ids)))
        engine.dispose()
