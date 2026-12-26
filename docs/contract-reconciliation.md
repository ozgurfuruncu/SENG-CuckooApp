# Contract baseline and later-feature decisions

The running contract follows the checked-out [OpenAPI](../api/openapi.yaml).
The assessed `sprint-3` tag uses API `0.2.1-draft`, with simulated hold and
release, private evidence, and required city for new task takers.
Post-tag `develop` uses API `0.3.0-draft`. PR #63 replaces the hold endpoint
with `POST /tasks/{taskId}/payment`, changes `Task.paymentSimulationStatus`
to `Task.paymentStatus`, and adds `GET /me/payment-stats`. Migration
`0005_payment_milestones` maps existing state and backfills the simulated
ledger. [Assessed OpenAPI](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-3/api/openapi.yaml) ·
[Payment decision](decisions/ADR-003-payment-milestones.md) ·
[Sprint 4 handoff](sprint-4-handoff.md)

The old /jobs app, WORKER/ADMIN roles and three-category flow were removed from the
working tree during authorized cleanup. Their source history and the archived
3.0 contract remain recoverable; they are not an alternate current API.

For later reviewed issues, resolve these existing specification questions before
implementation:

- Retention of abandoned evidence and any backup copies before using real photos.
- Participant task history, caller-only application statuses and applicant name visibility.

The active scope is `VEHICLE_PHOTO_CHECK`. Employers select one task taker,
fund the task using the simulated provider, review private evidence and
approve completion. US-11 cancellation and US-12 task history are specified
in OpenAPI for later implementation. Occupation, skills and operating city
are self-declared. Ratings, recommendations and messaging remain deferred.

The draft API baseline is a Sprint 1 deliverable; full endpoint implementation is
not. No additional product scope or real-money integration is introduced by cleanup.
