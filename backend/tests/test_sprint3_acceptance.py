"""Acceptance checks for a running Sprint 3 API backed by disposable PostgreSQL."""

import base64
import os
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import httpx
import pytest
import yaml
from jsonschema import Draft202012Validator
from PIL import Image


CONTRACT_PATH = Path(__file__).resolve().parents[2] / "api" / "openapi.yaml"
CONTRACT = yaml.safe_load(CONTRACT_PATH.read_text(encoding="utf-8"))
PASSWORD = "Sprint3-local-QA!"
# Synthetic 1×1 PNG. The fixture contains no vehicle or personal information.
PHOTO = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNQMnYBAAEUAJrDMPi0AAAAAElFTkSuQmCC"
)


@pytest.fixture()
def api():
    base_url = os.environ.get("CUCKOO_MVP_API_URL")
    if not base_url:
        pytest.skip("Set CUCKOO_MVP_API_URL to an isolated Sprint 3 API backed by PostgreSQL")
    with httpx.Client(base_url=base_url, timeout=10, trust_env=False) as client:
        yield client


def check_response(response, status, schema):
    assert response.status_code == status, (
        f"{response.request.method} {response.request.url.path}: "
        f"expected HTTP {status}, got {response.status_code}"
    )
    content_type = "application/problem+json" if status >= 400 else "application/json"
    assert response.headers["content-type"].split(";", 1)[0] == content_type
    body = response.json()
    validator = Draft202012Validator({
        "components": CONTRACT["components"],
        "$ref": f"#/components/schemas/{schema}",
    }, format_checker=Draft202012Validator.FORMAT_CHECKER)
    validator.validate(body)
    if status >= 400:
        assert body["status"] == status
    return body


def check_problem(response, status):
    return check_response(response, status, "Problem")


def signup_data(role="EMPLOYER", **fields):
    return {"email": f"cuckoo-qa-{uuid4().hex}@example.com", "password": PASSWORD, "role": role, **fields}


def sign_in(api, credentials):
    response = api.post("auth/login", json={key: credentials[key] for key in ("email", "password")})
    token = check_response(response, 200, "AccessToken")["accessToken"]
    assert token
    return {"Authorization": f"Bearer {token}"}


def register(api, role, **fields):
    data = signup_data(role, **fields)
    profile = check_response(api.post("auth/register", json=data), 201, "Profile")
    return profile, sign_in(api, data)


def simultaneous_posts(api, path, payloads, headers=None):
    ready = Barrier(len(payloads), timeout=10)

    def post(payload):
        ready.wait()
        return api.post(path, json=payload, headers=headers)

    with ThreadPoolExecutor(max_workers=len(payloads)) as executor:
        return list(executor.map(post, payloads))


def test_us01_both_roles_sign_in_and_read_their_own_profiles(api):
    employer, employer_auth = register(api, "EMPLOYER")
    taker, taker_auth = register(api, "TASK_TAKER", operatingCity="Ankara")

    assert employer["id"] != taker["id"]
    for expected, role, auth in [(employer, "EMPLOYER", employer_auth), (taker, "TASK_TAKER", taker_auth)]:
        current = check_response(api.get("me", headers=auth), 200, "Profile")
        for profile in (expected, current):
            assert profile["id"] == expected["id"]
            assert profile["role"] == role
            assert profile["selfDeclared"] is True
            assert {"password", "passwordHash", "password_hash", "accessToken"}.isdisjoint(profile)
    assert taker["operatingCity"] == "Ankara"
    assert employer["operatingCity"] is None
    assert check_response(api.get("me", headers=taker_auth), 200, "Profile")["operatingCity"] == "Ankara"


@pytest.mark.parametrize(
    "city_fields",
    [{}, {"operatingCity": None}, {"operatingCity": ""}, {"operatingCity": " \t "}],
    ids=["omitted", "null", "empty", "blank"],
)
def test_d9_task_taker_signup_requires_city_without_reserving_email(api, city_fields):
    data = signup_data("TASK_TAKER")
    rejected = check_problem(api.post("auth/register", json={**data, **city_fields}), 400)
    assert rejected["code"] == "INVALID_INPUT"
    registered = check_response(
        api.post("auth/register", json={**data, "operatingCity": "  İzmir  "}), 201, "Profile",
    )
    assert registered["operatingCity"] == "İzmir"


@pytest.mark.parametrize("field,invalid", [
    ("email", "not-an-email"), ("password", "short"), ("role", "ADMIN"), ("operatingCity", "A"),
])
def test_us01_invalid_signup_does_not_reserve_the_email(api, field, invalid):
    data = signup_data()
    check_problem(api.post("auth/register", json={**data, field: invalid}), 400)
    check_response(api.post("auth/register", json=data), 201, "Profile")


