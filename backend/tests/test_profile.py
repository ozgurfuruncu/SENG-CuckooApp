import os
from io import BytesIO
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import delete, select, text

from app.foundation.database import create_database_engine
from app.identity.account import accounts, choices, profiles
from app.identity.avatar import MAX_AVATAR_BYTES
from app.identity.security import password_hash
from app.main import create_app
from tests.test_identity import (
    BACKEND, LOGIN, ORIGIN, PASSWORD, PROFILE, PROFILES, SWITCH, assert_problem, client, database, migrate_database, register,
)

AVATAR = PROFILE + "/avatar"


def test_patch_is_partial_and_visible_only_to_caller(client):
    initial, first = register(client, "first@example.com", "CREATE", activeRole="TAKE")
    other, second = register(client, "second@example.com", "TAKE")
    edits = {
        "firstName": "Elif", "lastName": "Yılmaz", "preference": "BOTH", "operatingCity": "İzmir",
        "occupation": "Öğrenci", "skills": ["Gece çekimi", "Kadraj"],
        "description": "Ürün fotoğrafçılığı yapıyorum.", "preferredTaskTypes": ["PRODUCT_PHOTO"],
    }
    response = client.patch(PROFILE, headers=first, json=edits)
    assert response.status_code == 200
    assert response.json() == {**initial, **edits}
    for field, cleared in (("occupation", None), ("skills", []), ("description", ""), ("preferredTaskTypes", [])):
        edits[field] = cleared
        changed = client.patch(PROFILE, headers=first, json={field: cleared})
        assert changed.json() == {**initial, **edits}
    assert client.get(PROFILE, headers=second).json() == other
    assert client.get(PROFILE, headers=first).json() == {**initial, **edits}


def test_invalid_profile_and_immutable_attributes_have_no_side_effects(client):
    profile, auth = register(client, activeRole="TAKE")
    for invalid in [
        {"firstName": ""}, {"lastName": None}, {"operatingCity": "Van"}, {"operatingCity": None},
        {"occupation": "Unknown"}, {"skills": None}, {"skills": ["Kadraj", "Kadraj"]},
        {"skills": [" IŞIK ", "ışık"]}, {"skills": ["İş", "iş"]}, {"skills": [" "]},
        {"skills": ["x" * 41]}, {"skills": [str(n) for n in range(11)]}, {"skills": ["x\x00y"]},
        {"preferredTaskTypes": ["OTHER"]}, {"preferredTaskTypes": ["PRODUCT_PHOTO", "PRODUCT_PHOTO"]},
        {"description": "x" * 1001}, {"description": "a\x00b"}, {"id": "another"}, {"preference": "ADMIN"},
        {"selfDeclared": False}, {"email": "change@example.com"}, {"hasAvatar": True},
    ]:
        assert_problem(client.patch(PROFILE, headers=auth, json=invalid), 400, "INVALID_INPUT")
    assert client.get(PROFILE).json() == profile
    client.cookies.clear()
    assert client.patch(PROFILE, json={"lastName": "Kaya"}).status_code == 401


def photo_file(kind="PNG"):
    file = BytesIO()
    image = Image.new("RGB", (460, 400), "coral")
    exif = Image.Exif()
    exif[270] = "sensitive-location"
    image.save(file, format=kind, exif=exif)
    return ("photo." + kind.lower(), file.getvalue(), "image/" + kind.lower())


def test_avatar_upload_sanitizes_input_and_delete_clears_bytes(client, database):
    profile, auth = register(client)
    assert client.get(AVATAR).status_code == 404
    for kind in ("PNG", "JPEG"):
        uploaded = client.put(AVATAR, headers=auth, files={"photo": photo_file(kind)})
        assert uploaded.json() == {**profile, "hasAvatar": True}
        result = client.get(AVATAR)
        assert "no-store" in result.headers["cache-control"] and result.headers["content-type"] == "image/jpeg"
        image = Image.open(BytesIO(result.content))
        assert image.format == "JPEG" and image.size == (384, 384)
        assert not image.getexif() and b"sensitive-location" not in result.content
    assert client.delete(AVATAR, headers=auth).json() == profile
    assert client.get(AVATAR).status_code == 404
    with database.connect() as db:
        assert db.scalar(select(accounts.c.avatar)) is None


