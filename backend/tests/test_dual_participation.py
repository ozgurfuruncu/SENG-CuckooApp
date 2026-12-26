"""Shared personal details, independently registered profiles and role-specific data."""

import pytest
from sqlalchemy import select

from app.identity.account import accounts, profiles
from app.identity.security import sessions
from .test_applications import API, VALID_TASK, assert_problem, post_task, register
from .test_identity import (
    LOGIN, PROFILE, PROFILES, REGISTER, SESSION, SWITCH, add_profile, client, database, signup, switch_role,
)
from .test_profile import AVATAR, photo_file


@pytest.mark.parametrize(("first", "second"), [("CREATE", "TAKE"), ("TAKE", "CREATE")])
def test_same_credentials_require_independent_role_registration(client, database, first, second):
    body = signup(database, activeRole=first)
    del body["preference"]
    created = client.post(REGISTER, json=body)
    assert created.status_code == 201, created.text
    profile = created.json()["profile"]
    assert profile["preference"] == "BOTH" and created.json()["activeRole"] == first
    assert created.json()["registeredRoles"] == [first]
    credentials = {"email": body["email"], "password": body["password"]}
    for invalid in ({}, {"activeRole": "BOTH"}, {"activeRole": None}, {"activeRole": "ADMIN"}):
        assert_problem(client.post(LOGIN, json={**credentials, **invalid}), 400, "INVALID_INPUT")
    refused = client.post(LOGIN, json={**credentials, "activeRole": second})
    assert_problem(refused, 403, "ROLE_NOT_REGISTERED")
    wrong = client.post(LOGIN, json={**credentials, "activeRole": second, "password": "invalid"})
    assert_problem(wrong, 401, "INVALID_CREDENTIALS")
    old = {"X-CSRF-Token": created.json()["csrfToken"]}
    assert_problem(client.post(SWITCH, headers=old, json={"activeRole": second}), 403, "ROLE_NOT_REGISTERED")
    assert client.get(SESSION).json() == created.json()
    personal = {"activeRole": second, "description": "Second role"}
    if second == "TAKE":
        personal.update(skills=["  Gece   çekimi "], occupation="Öğrenci", preferredTaskTypes=["PRODUCT_PHOTO"])
        # A taker introduction in the request cannot substitute for the creator's introduction.
        assert_problem(client.post(PROFILES, headers=old, json=personal), 409, "PROFILE_INCOMPLETE")
        assert client.patch(PROFILE, headers=old, json={"description": " \n\u200b "}).json()["description"] == ""
        assert_problem(client.post(PROFILES, headers=old, json=personal), 409, "PROFILE_INCOMPLETE")
        profile = client.patch(PROFILE, headers=old, json={"description": " First role "}).json()
        assert profile["description"] == "First role"
    else:
        assert_problem(client.post(PROFILES, headers=old, json={**personal, "skills": []}), 400, "INVALID_INPUT")
    added = client.post(PROFILES, headers=old, json=personal)
    assert added.status_code == 201
    assert added.json()["activeRole"] == second and added.json()["registeredRoles"] == ["CREATE", "TAKE"]
    alternate = added.json()["profile"]
    assert alternate["id"] == profile["id"] and alternate["email"] == profile["email"]
    assert all(alternate[field] == profile[field] for field in ("firstName", "lastName", "operatingCity"))
    assert alternate["description"] == "Second role"
    if second == "TAKE":
        assert alternate["skills"] == ["Gece çekimi"] and alternate["occupation"] == "Öğrenci"
        assert alternate["preferredTaskTypes"] == ["PRODUCT_PHOTO"]
    expected = {first: profile, second: alternate}
    for role in ("CREATE", "TAKE"):
        login = client.post(LOGIN, json={**credentials, "activeRole": role})
        assert login.status_code == 200
        assert login.json()["activeRole"] == role and login.json()["profile"] == expected[role]
        assert login.json()["registeredRoles"] == ["CREATE", "TAKE"]
        assert client.get(SESSION).json() == login.json()


