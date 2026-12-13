import asyncio
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine, delete, select
from sqlalchemy.exc import SQLAlchemyError

from ..tasks.model import TaskStatus, as_utc, tasks
from .model import evidence_submissions


RETENTION_PERIOD = timedelta(days=30)
PURGE_INTERVAL_SECONDS = 3600
log = logging.getLogger(__name__)


def evidence_is_expired(terminal_at: datetime | None, *, now: datetime | None = None) -> bool:
    return terminal_at is not None and as_utc(terminal_at) <= (now or datetime.now(UTC)) - RETENTION_PERIOD


def purge_expired_evidence(engine: Engine, *, now: datetime | None = None) -> int:
    cutoff = (now or datetime.now(UTC)) - RETENTION_PERIOD
    expired_tasks = select(tasks.c.id).where(
        tasks.c.status.in_((TaskStatus.COMPLETED, TaskStatus.CANCELLED)),
        tasks.c.terminal_at <= cutoff,
    )
    with engine.begin() as connection:
        # The photo foreign key deletes these submissions' image bytes in the same transaction.
        result = connection.execute(delete(evidence_submissions).where(
            evidence_submissions.c.task_id.in_(expired_tasks),
        ))
    return result.rowcount


async def maintain_evidence_retention(engine: Engine, stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            await asyncio.wait_for(stop.wait(), timeout=PURGE_INTERVAL_SECONDS)
        except TimeoutError:
            try:
                await asyncio.to_thread(purge_expired_evidence, engine)
            except SQLAlchemyError:
                log.warning("Evidence purge failed. It will be retried on the next scheduled run.")
