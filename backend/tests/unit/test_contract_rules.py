from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import jwt
import pytest
from pydantic import ValidationError

from app.applications.routes import ApplicationRequest, apply_for_task
from app.foundation.problems import Problem
from app.identity.account import Profile, ProfileUpdate, Role
from app.identity.security import create_signing_key, decode_token, encode_token
from app.simulated_payment.routes import simulate_payment_hold
from app.tasks.model import NewTask, PaymentSimulationStatus, TaskStatus
from app.tasks.routes import create_task


def test_profile_update_distinguishes_omission_from_explicit_clears():
    assert ProfileUpdate().model_dump(exclude_unset=True) == {}
    assert ProfileUpdate(operatingCity=None, occupation=None, skills=[]).model_dump(exclude_unset=True) == {
        "operating_city": None, "occupation": None, "skills": [],
    }
    assert ProfileUpdate(operatingCity="  Ankara ").model_dump(exclude_unset=True) == {
        "operating_city": "Ankara",
    }
    with pytest.raises(ValidationError):
        ProfileUpdate(operatingCity="   ")
    with pytest.raises(ValidationError):
        ProfileUpdate(skills=None)


@pytest.fixture
def new_task_fields():
    return {
        "title": "Exterior photo check",
        "description": "Capture the front and rear of the vehicle.",
        "city": "Ankara",
        "category": "VEHICLE_PHOTO_CHECK",
        "proposedCompensation": 0,
        "requiredEvidence": "Two photos",
        "permissionConfirmed": True,
    }


@pytest.mark.parametrize("field, value", [
    ("requiredEvidence", "   "),
    ("permissionConfirmed", 1),
    ("proposedCompensation", float("inf")),
    ("proposedCompensation", "0"),
    ("requestedBy", "2026-12-14T09:00:00"),
])
def test_new_task_rejects_values_outside_the_contract(new_task_fields, field, value):
    with pytest.raises(ValidationError) as error:
        NewTask.model_validate({**new_task_fields, field: value})
    assert error.value.errors()[0]["loc"] == (field,)


def test_new_task_accepts_zero_and_a_timestamp_with_an_offset(new_task_fields):
    task = NewTask.model_validate({**new_task_fields, "requestedBy": "2026-12-14T09:00:00+03:00"})
    assert task.proposedCompensation == 0
    assert task.requestedBy.astimezone(UTC) == datetime(2026, 12, 14, 6, tzinfo=UTC)


def test_task_taker_cannot_create_a_task_or_open_a_database_transaction(new_task_fields):
    task_taker = Profile(id="worker", role=Role.TASK_TAKER, selfDeclared=True)
    with pytest.raises(Problem) as error:
        create_task(None, NewTask.model_validate(new_task_fields), task_taker)
    assert (error.value.body.status, error.value.body.code) == (403, "FORBIDDEN")


def test_application_requires_a_declared_city_before_accessing_the_database():
    taker = Profile(id="worker", role=Role.TASK_TAKER, operatingCity="  ", selfDeclared=True)
    with pytest.raises(Problem) as error:
        apply_for_task(None, "task", ApplicationRequest(), taker)
    assert (error.value.body.status, error.value.body.code) == (400, "OPERATING_CITY_REQUIRED")


@pytest.mark.parametrize("owner, status, payment_status, expected", [
    ("another-owner", TaskStatus.ASSIGNED, PaymentSimulationStatus.NOT_HELD, (403, "FORBIDDEN")),
    ("employer", TaskStatus.OPEN, PaymentSimulationStatus.NOT_HELD, (409, "PAYMENT_HOLD_CONFLICT")),
    ("employer", TaskStatus.ASSIGNED, PaymentSimulationStatus.HELD_SIMULATED, (409, "PAYMENT_HOLD_CONFLICT")),
])
def test_rejected_simulated_holds_issue_no_update(owner, status, payment_status, expected):
    employer = Profile(id="employer", role=Role.EMPLOYER, selfDeclared=True)
    task = SimpleNamespace(employer_id=owner, status=status, payment_simulation_status=payment_status)
    connection = Mock()
    connection.execute.return_value.one_or_none.return_value = task
    engine = SimpleNamespace(begin=lambda: nullcontext(connection))
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(database_engine=engine)))
    with pytest.raises(Problem) as error:
        simulate_payment_hold(request, "task", employer)
    assert (error.value.body.status, error.value.body.code) == expected
    connection.execute.assert_called_once()
    assert connection.execute.call_args.args[0].is_select


def test_access_token_lifetime_and_signature(monkeypatch):
    monkeypatch.setenv("CUCKOO_JWT_SECRET", "x" * 32)
    signing_key = create_signing_key()
    token = encode_token("worker", signing_key)
    assert decode_token(token, signing_key) == "worker"
    claims = jwt.decode(token, signing_key, algorithms=["HS256"])
    assert claims["exp"] - claims["iat"] == timedelta(hours=1).total_seconds()
    with pytest.raises(jwt.InvalidSignatureError):
        decode_token(token, b"y" * 32)
