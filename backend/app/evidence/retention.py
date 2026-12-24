import asyncio
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine, delete, select, update, or_, and_
from sqlalchemy.exc import SQLAlchemyError

from ..tasks.model import TaskStatus, as_utc, tasks, record_event
from .model import evidence_submissions, evidence_photos, version_photos


RETENTION_PERIOD = timedelta(days=30)
PURGE_INTERVAL_SECONDS = 3600
log = logging.getLogger(__name__)


def evidence_is_expired(terminal_at: datetime | None, *, now: datetime | None = None) -> bool:
    return terminal_at is not None and as_utc(terminal_at) <= (now or datetime.now(UTC)) - RETENTION_PERIOD


def purge_expired_evidence(engine: Engine, *, now: datetime | None = None) -> int:
    cutoff = (now or datetime.now(UTC)) - RETENTION_PERIOD
    expired_tasks = select(tasks.c.id).where(
        tasks.c.status.in_((TaskStatus.COMPLETED, TaskStatus.CANCELLED, TaskStatus.EXPIRED)),
        tasks.c.terminal_at <= cutoff,
    )
    with engine.begin() as connection:
        # Also clear photo bytes on SQLite test connections without FK cascades.
        if connection.dialect.name == "sqlite":
            versions = select(evidence_submissions.c.id).where(evidence_submissions.c.task_id.in_(expired_tasks))
            connection.execute(delete(version_photos).where(version_photos.c.evidence_id.in_(versions)))
            connection.execute(delete(evidence_photos).where(evidence_photos.c.evidence_id.in_(versions)))
        result = connection.execute(delete(evidence_submissions).where(
            evidence_submissions.c.task_id.in_(expired_tasks),
        ))
    return result.rowcount


def maintain_private_data(engine: Engine, *, now: datetime | None = None):
    from ..applications.conversations import messages
    from ..applications.model import task_applications
    from ..identity.security import purge_auth

    now = now or datetime.now(UTC)
    with engine.begin() as db:
        stale = select(tasks.c.id).where(
            tasks.c.terminal_at.is_(None),
            or_(tasks.c.last_activity_at <= now - timedelta(days=90),
                and_(tasks.c.status == TaskStatus.OPEN, tasks.c.requested_by <= now)),
        ).with_for_update(skip_locked=True)
        for task_id in db.scalars(stale).all():
            db.execute(update(tasks).where(tasks.c.id == task_id).values(status=TaskStatus.EXPIRED, terminal_at=now))
            record_event(db, task_id, None, TaskStatus.EXPIRED)
        expired = select(tasks.c.id).where(tasks.c.terminal_at <= now - RETENTION_PERIOD)
        db.execute(delete(messages).where(messages.c.task_id.in_(expired)))
        db.execute(update(task_applications).where(
            task_applications.c.task_id.in_(expired), task_applications.c.note.is_not(None),
        ).values(note=None))
        db.execute(update(tasks).where(tasks.c.terminal_at <= now - RETENTION_PERIOD,
                   or_(tasks.c.private_instructions.is_not(None), tasks.c.cancellation_reason.is_not(None))
                   ).values(private_instructions=None, cancellation_reason=None))
    purge_expired_evidence(engine, now=now)
    purge_auth(engine)


async def maintain_evidence_retention(engine: Engine, stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            await asyncio.wait_for(stop.wait(), timeout=PURGE_INTERVAL_SECONDS)
        except TimeoutError:
            try:
                await asyncio.to_thread(maintain_private_data, engine)
            except SQLAlchemyError:
                log.warning("Evidence purge failed. It will be retried on the next scheduled run.")
