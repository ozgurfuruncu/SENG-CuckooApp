# Cuckoo — Sprint 3 Submission

| | |
| --- | --- |
| **Project** | Cuckoo: a marketplace for bounded, permitted vehicle photo-check tasks |
| **Course** | SENG 321, Team 5 |
| **Sprint** | Sprint 3: first working MVP |
| **Dates** | Handoff recorded on 28 November 2026. Release verified on 14 December 2026. Official sprint dates are pending confirmation. |
| **Team** | Elif Nur Akbaş (Product Owner), Aslı Arıkoğlu (Scrum Master), Emmanuel Alabi (Technical Lead / backend), Özgür Furuncuoğlu (frontend), Jumanah Almodaen (QA), Emir Dizman (DevOps). [Team responsibilities](../team-raci.md) |
| **Repository** | https://github.com/ozgurfuruncu/SENG-CuckooApp, branch `main` |
| **Assessed commit** | `2b2177c6be2c1323937d5be0e17a15b0768ac5b4`, annotated tag [`sprint-3`](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-3), promoted by [PR #58](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58) |

The assessed application and API source are available at the tag. The
[release verification record](README.md#sprint-3-final-submission-and-release-verification)
links the final checks, reports, and publication evidence. [PR #65](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/65)
added that record after tagging.

## 1. Sprint Goal

Deliver the first working Cuckoo MVP. Two separate accounts, an employer and a task taker, complete one vehicle photo-check task end to end through a Turkish React UI backed by FastAPI and PostgreSQL. GitHub Actions verifies changes to the integration branches and enforces at least 50% backend unit-test coverage. [Sprint 3 plan](../sprint-3-plan.md)

## 2. Scope / User Stories Covered

The agreed scope is US-01–10 and US-13 ([MVP definition](../specs/sprint-3-mvp.md)). Owners below are the implementation owners from the WBS and PR authorship. Elif Nur Akbaş holds the backlog and acceptance-criteria ownership of every story.

| ID | User story / feature | Owner | Status | Related commits / PRs |
| --- | --- | --- | --- | --- |
| US-01 | Register and sign in with an enforced role. Task takers must give a city at signup (decision D9). | Emmanuel (API), Özgür (UI) | Done | #47, #49, #51, #52, #59 (`f8b099f`, `70ae4f9`) |
| US-02 | Task taker sets an operating city and optional self-declared occupation and skills | Emmanuel, Özgür | Done | #52 (`fc47d60`) |
| US-03 | Employer creates a vehicle photo-check task | Emmanuel, Özgür | Done | #52 (`fc47d60`) |
| US-04 | Task taker finds open tasks by city and category | Emmanuel, Özgür | Done | #52 (`fc47d60`) |
| US-05 | Task taker applies to an open task | Emmanuel, Özgür | Done | #52 (`fc47d60`) |
| US-06 | Employer selects exactly one applicant | Emmanuel, Özgür | Done | #52 (`fc47d60`) |
| US-07 | Employer records a simulated payment hold | Emmanuel, Özgür | Done | #52 (`fc47d60`) |
| US-08 | Assigned task taker submits private photo evidence | Emmanuel | Done | #53 (`d6a4720`), #57 (`7b6ca97`) |
| US-09 | Employer approves the evidence or requests a revision | Emmanuel | Done | #53, #57 |
| US-10 | Approval completes the task and records a simulated release | Emmanuel | Done | #53, #57 |
| US-13 | Private task data is access controlled, with 30-day evidence retention | Emmanuel | Done | #53, #57 |
| US-11 | Employer cancels an eligible unfinished task | — | Not started (deferred, capacity-dependent) | — |
| US-12 | Participant views task status history | — | Not started (deferred, capacity-dependent) | — |

Supporting work packages: CI and test reporting (#50), the QA suite and acceptance evidence (`c090d2e`, #64), the DevOps verification report (#56) and the live-mode documentation (#55).

## 3. Implemented Features

- **Identity and profiles (US-01/02).** Users register, sign in with a JWT and read or edit their own profile. Occupation, skills and city are marked self-declared. Files: `backend/app/identity/`, `frontend/src/api/{identity,session,client}.ts`, `auth-screen.tsx`, `live-session.tsx`, `form-screens.tsx`.
- **Tasks and discovery (US-03/04).** An employer posts a task, which requires confirming permission to photograph the vehicle. The task list API supports city, category, and status filters. Files: `backend/app/tasks/`, `list-screens.tsx`, `form-screens.tsx`.
- **Applications and assignment (US-05/06).** A task taker can apply to a task only once, and assignment selects exactly one applicant atomically. Files: `backend/app/applications/`, `task-screens.tsx`.
- **Simulated payment (US-07/10).** The owner records a hold before evidence is submitted. Approval records the simulated release in the same transaction as completion. No real money is moved. Files: `backend/app/simulated_payment/`, `backend/app/evidence/review.py`.
- **Private evidence and review (US-08/09/10/13).** The assigned task taker uploads 1–5 JPEG or PNG photos with notes. The owner requests a revision with a reason or approves. Photos are readable only by participants, and evidence becomes invisible and is purged 30 days after completion. Files: `backend/app/evidence/{routes,media,review,retention,model}.py`, `frontend/src/components/cuckoo/live-evidence-screens.tsx`.
- **Live mode.** `VITE_IDENTITY_API=live` switches the Sprint 2 mock UI to the real API through the frontend container's `/api` proxy. Files: `frontend/src/api/live.ts`, `vite.config.ts`, `docker-compose.yml`.

## 4. Technical Changes

**API endpoints added** (base `/api/v1`, assessed [OpenAPI contract](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-3/api/openapi.yaml) 0.2.1-draft):

| Area | Operations |
| --- | --- |
| Identity | `POST /auth/register`, `POST /auth/login`, `GET /me`, `PATCH /me` |
| Tasks | `POST /tasks`, `GET /tasks`, `GET /tasks/{taskId}` |
| Applications | `POST /tasks/{taskId}/applications`, `GET /tasks/{taskId}/applications`, `POST /tasks/{taskId}/assignment` |
| Payment (simulated) | `POST /tasks/{taskId}/payment-simulation/hold` |
| Evidence / review | `POST /tasks/{taskId}/evidence`, `GET /tasks/{taskId}/evidence`, `GET /tasks/{taskId}/evidence/{evidenceId}/photos/{photoId}`, `POST /tasks/{taskId}/review` |

Errors use `application/problem+json` with stable codes. The frontend maps these codes to Turkish messages.

**Database migrations (Alembic):**

| Migration | Changes |
| --- | --- |
| `0002_identity` | `accounts` |
| `0003_profiles_tasks` | Profile fields, `tasks`, `task_applications` |
| `0004_private_evidence` | `evidence_submissions`, `evidence_photos`, `tasks.terminal_at` |

`0001_foundation` predates Sprint 3.

**UI screens (Turkish):**
- Sign in and sign up
- Employer dashboard, profile, create task, task details with the applicant list, evidence review, completed task
- Task-taker dashboard, profile, find tasks, task details, evidence upload

**Docker and configuration:**
- `docker-compose.yml` passes `CUCKOO_JWT_SECRET`, `CUCKOO_CORS_ORIGINS`, the `VITE_IDENTITY_API` build argument and the API proxy target.
- `.env.example` documents these settings.
- `.github/workflows/ci.yml` runs on sprint branches and PRs. It publishes backend JUnit and coverage reports, measures unit-only coverage separately, runs the live HTTP acceptance suite against a started API, and runs the Compose browser acceptance test.

## 5. Testing

**Test types:**
- Backend unit tests (domain and contract rules).
- Backend integration tests on SQLite and PostgreSQL, covering migrations, races, rollbacks and no-write assertions on rejected actions.
- A live HTTP acceptance suite against a running API.
- Frontend unit tests.
- Playwright browser tests in mock and live modes.
- One end-to-end Compose browser scenario with employer, task-taker and unrelated-user sessions.

QA maps every acceptance criterion to its tests in the [Sprint 3 QA test plan](../specs/sprint-3-qa-test-plan.md).

For setup and verification commands, see the [development guide at the assessed tag](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/sprint-3/docs/development.md).

```sh
cd backend
python -m pytest --cov=app --cov-fail-under=50          # set BOOTSTRAP_TEST_DATABASE_URL / CUCKOO_MVP_API_URL for PostgreSQL and live-API cases
python -m pytest tests/unit --cov=app --cov-fail-under=50
cd ../frontend && npm ci && npm test && npm run build
npx playwright test --config playwright.acceptance.config.ts   # with CUCKOO_WEB_URL set to a live-mode Compose frontend
```

**Assessed CI results.** All five checks passed on `2b2177c`. [GitHub Actions run](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49286040163)

- 125 backend tests passed with zero failures and zero skips. Combined backend line coverage was 97.05%.
- 37 unit tests passed, with **58.23%** unit-only backend line coverage, above the 50% gate.
- The live browser acceptance scenario passed. [Browser report](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49286040163/artifacts/16750213268)

[Backend test and coverage reports](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49286040163/artifacts/16751017541)

**Local rerun on `2b2177c`** (14 Dec 2026, Windows, Python 3.14, Node 22):

| Suite | Result |
| --- | --- |
| Backend, SQLite | 102 passed, 23 skipped (PostgreSQL and live-only cases) |
| Backend, disposable PostgreSQL 16 | 110 passed, 15 skipped |
| Backend, PostgreSQL + live API | **125 passed**, 97% combined coverage |
| Backend unit tests | 37 passed, 56% coverage, gate passed |
| Frontend unit tests | 43 passed |
| Frontend build | Succeeded |

The local unit-coverage figure differs slightly from CI (Python 3.14 locally, 3.12 in CI). The Playwright suites were not rerun locally; see the CI reports.

The CI coverage gate measures backend line coverage. Course treatment of frontend coverage is pending confirmation.

## 6. How to Run / Demo

1. Install and start Docker Desktop (Linux engine). Clone the repository and check out the `sprint-3` tag.
2. Copy `.env.example` to `.env`. Set `VITE_IDENTITY_API=live`, and optionally set `CUCKOO_JWT_SECRET` to a random value of at least 32 bytes.
3. Run `docker compose up --build --wait`.
4. Open:
   - Frontend: http://localhost:5173
   - API health: http://localhost:8000/api/v1/health
   - API docs: http://localhost:8000/api/v1/docs

   The database is not exposed to the host. Use `docker compose exec db psql -U cuckoo -d cuckoo`.
5. Demo with two browser contexts (for example a normal and a private window):
   1. Register an employer and a task taker (with a city).
   2. The employer posts a task. The task taker finds it and applies.
   3. The employer assigns the applicant and records the simulated hold.
   4. The task taker uploads synthetic photos.
   5. The employer requests a revision. The task taker resubmits.
   6. The employer approves. After a reload, the task shows Completed and the simulated release.
   7. A third account cannot read the evidence.

A publicly hosted deployment URL has not been verified.

## 7. Individual Contributions

Based on git authorship (`sprint-2..sprint-3`, non-merge commits from 28 Nov 2026 onward), PRs and recorded reviews. Commit counts do not show reviews, decisions, demos or coordination. Commits from 23 Nov 2026 belong to the Sprint 2 closeout.

| Member | Commits | Main contributions |
| --- | --- | --- |
| Emmanuel Alabi (`anyx05`) | 17 | Wrote the Sprint 3 plan and MVP definition (#46, #48). Built the backend for US-01–10 and US-13, the branch consolidation (#52), the evidence backend (#53), the live evidence UI (#57), D9 (#59) and the promotion PR (#58). Approved #51 and #56. |
| Özgür Furuncuoğlu (`ozgurfuruncu`) | 8 | Mapped the US-01 UI to the API (#47). Built the live identity client, session handling and API proxy (#49), and wrote the live-mode documentation (#55). Approved #52, #57 and #59. Commits were agent-assisted (Claude co-authored). |
| Jumanah Almodaen (`j7766n`) | 5 | Wrote the QA test plan and acceptance suite. Added US-01 verification tests (#51) and the final QA acceptance evidence (#64). Reviewed and approved #53, #55, #57 and #59. Documented the acceptance demo in #60. |
| Emir Dizman (`lilemiv`) | 2 | Set up CI for the sprint branches and the test reports (#50). Wrote the DevOps verification report (#56). Approved #58 and #64. Created and verified the `sprint-3` tag. |
| Aslı Arıkoğlu (`asliarikoglu`) | 1 | Wrote the submission evidence tracking (`5e85a1b`). Recorded the kickoff approval on #46. |
| Elif Nur Akbaş (`elfn0909`) | 0 | Product Owner. Confirmed the scope (#46) and recorded the D9 and other product decisions (#47, #60). Wrote the PO reviews, the [WBS 1.2 closure](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58#issuecomment-7701070505) and the [WBS 4.1 final acceptance (ACCEPTED)](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58#issuecomment-7701114135). |

The Product Owner recorded the WBS 1.2 closure and WBS 4.1 acceptance. Shared team confirmation and official course submission are tracked separately.

## 8. Known Issues / Incomplete Items

- **US-11 (cancellation) and US-12 (history).** Deferred as capacity-dependent; not in the assessed scope. US-14/15 were deferred before Sprint 3.
- **[Issue #60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60) (open).** Six UI follow-ups from the acceptance demo: a duplicate create-task card, refresh controls, a "My Applications" view, applicant names, and payment-status visibility. The PO decided these should not delay the submission.
- **Evidence retention.** Retention for abandoned tasks and for backups remains open before any use with real photos.
- **Deployment and coverage.** No hosted deployment is verified. Frontend coverage counting is unconfirmed.

## 9. Sprint 4 Plan

Sprint 4 tracks the UI follow-ups and acceptance of the simulated milestone-payment
workflow already integrated into `develop`. The carryover also includes cancellation
and participant task history. [Sprint 4 milestone](https://github.com/ozgurfuruncu/SENG-CuckooApp/milestone/1) · [Payment implementation](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/63)
