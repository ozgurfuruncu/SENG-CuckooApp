import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import jwt
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from sqlalchemy import text

from app.foundation.database import create_database_engine
from app.foundation.problems import Problem
from app.identity import security
from app.identity.account import Profile, Role
from app.identity.routes import require_role
from app.main import create_app


BACKEND = Path(__file__).resolve().parents[1]
JWT_SECRET = "identity-test-signing-key-only-0123456789"
PASSWORD = "synthetic-account-password"
REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
PROFILE = "/api/v1/me"


@pytest.fixture(autouse=True)
def configure_signing_key(monkeypatch):
    monkeypatch.setenv("CUCKOO_JWT_SECRET", JWT_SECRET)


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
    with TestClient(create_app(database)) as test_client:
        yield test_client


def signup(email="employer@example.com", role="EMPLOYER", **fields):
    return {"email": email, "password": PASSWORD, "role": role, **fields}


def assert_problem(response, status, code):
    assert response.status_code == status, response.text
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert body["status"] == status
    assert isinstance(body["title"], str) and body["title"]
    assert body["code"] == code
    assert PASSWORD not in response.text
    assert JWT_SECRET not in response.text


def test_accounts_persist_and_each_role_can_read_its_own_profile(database):
    employer = signup()
    taker = signup("taker@example.com", "TASK_TAKER", operatingCity="Ankara")
    with TestClient(create_app(database)) as first_client:
        profiles = []
        for account in (employer, taker):
            response = first_client.post(REGISTER, json=account)
            assert response.status_code == 201, response.text
            profile = response.json()
            assert profile["role"] == account["role"]
            assert profile["selfDeclared"] is True
            assert profile.get("operatingCity") == account.get("operatingCity")
            assert set(profile) <= {"id", "role", "operatingCity", "occupation", "skills", "selfDeclared"}
            assert isinstance(profile["id"], str) and profile["id"]
            profiles.append(profile)
    assert profiles[0]["id"] != profiles[1]["id"]

    with database.connect() as connection:
        hashes = connection.execute(text("SELECT password_hash FROM accounts")).scalars().all()
    assert len(hashes) == 2
    assert hashes[0] != hashes[1]
    assert all(PasswordHash.recommended().verify(PASSWORD, password_hash) for password_hash in hashes)

    with TestClient(create_app(database)) as second_client:
        for account, expected_profile in zip((employer, taker), profiles, strict=True):
            login = second_client.post(LOGIN, json={
                "email": account["email"].upper(), "password": PASSWORD,
            })
            assert login.status_code == 200, login.text
            session = login.json()
            assert set(session) == {"accessToken", "tokenType"}
            assert session["tokenType"] == "bearer"
            token = session["accessToken"]
            claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            assert claims["sub"] == expected_profile["id"]
            assert claims["exp"] - claims["iat"] == 3600
            assert PASSWORD not in str(claims) and JWT_SECRET not in str(claims)
            profile = second_client.get(PROFILE, headers={"Authorization": f"Bearer {token}"})
            assert profile.status_code == 200, profile.text
            assert profile.json() == expected_profile


@pytest.mark.parametrize("payload", [
    {"email": "invalid-email"},
    {"password": "short"},
    {"role": "ADMIN"},
    {"role": None},
    {"operatingCity": "A"},
    {"operatingCity": "A" * 101},
])
def test_invalid_registration_returns_problem_without_account_write(client, database, payload):
    assert_problem(client.post(REGISTER, json=signup(**payload)), 400, "INVALID_INPUT")
    with database.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM accounts")).scalar_one() == 0


@pytest.mark.parametrize("field", ["email", "password", "role"])
def test_registration_requires_each_mandatory_field(client, database, field):
    data = signup()
    del data[field]

    response = client.post(REGISTER, json=data)

    assert_problem(response, 400, "INVALID_INPUT")
    with database.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM accounts")).scalar_one() == 0


@pytest.mark.parametrize("city_fields", [
    {},
    {"operatingCity": None},
    {"operatingCity": ""},
    {"operatingCity": " \t\n "},
    {"operatingCity": " A "},
    {"operatingCity": "A" * 101},
])
def test_task_taker_city_is_required_and_rejected_signup_does_not_reserve_email(client, database, city_fields):
    account = signup("taker@example.com", "TASK_TAKER")
    assert_problem(client.post(REGISTER, json={**account, **city_fields}), 400, "INVALID_INPUT")
    with database.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM accounts")).scalar_one() == 0

    city = "A" * 100
    corrected = client.post(REGISTER, json={**account, "operatingCity": f"  {city}  "})
    assert corrected.status_code == 201, corrected.text
    assert corrected.json()["operatingCity"] == city
    with database.connect() as connection:
        assert connection.execute(text("SELECT operating_city FROM accounts")).scalar_one() == city