def test_us01_same_email_registrations_return_one_success_and_one_conflict(api):
    data = signup_data()
    results = sorted(simultaneous_posts(api, "auth/register", [data, data]), key=lambda response: response.status_code)
    winner = check_response(results[0], 201, "Profile")
    check_problem(results[1], 409)
    persisted = check_response(api.get("me", headers=sign_in(api, data)), 200, "Profile")
    assert persisted["id"] == winner["id"]


def test_us01_invalid_credentials_and_malformed_login_have_distinct_responses(api):
    data = signup_data()
    check_response(api.post("auth/register", json=data), 201, "Profile")
    check_problem(api.post("auth/login", json={"email": data["email"], "password": "Wrong-password!"}), 401)
    check_problem(api.post("auth/login", json={"email": data["email"]}), 400)


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer invalid-token"}])
def test_us01_unauthenticated_profile_read_returns_401(api, headers):
    check_problem(api.get("me", headers=headers), 401)


def task_data():
    return {
        "title": f"QA vehicle photo check {uuid4().hex}",
        "description": "Use a synthetic exterior photograph for the Sprint 3 test task.",
        "city": "Ankara",
        "category": "VEHICLE_PHOTO_CHECK",
        "proposedCompensation": 0,
        "requiredEvidence": "Exterior photograph and visible condition notes.",
        "permissionConfirmed": True,
    }


def test_us03_rejected_task_creation_is_absent_from_discovery(api):
    _, employer_auth = register(api, "EMPLOYER")
    _, taker_auth = register(api, "TASK_TAKER", operatingCity="Ankara")
    task = task_data()
    check_problem(api.post("tasks", json=task), 401)
    check_problem(api.post("tasks", json=task, headers=taker_auth), 403)
    check_problem(api.post("tasks", json={**task, "permissionConfirmed": False}, headers=employer_auth), 400)
    tasks = api.get("tasks", params={"status": "OPEN", "city": task["city"]}, headers=taker_auth)
    assert tasks.status_code == 200
    assert all(item["title"] != task["title"] for item in tasks.json())


def upload_photo(api, path, auth, notes):
    return api.post(
        path, headers=auth, data={"notes": notes, "permissionConfirmed": "true"},
        files={"photos": ("synthetic.png", PHOTO, "image/png")},
    )


