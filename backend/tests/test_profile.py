import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.foundation.database import create_database_engine
from app.identity.account import accounts
from app.main import create_app
from tests.test_identity import (
    LOGIN,
    PASSWORD,
    PROFILE,
    REGISTER,
    assert_problem,
    client,
    database,
    migrate_database,
    signup,
)


def register_and_sign_in(client, email, role, **fields):
    registered = client.post(REGISTER, json=signup(email, role, **fields))
    assert registered.status_code == 201, registered.text
    login = client.post(LOGIN, json={"email": email, "password": PASSWORD})
    assert login.status_code == 200, login.text
    return registered.json(), {"Authorization": f"Bearer {login.json()['accessToken']}"}


def patch_profile(client, headers, **updates):
    response = client.patch(PROFILE, headers=headers, json=updates)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture()
def taker_profile(client):
    _, headers = register_and_sign_in(client, "taker@example.com", "TASK_TAKER", operatingCity="İzmir")
    profile = patch_profile(
        client, headers, operatingCity="Ankara", occupation="Öğrenci", skills=["Fotoğraf"],
    )
    return profile, headers


def test_patch_updates_only_supplied_fields_for_the_current_account(client, taker_profile):
    taker, taker_headers = taker_profile
    employer, employer_headers = register_and_sign_in(client, "employer@example.com", "EMPLOYER")
    employer = patch_profile(client, employer_headers, operatingCity="Ankara", occupation="Sürücü", skills=["Planlama"])
    city = "İstanbul"

    updated = patch_profile(
        client, taker_headers,
        operatingCity=f"  {city}  ", id=employer["id"], role="EMPLOYER", selfDeclared=False,
    )

    assert updated == {**taker, "operatingCity": city}
    assert patch_profile(client, taker_headers) == updated
    assert client.get(PROFILE, headers=taker_headers).json() == updated
    assert client.get(PROFILE, headers=employer_headers).json() == employer


def test_patch_checks_city_length_after_trimming(client, taker_profile):
    profile, headers = taker_profile
    city = "A" * 100
    assert patch_profile(client, headers, operatingCity=f" {city} ") == {**profile, "operatingCity": city}


def test_patch_clears_nullable_fields_and_skills_independently(client, taker_profile):
    profile, headers = taker_profile
    after_city = {**profile, "operatingCity": None}
    after_occupation = {**after_city, "occupation": None}
    after_skills = {**after_occupation, "skills": []}

    assert patch_profile(client, headers, operatingCity=None) == after_city
    assert patch_profile(client, headers, occupation=None) == after_occupation
    assert patch_profile(client, headers, skills=[]) == after_skills
    assert client.get(PROFILE, headers=headers).json() == after_skills


@pytest.mark.parametrize("invalid", [
    {"operatingCity": "  \t  "},
    {"operatingCity": " A "},
    {"operatingCity": "A" * 101},
    {"occupation": "A" * 101},
    {"skills": ["skill"] * 11},
    {"skills": ["A" * 61]},
    {"skills": None},
])
def test_patch_rejects_invalid_fields_without_changing_profile(client, taker_profile, invalid):
    profile, headers = taker_profile
    payload = {"occupation": "new occupation", "skills": ["new skill"], **invalid}
    response = client.patch(PROFILE, headers=headers, json=payload)
    assert_problem(response, 400, "INVALID_INPUT")
    assert client.get(PROFILE, headers=headers).json() == profile


def test_patch_requires_authentication_and_leaves_profile_unchanged(client, taker_profile):
    profile, headers = taker_profile
    for invalid_headers in ({}, {"Authorization": "Bearer malformed-token"}):
        response = client.patch(PROFILE, headers=invalid_headers, json={"operatingCity": None})
        assert_problem(response, 401, "AUTHENTICATION_REQUIRED")
        assert response.headers["www-authenticate"].lower() == "bearer"
    assert client.get(PROFILE, headers=headers).json() == profile


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_patch_persists_postgresql_profile_values(monkeypatch):
    url = os.environ["BOOTSTRAP_TEST_DATABASE_URL"]
    migrate_database(url, monkeypatch)
    engine = create_database_engine(url)
    email = f"us02-{uuid4().hex}@example.com"
    account_filter = accounts.c.email == email
    try:
        assert engine.dialect.name == "postgresql"
        with TestClient(create_app(engine)) as profile_client:
            _, headers = register_and_sign_in(profile_client, email, "TASK_TAKER", operatingCity="İzmir")
            profile = patch_profile(
                profile_client, headers, operatingCity=" Ankara ", occupation="Öğrenci", skills=["Fotoğraf", "İletişim"],
            )
            assert patch_profile(profile_client, headers, occupation=None) == {**profile, "occupation": None}
        with engine.connect() as connection:
            stored = connection.execute(
                select(accounts.c.operating_city, accounts.c.occupation, accounts.c.skills).where(account_filter),
            ).one()
        assert stored == ("Ankara", None, ["Fotoğraf", "İletişim"])
    finally:
        try:
            with engine.begin() as connection:
                connection.execute(delete(accounts).where(account_filter))
        finally:
            engine.dispose()
