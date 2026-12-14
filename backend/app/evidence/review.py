from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import update

from ..foundation.problems import Problem, problem_spec
from ..identity.account import Profile, Role
from ..identity.routes import current_profile, require_role
from ..payments.ledger import release_second_half
from ..tasks.model import PaymentStatus, Task, TaskStatus, fetch_task, require_task_owner, task_from_row, tasks
from .model import evidence_submissions


router = APIRouter(tags=["Task reviews"])
Principal = Annotated[Profile, Depends(current_profile)]


class ReviewRequest(BaseModel):
    decision: Literal["APPROVE", "REQUEST_REVISION"]
    evidenceId: str = Field(min_length=1)
    note: str = Field(default="", max_length=500)

    @model_validator(mode="after")
    def require_revision_reason(self) -> "ReviewRequest":
        if self.decision == "REQUEST_REVISION" and not self.note.strip():
            raise ValueError("A revision requires a reason")
        return self


def review_conflict() -> Problem:
    return Problem(409, "EVIDENCE_REVIEW_CONFLICT", "Review requires the current evidence submission and an active hold")


@router.post(
    "/tasks/{taskId}/review",
    operation_id="reviewTaskEvidence",
    summary="Employer approves evidence or requests revised evidence",
    response_description="Review recorded and task updated",
    responses={
        400: problem_spec("Invalid request fields or input"),
        401: problem_spec("Authentication required or invalid"),
        403: problem_spec("User is not permitted to perform this operation"),
        404: problem_spec("Requested resource not found"),
        409: problem_spec("Domain conflict or invalid lifecycle transition"),
    },
)
def review_task_evidence(request: Request, taskId: str, body: ReviewRequest, actor: Principal) -> Task:
    require_role(actor, Role.EMPLOYER)
    with request.app.state.database_engine.begin() as connection:
        task = fetch_task(connection, taskId, lock=True)
        require_task_owner(actor, task)
        if task.status != TaskStatus.EVIDENCE_SUBMITTED or task.payment_status != PaymentStatus.FIRST_HALF_RELEASED:
            raise review_conflict()

        reviewed_at = datetime.now(UTC)
        evidence_id = connection.scalar(
            update(evidence_submissions).where(
                evidence_submissions.c.id == body.evidenceId,
                evidence_submissions.c.task_id == taskId,
                evidence_submissions.c.review_decision.is_(None),
            ).values(
                review_decision=body.decision,
                review_note=body.note.strip() or None,
                reviewed_at=reviewed_at,
                reviewer_id=actor.id,
            ).returning(evidence_submissions.c.id),
        )
        if evidence_id is None:
            raise review_conflict()

        if body.decision == "APPROVE":
            release_second_half(connection, request.app.state.payment_provider, task)
            changes = {
                "status": TaskStatus.COMPLETED,
                "payment_status": PaymentStatus.FULLY_RELEASED,
                "terminal_at": reviewed_at,
            }
        else:
            changes = {"status": TaskStatus.REVISION_REQUESTED}
        reviewed_task = connection.execute(
            update(tasks).where(tasks.c.id == taskId).values(**changes).returning(tasks),
        ).one()
        return task_from_row(reviewed_task)