def test_invalid_or_forged_avatar_upload_cannot_replace_photo(client):
    _, auth = register(client)
    photo = photo_file()
    assert client.put(AVATAR, files={"photo": photo}, headers=auth).status_code == 200
    before = client.get(AVATAR).content
    assert client.put(AVATAR, files={"photo": photo}).status_code == 403
    assert client.delete(AVATAR).status_code == 403
    for files in (
        {"photo": ("broken.png", b"not a photo", "image/png")},
        {"photo": ("huge.png", b"X" * (MAX_AVATAR_BYTES + 1), "image/png")},
        [("photo", photo), ("photo", photo)], {"other": photo},
    ):
        assert_problem(client.put(AVATAR, files=files, headers=auth), 400, "INVALID_AVATAR")
    assert client.get(AVATAR).content == before


def test_avatar_disclosure_follows_application_and_assignment(client):
    creator, owner = register(client, "a@example.com")
    applicant, worker = register(client, "b@example.com", activeRole="TAKE")
    withdrawn, other = register(client, "c@example.com", activeRole="TAKE")
    for headers in (owner, worker, other):
        assert client.put(AVATAR, files={"photo": photo_file()}, headers=headers).status_code == 200

    def read(subject, headers):
        return client.get(f"/api/v1/profiles/{subject['id']}/avatar", headers=headers).status_code

    assert read(applicant, owner) == read(creator, worker) == 403
    task = client.post("/api/v1/tasks", headers=owner, json={
        "title": "Storefront", "description": "Photograph the permitted storefront.",
        "city": "Ankara", "category": "STOREFRONT_PHOTO", "budgetKurus": 1000,
        "requiredEvidence": "Photo of the storefront", "permissionConfirmed": True,
    }).json()
    path = f"/api/v1/tasks/{task['id']}"
    body = {"version": task["version"]}
    chosen = client.post(path + "/applications", headers=worker, json=body).json()
    rejected = client.post(path + "/applications", headers=other, json=body).json()
    assert read(applicant, owner) == read(withdrawn, owner) == 200
    assert read(creator, worker) == read(applicant, other) == 403
    assert client.post(f"{path}/applications/{rejected['id']}/withdraw", headers=other).status_code == 200
    assert read(withdrawn, owner) == 403
    visible = {a["workerId"]: a for a in client.get(f"{path}/applications", headers=owner).json()}
    assert visible[withdrawn["id"]]["workerName"] is None
    assert visible[applicant["id"]]["workerName"] is not None
    assert client.post(path + "/assignment", headers=owner, json={"applicationId": chosen["id"]}).status_code == 200
    assert read(creator, worker) == read(applicant, owner) == 200
    assert read(creator, other) == read(applicant, other) == 403


