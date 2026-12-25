"""A thread is identified by its task. Assignment is immutable and defines both members."""
import logging
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, and_, func, insert, select, update

from ..evidence.retention import evidence_is_expired
from ..foundation.problems import Problem
from ..identity.account import ActiveRole, Profile, identity_profiles
from ..identity.routes import current_profile
from ..tasks.model import TaskCategory, TaskStatus, as_utc, fetch_task, tasks

router = APIRouter(tags=["Conversations"])
actor_type = Annotated[Profile, Depends(current_profile)]
messages = Table(
    "task_messages", MetaData(),
    Column("id", Integer, primary_key=True),
    Column("task_id", String(32)), Column("sender_id", String(32)),
    Column("client_id", String(64)), Column("body", String(2000)),
    Column("created_at", DateTime(timezone=True)), Column("read_at", DateTime(timezone=True)),
    Column("report_reason", String(500)),
)
closed = (TaskStatus.CANCELLED, TaskStatus.EXPIRED)


class Message(BaseModel):
    id: int
    taskId: str
    senderId: str
    text: str
    createdAt: AwareDatetime


class Conversation(BaseModel):
    taskId: str
    title: str
    peerName: str
    peerId: str
    hasAvatar: bool
    category: TaskCategory
    status: TaskStatus
    city: str
    budgetKurus: int | None
    unread: int
    readOnly: bool
    updatedAt: AwareDatetime


class Send(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=2000, pattern=r"^[^\x00]+$")
    clientId: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class Receipt(BaseModel):
    through: int = Field(gt=0, strict=True)


class Report(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    reason: str = Field(min_length=1, max_length=500, pattern=r"^[^\x00]+$")


def thread(db, task_id, actor, role: ActiveRole, *, lock=False):
    task = fetch_task(db, task_id, lock=lock)
    if not task.assigned_worker_id or actor.id not in (task.employer_id, task.assigned_worker_id):
        raise Problem(403, "FORBIDDEN", "Only assigned participants can access a conversation")
    if role != ("CREATE" if task.employer_id == actor.id else "TAKE"):
        raise Problem(403, "ROLE_REQUIRED", "Switch to the participating role")
    if task.status in closed or evidence_is_expired(task.terminal_at):
        raise Problem(404, "THREAD_CLOSED", "Conversation unavailable")
    return task


def present(row):
    return Message(id=row.id, taskId=row.task_id, senderId=row.sender_id,
                   text=row.body, createdAt=as_utc(row.created_at))


@router.get("/me/conversations", operation_id="listConversations")
def list_threads(request: Request, actor: actor_type) -> list[Conversation]:
    t, m, a = tasks.c, messages.c, identity_profiles.c
    creating = request.state.active_role == "CREATE"
    mine, peer = (t.employer_id, t.assigned_worker_id) if creating else (t.assigned_worker_id, t.employer_id)
    peer_profile = and_(a.account_id == peer, a.role == ("TAKE" if creating else "CREATE"))
    unread = select(func.count()).where(m.task_id == t.id, m.sender_id != actor.id, m.read_at.is_(None)).scalar_subquery()
    last = select(func.max(m.created_at)).where(m.task_id == t.id).scalar_subquery()
    timestamp = func.coalesce(last, t.last_activity_at, t.created_at).label("updated")
    query = select(t.id, t.title, t.status, t.terminal_at, a.first_name, a.last_name, a.account_id,
                   a.has_avatar, t.city, t.category, t.budget_kurus,
                   unread.label("unread"), timestamp).select_from(tasks.join(identity_profiles, peer_profile)).where(
        t.assigned_worker_id.is_not(None), t.status.not_in(closed),
        mine == actor.id,
    ).order_by(timestamp.desc(), t.id)
    with request.app.state.database_engine.connect() as db:
        return [
            Conversation(taskId=r.id, title=r.title, unread=r.unread,
                         peerId=r.account_id, hasAvatar=r.has_avatar, category=r.category, status=r.status,
                         city=r.city, budgetKurus=r.budget_kurus,
                         peerName=" ".join(filter(None, [r.first_name, r.last_name])) or "Katılımcı",
                         readOnly=r.status == TaskStatus.COMPLETED, updatedAt=as_utc(r.updated))
            for r in db.execute(query) if not evidence_is_expired(r.terminal_at)
        ]


@router.get("/tasks/{taskId}/messages", operation_id="listMessages")
def list_messages(request: Request, actor: actor_type, taskId: str,
                  before: int | None = Query(None, gt=0)) -> list[Message]:
    with request.app.state.database_engine.begin() as db:
        thread(db, taskId, actor, request.state.active_role, lock=True)
        query = select(messages).where(messages.c.task_id == taskId)
        if before is not None:
            query = query.where(messages.c.id < before)
        return [present(r) for r in db.execute(query.order_by(messages.c.id.desc()).limit(40))]


@router.post("/tasks/{taskId}/messages", operation_id="sendMessage", status_code=201)
def send(request: Request, actor: actor_type, taskId: str, body: Send) -> Message:
    with request.app.state.database_engine.begin() as db:
        task = thread(db, taskId, actor, request.state.active_role, lock=True)
        if task.status == TaskStatus.COMPLETED:
            raise Problem(409, "THREAD_READ_ONLY", "Completed conversations are read only")
        prior = db.execute(select(messages).where(
            messages.c.task_id == taskId, messages.c.sender_id == actor.id, messages.c.client_id == body.clientId,
        )).one_or_none()
        if prior:
            if prior.body != body.text:
                raise Problem(409, "MESSAGE_CONFLICT", "Message key already used")
            return present(prior)
        row = db.execute(insert(messages).values(
            task_id=taskId, sender_id=actor.id, body=body.text, client_id=body.clientId,
            created_at=datetime.now(UTC),
        ).returning(messages)).one()
        return present(row)


@router.post("/tasks/{taskId}/messages/read", operation_id="readMessages", status_code=204)
def mark_read(request: Request, actor: actor_type, taskId: str, body: Receipt):
    with request.app.state.database_engine.begin() as db:
        thread(db, taskId, actor, request.state.active_role, lock=True)
        m = messages.c
        if db.scalar(select(m.id).where(m.task_id == taskId, m.id == body.through)) is None:
            raise Problem(404, "MESSAGE_NOT_FOUND", "Message unavailable")
        db.execute(update(messages).where(m.task_id == taskId, m.id <= body.through,
                   m.read_at.is_(None), m.sender_id != actor.id).values(read_at=datetime.now(UTC)))


@router.post("/tasks/{taskId}/messages/{messageId}/report", operation_id="reportMessage", status_code=204)
def report(request: Request, actor: actor_type, taskId: str, messageId: int, body: Report):
    with request.app.state.database_engine.begin() as db:
        thread(db, taskId, actor, request.state.active_role, lock=True)
        m = messages.c
        flagged = db.scalar(update(messages).where(
            m.id == messageId, m.task_id == taskId, m.sender_id != actor.id, m.report_reason.is_(None),
        ).values(report_reason=body.reason).returning(m.id))
        if flagged is None:
            raise Problem(404, "MESSAGE_NOT_FOUND", "Message unavailable or already reported")
    logging.getLogger(__name__).warning("Conversation review required for message %d", flagged)
