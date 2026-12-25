import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select, update

from app.foundation.database import create_database_engine
from app.identity.account import accounts
from app.identity.cli import issue_token
from app.identity.security import digest, password_hash, purge_auth, sessions, tokens
from app.main import create_app

BACKEND = Path(__file__).resolve().parents[1]
PASSWORD = "synthetic-account-password"
REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
SWITCH = "/api/v1/auth/role"
PROFILES = "/api/v1/auth/profiles"
RECOVER = "/api/v1/auth/recover"
SESSION = "/api/v1/auth/session"
PROFILE = "/api/v1/me"
REFRESH = "/api/v1/auth/refresh"
LOGOUT = "/api/v1/auth/logout"
ORIGIN = "https://testserver"


def migrate_database(url, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(Config(str(BACKEND / "alembic.ini")), "head")


@pytest.fixture()
def database(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'identity.db').as_posix()}"
    migrate_database(url, monkeypatch)
    engine = create_database_engine(url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def client(database):
    with TestClient(create_app(database), base_url=ORIGIN, headers={"Origin": ORIGIN}) as test_client:
        yield test_client


def signup(engine, email="employer@example.com", preference="BOTH", **fields):
    return {
        "firstName": "Ada", "lastName": "Kaya", "email": email, "password": PASSWORD,
        "activeRole": "CREATE", "preference": preference, "operatingCity": "Ankara",
        "invitationToken": issue_token(engine, email), **fields,
    }


def register(client, email="employer@example.com", preference="BOTH", **fields):
    """Simulate independent browsers, returning explicit headers for each account."""
    client.cookies.clear()
    origin = str(client.base_url).rstrip("/")
    body = signup(client.app.state.database_engine, email, preference, **fields)
    result = client.post(REGISTER, headers={"Origin": origin}, json=body)
    assert result.status_code == 201, result.text
    session = result.json()
    assert session["activeRole"] == body["activeRole"]
    assert session["registeredRoles"] == [body["activeRole"]]
    credential = result.headers["set-cookie"].split(";", 1)[0]
    return session["profile"], {"Cookie": credential, "X-CSRF-Token": session["csrfToken"], "Origin": origin}


def rotated_headers(client, headers, result, role):
    assert result.json()["activeRole"] == role
    assert result.json()["registeredRoles"] == ["CREATE", "TAKE"]
    client.cookies.clear()
    return {
        "Cookie": result.headers["set-cookie"].split(";", 1)[0],
        "X-CSRF-Token": result.json()["csrfToken"], "Origin": headers["Origin"],
    }


def add_profile(client, headers, role):
    if role == "TAKE" and not client.get(PROFILE, headers=headers).json()["description"]:
        intro = client.patch(PROFILE, headers=headers, json={"description": "I organize local photo requests."})
        assert intro.status_code == 200, intro.text
    result = client.post(PROFILES, headers=headers, json={"activeRole": role})
    assert result.status_code == 201, result.text
    return rotated_headers(client, headers, result, role)


def switch_role(client, headers, role):
    """Switch one explicit session and return only its fresh credentials."""
    result = client.post(SWITCH, headers=headers, json={"activeRole": role})
    assert result.status_code == 200, result.text
    return rotated_headers(client, headers, result, role)


def assert_problem(response, status, code):
    assert response.status_code == status, response.text
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert body["status"] == status
    assert isinstance(body["title"], str) and body["title"]
    assert body["code"] == code
    assert PASSWORD not in response.text


def test_validation_exposes_only_recognized_field_names(client, database):
    body = signup(database)
    result = client.post(REGISTER, json={**body, "email": "not-an-email", "firstName": " ",
                                        "private-user-input": "secret-value"})
    assert_problem(result, 400, "INVALID_INPUT")
    assert set(result.json()["invalidFields"]) == {"firstName", "email"}
    for secret in (body["invitationToken"], "private-user-input", "not-an-email", "secret-value"):
        assert secret not in result.text


def test_signup_once_bound_to_canonical_email_and_hashes_secrets(client, database):
    body = signup(database, "Ada@Example.com")
    secret = body["invitationToken"]
    with database.connect() as db:
        assert db.scalar(select(tokens.c.digest)) == digest(secret)
    for invalid in ({"email": "other@example.com"}, {"invitationToken": "incorrect"}):
        assert_problem(client.post(REGISTER, json={**body, **invalid}), 403, "INVALID_TOKEN")
    response = client.post(REGISTER, json=body)
    assert response.status_code == 201
    assert response.json()["profile"]["email"] == "ada@example.com"
    assert secret not in response.text and PASSWORD not in response.text
    assert_problem(client.post(REGISTER, json=body), 403, "INVALID_TOKEN")
    with pytest.raises(ValueError):
        issue_token(database, body["email"])
    with database.connect() as db:
        assert password_hash.verify(PASSWORD, db.execute(select(accounts.c.password_hash)).scalar_one())
        assert db.scalar(select(tokens.c.digest)) is None
        assert db.scalar(select(sessions.c.digest)) == digest(client.cookies["__Host-cuckoo"])


@pytest.mark.parametrize("preference", ["CREATE", "TAKE", "BOTH"])
def test_signup_validation_does_not_consume_invite(client, database, preference):
    body = signup(database, preference=preference)
    for field in body.keys() - {"preference"}:
        assert_problem(client.post(REGISTER, json={k: v for k, v in body.items() if k != field}), 400, "INVALID_INPUT")
    for bad in [
        {"operatingCity": None}, {"operatingCity": "Adana"}, {"operatingCity": " "}, {"role": "EMPLOYER"},
        {"email": "broken"}, {"password": "short"}, {"preference": "ADMIN"}, {"preference": None},
        {"firstName": "  "}, {"activeRole": "BOTH"}, {"activeRole": None},
        {"lastName": "x" * 81}, {"lastName": "A\x00B"},
    ]:
        assert_problem(client.post(REGISTER, json={**body, **bad}), 400, "INVALID_INPUT")
    with database.connect() as db:
        assert not db.scalar(select(accounts.c.id))
    response = client.post(REGISTER, json=body)
    assert response.status_code == 201
    assert response.json()["profile"]["preference"] == preference


def test_origin_and_csrf_protect_writes_including_login_and_logout(client, database):
    body = signup(database)
    cross_site = {"Origin": "https://untrusted.example"}
    assert_problem(client.post(REGISTER, json=body, headers=cross_site), 403, "INVALID_ORIGIN")
    registered = client.post(REGISTER, json=body)
    assert registered.status_code == 201
    csrf = registered.json()["csrfToken"]
    credentials = {"email": body["email"], "password": PASSWORD, "activeRole": "CREATE"}
    assert_problem(client.post(LOGIN, json=credentials, headers=cross_site), 403, "INVALID_ORIGIN")
    for headers in ({}, {"X-CSRF-Token": "invalid"}, {**cross_site, "X-CSRF-Token": csrf}):
        assert client.patch(PROFILE, headers=headers, json={"firstName": "Other"}).status_code == 403
        assert client.post(REFRESH, headers=headers).status_code == 403
        assert client.post(SWITCH, headers=headers, json={"activeRole": "TAKE"}).status_code == 403
        assert client.post(PROFILES, headers=headers, json={"activeRole": "TAKE"}).status_code == 403
        assert client.post(LOGOUT, headers=headers).status_code == 403
    assert client.get(SESSION).json() == registered.json()


def test_browser_session_across_restart_logout_and_isolation(client, database):
    register_response = client.post(REGISTER, json=signup(database))
    cookie = register_response.headers["set-cookie"].lower()
    assert cookie.startswith("__host-cuckoo=") and "httponly" in cookie and "secure" in cookie
    assert "path=/" in cookie and "samesite=lax" in cookie
    assert "domain=" not in cookie and "expires=" not in cookie and "max-age=" not in cookie
    headers = {"X-CSRF-Token": register_response.json()["csrfToken"]}
    with TestClient(create_app(database), base_url=ORIGIN, headers={"Origin": ORIGIN}) as other:
        assert other.get(SESSION).status_code == 401
        other.cookies.update(client.cookies)
        restored = other.get(SESSION)
        assert restored.json() == register_response.json()
        assert "no-store" in restored.headers["cache-control"]
        logout = other.post(LOGOUT, headers=headers)
        assert logout.status_code == 204 and "Max-Age=0" in logout.headers["set-cookie"]
        assert not other.cookies
    assert_problem(client.get(SESSION), 401, "AUTHENTICATION_REQUIRED")
    assert client.post(REFRESH, headers=headers).status_code == 401


def test_login_rotates_session_and_rejects_old_csrf_token(client):
    profile, old = register(client, activeRole="TAKE")
    credentials = {"email": profile["email"].upper(), "password": PASSWORD, "activeRole": "TAKE"}
    assert_problem(client.post(LOGIN, json={**credentials, "role": "EMPLOYER"}), 400, "INVALID_INPUT")
    assert_problem(client.patch(PROFILE, headers=old, json={"role": "WORKER"}), 400, "INVALID_INPUT")
    assert client.get(SESSION, headers=old).json()["profile"] == profile
    wrong = client.post(LOGIN, json={**credentials, "password": "wrong"})
    unknown = client.post(LOGIN, json={**credentials, "email": "unknown@example.com"})
    assert_problem(wrong, 401, "INVALID_CREDENTIALS")
    assert wrong.json() == unknown.json()
    session = client.post(LOGIN, json=credentials).json()
    assert session["activeRole"] == "TAKE"
    assert session["profile"] == profile and session["csrfToken"] != old["X-CSRF-Token"]
    assert client.get(SESSION, headers=old).status_code == 401
    assert client.post(LOGOUT, headers={"X-CSRF-Token": old["X-CSRF-Token"]}).status_code == 403


@pytest.mark.parametrize("boundary", ["idle_until", "expires_at"])
def test_polling_never_refreshes_session_or_bypasses_expiry(client, database, boundary):
    _, auth = register(client)
    soon = datetime.now(UTC) + timedelta(minutes=2)
    with database.begin() as db:
        db.execute(update(sessions).values(idle_until=soon))
        absolute = db.scalar(select(sessions.c.expires_at))
    assert client.get(SESSION).status_code == 200
    with database.connect() as db:
        assert db.scalar(select(sessions.c.idle_until)).replace(tzinfo=UTC) == soon
    assert client.post(REFRESH, headers=auth).status_code == 204
    with database.begin() as db:
        assert db.scalar(select(sessions.c.idle_until)).replace(tzinfo=UTC) > soon
        assert db.scalar(select(sessions.c.expires_at)) == absolute
        db.execute(update(sessions).values(**{boundary: datetime.now(UTC)}))
    assert client.get(PROFILE).status_code == client.post(REFRESH, headers=auth).status_code == 401
    purge_auth(database)
    with database.connect() as db:
        assert db.scalar(select(sessions.c.digest)) is None


def test_invite_reissue_and_expiry(client, database):
    first = signup(database)
    second = signup(database)
    assert_problem(client.post(REGISTER, json=first), 403, "INVALID_TOKEN")
    with database.begin() as db:
        db.execute(update(tokens).values(expires_at=datetime.now(UTC)))
    assert_problem(client.post(REGISTER, json=second), 403, "INVALID_TOKEN")
    purge_auth(database)
    with database.connect() as db:
        assert db.scalar(select(tokens.c.digest)) is None


def test_recover_only_once_and_revoke_all_sessions(client, database):
    profile, first = register(client)
    first = add_profile(client, first, "TAKE")
    credentials = {"email": profile["email"], "password": PASSWORD, "activeRole": "TAKE"}
    client.cookies.clear()
    assert client.post(LOGIN, json=credentials).status_code == 200
    with pytest.raises(ValueError):
        issue_token(database, "unknown@example.com", "recover")
    token = issue_token(database, profile["email"], "recover")
    reset = {"token": token, "password": "another-test-password"}
    assert client.post(RECOVER, json={**reset, "password": "short"}).status_code == 400
    assert client.post(RECOVER, json=reset).status_code == 204
    assert client.get(SESSION, headers=first).status_code == client.get(SESSION).status_code == 401
    assert client.post(LOGIN, json=credentials).status_code == 401
    assert_problem(client.post(RECOVER, json=reset), 403, "INVALID_TOKEN")
    for role in ("CREATE", "TAKE"):
        restored = client.post(LOGIN, json={**credentials, "password": reset["password"], "activeRole": role})
        assert restored.status_code == 200 and restored.json()["profile"]["id"] == profile["id"]


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_concurrent_case_variant_signups_consume_one_invitation(monkeypatch):
    url = os.environ["BOOTSTRAP_TEST_DATABASE_URL"]
    migrate_database(url, monkeypatch)
    engine = create_database_engine(url)
    email = f"invite-{uuid4().hex}@example.com"
    body = signup(engine, email)
    ready = Barrier(2)

    def attempt(candidate):
        with TestClient(create_app(engine), base_url=ORIGIN, headers={"Origin": ORIGIN}) as browser:
            ready.wait(timeout=10)
            return browser.post(REGISTER, json={**body, "email": candidate}).status_code

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            assert sorted(executor.map(attempt, (email, email.upper()))) == [201, 403]
        with engine.connect() as db:
            assert db.scalar(select(func.count()).select_from(accounts).where(accounts.c.email == email)) == 1
    finally:
        with engine.begin() as db:
            db.execute(delete(accounts).where(accounts.c.email == email))
            db.execute(delete(tokens).where(tokens.c.email == email))
        engine.dispose()
