import os
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.pool import StaticPool

from app.main import create_app
from app.foundation.database import create_database_engine

BACKEND = Path(__file__).resolve().parents[1]
CONTRACT = yaml.safe_load((BACKEND.parent / "api/openapi.yaml").read_text(encoding="utf-8"))


@pytest.fixture()
def bootstrap_engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    yield engine
    engine.dispose()


def test_healthy_database_matches_contract_and_creates_no_business_tables(bootstrap_engine):
    with TestClient(create_app(bootstrap_engine)) as client:
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "database": "up"}
        Draft202012Validator(CONTRACT["components"]["schemas"]["HealthResponse"]).validate(response.json())
    assert inspect(bootstrap_engine).get_table_names() == []


def test_database_failure_matches_contract_without_leaking_details(bootstrap_engine):
    with TestClient(create_app(bootstrap_engine)) as client:
        with patch.object(bootstrap_engine, "connect", side_effect=OperationalError(
            "secret-dsn", {}, Exception("private-password-and-database-details")
        )):
            response = client.get("/api/v1/health")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "down"}
    Draft202012Validator(CONTRACT["components"]["schemas"]["HealthUnavailable"]).validate(response.json())
    assert "secret" not in response.text and "password" not in response.text


def test_application_owned_engine_is_disposed_after_shutdown(bootstrap_engine):
    with patch("app.main.create_database_engine", return_value=bootstrap_engine) as factory:
        with patch.object(bootstrap_engine, "dispose", wraps=bootstrap_engine.dispose) as dispose:
            with TestClient(create_app()) as client:
                assert client.get("/api/v1/health").status_code == 200
                dispose.assert_not_called()
            factory.assert_called_once_with()
            dispose.assert_called_once_with()


def test_injected_engine_remains_owned_by_the_caller(bootstrap_engine):
    with patch.object(bootstrap_engine, "dispose", wraps=bootstrap_engine.dispose) as dispose:
        with TestClient(create_app(bootstrap_engine)) as client:
            assert client.get("/api/v1/health").status_code == 200
        dispose.assert_not_called()


@pytest.mark.parametrize("method,path", [
    ("GET", "/jobs"), ("POST", "/jobs"), ("GET", "/users/me"),
    ("POST", "/auth/register"), ("GET", "/api/v1/me/payment-stats"),
    ("POST", "/api/v1/tasks/sample/payment"), ("GET", "/api/v1/jobs"),
])
def test_unimplemented_business_routes_are_not_exposed(bootstrap_engine, method, path):
    with TestClient(create_app(bootstrap_engine)) as client:
        assert client.request(method, path).status_code == 404


def test_generated_contract_matches_implemented_slice(bootstrap_engine):
    schema = create_app(bootstrap_engine).routes[-1].app.openapi()
    assert set(schema["paths"]) == set(CONTRACT["paths"])
    for path, methods in schema["paths"].items():
        assert set(methods) == set(CONTRACT["paths"][path]) - {"parameters"}
        for method, actual in methods.items():
            expected = CONTRACT["paths"][path][method]
            assert actual["operationId"] == expected["operationId"]
            assert {k for k in actual["responses"] if k.startswith("2")} == {
                k for k in expected["responses"] if k.startswith("2")
            }
            def queries(op):
                return {p["name"] for p in op.get("parameters", []) if p.get("in") == "query"}
            assert queries(actual) == queries(expected)
            assert actual.get("security", []) == expected.get("security", CONTRACT["security"])


def test_city_required_for_each_active_role():
    validator = Draft202012Validator({
        "$ref": "#/components/schemas/RegisterRequest", "components": CONTRACT["components"],
    })
    for role in ("CREATE", "TAKE"):
        signup = dict(firstName="Ada", lastName="Kaya", email="name@example.com", password="temporary",
                      invitationToken="token", activeRole=role)
        assert not validator.is_valid(signup)
        assert not validator.is_valid(dict(signup, operatingCity="Other"))
        assert validator.is_valid(dict(signup, operatingCity="Ankara"))
        assert not validator.is_valid(dict(signup, operatingCity="Ankara", activeRole="BOTH"))