def test_employer_can_register_with_an_explicit_null_city(client):
    created = client.post(REGISTER, json=signup(operatingCity=None))
    assert created.status_code == 201, created.text
    assert created.json()["operatingCity"] is None


def test_legacy_cityless_task_taker_can_sign_in_and_update_profile(client, database):
    credentials = {"email": "legacy@example.com", "password": PASSWORD}
    with database.begin() as connection:
        connection.execute(text(
            "INSERT INTO accounts (id, email, password_hash, role) "
            "VALUES ('legacy-taker', :email, :password_hash, 'TASK_TAKER')"
        ), {"email": credentials["email"], "password_hash": security.password_hash.hash(PASSWORD)})

    login = client.post(LOGIN, json=credentials)
    assert login.status_code == 200, login.text
    auth = {"Authorization": "Bearer " + login.json()["accessToken"]}
    original = client.get(PROFILE, headers=auth)
    assert original.status_code == 200, original.text
    assert original.json()["operatingCity"] is None

    edited = client.patch(PROFILE, headers=auth, json={"operatingCity": " Ankara "})
    assert edited.status_code == 200, edited.text
    assert edited.json()["operatingCity"] == "Ankara"


def test_duplicate_registration_keeps_original_account(client, database):
    created = client.post(REGISTER, json=signup("Employer@Example.com"))
    assert created.status_code == 201, created.text
    duplicate = client.post(REGISTER, json=signup(
        "employer@example.com", "TASK_TAKER", operatingCity="Ankara",
    ))
    assert_problem(duplicate, 409, "EMAIL_ALREADY_REGISTERED")
    with database.connect() as connection:
        rows = connection.execute(text("SELECT id, email, role FROM accounts")).all()
    assert rows == [(created.json()["id"], "employer@example.com", "EMPLOYER")]


def test_login_validates_input_and_uses_the_same_problem_for_unknown_or_wrong_password(client):
    assert_problem(client.post(LOGIN, json={"email": "employer@example.com"}), 400, "INVALID_INPUT")
    assert_problem(client.post(LOGIN, json={"email": "invalid", "password": PASSWORD}), 400, "INVALID_INPUT")
    assert client.post(REGISTER, json=signup()).status_code == 201

    wrong_password = client.post(LOGIN, json={"email": "employer@example.com", "password": "wrong"})
    unknown_email = client.post(LOGIN, json={"email": "unknown@example.com", "password": PASSWORD})
    assert_problem(wrong_password, 401, "INVALID_CREDENTIALS")
    assert_problem(unknown_email, 401, "INVALID_CREDENTIALS")
    assert wrong_password.json() == unknown_email.json()
    assert "employer@example.com" not in wrong_password.text
    assert "unknown@example.com" not in unknown_email.text


def test_profile_rejects_missing_malformed_invalid_and_expired_tokens(client, database):
    assert client.post(REGISTER, json=signup()).status_code == 201
    login = client.post(LOGIN, json={"email": "employer@example.com", "password": PASSWORD})
    assert login.status_code == 200, login.text
    token = login.json()["accessToken"]
    claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    invalid = jwt.encode(claims, "different-signing-key-for-tests-0123456789", algorithm="HS256")
    expired = jwt.encode(
        {**claims, "iat": claims["iat"] - 7200, "exp": claims["exp"] - 7200},
        JWT_SECRET,
        algorithm="HS256",
    )
    unknown_account = jwt.encode({**claims, "sub": uuid4().hex}, JWT_SECRET, algorithm="HS256")
    with database.connect() as connection:
        accounts_before = connection.execute(text("SELECT * FROM accounts")).all()
    for headers in (
        {},
        {"Authorization": f"Basic {token}"},
        {"Authorization": "Bearer malformed-token"},
        {"Authorization": f"Bearer {invalid}"},
        {"Authorization": f"Bearer {expired}"},
        {"Authorization": f"Bearer {unknown_account}"},
    ):
        response = client.get(PROFILE, headers=headers)
        assert_problem(response, 401, "AUTHENTICATION_REQUIRED")
        assert response.headers["www-authenticate"].lower() == "bearer"
        assert all(value not in response.text for value in (token, invalid, expired, unknown_account))
    with database.connect() as connection:
        assert connection.execute(text("SELECT * FROM accounts")).all() == accounts_before


