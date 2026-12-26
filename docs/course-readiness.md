# Cuckoo · Team 5 course readiness

## Sprint 4 evidence · 26 December 2026

**Sprint 4 published at `ac00a42` · API 0.6.0 · Alembic `0012_revisions`.** Start with the [submission index](submissions/final.md) for setup, ownership and review evidence. The [traceability matrix](submissions/final-traceability.md) identifies the tests and remaining gaps for each requirement.

| Milestone | Verified evidence |
| --- | --- |
| Pilot integration | [PR #71](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71) merged at `d931fae` after teammate review. All five [develop checks](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51848774101) passed. |
| Requirements traceability | [PR #72](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/72) merged at [`d68e66a`](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/d68e66abb47ee345d349644282545b42b4bc938f). All five [develop checks](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51908253328) passed. |
| Original tests and technical debt | The [test report](evidence/final-tests.md) records 165 backend passes including 82 unit cases, 39 frontend passes, 7 contract checks and 16 browser passes. The [SonarQube baseline](evidence/final-sonar.md) evaluated zero conditions and lists 11 open findings. Both reports cover `2ad335b`. |
| Publication | [PR #73](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/73) merged at `ac00a42`. All five [main checks](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51923985996) passed. The [receipt](submissions/final.md#publication) records the verified annotated `sprint-4` tag. |
| Updates after publication | [Verification at `a50b519`](evidence/sprint-4-followup.md) covers #75–77. All five [develop checks](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51940720425) passed. SonarQube closed both credential findings and retained nine UI findings. |

The [earlier assessment](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/e9c28700146628b60bd7dcf74542997c618646da/docs/course-readiness.md) recommended waiting for review and CI on the 21–23 December local builds. The integration records above supersede that recommendation. The [historical test results](#historical-local-tests) preserve the earlier measurements.

## Assessment basis

The sources are the supplied **BM 321 Semester Team Project Specification and Assessment Rubric v2** (pp. 1–3), **SENG 321 Revised Assignment Sprint 1** (pp. 2, 4–11, 13–17) and **SENG 321 Assignment Sprint 2** (pp. 2–11, 14–18). The campus equipment examples illustrate the method. They do not set the scope of Cuckoo. The delivery schedule and grading criteria below are separate views of the course.

| Delivery stage · BM p. 2 | Evidence | Scope and later work |
| --- | --- | --- |
| Sprint 1 · week 2 · 15% | [Submission record](submissions/README.md), [proposal and boundary](submissions/Cuckoo_Sprint1_Submission.md), [MIT license](../LICENSE), [RACI](team-raci.md), [backlog](product-backlog.md), [workflow](branch-process.md) and [tag 39dccc7](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-1). | The [pilot requirements](pilot-requirements.md) describe the revised scope, invitations and role enrollment. |
| Sprint 2 · week 5 · 20% | [Submission and prototype links](submissions/sprint-2.md), [SRS](sprint-2-srs.md), [estimated backlog](sprint-2-backlog.md), [quality matrix](sprint-2-quality.md), [Figma handoff](../prototypes/sprint-2/README.md) and [tag cb34a67](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-2). | The assessed prototype documents the earlier vehicle scenario and simulated payment. See the [pilot architecture](diagrams/pilot.md) for the budget-only workflow. |
| Sprint 3 · week 8 · 25% | [Assessed MVP](submissions/sprint-3.md), [tag 2b2177c](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-3) and [earlier Actions run](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49286040163). | The [CI workflow](../.github/workflows/ci.yml) measures backend unit coverage against a 50% minimum. Frontend tests run separately. |
| Final · week 10 · 40% | [One-command local setup](submissions/final.md#run-locally), [integration and browser tests](evidence/final-tests.md), [upgrade results](evidence/final-upgrade.md) and [updated technical debt](evidence/sprint-4-followup.md). | The course pilot uses synthetic data locally. The [operations guide](pilot-operations.md) covers prerequisites for external use. |

## Rubric assessment · BM p. 3

| Criterion | Evidence | Scope and limitations |
| --- | --- | --- |
| Requirements and backlog · 20 | [ADR-004](decisions/ADR-004-photo-pilot.md) and [ADR-005](decisions/ADR-005-shared-identity-and-revisions.md) define the pilot. The [acceptance decisions](submissions/final.md#reconciled-acceptance-criteria) reconcile #60, #11 and #61. | The pilot retires payment actions and retains historical entries. Acceptance of ADR-003 remains separate. |
| C4 and UML · 25 | The [six pilot views](diagrams/pilot.md) cover context, containers, components, data relationships, task states and an authorization denial. | The [Sprint 2 diagrams](diagrams/sprint-2) describe the earlier design, including the simulated payment guard. |
| Live demo and Docker · 20 | The [Compose and browser checks](evidence/final-tests.md) cover startup, assignment, corrections and completion. | Use the [local walkthrough](teammate-review.md) to reproduce the workflow. The database outage and recovery measurements below cover the earlier build. |
| In-class assessment · 20 | Unverified. | Assessed separately by the instructors. |
| Peer assessment and individual contribution · 15 | The [contribution record](submissions/final.md#review-and-responsibility-record) links individual work and the [integration record](submissions/final.md#integration-evidence) links teammate reviews. | Compare contributions with the [named RACI](team-raci.md). Individual peer assessments remain private. |

The [branch process](branch-process.md) lists the required checks for `main` and `develop`. The [Sprint 1 audit](audits/sprint1-final-evidence.json) records the settings observed at that time.

## What changed since the course baseline

This table is a review aid for the current [OpenAPI contract](../api/openapi.yaml). Preserve the IDs when updating the SRS. No new team acceptance or estimates are implied.

| Prior requirement | Implemented rule and API | Verification |
| --- | --- | --- |
| FR-001–004, 017 · identity | `registerUser` creates one invited identity and one profile. `registerRoleProfile` adds the second. `createSession` and `switchRole` require that profile. | [Tests](../backend/tests/test_dual_participation.py). |
| FR-005–007 · marketplace | `createTask`, `listTasks`, `getTask`, `updateTask` and `deleteTask` support three permitted photo categories in five cities. An owner may edit or delete an open task only before any application. | [Tests](../backend/tests/test_tasks.py). |
| FR-008–010 · participation | `applyForTask`, `listMyApplications`, `withdrawApplication`, `listTaskApplications` and `assignTask` separate management from participation. Only one applicant can be selected. | [Tests](../backend/tests/test_applications.py). |
| FR-011–014 · delivery | The simulated funding operation is retired. Assignment permits direct `submitTaskEvidence`, followed by `reviewTaskEvidence` and possible revision. No real money moves. | [Evidence tests](../backend/tests/test_evidence.py) and [ledger tests](../backend/tests/test_payments.py). |
| FR-015–017 · cancellation and privacy | `cancelTask` requires a reason before first evidence. `getTaskHistory` and private data access depend on the task relationship. The participating role controls inbox access. | [Privacy tests](../backend/tests/test_privacy.py). |

**Task lifecycle.** An operator issues an email-bound invitation. The browser talks to nginx on the same origin. FastAPI verifies the session, active role, ownership and task state. PostgreSQL stores the application and assignment in the modular monolith. Assignment opens the private thread. An upload starts review. A revision can return to review, and approval closes the task.

**Authorization check.** If an account has only a taker profile, signing in as a creator with the correct password returns `403 ROLE_NOT_REGISTERED`. The creator role requires separate enrollment. Even with both profiles, applying to a task owned by the same identity is forbidden. See [identity routes](../backend/app/identity/routes.py), [application routes](../backend/app/applications/routes.py), [the schema migration](../backend/migrations/versions/0010_profiles.py) and [the live browser journey](../frontend/tests/pilot/journey.spec.ts).

## Historical local tests

**21 December 2026 · API 0.5.0 · Alembic `0010_profiles`.** The counts in this section belong to the earlier pilot. See the [23 December verification](pilot-verification.md) for shared profiles and revisions and the [CI report](evidence/final-tests.md) for the integrated implementation.

Tests used Windows 11, Python 3.12, PostgreSQL 16, Docker Engine 29.5.3, Compose 5.1.4, Linux containers and Chrome desktop and mobile emulation. Databases and invitation identities were disposable. The review copy used ports 15178 and 18098. Results apply to local source and have no GitHub run ID. The review bundle contains JUnit and coverage XML under `review-results/`.

| Check | Result | Scope |
| --- | --- | --- |
| Backend unit-only | **75 passed, 60.71%** | `python -m pytest tests/unit --cov=app --cov-fail-under=50`. 771 of 1,270 executable lines. This is the relevant unit measure. |
| Full backend | **148 passed, no skips, 97.48%** | `python -m pytest --cov=app --cov-fail-under=50` with separate PostgreSQL and HTTP acceptance databases. Includes the 75 unit tests. One Starlette TestClient deprecation warning. |
| Browser | **12 passed** | `npx playwright test --config playwright.acceptance.config.ts --reporter=line,junit --workers=2` against the extracted build. Role registration, cross-tab changes, isolation, logout, recovery, task management, filters, messaging, evidence, revision, cancellation and public-page Axe checks. |
| Contract and client | **7 contract checks and 21 frontend tests passed** | [Same-source verification](pilot-verification.md). Redocly, TypeScript and Vite production build passed. |
| Startup and persistence | **Passed** | [Guide step 2](teammate-review.md). Migration exited 0. A down/up cycle retained 12 identities, 16 profiles and two completed tasks at schema `0010_profiles`. |
| Availability · NFR-REL-01 | **Passed** | Stopped only the test database. The proxied health endpoint returned 503 with safe unavailable status and returned 200 after recovery. |
| Discovery · NFR-PERF-01 | **Local sample passed** | 1,000 synthetic open tasks, 20 authenticated clients, 60 seconds, 1 request/client/second. **1,200 requests, 0 errors, p95 146.7 ms**, max 199.0 ms. |

The discovery sample used one local Uvicorn process on Windows 11 with 16 logical CPUs and PostgreSQL 16.15 in Docker. Each client warmed all four queries, then rotated unfiltered, city, category and budget queries at 13 rows each. Timings measured the HTTP round trip directly to the API. This tests the illustrative 500 ms target in [the quality matrix](sprint-2-quality.md), without TLS or realistic WAN latency. It is not a production capacity guarantee.

The earlier tests covered NFR-PRIV-01 and the assignment portion of NFR-INT-01. NFR-A11Y-01 still needs keyboard and focus checks across signed-in screens. NFR-USE-01 calls for two unassisted human walkthroughs. The [traceability matrix](submissions/final-traceability.md#decisions-and-outstanding-evidence) records the limits of the available evidence.

## Release checklist

1. For subsequent Sprint 4 changes, verify teammate review and required checks on the latest promotion head under the [protected branch process](branch-process.md).
2. Verify the resulting `main` commit, tree and CI. Repeat the [analysis](evidence/sprint-4-followup.md) if the analyzed files changed.
3. Identify the update by its merge commit and checks. Preserve the published [Sprint 4 tag and receipt](submissions/final.md#publication).