def test_legacy_upgrade_retains_accounts_preferences_and_unmapped_data(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'legacy.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(BACKEND / "alembic.ini"))
    command.upgrade(config, "0005_payment_milestones")
    engine = create_database_engine(url)
    try:
        with engine.begin() as db:
            db.execute(text(
                "INSERT INTO accounts (id, email, password_hash, role, operating_city) VALUES "
                "('a', 'ada@example.com', :password, 'EMPLOYER', 'Rize'),"
                "('b', 'b@example.com', :password, 'TASK_TAKER', ' Istanbul ')"
            ), {"password": password_hash.hash(PASSWORD)})
        command.upgrade(config, "head")
        with engine.connect() as db:
            assert db.execute(text(
                "SELECT preference, role, operating_city, legacy_city FROM accounts "
                "JOIN role_profiles ON accounts.id=role_profiles.account_id ORDER BY accounts.id"
            )).all() == [("CREATE", "CREATE", None, "Rize"), ("TAKE", "TAKE", "İstanbul", " Istanbul ")]
        with TestClient(create_app(engine), base_url=ORIGIN, headers={"Origin": ORIGIN}) as session:
            credentials = {"email": "ada@example.com", "password": PASSWORD}
            assert_problem(session.post(LOGIN, json={**credentials, "activeRole": "TAKE"}), 403, "ROLE_NOT_REGISTERED")
            login = session.post(LOGIN, json={**credentials, "activeRole": "CREATE"}).json()
            assert login["activeRole"] == "CREATE" and login["registeredRoles"] == ["CREATE"]
            assert login["profile"]["firstName"] is None and login["profile"]["operatingCity"] is None
            auth = {"X-CSRF-Token": login["csrfToken"]}
            assert session.patch(PROFILE, headers=auth, json={"description": "Test"}).status_code == 200
            assert_problem(session.post(PROFILES, headers=auth, json={"activeRole": "TAKE"}), 409, "PROFILE_INCOMPLETE")
            updated = session.patch(PROFILE, headers={"X-CSRF-Token": login["csrfToken"]}, json={
                "firstName": "Ada", "lastName": "Kaya", "operatingCity": "Bursa",
            })
            assert updated.json()["operatingCity"] == "Bursa"
    finally:
        engine.dispose()


@pytest.mark.parametrize("source", ["CREATE", "TAKE"])
def test_profile_migration_retains_private_choices_until_owner_resolves(tmp_path, monkeypatch, source):
    url = f"sqlite:///{(tmp_path / 'conflicting.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(BACKEND / "alembic.ini"))
    command.upgrade(config, "0010_profiles")
    engine = create_database_engine(url)
    try:
        with engine.begin() as db:
            db.execute(text(
                "INSERT INTO accounts (id, email, password_hash) VALUES ('dual','dual@example.com',:hash)"
            ), {"hash": password_hash.hash(PASSWORD)})
            db.execute(text(
                "INSERT INTO role_profiles (account_id, role, first_name, last_name, operating_city, avatar) "
                "VALUES ('dual','CREATE','Ada','Kaya','Ankara',:photo),"
                "('dual','TAKE','Ece','Kaya','Antalya',NULL)"
            ), {"photo": b"creator-photo"})
            db.execute(text("UPDATE role_profiles SET occupation='legacy', skills=:tags WHERE role='CREATE'"),
                       {"tags": '["legacy skill"]'})
        command.upgrade(config, "head")
        with TestClient(create_app(engine), base_url=ORIGIN, headers={"Origin": ORIGIN}) as session:
            credentials = {"email": "dual@example.com", "password": PASSWORD, "activeRole": "CREATE"}
            login = session.post(LOGIN, json=credentials).json()
            headers = {"X-CSRF-Token": login["csrfToken"]}
            profile = login["profile"]
            assert profile["firstName"] == "Ada" and profile["hasAvatar"]
            assert profile["skills"] == [] and profile["occupation"] is None
            assert [row["activeRole"] for row in profile["identityChoices"]] == ["CREATE", "TAKE"]
            assert "creator-photo" not in str(profile)
            assert session.get(AVATAR + "?identitySource=CREATE").content == b"creator-photo"
            assert session.get(AVATAR + "?identitySource=TAKE").status_code == 404
            switch = session.post(SWITCH, headers=headers, json={"activeRole": "TAKE"}).json()
            assert switch["profile"]["firstName"] == "Ece" and not switch["profile"]["hasAvatar"]
            assert session.get(AVATAR).status_code == 404
            headers = {"X-CSRF-Token": switch["csrfToken"]}
            blocked = session.patch(PROFILE, headers=headers, json={"firstName": "Replace"})
            assert_problem(blocked, 409, "IDENTITY_CHOICE_REQUIRED")
            assert_problem(session.delete(AVATAR, headers=headers), 409, "IDENTITY_CHOICE_REQUIRED")
            choice = {"identitySource": source}
            mixed = session.patch(PROFILE, headers=headers, json={**choice, "firstName": "Conflict"})
            assert_problem(mixed, 400, "INVALID_INPUT")
            resolved = session.patch(PROFILE, headers=headers, json=choice).json()
            selected = profile if source == "CREATE" else switch["profile"]
            assert resolved == {**selected, "identityChoices": []}
            assert_problem(session.patch(PROFILE, headers=headers, json=choice), 409, "IDENTITY_ALREADY_RESOLVED")
            assert session.get(AVATAR + "?identitySource=CREATE").status_code == 404
            assert session.get(AVATAR).status_code == (200 if resolved["hasAvatar"] else 404)
            assert session.post(LOGIN, json=credentials).json()["profile"] == resolved
        with engine.connect() as db:
            assert db.scalar(select(choices.c.role)) is None
            assert db.scalar(select(accounts.c.first_name)) == resolved["firstName"]
    finally:
        engine.dispose()


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_patch_persists_postgresql_profile_values(monkeypatch):
    url = os.environ["BOOTSTRAP_TEST_DATABASE_URL"]
    migrate_database(url, monkeypatch)
    engine = create_database_engine(url)
    email = f"us02-{uuid4().hex}@example.com"
    try:
        with TestClient(create_app(engine), base_url=ORIGIN) as browser:
            _, auth = register(browser, email, activeRole="TAKE")
            changes = {"operatingCity": "İstanbul", "occupation": "Öğrenci", "skills": ["Kadraj"]}
            assert browser.patch(PROFILE, headers=auth, json=changes).status_code == 200
        with engine.connect() as db:
            stored = db.execute(select(
                accounts.c.operating_city, profiles.c.occupation, profiles.c.skills,
            ).join_from(profiles, accounts, profiles.c.account_id == accounts.c.id).where(accounts.c.email == email)).one()
            assert stored == ("İstanbul", "Öğrenci", ["Kadraj"])
    finally:
        with engine.begin() as db:
            db.execute(delete(accounts).where(accounts.c.email == email))
        engine.dispose()