def test_registration_rejects_missing_csrf_invalid_and_duplicate_profiles_without_overwriting(client, database):
    payload = {"activeRole": "TAKE"}
    assert_problem(client.post(PROFILES, json=payload), 401, "AUTHENTICATION_REQUIRED")
    account_id, old = register(client, "user")
    original = client.get(SESSION, headers=old).json()
    assert_problem(client.post(PROFILES, headers={"Cookie": old["Cookie"]}, json=payload), 403, "INVALID_CSRF")
    for field in payload:
        incomplete = {k: v for k, v in payload.items() if k != field}
        assert_problem(client.post(PROFILES, headers=old, json=incomplete), 400, "INVALID_INPUT")
    for patch in ({"activeRole": "BOTH"}, {"firstName": "Ece"}, {"operatingCity": "Ankara"},
                  {"id": "fake"}, {"email": "other@example.com"}, {"password": "otherpassword"}):
        assert_problem(client.post(PROFILES, headers=old, json={**payload, **patch}), 400, "INVALID_INPUT")
    duplicate = client.post(PROFILES, headers=old, json={**payload, "activeRole": "CREATE"})
    assert_problem(duplicate, 409, "ROLE_ALREADY_REGISTERED")
    assert client.get(SESSION, headers=old).json() == original
    with database.connect() as db:
        assert db.execute(select(profiles.c.account_id, profiles.c.role)).all() == [(account_id, "CREATE")]
    new = add_profile(client, old, "TAKE")
    assert new["Cookie"] != old["Cookie"] and new["X-CSRF-Token"] != old["X-CSRF-Token"]
    assert_problem(client.get(SESSION, headers=old), 401, "AUTHENTICATION_REQUIRED")
    stale = {**new, "X-CSRF-Token": old["X-CSRF-Token"]}
    assert_problem(client.patch(PROFILE, headers=stale, json={"firstName": "Other"}), 403, "INVALID_CSRF")
    assert_problem(client.post(PROFILES, headers=new, json=payload), 409, "ROLE_ALREADY_REGISTERED")
    assert client.get(PROFILE, headers=new).json()["firstName"] == "Ada"
    with database.connect() as db:
        assert db.scalars(select(accounts.c.id)).all() == [account_id]
        assert sorted(db.scalars(select(profiles.c.role))) == ["CREATE", "TAKE"]


def test_avatar_and_name_shared_skills_private_to_taker(client):
    applicant_id, creator = register(client, "dual")
    owner_id, owner = register(client, "owner")
    path = f"{API}/tasks/{post_task(client, owner)}"
    assert client.put(AVATAR, files={"photo": photo_file()}, headers=creator).status_code == 200
    original = client.get(AVATAR, headers=creator).content
    for taker_only in ({"skills": ["Kadraj"]}, {"occupation": "Öğrenci"}, {"preferredTaskTypes": []}):
        assert_problem(client.patch(PROFILE, headers=creator, json=taker_only), 400, "INVALID_INPUT")
    creator_data = client.patch(PROFILE, headers=creator, json={"description": "Creator"}).json()
    taker = add_profile(client, creator, "TAKE")
    task_profile = client.get(PROFILE, headers=taker).json()
    assert task_profile["occupation"] is None and not task_profile["skills"] and not task_profile["description"]
    assert task_profile["hasAvatar"] and client.get(AVATAR, headers=taker).content == original
    shared = {"firstName": "Lale", "lastName": "Deniz", "operatingCity": "Bursa"}
    changed = client.patch(PROFILE, headers=taker, json={**shared, "skills": ["Işık kullanımı"]}).json()
    assert changed["firstName"] == "Lale" and changed["skills"] == ["Işık kullanımı"]
    applied = client.post(path + "/applications", headers=taker, json={"version": 1}).json()
    creator = switch_role(client, taker, "CREATE")
    assert client.get(PROFILE, headers=creator).json() == {**creator_data, **shared}
    assert client.get(AVATAR, headers=creator).content == original
    applicant, = client.get(path + "/applications", headers=owner).json()
    assert applicant["workerName"] == "Lale Deniz" and applicant["hasAvatar"]
    avatar_url = f"{API}/profiles/{applicant_id}/avatar"
    assert client.get(avatar_url, headers=owner).content == original
    assigned = client.post(path + "/assignment", headers=owner, json={"applicationId": applied["id"]})
    assert assigned.status_code == 200
    assert client.get(f"{API}/me/conversations", headers=owner).json()[0]["peerName"] == "Lale Deniz"
    assert client.put(AVATAR, files={"photo": photo_file()}, headers=owner).status_code == 200
    owner_url = f"{API}/profiles/{owner_id}/avatar"
    assert client.get(owner_url, headers=creator).status_code == 403
    taker = switch_role(client, creator, "TAKE")
    assert client.get(owner_url, headers=taker).status_code == 200
    assert client.get(PROFILE, headers=taker).json() == changed


