# Feature specification — Milestone payments and employer payment stats

Issue: [#61](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61). Source: product owner direction in conversation, 2026-12-14. Decision:
[ADR-003](../decisions/ADR-003-payment-milestones.md). Sequenced after the
Sprint 3 submission (PR #58). No real money is moved.

## Contract and behavior

| ID | Rule |
| --- | --- |
| PAY-1 | A new task has `paymentStatus: NOT_FUNDED`. Assignment does not change it. |
| PAY-2 | `POST /tasks/{taskId}/payment`: only the owning EMPLOYER may call it, only while the task is `ASSIGNED` and `NOT_FUNDED`. In one transaction it charges the full `proposedCompensation`, pays the first half to the assigned taker and sets `FIRST_HALF_RELEASED`. Returns `TaskPayment`. |
| PAY-3 | The first half is `floor(total_kuruş / 2)`; the second half is the remainder, so halves always add up to the total. |
| PAY-4 | Evidence can be submitted only when `paymentStatus` is `FIRST_HALF_RELEASED` (previously `HELD_SIMULATED`). |
| PAY-5 | Review `APPROVE` pays the held second half to the taker and sets `COMPLETED` + `FULLY_RELEASED`. `REQUEST_REVISION` keeps the half held. |
| PAY-6 | Every movement is a ledger entry (`CHARGE`, `PAYOUT`, `REFUND`) with the provider name, provider reference and an idempotency key `{taskId}:{milestone}`. A milestone can occur only once per task. |
| PAY-7 | `TaskPayment` exposes `totalAmount`, `releasedToTaker`, `heldAmount`, `refundedToEmployer`, `provider: SIMULATED` and the disclaimer. |
| PAY-8 | Cancellation policy (contract only; `cancelTask` is not implemented): a `FIRST_HALF_RELEASED` task refunds the held half and becomes `REMAINDER_REFUNDED`. |
| STAT-1 | `GET /me/payment-stats` (EMPLOYER only) returns, for the caller's own tasks only: `totalFunded`, `releasedToTakers`, `currentlyHeld`, `refundedToEmployer` and task counts per `PaymentStatus`. |

## Exceptional behaviors

- No or invalid token → 401. TASK_TAKER funding or reading stats → 403. Employer
  who does not own the task → 403. Unknown task → 404.
- Funding a task that is not `ASSIGNED`/`NOT_FUNDED` (already funded, OPEN,
  completed) → 409 `PAYMENT_FUNDING_CONFLICT`.
- If the provider raises an error, the transaction rolls back: no status change
  and no ledger entries. The response is 502 `PAYMENT_PROVIDER_ERROR`.
- A zero-amount task is funded without calling the provider; ledger entries are still recorded with amount 0.

## Test evidence before implementation

Backend (pytest): funding happy path with ledger amounts; odd-kuruş split;
repeat funding 409; OPEN task 409; taker 403; non-owner 403; unknown task 404;
evidence blocked before funding; approval releases the second half; revision
keeps it held; provider failure rolls back; a fake provider records the calls
with idempotency keys (proves the provider can be replaced); stats are scoped to
the caller; stats for a taker 403; migration upgrade/downgrade; contract parity.
Frontend: typecheck/build and existing unit tests updated to the new field.

## Agent boundaries

No real provider SDK, card data, KYC or payout accounts. Do not implement
`cancelTask`. Keep the disclaimer visible in the UI.

## Delivery mapping

Reviewed [PR #63](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/63) merged
into `develop` at `434d962` after #58 and the assessed `sprint-3` tag.
[Develop CI](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49298246833)
Changed operations: `fundTaskPayment` (replaces `simulatePaymentHold`),
`getEmployerPaymentStats` (new); the `Task` schema field is renamed.
