# ADR-003 — Milestone payment flow behind a replaceable provider

**Status:** Implemented in `develop` after the Sprint 3 tag by reviewed
[PR #63](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/63).
Record the final Product Owner, technical and QA acceptance in
[#61](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61).
Amends: [ADR-002](ADR-002-mvp-boundary.md) ("payment state is simulated")

The invitation pilot retires funding and freezes historical entries under [ADR-004](ADR-004-photo-pilot.md).

## Context / quality drivers

The Sprint 3 MVP has a single "simulated hold" step and a matching
`paymentSimulationStatus`. It does not describe how money would really move,
so a future real integration would have to redesign the domain and the API.
The product owner's intended flow:

1. When the employer confirms (assigns) a task taker, the employer funds the
   **full** price.
2. **Half** is paid to the task taker immediately.
3. The **remaining half** is paid after completion is confirmed (evidence approved).
4. If a funded task is cancelled, the taker keeps the released half and the
   still-held half is refunded to the employer.

Drivers: a realistic domain model now, a cheap swap to a real provider later,
and the continued MVP rule that no real money is moved (ADR-002, AGENTS.md rule 4).

## Decision

- Model the real flow in the domain: `PaymentStatus` =
  `NOT_FUNDED → FIRST_HALF_RELEASED → FULLY_RELEASED`, with
  `FIRST_HALF_RELEASED → REMAINDER_REFUNDED` on cancellation.
- Record every money movement in an append-only `payment_entries` ledger
  (`CHARGE`, `PAYOUT`, `REFUND`) in integer minor units (kuruş). The first half is
  `floor(total / 2)`; the second half is the remainder.
- All money movement goes through a `PaymentProvider` port
  (`charge`, `payout`, `refund`), each with an idempotency key
  `"{taskId}:{milestone}"`. The MVP ships only `SimulatedPaymentProvider`,
  which returns `sim_…` references and moves nothing. The provider is injected
  through `create_app`, so a real adapter replaces it without route changes.
- Rename the backend boundary `simulated_payment` → `payments`. Responses keep
  `provider: SIMULATED` and the `No real money is moved.` disclaimer.
- Add employer payment stats computed from the ledger.
- The cancellation refund rule is fixed in the contract for `cancelTask`, but the
  cancel endpoint stays unimplemented until its own story is approved.

## Considered alternatives

| Option | Why not chosen |
| --- | --- |
| Keep a single simulated hold | Does not reflect the intended product and forces a redesign later. |
| Fund automatically inside assignment | A real charge can fail or need user action (3-D Secure), so funding stays a separate, retryable employer step. |
| Integrate a real provider sandbox now | Out of MVP scope (ADR-002) and needs legal/KYC decisions. |
| Store derived balances on the task | Stats and audits would drift; the ledger is the single source. |

## Consequences and verification

- Breaking API change: `paymentSimulationStatus` → `paymentStatus`;
  `POST /tasks/{taskId}/payment-simulation/hold` → `POST /tasks/{taskId}/payment`.
  The frontend is updated in the same PR. Migration `0005` maps existing rows and
  backfills ledger entries.
- Provider calls happen inside the database transaction. With the simulated
  provider this is atomic. A real provider needs an outbox or webhook
  reconciliation; idempotency keys are already passed for that reason.
- Real payments still need a separate ADR covering provider choice, KYC,
  licensing and the legal review that ADR-002 excludes.
- Verification: contract-parity test, ledger and provider-call tests, negative
  authorization and state tests, and stats tests.

## Domain model and API change control

Issue: [#61](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61). Contract: `api/openapi.yaml` 0.3.0-draft. Spec:
[payment milestones](../specs/payment-milestones.md).
