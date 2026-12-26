"""Acceptance checks for a running invitation-only pilot API backed by disposable PostgreSQL."""

import base64
import os
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from threading import Barrier
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
import pytest
import yaml
from jsonschema import Draft202012Validator
from PIL import Image

from app.foundation.database import create_database_engine
from app.identity.cli import issue_token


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
        pytest.skip("Set CUCKOO_MVP_API_URL and CUCKOO_ACCEPTANCE_DATABASE_URL for an isolated pilot API")
    target = urlsplit(base_url)
    origin = f"{target.scheme}://{target.netloc}"
    with httpx.Client(base_url=base_url, headers={"Origin": origin}, timeout=10, trust_env=False) as client:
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


def signup_data(role="CREATE", **fields):
    email = f"cuckoo-qa-{uuid4().hex}@example.com"
    engine = create_database_engine(os.environ["CUCKOO_ACCEPTANCE_DATABASE_URL"])
    try:
        invite = issue_token(engine, email)
    finally:
        engine.dispose()
    return {
        "email": email, "password": PASSWORD, "invitationToken": invite, "activeRole": role,
        "firstName": "Ada", "lastName": "Kaya", "operatingCity": "Ankara", **fields,
    }


def register(api, role, **fields):
    response = api.post("auth/register", json=signup_data(role, **fields))
    session = check_response(response, 201, "Session")
    assert session["activeRole"] == role
    assert session["registeredRoles"] == [role]
    api.cookies.clear()
    return session["profile"], {
        "Cookie": response.headers["set-cookie"].split(";", 1)[0],
        "X-CSRF-Token": session["csrfToken"],
    }


def simultaneous_posts(api, path, payloads, headers=None):
    ready = Barrier(len(payloads), timeout=10)

    def post(payload):
        ready.wait()
        return api.post(path, json=payload, headers=headers)

    with ThreadPoolExecutor(max_workers=len(payloads)) as executor:
        return list(executor.map(post, payloads))


def test_cookie_authentication_needs_csrf_and_logout_revokes_server_session(api):
    check_problem(api.get("me"), 401)
    check_problem(api.get("me", headers={"Authorization": "Bearer retired-token"}), 401)
    body = signup_data()
    session = check_response(api.post("auth/register", json=body), 201, "Session")
    check_problem(api.post("auth/register", json=body), 403)
    assert check_response(api.get("me"), 200, "Profile") == session["profile"]
    check_problem(api.patch("me", json={"operatingCity": "Bursa"}), 403)
    headers = {"X-CSRF-Token": session["csrfToken"]}
    assert api.post("auth/refresh", headers=headers).status_code == 204
    old = api.cookies.get("cuckoo") or api.cookies.get("__Host-cuckoo")
    check_problem(api.post("auth/role", json={"activeRole": "TAKE"}), 403)
    check_problem(api.post("auth/role", json={"activeRole": "BOTH"}, headers=headers), 400)
    denied = check_problem(api.post("auth/role", json={"activeRole": "TAKE"}, headers=headers), 403)
    assert denied["code"] == "ROLE_NOT_REGISTERED"
    assert api.get("auth/session").json() == session
    extra = {"activeRole": "TAKE", "description": "I photograph products."}
    check_problem(api.post("auth/profiles", json=extra), 403)
    blocked = check_problem(api.post("auth/profiles", json=extra, headers=headers), 409)
    assert blocked["code"] == "PROFILE_INCOMPLETE"
    creator = check_response(api.patch("me", json={"description": "I run a shop."}, headers=headers), 200, "Profile")
    added = check_response(api.post("auth/profiles", json=extra, headers=headers), 201, "Session")
    assert added["registeredRoles"] == ["CREATE", "TAKE"] and added["activeRole"] == "TAKE"
    assert added["profile"]["id"] == session["profile"]["id"]
    assert added["profile"]["operatingCity"] == creator["operatingCity"]
    assert added["profile"]["firstName"] == creator["firstName"]
    assert added["profile"]["description"] == extra["description"]
    assert added["csrfToken"] != session["csrfToken"]
    check_problem(api.get("auth/session", headers={"Cookie": f"cuckoo={old}; __Host-cuckoo={old}"}), 401)
    check_problem(api.post("auth/logout", headers=headers), 403)
    headers = {"X-CSRF-Token": added["csrfToken"]}
    duplicate = check_problem(api.post("auth/profiles", json=extra, headers=headers), 409)
    assert duplicate["code"] == "ROLE_ALREADY_REGISTERED"
    switched = check_response(api.post("auth/role", json={"activeRole": "CREATE"}, headers=headers), 200, "Session")
    assert switched["profile"] == creator and switched["activeRole"] == "CREATE"
    assert switched["csrfToken"] != added["csrfToken"]
    check_problem(api.post("auth/logout", headers=headers), 403)
    headers = {"X-CSRF-Token": switched["csrfToken"]}
    cookie = api.cookies.get("cuckoo") or api.cookies.get("__Host-cuckoo")
    assert api.post("auth/logout", headers=headers).status_code == 204
    check_problem(api.get("auth/session", headers={"Cookie": f"cuckoo={cookie}; __Host-cuckoo={cookie}"}), 401)
    credentials = {"email": body["email"], "password": body["password"]}
    check_problem(api.post("auth/login", json=credentials), 400)
    credentials["activeRole"] = "TAKE"
    check_problem(api.post("auth/login", json={"email": body["email"], "activeRole": "TAKE"}), 400)
    check_problem(api.post("auth/login", json={**credentials, "password": "unrelated"}), 401)
    credentials["email"] = credentials["email"].upper()
    signed_in = check_response(api.post("auth/login", json=credentials), 200, "Session")
    assert signed_in["activeRole"] == "TAKE"
    assert signed_in["profile"] == added["profile"] and signed_in["csrfToken"] != added["csrfToken"]


