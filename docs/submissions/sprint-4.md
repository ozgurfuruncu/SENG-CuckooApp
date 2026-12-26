# Cuckoo — Sprint 4 Submission

**SENG 321 · Team 5 · Week 10 · 26 December 2026**

Sprint 4 expanded Cuckoo from a vehicle photography MVP into an invitation-only marketplace for permitted vehicle exterior, storefront and product photography. A creator can now select one applicant, exchange private messages, request a correction and approve the revised photos while keeping the original delivery available for review.

| Submission record | Verified reference |
| --- | --- |
| Project | [Cuckoo repository](https://github.com/ozgurfuruncu/SENG-CuckooApp) · Turkish-language web application |
| Assessed version | Annotated tag [`sprint-4`](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-4) · [`ac00a42281513d5cae176a573bc50f2d759b8e24`](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/ac00a42281513d5cae176a573bc50f2d759b8e24) |
| Publication | [Promotion and receipt · PR #73](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/73) · [All five checks passed on main](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51923985996) |
| Requirements | [Pilot acceptance criteria](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/docs/pilot-requirements.md) · [Requirements and test matrix](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/docs/submissions/final-traceability.md) |
| Technical baseline | [OpenAPI 0.6.0](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/api/openapi.yaml) · [Architecture diagrams](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/docs/diagrams/pilot.md) · PostgreSQL 16 · Alembic `0012_revisions` |

## 1. Sprint goal

The [Sprint 3 submission](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/docs/submissions/sprint-3.md) left cancellation, participant history and several usability improvements for Sprint 4. We completed those workflows and extended the pilot to Ankara, İstanbul, İzmir, Bursa and Antalya. We also changed how users participate. One person can create tasks and take other people's tasks through separately enrolled profiles on one account.

The team revised the payment requirement. A budget describes the creator's terms in Turkish lira. Assignment now opens delivery immediately, and approval completes the task. The pilot preserves historical ledger records and offers no funding, release, refund or real payment actions. [Pilot decision](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/docs/decisions/ADR-004-photo-pilot.md) · [Product Owner's decision](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61#issuecomment-8045311415)

## 2. Scope and user stories delivered

| Requirement | What users can do | Evidence |
| --- | --- | --- |
| PIL-1 · Identity and profiles | Register through a single-use invitation, recover access and switch between enrolled roles. Name, city and photo are shared. Introductions remain role-specific. Occupation, skills and operating city are self-declared. | [Role and account tests](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/backend/tests/test_dual_participation.py) |
| PIL-2 · Publishing and discovery | Publish a permitted photo request and filter listings by city, category and budget. Owners may edit or delete an open listing only before its first application. | [Task tests](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/backend/tests/test_tasks.py) |
| PIL-3 · Applications and cancellation | Track applications in **Başvurularım**, withdraw a pending application and select one applicant. The owner can cancel with a reason until the first delivery, including after assignment. This completes the US-11 carryover. | [Application tests](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/backend/tests/test_applications.py) · [Cancellation decision](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11#issuecomment-8046540115) |
| PIL-4 · Coordination and history | Assigned participants can exchange private messages and review task events. The owner and assigned taker can read task history through `getTaskHistory`, completing the US-12 carryover. | [History access rules](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/backend/app/tasks/routes.py) · [Privacy tests](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/backend/tests/test_privacy.py) |
| PIL-4 · Evidence and review | Submit one to five JPEG or PNG photos with notes. When the owner requests a correction, the taker can retain selected photos, replace others and submit a new version. Both parties can inspect earlier versions during retention. | [Evidence tests](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/backend/tests/test_evidence.py) |
| PIL-5 · Usability | Use responsive Turkish screens, retain a theme choice, recover from a failed session check and correct invalid fields without losing the rest of a form. | [Browser journeys](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/frontend/tests/pilot/journey.spec.ts) · [Public-page accessibility checks](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/frontend/tests/pilot/accessibility.spec.ts) |
| PIL-6 · Local operation | Start the stack with Docker Compose, apply migrations and check database readiness. The team also verified an upgrade from the previous assessed schema. | [Upgrade report](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/docs/evidence/final-upgrade.md) · [Health tests](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/backend/tests/test_api.py) |

## 3. Architecture and technical changes

The React and TypeScript client calls FastAPI through a same-origin proxy. The backend remains a modular monolith with one PostgreSQL database. Server-managed sessions identify the active profile. Authenticated writes require origin and CSRF checks, and the API checks ownership, participation and task state.

Two design decisions matter to the user experience.

- **One identity across roles.** A creator cannot apply to their own listing by switching to the taker profile. The API checks the underlying account as well as the active role. [Authorization sequence](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/docs/diagrams/pilot.md#sequence--why-the-owner-cannot-apply-under-a-second-profile)
- **Corrections preserve prior work.** Each correction creates a new submission version. It can reference retained photos from an earlier version. The owner reviews the current submission, and earlier photos, notes and feedback remain available within the retention period. [Shared identity and revision design](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/docs/decisions/ADR-005-shared-identity-and-revisions.md)

For the database upgrade, the team restored a clean Sprint 3 dump into an isolated volume and verified the path from `0004_private_evidence` through `0005_payment_milestones` to `0012_revisions`. [Ledger tests](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/backend/tests/test_payments.py) separately check preservation of historical entries.

## 4. Testing and acceptance evidence

All five [GitHub Actions jobs on the assessed commit](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51923985996) passed. The backend unit suite is a subset of the full backend suite.

| Check | Result at `ac00a42` |
| --- | --- |
| [Backend](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51923985996/job/160537637041) | 165 tests passed with 97.59% application line coverage. The 82 unit tests measured separately reached 59.30%, above the 50% course threshold. |
| [OpenAPI](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51923985996/job/160537637341) | Lint passed and all 7 contract tests passed. |
| [Frontend](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51923985996/job/160537637369) | 39 tests passed. TypeScript and the production build passed. |
| [Compose and Playwright](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51923985996/job/160537637394) | 16 cases passed across desktop and emulated mobile Chromium. |

The fifth job checks the backend result. It adds no test cases. The [test report](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/docs/evidence/final-tests.md) describes the eight scenarios run at both screen sizes, including stale edits, withdrawal, cancellation, password recovery and correction followed by approval.

## 5. Run and verify the assessed version

Use Docker with Linux containers, a fresh Compose project and synthetic data. From a terminal, check out the published version in a separate folder.

```sh
git clone --branch sprint-4 --single-branch https://github.com/ozgurfuruncu/SENG-CuckooApp.git cuckoo-sprint-4
cd cuckoo-sprint-4
docker compose -p cuckoo-s4-assessment up --build -d --wait --wait-timeout 240
```

Open [Cuckoo](http://127.0.0.1:5173) and check [API health](http://127.0.0.1:5173/api/v1/health). The health response should report `status` as `ok` and `database` as `up`. Generate two private registration links.

```sh
docker compose -p cuckoo-s4-assessment exec -T backend python -m app.identity.cli invite creator@example.com --link
docker compose -p cuckoo-s4-assessment exec -T backend python -m app.identity.cli invite taker@example.com --link
```

1. Open the links in separate browser profiles. Register **Görev veren** (creator) and **Görev alan** (taker) in the same pilot city.
2. Publish a request for two product photos. Apply from the taker account and check that private instructions are hidden until selection.
3. Select the applicant, exchange a message and submit two sample photos with notes.
4. Request another angle. Retain the first two photos, add a third and submit the correction. Verify that both versions remain visible, then approve the latest version.
5. On a separate task, cancel before the first delivery and check that the applicant sees the reason.

The [full walkthrough](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/docs/teammate-review.md) includes account recovery and persistence checks. Use the same project name throughout. Stop the stack with `docker compose -p cuckoo-s4-assessment down`.

## 6. Team contributions and review

| Team member | Responsibility and recorded contribution |
| --- | --- |
| Elif Nur Akbaş · Product Owner | Clarified [pilot scope and acceptance criteria](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71#issuecomment-8064861814) and approved integration. |
| Aslı Arıkoğlu · Scrum Master | Connected requirements, test evidence and open criteria in [PR #72](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/72) and reviewed the [submission documentation](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/74#pullrequestreview-6513371380). |
| Emmanuel Alabi · Technical Lead | Integrated the [pilot application, API and migrations](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/2ad335bf08c39e29c7288d75bcfc9e17ed1cd8da) and recorded the [verification evidence](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/81e7631). |
| Özgür Furuncuoğlu · Frontend | Addressed [dashboard and refresh controls](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/35d68ad) from the Sprint 3 acceptance review and proposed the Sprint 4 work allocation. |
| Jumanah Almodaen · QA | Recorded [pilot QA findings](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71#pullrequestreview-6508534510), clarified the submission index and [approved the assessed promotion](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/73#pullrequestreview-6513452377). |
| Emir Dizman · DevOps | Held responsibility for Compose, CI and upgrade evidence. After publication, contributed the [credential changes](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/75), [photo picker](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/76) and [skill suggestions](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/77). |

The [integration record](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/docs/submissions/final.md#review-and-responsibility-record) identifies agent-assisted work and individual contributions. [PR #71](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71) integrated the pilot, [PR #72](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/72) added traceability and [PR #74](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/74) refined the evidence before [PR #73](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/73) promoted the assessed version.

## 7. Technical debt and remaining limits

The [original SonarQube scan](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-4/docs/evidence/final-sonar.md) reported 11 findings, including two local database credential issues. The initial quality gate evaluated zero conditions. The [source comparison](https://github.com/ozgurfuruncu/SENG-CuckooApp/compare/2ad335b...ac00a42) shows that only documentation changed between the scan and the assessed tag.

The browser suite covers desktop and mobile emulation. Independent usability measurements, physical-device testing and long-running retention checks remain unverified. The course delivery runs locally with synthetic data. Public deployment, real payments, professional inspection and identity verification are outside its scope.

## 8. Sprint 4 updates after publication

The assessed tag remains at `ac00a42`. The team subsequently integrated separate local database credentials, searchable skill suggestions and photo previews with batch selection and removal. [PR #78](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/78) reconciled the documentation and [PR #79](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/79) tracks promotion of the updated pilot.

At [`81f45b8` on develop](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51997826623), all five checks passed. The backend suite grew to 169 tests, including 86 unit tests. The [follow-up report](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/81f45b8fb582fbfccc75a40fe47bf0cfa1ae155f/docs/evidence/sprint-4-followup.md) records both credential findings as fixed. With measured coverage imported, the SonarQube gate passed at 87.4% new-code coverage with zero new issues. Six existing button-type findings and three accessibility findings remain open.