def test_live_api_journey_selects_one_applicant_and_completes_after_revision(api):
    employer, employer_auth = register(api, "EMPLOYER")
    first, first_auth = register(api, "TASK_TAKER", operatingCity="İzmir")
    second, second_auth = register(api, "TASK_TAKER", operatingCity="Ankara")

    # US-02/03/04: profile persistence, employer ownership, and filtered discovery.
    profile_data = {"operatingCity": "Ankara", "occupation": "Photographer", "skills": ["Photography"]}
    check_response(api.patch("me", json=profile_data, headers=first_auth), 200, "Profile")
    profile = check_response(api.get("me", headers=first_auth), 200, "Profile")
    assert all(profile[field] == value for field, value in profile_data.items())
    assert profile["id"] == first["id"]
    task = check_response(api.post("tasks", json=task_data(), headers=employer_auth), 201, "Task")
    assert task["employerId"] == employer["id"] and task["status"] == "OPEN"
    listing = api.get("tasks", params={"status": "OPEN", "city": "Ankara", "category": task["category"]}, headers=first_auth)
    assert listing.status_code == 200
    matching = listing.json()
    assert task["id"] in {item["id"] for item in matching}
    assert all(item["status"] == "OPEN" and item["city"] == "Ankara" and item["category"] == task["category"]
               for item in matching)
    path = f"tasks/{task['id']}"

    # US-05/06: simultaneous duplicate applications and simultaneous distinct assignments.
    applications_path = f"{path}/applications"
    duplicates = sorted(simultaneous_posts(api, applications_path, [{}, {}], first_auth), key=lambda r: r.status_code)
    first_application = check_response(duplicates[0], 201, "TaskApplication")
    check_problem(duplicates[1], 409)
    second_application = check_response(api.post(applications_path, json={}, headers=second_auth), 201, "TaskApplication")
    applicants = api.get(applications_path, headers=employer_auth)
    assert applicants.status_code == 200
    assert sorted(item["id"] for item in applicants.json()) == sorted([first_application["id"], second_application["id"]])
    assignments = simultaneous_posts(api, f"{path}/assignment", [
        {"applicationId": first_application["id"]}, {"applicationId": second_application["id"]},
    ], employer_auth)
    assert sorted(response.status_code for response in assignments) == [200, 409]
    winner_index = next(index for index, response in enumerate(assignments) if response.status_code == 200)
    winner, winner_auth = [(first, first_auth), (second, second_auth)][winner_index]
    _, losing_auth = [(first, first_auth), (second, second_auth)][1 - winner_index]
    assigned = check_response(assignments[winner_index], 200, "Task")
    check_problem(assignments[1 - winner_index], 409)
    assert assigned["assignedWorkerId"] == winner["id"] and assigned["status"] == "ASSIGNED"
    persisted = check_response(api.get(path, headers=employer_auth), 200, "Task")
    assert persisted["assignedWorkerId"] == winner["id"] and persisted["status"] == "ASSIGNED"

    # US-07/08/13: one simulated hold, no partial evidence for a bad upload, and private metadata.
    evidence_path = f"{path}/evidence"
    review_path = f"{path}/review"
    premature = {"decision": "APPROVE", "evidenceId": uuid4().hex}
    check_problem(api.post(review_path, json=premature, headers=employer_auth), 409)
    check_problem(upload_photo(api, evidence_path, winner_auth, "Front exterior condition recorded."), 409)
    hold_path = f"{path}/payment-simulation/hold"
    held = check_response(api.post(hold_path, headers=employer_auth), 200, "PaymentSimulation")
    assert held["taskId"] == task["id"] and held["status"] == "HELD_SIMULATED"
    check_problem(api.post(hold_path, headers=employer_auth), 409)
    check_problem(upload_photo(api, evidence_path, winner_auth, "short"), 400)
    empty_evidence = api.get(evidence_path, headers=employer_auth)
    assert empty_evidence.status_code == 200 and empty_evidence.json() == []
    first_evidence = check_response(upload_photo(api, evidence_path, winner_auth, "Front exterior condition recorded."), 201, "EvidenceSubmission")
    assert first_evidence["workerId"] == winner["id"] and first_evidence["photoCount"] == 1
    assert first_evidence["revisionReason"] is None
    photo_path = f"{evidence_path}/{first_evidence['id']}/photos/{first_evidence['photos'][0]['id']}"
    check_problem(api.get(evidence_path), 401)
    check_problem(api.get(photo_path), 401)
    check_problem(api.get(photo_path, headers=losing_auth), 403)
    denied = check_problem(api.get(evidence_path, headers=losing_auth), 403)
    assert first_evidence["notes"] not in str(denied)
    assert first_evidence["id"] not in str(denied)
    for participant_auth in (employer_auth, winner_auth):
        visible = api.get(evidence_path, headers=participant_auth)
        assert visible.status_code == 200
        assert first_evidence["id"] in {item["id"] for item in visible.json()}
        photo = api.get(photo_path, headers=participant_auth)
        assert photo.status_code == 200
        assert photo.headers["content-type"] == "image/png"
        assert "no-store" in photo.headers["cache-control"]
        with Image.open(BytesIO(photo.content)) as image:
            assert image.size == (1, 1) and image.convert("RGB").getpixel((0, 0)) == (34, 51, 68)

    # US-09/10: owner requests a revision, the worker resubmits, and completion survives a reread.
    reason = "Please document the rear exterior as well."
    revised = check_response(api.post(review_path, json={
        "decision": "REQUEST_REVISION", "evidenceId": first_evidence["id"], "note": reason,
    }, headers=employer_auth), 200, "Task")
    assert revised["status"] == "REVISION_REQUESTED" and revised["paymentSimulationStatus"] == "HELD_SIMULATED"
    readback = api.get(evidence_path, headers=winner_auth)
    assert readback.status_code == 200
    assert readback.json()[0]["revisionReason"] == reason
    resubmitted = check_response(upload_photo(api, evidence_path, winner_auth, "Rear exterior condition recorded."), 201, "EvidenceSubmission")
    assert resubmitted["id"] != first_evidence["id"]
    mixed_photo_path = f"{evidence_path}/{first_evidence['id']}/photos/{resubmitted['photos'][0]['id']}"
    check_problem(api.get(mixed_photo_path, headers=employer_auth), 404)
    stale_approval = {"decision": "APPROVE", "evidenceId": first_evidence["id"]}
    stale = check_problem(api.post(review_path, json=stale_approval, headers=employer_auth), 409)
    assert stale["code"] == "EVIDENCE_REVIEW_CONFLICT"
    approval = {"decision": "APPROVE", "evidenceId": resubmitted["id"]}
    completed = check_response(api.post(review_path, json=approval, headers=employer_auth), 200, "Task")
    check_problem(api.post(review_path, json=approval, headers=employer_auth), 409)
    persisted = check_response(api.get(path, headers=employer_auth), 200, "Task")
    for result in (completed, persisted):
        assert result["status"] == "COMPLETED" and result["paymentSimulationStatus"] == "RELEASED_SIMULATED"