@pytest.mark.parametrize("role", ["CREATE", "TAKE"])
def test_registration_rejects_invalid_fields_without_consuming_invitation(api, role):
    body = signup_data(role)
    check_problem(api.post("auth/register", json={k: v for k, v in body.items() if k != "activeRole"}), 400)
    for patch in (
        {"activeRole": "BOTH"}, {"activeRole": None},
        {"operatingCity": None}, {"operatingCity": "  "}, {"operatingCity": "London"},
        {"email": "not-an-email"}, {"password": "short"}, {"preference": "ADMIN"}, {"firstName": ""},
    ):
        check_problem(api.post("auth/register", json={**body, **patch}), 400)
    registered = check_response(api.post("auth/register", json=body), 201, "Session")
    assert registered["activeRole"] == role and registered["profile"]["preference"] == "BOTH"
    assert registered["registeredRoles"] == [role]


def test_simultaneous_registration_consumes_invitation_once(api):
    body = signup_data()
    results = simultaneous_posts(api, "auth/register", [body, body])
    assert sorted(r.status_code for r in results) == [201, 403]


def task_data():
    return {
        "title": f"QA vehicle photo check {uuid4().hex}",
        "description": "Use a synthetic exterior photograph for the pilot test task.",
        "city": "Ankara",
        "category": "VEHICLE_PHOTO_CHECK",
        "budgetKurus": 45001,
        "privateInstructions": "Meet at the blue gate.",
        "requiredEvidence": "Exterior photograph and visible condition notes.",
        "permissionConfirmed": True,
    }


def test_us03_rejected_task_creation_is_absent_from_discovery(api):
    _, employer_auth = register(api, "CREATE")
    _, taker_auth = register(api, "TAKE", operatingCity="Ankara")
    task = task_data()
    check_problem(api.post("tasks", json=task), 401)
    check_problem(api.post("tasks", json=task, headers=taker_auth), 403)
    check_problem(api.post("tasks", json={**task, "budgetKurus": -1}, headers=employer_auth), 400)
    check_problem(api.post("tasks", json={**task, "permissionConfirmed": False}, headers=employer_auth), 400)
    tasks = api.get("tasks", params={"status": "OPEN", "city": task["city"]}, headers=taker_auth)
    assert tasks.status_code == 200
    assert all(item["title"] != task["title"] for item in tasks.json())