def test_session_role_upgrade_preserves_credentials_and_expiry(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'roles.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(BACKEND / "alembic.ini"))
    command.upgrade(config, "0008_threads")
    engine = create_database_engine(url)
    try:
        with engine.begin() as db:
            for preference in ("CREATE", "TAKE", "BOTH"):
                db.execute(text(
                    "INSERT INTO accounts (id, email, password_hash, preference) "
                    "VALUES (:pref, :email, 'test', :pref)"
                ), {"pref": preference, "email": f"{preference}@example.com"})
                db.execute(text(
                    "INSERT INTO auth_sessions (digest, account_id, idle_until, expires_at) "
                    "VALUES (:digest, :pref, '2030-01-01 01:00:00', '2030-01-01 02:00:00')"
                ), {"pref": preference, "digest": "token-" + preference})
            original = db.execute(text("SELECT * FROM auth_sessions ORDER BY account_id")).all()
        command.upgrade(config, "head")
        with engine.connect() as db:
            assert db.execute(text(
                "SELECT digest, account_id, idle_until, expires_at FROM auth_sessions ORDER BY account_id"
            )).all() == original
            assert dict(db.execute(text("SELECT account_id, active_role FROM auth_sessions")).all()) == {
                "CREATE": "CREATE", "TAKE": "TAKE", "BOTH": "TAKE",
            }
            assert db.execute(text("SELECT account_id, role FROM role_profiles ORDER BY account_id")).all() == [
                ("BOTH", "TAKE"), ("CREATE", "CREATE"), ("TAKE", "TAKE"),
            ]
        for invalid in ("BOTH", None):
            with pytest.raises(IntegrityError), engine.begin() as db:
                db.execute(text("UPDATE auth_sessions SET active_role = :role"), {"role": invalid})
    finally:
        engine.dispose()


def test_profile_upgrade_matches_participation_and_realigns_existing_sessions(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'profiles.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(BACKEND / "alembic.ini"))
    command.upgrade(config, "0009_roles")
    engine = create_database_engine(url)
    try:
        with engine.begin() as db:
            for person in ("author", "dual", "applicant"):
                db.execute(text(
                    "INSERT INTO accounts (id, email, password_hash, first_name, operating_city, avatar) "
                    "VALUES (:person, :email, 'test', :person, 'Bursa', :photo)"
                ), {"person": person, "email": f"{person}@example.com", "photo": b"original"})
            db.execute(text(
                "INSERT INTO tasks (id, employer_id, assigned_worker_id, title, description, city, category, "
                "budget_kurus, required_evidence, permission_confirmed, status, created_at, last_activity_at) VALUES "
                "('a', 'author', 'dual', 'Title', 'Task', 'Bursa', 'PRODUCT_PHOTO', 100, 'Photo', 1, "
                "'ASSIGNED', '2026-01-01', '2026-01-01'),"
                "('b', 'dual', NULL, 'Title', 'Task', 'Bursa', 'PRODUCT_PHOTO', 100, 'Photo', 1, "
                "'OPEN', '2026-01-01', '2026-01-01')"
            ))
            db.execute(text(
                "INSERT INTO task_applications (id, task_id, worker_id, submitted_at) "
                "VALUES ('pending', 'b', 'applicant', '2026-01-01')"
            ))
            db.execute(text(
                "INSERT INTO auth_sessions (digest, account_id, active_role, idle_until, expires_at) "
                "VALUES ('existing', 'author', 'TAKE', '2030-01-01', '2030-01-02')"
            ))
        command.upgrade(config, "head")
        with engine.connect() as db:
            assert db.execute(text(
                "SELECT account_id, role FROM role_profiles JOIN accounts ON account_id = accounts.id "
                "WHERE avatar = :photo AND first_name = account_id "
                "AND operating_city = 'Bursa' ORDER BY account_id, role"
            ), {"photo": b"original"}).all() == [
                ("applicant", "TAKE"), ("author", "CREATE"), ("dual", "CREATE"), ("dual", "TAKE"),
            ]
            assert db.scalar(text("SELECT active_role FROM auth_sessions WHERE digest = 'existing'")) == "CREATE"
    finally:
        engine.dispose()


def test_sprint_migration_retains_identity_data_and_rejects_lossy_downgrades(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'migrations.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(BACKEND / "alembic.ini"))
    command.upgrade(config, "0002_identity")
    engine = create_database_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(text(
                "INSERT INTO accounts (id, email, password_hash, role) "
                "VALUES ('existing', 'existing@example.com', 'test-only', 'EMPLOYER')"
            ))
        command.upgrade(config, "head")
        command.upgrade(config, "head")
        expected_tables = [
            "accounts", "alembic_version", "evidence_photos", "evidence_submissions", "payment_entries",
            "task_applications", "tasks", "role_profiles", "identity_choices", "evidence_version_photos",
        ]
        assert set(expected_tables + ["task_messages", "task_events", "auth_sessions", "auth_tokens"]) == set(inspect(engine).get_table_names())
        with engine.connect() as connection:
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0012_revisions"
            assert connection.execute(text("SELECT skills FROM role_profiles WHERE account_id = 'existing'")).scalar_one() == "[]"
        with pytest.raises(RuntimeError, match="snapshot"):
            command.downgrade(config, "0005_payment_milestones")
    finally:
        engine.dispose()


@pytest.mark.skipif(not os.environ.get("BOOTSTRAP_TEST_DATABASE_URL"), reason="PostgreSQL integration URL not supplied")
def test_postgresql_connectivity_migrations_and_health(monkeypatch):
    url = os.environ["BOOTSTRAP_TEST_DATABASE_URL"]
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(Config(str(BACKEND / "alembic.ini")), "head")
    command.upgrade(Config(str(BACKEND / "alembic.ini")), "head")
    engine = create_database_engine(url)
    try:
        assert engine.dialect.name == "postgresql"
        with engine.connect() as connection:
            assert connection.execute(text("SELECT 1")).scalar_one() == 1
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0012_revisions"
        with TestClient(create_app(engine)) as client:
            assert client.get("/api/v1/health").json() == {"status": "ok", "database": "up"}
    finally:
        engine.dispose()


def test_pilot_catalogs_match_the_browser_and_contract():
    import json
    import re
    from typing import get_args

    from app.identity.account import City, Occupation, PreferredTaskType
    from app.tasks.model import TaskCategory

    source = (BACKEND.parent / "frontend/src/pilot/client.tsx").read_text(encoding="utf-8")
    schemas = CONTRACT["components"]["schemas"]
    for model, variable, annotation in (
        ("City", "cities", City), ("Occupation", "occupations", Occupation),
    ):
        choices = schemas[model]["enum"]
        assert choices == list(get_args(annotation))
        declared = re.search(rf"export const {variable} = (\[.*?\]);", source, re.S)
        assert declared and json.loads(re.sub(r",\s*\]", "]", declared[1])) == choices
    assert schemas["TaskCategory"]["enum"] == [category.value for category in TaskCategory]
    assert set(get_args(PreferredTaskType)) == set(schemas["TaskCategory"]["enum"])
    skill = Draft202012Validator(schemas["Skill"])
    assert skill.is_valid("Gece çekimi") and not skill.is_valid("x" * 41)
