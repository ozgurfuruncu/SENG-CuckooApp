# Sprint 4 handoff

**Updated 21 December 2026 · Carryover for team planning**

The [invitation pilot decision](decisions/ADR-004-photo-pilot.md) supersedes the development baseline below on the pilot branch. See the [operations guide](pilot-operations.md).

Start Sprint 4 from protected `develop`. The assessed Sprint 3 version is the
annotated `sprint-3` tag at `2b2177c`. It includes required city at task-taker
signup, editing that city in Profile, and the live journey through private
evidence, revision, and simulated payment release. CI ran 125 backend tests,
37 backend unit tests at 58.23% line coverage, and the live browser journey
with zero skips. All five jobs passed.
[Assessed version](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-3) ·
[Promotion PR #58](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58) ·
[Assessed CI](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49286040163)

Emir's promotion approval references `b69100f`. Jumanah's QA evidence in
separately approved PR #64 then brought the promotion head to `fcfeaae`.
After promotion, PR #65 added the verified publication record on `main`.
The reviewed report and CI for the tagged commit are recorded in the
submission index.
[Promotion approval](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58#pullrequestreview-6330324230) ·
[QA documentation review](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/64#pullrequestreview-6330460723) ·
[Sprint 3 publication record](submissions/README.md#sprint-3-final-submission-and-release-verification)

## Starting point in develop

PR #63 merged the simulated milestone-payment implementation at `434d962`
after the assessed tag. It includes migration `0005_payment_milestones`,
the current OpenAPI `0.3.0-draft`, and employer payment stats. The active
endpoint is `POST /tasks/{taskId}/payment`, followed by evidence and final
approval. The application uses the simulated provider. CI for
`434d962` passed all five jobs, with 143 backend tests, 39 unit tests
at 60.29% backend line coverage, and one live browser acceptance test.
[PR #63](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/63) ·
[Exact-head approval](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/63#pullrequestreview-6331537705) ·
[Develop CI](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49298246833)

Jumanah recorded [QA evidence for the merged payment workflow](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61#issuecomment-7894843600).
ADR-003 and issue #61
still call for Product Owner, technical and QA acceptance of the post-tag
contract. Record that decision against the implemented revision before
promoting the payment change. Use separate Compose projects for reproducing
the submitted tag and testing the current migration.
[ADR-003](decisions/ADR-003-payment-milestones.md) ·
[Payment specification](specs/payment-milestones.md) · [Development setup](development.md)

## Sprint 4 work

The live carryover issues are on the
[Sprint 4 milestone](https://github.com/ozgurfuruncu/SENG-CuckooApp/milestone/1).
The order and [team assignments](sprint-4-task-distribution.md) are proposed for kickoff. Reuse the linked stories
for contract work and acceptance evidence.

| Order | Work and proposed owners | Completion evidence |
| --- | --- | --- |
| 1 | **Accept simulated milestone payments.** Elif and Emmanuel confirm the deployed contract with Jumanah. Özgür and Emir verify the integration and reports. [#61](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61) | Record acceptance of the merged implementation and migration. Confirm old data upgrades, both release milestones, permission denials, ledger totals and employer-only stats against PostgreSQL and the live browser. |
| 2 | **Merged UI follow-ups for the existing API.** Özgür and Jumanah. [#60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60#issuecomment-7697946358) | [PR #69](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/69) merged at `b85a564`. Jumanah verified the single create-task action, combined employer refresh, retained task-taker refresh, and simulated balance display. Items 4 and 5 of #60 still need contract review. |
| 3 | **Implement cancellation after reviewing the policy.** Emmanuel and Özgür with Elif and Jumanah. [US-11](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11) · [PAY-8](specs/payment-milestones.md#contract-and-behavior) | Settle eligible states and the return contract. Prove owner-only cancellation, one refund of the held remainder for an eligible funded task, consistent task and ledger state, and no writes on forbidden or repeated attempts. |
| 4 | **Add participant task history after the event contract is agreed.** Emmanuel and Özgür with Jumanah. [US-12](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/12) | Define actor visibility, events, ordering and the response. Verify that task participants see the agreed lifecycle events and unrelated accounts cannot read them. Keep private evidence content and payment-provider references out of the view. |
| 5 | **Refine My Applications and applicant names.** Elif and Emmanuel review the contract, then Özgür integrates it and Jumanah tests it. [#60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60) · [US-01](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/1) · [US-05](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/5) · [US-13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13) | Define a caller-only application list and statuses. Agree on the signup name fields, legacy-account fallback, and which applicant names the owning employer may see. Verify that unrelated accounts cannot read applications or private profile data. |
| Before using real photos | **Decide what to retain when tasks are abandoned and what to do with backup copies.** Elif, Emmanuel, Emir and Jumanah. [US-08](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/8) · [US-13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13) | Agree on deletion rules and how to verify them. The assessed demo uses synthetic uploads. |

Ratings, recommendations, email confirmation and broader product proposals
remain deferred pending prioritization. Real payments are outside the agreed
boundary. [Product backlog](product-backlog.md) · [MVP boundary](decisions/ADR-002-mvp-boundary.md)

## Repository closeout

- [Issue #54](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/54) is
  complete through PR #55. The active docs now distinguish the Sprint 3 tag
  from the post-tag payment contract.
- [PR #67](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/67) brought
  the [Sprint 3 submission](submissions/sprint-3.md) and the status corrections
  from [PR #66](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/66) to
  `main` at `31ae8f5`. [PR #68](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/68)
  brought the Sprint 4 handoff to `develop` at `9a498b1`.
- Official submission and instructor acceptance stay with Aslı and the team.
  Use the matching release evidence when preparing the course submission.
  [Submission index](submissions/README.md#sprint-3-final-submission-and-release-verification)
