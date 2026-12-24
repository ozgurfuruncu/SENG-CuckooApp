# Cuckoo · Team 5 course readiness

**25 December 2026 · [Final candidate and evidence](submissions/final.md)**

The team reports completing the local review. [PR #71](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71) carries the candidate. The [Actions report](evidence/final-tests.md), [SonarQube analysis](evidence/final-sonar.md), [upgrade results](evidence/final-upgrade.md) and issue decisions in the index supersede the earlier pending items below. Protected integration, promotion, tag verification and the human course deliverables remain separate.
**23 December 2026 · Current review candidate · API 0.6.0 · Alembic 0012_revisions**

Start with the [team walkthrough](teammate-review.md), [profile and revision decisions](decisions/ADR-005-shared-identity-and-revisions.md) and [verification record](pilot-verification.md). The candidate passed 165 backend tests, 39 frontend tests, 7 contract checks and 16 browser cases locally. The production Compose rehearsal used local HTTPS. Teammate review, remote checks and the course evidence items below still need completion before submission. The following baseline predates the shared identity and correction changes.

**21 December 2026 baseline · Local pilot · API 0.5.0 · Alembic 0010_profiles**

**23 December update** · The [revised requirements](pilot-requirements.md), [six architecture views](diagrams/pilot.md), [team walkthrough](teammate-review.md) and [new verification results](pilot-verification.md) supersede the corresponding gaps and local test counts in this dated assessment. The older review ZIP predates this pass. The team still needs to review the revised artifacts, reconcile issue descriptions, check prototype playback, collect human usability and contribution evidence, and complete CI, static analysis and submission review.

**Ready for a supervised teammate walkthrough. Hold the merge and the final submission.** A fresh copy starts, persists data and completes the two-person journey. The primary risk to the assessment is that the documents, GitHub work items and review evidence still describe different releases. No overall grade is inferred.

Use [the walkthrough](teammate-review.md) to reproduce the product. The candidate is the local working tree on `feature/60-pilot-marketplace` based on [4319c30](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/4319c304baa3ac688ed1f275a8f88c3ddefad4c8). The base commit alone omits the pilot. During this check the GitHub connector returned no published pilot branch or open PR. The ZIP is for inspection. Keep the repository's history and the three assessed tags intact.

## Assessment basis

The sources are the supplied **BM 321 Semester Team Project Specification and Assessment Rubric v2** (pp. 1–3), **SENG 321 Revised Assignment Sprint 1** (pp. 2, 4–11, 13–17) and **SENG 321 Assignment Sprint 2** (pp. 2–11, 14–18). The campus equipment examples illustrate the method. They do not set the scope of Cuckoo. The delivery schedule and grading criteria below are separate views of the course.

| Delivery stage · BM p. 2 | Evidence found | What remains for this candidate |
| --- | --- | --- |
| Sprint 1 · week 2 · 15% | [Submission record](submissions/README.md), [proposal and boundary](submissions/Cuckoo_Sprint1_Submission.md), [MIT license](../LICENSE), [RACI](team-raci.md), [backlog](product-backlog.md), [workflow](branch-process.md) and [tag 39dccc7](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-1). | Preserve those records. Update the current scope and boundary for the operator, invitations, two profiles and absence of funding. Check that the course accepts the current personal GitHub namespace if an organization-owned repository is expected. |
| Sprint 2 · week 5 · 20% | [Submission and prototype links](submissions/sprint-2.md), [SRS](sprint-2-srs.md), [estimated backlog](sprint-2-backlog.md), [quality matrix](sprint-2-quality.md), [Figma handoff](../prototypes/sprint-2/README.md) and [tag cb34a67](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-2). | The assessed artifacts describe the earlier vehicle scenario, simulated payment and prototype. Publish a dated pilot revision and annotated flows for success, failure, conflict, empty, loading and authorization states. Check shared Figma playback with a teammate. |
| Sprint 3 · week 8 · 25% | [Assessed MVP](submissions/sprint-3.md), [tag 2b2177c](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-3), [earlier Actions run](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49286040163) and [current CI workflow](../.github/workflows/ci.yml). Local unit coverage passes 50%. | Run GitHub Actions on the new commit. Prior runs cannot verify an uncommitted change. The configured coverage threshold measures the Python application. Frontend tests run separately without a line-coverage gate. |
| Final · week 10 · 40% | One-command local demo and automated integration/browser results reproduced below. The [production runbook](pilot-operations.md) covers separate HTTPS deployment. | No current SonarQube analysis or technical-debt report found. Supply reports for the reviewed commit, a demonstrable system link or agreed local demo access, a timed jury demonstration, architecture defense and final evidence index. |

## Rubric assessment · BM p. 3

| Criterion | Readiness | Action and proposed lead |
| --- | --- | --- |
| Requirements and backlog · 20 | Partial. [ADR-004](decisions/ADR-004-photo-pilot.md) establishes product direction, while the active issue criteria and older SRS still reference holds and releases. | **Elif and Aslı** reconcile [#60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60) and [#61](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61). Record which criteria are superseded, retained or deferred. Map each change to acceptance scenarios, estimates, priority, owner, dependencies, tests and the PR. Do not close payment requirements as implemented by a budget. |
| C4 and UML · 25 | Material mismatch. The [container diagram](diagrams/sprint-2/c4-container.md) describes the demo, the [lifecycle](diagrams/sprint-2/lifecycle.md) includes a payment guard, and the [domain view](diagrams/sprint-2/domain.md) predates role profiles. | **Emmanuel and Özgür** publish current context/container and relevant component, sequence, state and data views. Include deployment boundaries, role-specific authorization and a denied path. Use the trace table below to link the diagrams. |
| Live demo and Docker · 20 | Strong local evidence. Fresh build, two-person journey, revision, restart and database failure/recovery passed. | **Emir and Jumanah** repeat on the presentation laptop using a fresh project. Prepare two browser contexts, two invitations and harmless sample images. Keep a tested backup and practice restoration. |
| Presentation and defense · 20 | Unverified. Working software cannot demonstrate the team's explanation or timing. | **All six members** rehearse the outline below within the instructor's time limit. Record duration, questions, presenters and fixes. |
| Peer assessment and individual contribution · 15 | Historical evidence exists. No current pilot PR, real teammate approval or complete final contribution packet was verified. | **Aslı and each member** collect individual issue, commit, review, test, documentation and presentation links, stand-ups, impediments, retrospectives and peer evidence. Review actual contributions with the [named RACI](team-raci.md). |

The repository is public under an individual account with `main` as default. Public branch metadata showed [main](https://api.github.com/repos/ozgurfuruncu/SENG-CuckooApp/branches/main) at `31ae8f5` and [develop](https://api.github.com/repos/ozgurfuruncu/SENG-CuckooApp/branches/develop) at `4319c30`, both protected with five checks. They are **backend**, **Stack A backend**, **OpenAPI 3.1 validation**, **Stack A frontend** and **Stack A Compose smoke**. The [historical audit](audits/sprint1-final-evidence.json) records the approval rule. Current reviewer-count and bypass settings require owner-level confirmation. No settings were changed.

## What changed since the course baseline

This table is a review aid for the current [OpenAPI contract](../api/openapi.yaml). Preserve the IDs when updating the SRS. No new team acceptance or estimates are implied.

| Prior requirement | Implemented rule and API | Evidence and open documentation work |
| --- | --- | --- |
| FR-001–004, 017 · identity | `registerUser` creates one invited identity and one profile. `registerRoleProfile` adds the second. `createSession` and `switchRole` require that profile. | [Tests](../backend/tests/test_dual_participation.py). Document the difference between an account, registered role, active session and task relationship. |
| FR-005–007 · marketplace | `createTask`, `listTasks`, `getTask`, `updateTask` and `deleteTask` support three permitted photo categories in five cities. An owner may edit or delete an open task only before any application. | [Tests](../backend/tests/test_tasks.py). Replace the vehicle-only model and specify the exact ₺1–₺100,000 budget in integer kuruş. |
| FR-008–010 · participation | `applyForTask`, `listMyApplications`, `withdrawApplication`, `listTaskApplications` and `assignTask` separate management from participation. Only one applicant can be selected. | [Tests](../backend/tests/test_applications.py). Include self-application denial, withdrawal and competing assignment in the flow. |
| FR-011–014 · delivery | The simulated funding operation is retired. Assignment permits direct `submitTaskEvidence`, followed by `reviewTaskEvidence` and possible revision. No real money moves. | [Evidence tests](../backend/tests/test_evidence.py) and [ledger tests](../backend/tests/test_payments.py). Remove the hold prerequisite and release effects from current stories and diagrams. Preserve historical records. |
| FR-015–017 · cancellation and privacy | `cancelTask` requires a reason before first evidence. `getTaskHistory` and private data access depend on the task relationship. The participating role controls inbox access. | [Privacy tests](../backend/tests/test_privacy.py). Add explicit stories for role enrollment, assignment messages, reporting, retention, invitation and recovery. |

**Normal path for the jury.** An operator issues an email-bound invitation. The browser talks to nginx on the same origin. FastAPI verifies the session, active role, ownership and task state. PostgreSQL stores the application and assignment in the modular monolith. Assignment opens the private thread. An upload starts review. A revision can return to review, and approval closes the task.

**Failure path for the jury.** First register only the taker profile. The same valid password with the creator role returns `403 ROLE_NOT_REGISTERED`. Add the creator profile explicitly. Even with both profiles, applying to a task owned by the same identity is forbidden. Link the interaction to [identity routes](../backend/app/identity/routes.py), [application routes](../backend/app/applications/routes.py), [the schema migration](../backend/migrations/versions/0010_profiles.py) and [the live browser journey](../frontend/tests/pilot/journey.spec.ts).

## Local automated test report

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

NFR-PRIV-01 and the assignment portion of NFR-INT-01 have automated evidence. Replace the obsolete payment-atomicity condition with a current review rule. NFR-A11Y-01 still needs keyboard and focus checks through signed-in screens. NFR-USE-01 needs two unassisted human walkthroughs. Automated journeys do not establish either result in full.

## Decisions and release order

1. **Before requesting integration** · Keep a reviewable feature branch and the original history. Include new untracked files, migrations and intended deletions. Review the diff for secrets, test data and unrelated files. Link the actual issue scope and get the team to reconcile the superseded product requirements. The ZIP is unsuitable as a replacement repository.
2. **Before merging to develop** · Attach reproduction steps, the commit SHA, backend unit and integration reports, browser report and screenshots. Exercise the upgrade on a disposable database copy. Require at least one real teammate review addressing correctness, tests and contract impact, then all required checks on the candidate. Recheck protection enforcement. See [the branch process](branch-process.md).
3. **Before promoting to main and submitting** · Use a reviewed promotion PR. Resolve the documentation gaps. Run SonarQube on the reviewed revision, record project, SHA, date, quality gate, findings, duplication and technical debt, then link fixes or justified deferrals. No current analysis was available here. Supply reviewable reports, final demo access, the team and role owners, trace links, presentation and peer evidence in a submission index. Tag the assessed commit after review and CI. Preserve earlier sprint tags.
4. **Before admitting real users** · The production Compose definition passed configuration validation with placeholder settings. The earlier TLS and restore rehearsal predates role profiles. Rehearse the current revision with HTTPS, restricted database credentials, backup and restore, retention, monitoring and named support operators. See [operations](pilot-operations.md). The classroom demo can run locally. BM p. 2 requires one startup command and does not prescribe the number of Compose files.

### Rehearsal order

Elif explains the problem, permission boundaries and budgets. Aslı shows traceability and contribution evidence. Emir starts Docker and verifies health. Özgür demonstrates the two profiles and task journey. Emmanuel explains why one identity has two role records, how assignment prevents conflicting selection, and where private evidence is stored. Jumanah demonstrates a denied action, unit coverage and recovery. Rehearse who answers questions on trade-offs, retention, the limitations of local tests and technical debt.