def test_switch_rotates_session_and_csrf_without_extending_lifetime(client, database):
    assert_problem(client.post(SWITCH, json={"activeRole": "TAKE"}), 401, "AUTHENTICATION_REQUIRED")
    user_id, first = register(client, "user", "TAKE")
    old = add_profile(client, first, "CREATE")
    original = client.get(SESSION, headers=old).json()
    limits = select(sessions.c.idle_until, sessions.c.expires_at)
    with database.connect() as db:
        before = db.execute(limits).one()
    for invalid in ({}, {"activeRole": None}, {"activeRole": "BOTH"}, {"activeRole": "TAKE", "id": "fake"}):
        assert_problem(client.post(SWITCH, headers=old, json=invalid), 400, "INVALID_INPUT")
    assert_problem(client.patch(PROFILE, headers=old, json={"activeRole": "TAKE"}), 400, "INVALID_INPUT")
    assert client.get(SESSION, headers=old).json() == original
    new = switch_role(client, old, "TAKE")
    assert old["Cookie"] != new["Cookie"] and old["X-CSRF-Token"] != new["X-CSRF-Token"]
    assert_problem(client.get(SESSION, headers=old), 401, "AUTHENTICATION_REQUIRED")
    stale = {**new, "X-CSRF-Token": old["X-CSRF-Token"]}
    assert_problem(client.post(SWITCH, headers=stale, json={"activeRole": "CREATE"}), 403, "INVALID_CSRF")
    session = client.get(SESSION, headers=new).json()
    assert session["activeRole"] == "TAKE" and session["csrfToken"] == new["X-CSRF-Token"]
    assert session["profile"]["id"] == user_id and session["profile"]["firstName"] == "Ada"
    assert session["registeredRoles"] == ["CREATE", "TAKE"]
    with database.connect() as db:
        assert db.execute(limits).one() == before


