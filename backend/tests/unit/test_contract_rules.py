from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from app.applications.conversations import Send, thread
from app.evidence.routes import require_upload_state, require_evidence_participant
from app.foundation.problems import Problem
from app.identity.account import ProfileUpdate
from app.tasks.model import NewTask, require_version, require_task_owner, TaskStatus


@pytest.mark.parametrize("bad", [None, "", "Bolu", "   "])
def test_profile_city_cannot_be_cleared_or_set_outside_pilot(bad):
    with pytest.raises(ValidationError):
        ProfileUpdate(operatingCity=bad)


@pytest.mark.parametrize("value", [False, True, 0, -100, 99, 10000001, 1.001, "500", float("inf"), float("nan")])
def test_invalid_currency(value):
    with pytest.raises(ValidationError) as error:
        task_data(value)
    assert error.value.errors()[0]["loc"] == ("budgetKurus",)


def task_data(amount):
    return NewTask(title="Photo set", description="Photograph the product on the table",
                   requiredEvidence="Two photos", permissionConfirmed=True, budgetKurus=amount,
                   city="Ankara", category="PRODUCT_PHOTO", requestedBy=datetime.now(UTC)+timedelta(days=1))


@pytest.mark.parametrize("amount", [100, 10501, 10000000])
def test_exact_kurus(amount):
    assert task_data(amount).values()["budget_kurus"] == amount


@pytest.mark.parametrize("content", ["", " ", "x"*2001, "abc\x00xyz"])
def test_message_text_must_be_usable(content):
    with pytest.raises(ValidationError):
        Send(text=content, clientId="test")


@pytest.mark.parametrize("status", list(TaskStatus))
def test_evidence_and_thread_access_by_relationship(status):
    task = SimpleNamespace(id="a", employer_id="owner", assigned_worker_id="worker", version=1,
                           terminal_at=None, status=status)
    db = MagicMock()
    db.execute.return_value.one_or_none.return_value = task
    owner, worker, other = [SimpleNamespace(id=name) for name in ["owner", "worker", "other"]]
    require_task_owner(owner, task)
    for actor in [other, worker]:
        with pytest.raises(Problem):
            require_task_owner(actor, task)
    with pytest.raises(Problem):
        require_version(task, 2)
    with pytest.raises(Problem):
        require_evidence_participant(task, other)
    with pytest.raises(Problem):
        thread(db, "a", other, "CREATE")
    for actor, role in ((owner, "CREATE"), (worker, "TAKE")):
        with pytest.raises(Problem) as mismatch:
            thread(db, "a", actor, "TAKE" if role == "CREATE" else "CREATE")
        assert mismatch.value.body.code == "ROLE_REQUIRED"
        require_evidence_participant(task, actor)
        if status in (TaskStatus.EXPIRED, TaskStatus.CANCELLED):
            with pytest.raises(Problem):
                thread(db, "a", actor, role)
        else:
            assert thread(db, "a", actor, role) == task
    if status in (TaskStatus.ASSIGNED, TaskStatus.REVISION_REQUESTED):
        require_upload_state(task, worker)
    else:
        with pytest.raises(Problem):
            require_upload_state(task, worker)
    with pytest.raises(Problem):
        require_upload_state(task, owner)


@pytest.mark.parametrize("field", ["title", "description", "requiredEvidence", "privateInstructions"])
def test_task_rejects_postgresql_invalid_text(field):
    data = task_data(500).model_dump()
    data[field] = "invalid input with control\x00characters"
    with pytest.raises(ValidationError):
        NewTask.model_validate(data)