def upload_photo(api, path, auth, notes, **extra):
    return api.post(
        path, headers=auth, data={"notes": notes, "permissionConfirmed": "true", **extra},
        files={"photos": ("synthetic.png", PHOTO, "image/png")},
    )


def test_live_api_journey_selects_one_applicant_and_completes_after_revision(api):
    employer, employer_auth = register(api, "CREATE")
    first, first_auth = register(api, "TAKE", operatingCity="İzmir")
    second, second_auth = register(api, "TAKE", operatingCity="Ankara")

    # US-02/03/04: profile persistence, employer ownership, and filtered discovery.
    profile_data = {"operatingCity": "Ankara", "occupation": "Fotoğrafçı", "skills": ["Mobil fotoğrafçılık"]}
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
    duplicates = sorted(simultaneous_posts(api, applications_path, [{"version": 1}] * 2, first_auth), key=lambda r: r.status_code)
    first_application = check_response(duplicates[0], 201, "TaskApplication")
    check_problem(duplicates[1], 409)
    second_application = check_response(api.post(applications_path, json={"version": 1}, headers=second_auth), 201, "TaskApplication")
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

    accepted = check_response(api.get(path, headers=winner_auth), 200, "Task")
    assert accepted["privateInstructions"] == task["privateInstructions"]
    check_problem(api.get(path, headers=losing_auth), 403)
    rejected = api.get("me/applications", headers=losing_auth).json()[0]
    assert rejected["status"] == "REJECTED" and rejected["task"]["privateInstructions"] is None
    messages = f"{path}/messages"
    message = {"clientId": uuid4().hex, "text": "Ready for the photos."}
    sent = check_response(api.post(messages, headers=winner_auth, json=message), 201, "Message")
    check_problem(api.get(messages, headers=losing_auth), 403)
    check_problem(api.post(messages, headers=losing_auth, json=message), 403)
    assert api.get("me/conversations", headers=employer_auth).json()[0]["unread"] == 1
    assert api.post(messages + "/read", headers=employer_auth, json={"through": sent["id"]}).status_code == 204
    assert api.get("me/conversations", headers=employer_auth).json()[0]["unread"] == 0

    # Directly submit evidence after selection. Invalid submissions leave no partial data.
    evidence_path = f"{path}/evidence"
    review_path = f"{path}/review"
    premature = {"decision": "APPROVE", "evidenceId": uuid4().hex}
    check_problem(api.post(review_path, json=premature, headers=employer_auth), 409)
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
    assert revised["status"] == "REVISION_REQUESTED" and "paymentStatus" not in revised
    readback = api.get(evidence_path, headers=winner_auth)
    assert readback.status_code == 200
    assert readback.json()[0]["revisionReason"] == reason
    resubmitted = check_response(upload_photo(
        api, evidence_path, winner_auth, "Rear exterior condition recorded.", baseEvidenceId=first_evidence["id"],
    ), 201, "EvidenceSubmission")
    assert resubmitted["submissionId"] == first_evidence["submissionId"] == first_evidence["id"]
    assert (first_evidence["version"], resubmitted["version"]) == (1, 2)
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
        assert result["status"] == "COMPLETED" and "paymentStatus" not in result
    check_problem(api.post(messages, headers=winner_auth, json=message), 409)
    events = api.get(path + "/history", headers=winner_auth).json()
    assert [event["action"] for event in events][-4:] == [
        "EVIDENCE_SUBMITTED", "REVISION_REQUESTED", "EVIDENCE_SUBMITTED", "COMPLETED",
    ]