def test_role_and_ownership_are_independently_enforced_through_completion(client):
    _, peer = register(client, "peer")
    user_id, creator = register(client, "participant")
    tasks = f"{API}/tasks"
    own_id = post_task(client, creator)
    other_id = post_task(client, peer)
    own = f"{tasks}/{own_id}"
    other = f"{tasks}/{other_id}"
    mine = f"{API}/me/applications"
    assert_problem(client.post(other + "/applications", headers=creator, json={"version": 1}), 403, "ROLE_REQUIRED")
    assert client.get(other + "/applications", headers=peer).json() == []
    taker = add_profile(client, creator, "TAKE")
    assert_problem(client.post(own + "/applications", headers=taker, json={"version": 1}), 403, "FORBIDDEN")
    assert_problem(client.post(tasks, headers=taker, json=VALID_TASK), 403, "ROLE_REQUIRED")
    edit = {**VALID_TASK, "version": 1, "budgetKurus": 500}
    assert_problem(client.patch(own, headers=taker, json=edit), 403, "ROLE_REQUIRED")
    assert_problem(client.delete(own + "?version=1", headers=taker), 403, "ROLE_REQUIRED")
    assert_problem(client.post(own + "/cancel", headers=taker, json={"reason": "Closed"}), 403, "ROLE_REQUIRED")
    assert_problem(client.get(own + "/applications", headers=taker), 403, "ROLE_REQUIRED")
    unchanged = client.get(own, headers=taker).json()
    assert unchanged["status"] == "OPEN" and unchanged["applicationCount"] == 0
    assert unchanged["version"] == 1 and unchanged["budgetKurus"] == VALID_TASK["budgetKurus"]
    assert [row["id"] for row in client.get(tasks + "?scope=created", headers=taker).json()] == [own_id]

    applied = client.post(other + "/applications", headers=taker, json={"version": 1})
    assert applied.status_code == 201, applied.text
    selection = {"applicationId": applied.json()["id"]}
    creator = switch_role(client, taker, "CREATE")
    assert_problem(client.get(mine, headers=creator), 403, "ROLE_REQUIRED")
    withdraw = f"{other}/applications/{applied.json()['id']}/withdraw"
    assert_problem(client.post(withdraw, headers=creator), 403, "ROLE_REQUIRED")
    assert_problem(client.post(other + "/assignment", headers=creator, json=selection), 403, "FORBIDDEN")
    peer = add_profile(client, peer, "TAKE")
    assert_problem(client.post(other + "/assignment", headers=peer, json=selection), 403, "ROLE_REQUIRED")
    assert client.get(other, headers=peer).json()["status"] == "OPEN"
    peer = switch_role(client, peer, "CREATE")
    assigned = client.post(other + "/assignment", headers=peer, json=selection)
    assert assigned.status_code == 200, assigned.text
    assert assigned.json()["assignedWorkerId"] == user_id
    assert [row["id"] for row in client.get(tasks + "?scope=assigned", headers=creator).json()] == [other_id]
    thread = other + "/messages"
    inbox = f"{API}/me/conversations"
    message = {"text": "Meet by the sign", "clientId": "test-note"}
    sent = client.post(thread, headers=peer, json=message)
    assert sent.status_code == 201
    mid = sent.json()["id"]
    assert client.get(inbox, headers=creator).json() == []
    assert client.get(other, headers=creator).json()["canViewThread"] is False
    assert_problem(client.get(thread, headers=creator), 403, "ROLE_REQUIRED")
    assert_problem(client.post(thread, headers=creator, json=message), 403, "ROLE_REQUIRED")
    mark_read = thread + "/read"
    assert_problem(client.post(mark_read, headers=creator, json={"through": mid}), 403, "ROLE_REQUIRED")
    report = f"{thread}/{mid}/report"
    assert_problem(client.post(report, headers=creator, json={"reason": "Test"}), 403, "ROLE_REQUIRED")

    def submit(headers):
        return client.post(other + "/evidence", headers=headers, files={"photos": photo_file()},
                           data={"notes": "Synthetic photo", "permissionConfirmed": "true"})

    assert_problem(submit(creator), 403, "ROLE_REQUIRED")
    assert client.get(other + "/evidence", headers=creator).json() == []
    taker = switch_role(client, creator, "TAKE")
    assert client.get(thread, headers=taker).json() == [sent.json()]
    assert client.get(other, headers=taker).json()["canViewThread"] is True
    conversation, = client.get(inbox, headers=taker).json()
    assert conversation["unread"] == 1 and conversation["peerName"] == "Ada Kaya"
    assert client.post(mark_read, headers=taker, json={"through": mid}).status_code == 204
    assert client.post(report, headers=taker, json={"reason": "Test"}).status_code == 204
    assert client.get(mine, headers=taker).json()[0]["status"] == "ACCEPTED"
    evidence = submit(taker)
    assert evidence.status_code == 201
    review = {"evidenceId": evidence.json()["id"], "decision": "APPROVE"}
    peer = switch_role(client, peer, "TAKE")
    assert client.get(other + "/evidence", headers=peer).json() == [evidence.json()]
    assert_problem(client.post(other + "/review", headers=peer, json=review), 403, "ROLE_REQUIRED")
    assert client.get(other, headers=peer).json()["status"] == "EVIDENCE_SUBMITTED"
    peer = switch_role(client, peer, "CREATE")
    assert client.post(other + "/review", headers=peer, json=review).json()["status"] == "COMPLETED"