def test_access_token_expires_at_one_hour_and_sign_in_restores_access(client, monkeypatch):
    issued_at = datetime(2026, 12, 11, 12, tzinfo=timezone.utc)
    now = issued_at

    class ControlledClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(now.timestamp(), tz)

    monkeypatch.setattr(security, "datetime", ControlledClock)
    monkeypatch.setattr(jwt.api_jwt, "datetime", ControlledClock)
    account = signup()
    registered = client.post(REGISTER, json=account)
    assert registered.status_code == 201, registered.text
    credentials = {"email": account["email"].upper(), "password": account["password"]}

    first_login = client.post(LOGIN, json=credentials)
    assert first_login.status_code == 200, first_login.text
    first_token = first_login.json()["accessToken"]
    first_headers = {"Authorization": f"Bearer {first_token}"}

    now = issued_at + timedelta(seconds=3599)
    before_expiry = client.get(PROFILE, headers=first_headers)
    assert before_expiry.status_code == 200, before_expiry.text
    assert before_expiry.json() == registered.json()
    now = issued_at + timedelta(hours=1)
    assert_problem(client.get(PROFILE, headers=first_headers), 401, "AUTHENTICATION_REQUIRED")

    renewed = client.post(LOGIN, json=credentials)
    assert renewed.status_code == 200, renewed.text
    renewed_token = renewed.json()["accessToken"]
    assert renewed_token != first_token
    profile = client.get(PROFILE, headers={"Authorization": f"Bearer {renewed_token}"})
    assert profile.status_code == 200, profile.text
    assert profile.json() == registered.json()


@pytest.mark.parametrize("actual,other", [(Role.EMPLOYER, Role.TASK_TAKER), (Role.TASK_TAKER, Role.EMPLOYER)])
def test_role_check_accepts_matching_roles_and_rejects_the_other_role(actual, other):
    profile = Profile(id="example-account", role=actual, selfDeclared=True)
    require_role(profile, actual)
    with pytest.raises(Problem) as rejected:
        require_role(profile, other)
    assert rejected.value.body.status == 403
    assert rejected.value.body.code == "FORBIDDEN"


def test_profile_preflight_allows_configured_origin_only(database, monkeypatch):
    origin = "http://localhost:5173"
    monkeypatch.setenv("CUCKOO_CORS_ORIGINS", origin)
    headers = {
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "authorization",
    }
    with TestClient(create_app(database)) as cors_client:
        allowed = cors_client.options(PROFILE, headers={"Origin": origin, **headers})
        denied = cors_client.options(PROFILE, headers={"Origin": "https://example.com", **headers})
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == origin
    assert "authorization" in allowed.headers["access-control-allow-headers"].lower()
    assert denied.status_code == 400
    assert "access-control-allow-origin" not in denied.headers


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_concurrent_case_variant_registrations_persist_one_postgresql_account(monkeypatch):
    url = os.environ["BOOTSTRAP_TEST_DATABASE_URL"]
    migrate_database(url, monkeypatch)
    engine = create_database_engine(url)
    email = f"us01-{uuid4().hex}@example.com"
    parameters = {"email": email}
    ready = Barrier(2)

    def register(candidate):
        with TestClient(create_app(engine)) as concurrent_client:
            ready.wait(timeout=10)
            return concurrent_client.post(REGISTER, json=signup(candidate))

    try:
        assert engine.dialect.name == "postgresql"
        with ThreadPoolExecutor(max_workers=2) as executor:
            responses = list(executor.map(register, (email, email.upper())))
        responses.sort(key=lambda response: response.status_code)
        created, duplicate = responses
        assert created.status_code == 201, created.text
        assert_problem(duplicate, 409, "EMAIL_ALREADY_REGISTERED")
        with engine.connect() as connection:
            rows = connection.execute(text(
                "SELECT id, email FROM accounts WHERE lower(email) = :email"
            ), parameters).all()
        assert rows == [(created.json()["id"], email)]
    finally:
        try:
            with engine.begin() as connection:
                connection.execute(text("DELETE FROM accounts WHERE lower(email) = :email"), parameters)
        finally:
            engine.dispose()
