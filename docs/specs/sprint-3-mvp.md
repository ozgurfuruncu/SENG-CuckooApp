# Sprint 3 MVP implementation definition

**WBS 1.2 · Draft for Product Owner, technical and QA review**

The MVP is a complete vehicle photo-check journey with two separate accounts.
The employer posts a task, selects an applicant, records a simulated hold and
reviews private evidence. The task taker declares a city, finds and applies to
the task, uploads permitted photos and can resubmit after a revision request.
Approval completes the task and records simulated release in one transaction.
The scope is US-01–10 and US-13. Cancellation and participant history are
capacity-dependent and use their own issues if scheduled. Email confirmation is
deferred. All profile attributes remain self-declared.
[Sprint plan](../sprint-3-plan.md) · [Issue index](../issue-index.md)

[Sprint 3 technical confirmations](sprint-3-technical-confirmations.md) record
the agreed backend behavior and the evidence API handoff for integration.

## Shared contract and handoff

Use API `0.2.1-draft` at Sprint 3 base `c535a42` as the starting contract.
Paths below are relative to `/api/v1`. Registration and sign-in are public.
All other operations below require a valid Bearer token. Use the documented
`application/problem+json` errors with `title`, `status` and `code`. Resolve
differences between the issue and OpenAPI before wiring the affected behavior.
This definition maps the contract and proposes decisions for review.
[OpenAPI](../../api/openapi.yaml) · [Requirements and acceptance criteria](../sprint-2-backlog.md)

| Stories | API operations and success responses in the current draft | Özgür's live UI handoff | Jumanah's acceptance evidence |
| --- | --- | --- | --- |
| US-01 | `registerUser` · `POST /auth/register` → `201 Profile`. `createSession` · `POST /auth/login` → `200 AccessToken`. `getMyProfile` · `GET /me` → `200 Profile`. | `/signup`, `/signin` and the authenticated shell. Start from the returned profile. Route by server-resolved role. | AC01–05. Both roles, own-profile lookup, `400` invalid signup, `409` duplicate email with one persisted row, `401` invalid credentials and invalid or expired tokens. Exercise the forbidden role at task creation under US-03 if agreed. |
| US-02 | `updateMyProfile` · `PATCH /me` → `200 Profile`. Read with `getMyProfile`. | Role profile screens. Label city, occupation and skills as self-declared. Show the city prerequisite before application. | AC01–04. Persist and reread submitted fields, accept omitted optional fields, reject invalid bounds with `400`, require auth, and reject applications for a task taker with no declared city. |
| US-03 | `createTask` · `POST /tasks` → `201 Task`, initially `OPEN`. | `/employer/tasks/new` then the resulting task detail. Keep permission unchecked initially. Display the amount as illustrative. | Valid post with server-derived owner and ID. Test required fields, category, permission and bounds. Verify `401` and wrong-role `403` leave task count unchanged. [US-03 spec](US-03-create-task.md) |
| US-04 | `listTasks` · `GET /tasks` → `200 Task[]`. `getTask` · `GET /tasks/{taskId}` → `200 Task`. | `/taker/find`, role dashboards and detail. Use `status=OPEN` for discovery. Render empty results. | AC01–05. Combine filters, return an empty array, reject invalid filters, and verify visibility, `401`, `403` on forbidden detail and `404` on a missing task. |
| US-05 | `applyForTask` · `POST /tasks/{taskId}/applications` → `201 TaskApplication`. | Apply from task detail with an optional note. Submit `{}` for no note. Display the caller's application status using the reviewed read model. | AC01–04. One application per worker/task even under concurrent requests, `409` for duplicate or non-open task, missing city, wrong actor and unauthorized access with zero writes. |
| US-06 | `listTaskApplications` · `GET /tasks/{taskId}/applications` → `200 TaskApplication[]`. `assignTask` · `POST /tasks/{taskId}/assignment` → `200 Task`. | Employer's applicant list and single-worker selector. Use `applicationId` and refetch after assignment or conflict. | AC01–05. Owner-only list and assignment under the reviewed matrix. Two concurrent selections produce one winner and one `409`. Verify missing or mispaired application and no partial assignment. |
| US-07 | `simulatePaymentHold` · `POST /tasks/{taskId}/payment-simulation/hold` → `200 PaymentSimulation`. | Employer triggers an explicit hold after assignment. Display simulated status and refresh the task. | AC01–04. A single hold for an assigned task, `409` for repeat or ineligible state, and forbidden caller leaves task and payment unchanged. |
| US-08 | `submitTaskEvidence` · `POST /tasks/{taskId}/evidence` → `201 EvidenceSubmission` with multipart `photos`, `notes`, and `permissionConfirmed`. | `/taker/tasks/$taskId/evidence`. Permission acknowledgement, file count, pending state, validation and resubmission. | AC01–04. Submit 1–5 photos with notes from 10–2,000 characters. Test rejected file limits, actor, hold and state. Assert zero partial writes. |
| US-09/10 | `reviewTaskEvidence` · `POST /tasks/{taskId}/review` → `200 Task` for `REQUEST_REVISION` or `APPROVE` on the specified `evidenceId`. US-09 also uses `submitTaskEvidence` for resubmission. | Employer review, task taker sees the revision reason, resubmits, then both see completion and simulated release. | US-09 AC01–04 and US-10 AC01–04. Review only as owner, resubmit under the same hold, reject invalid and repeated decisions without writes, and verify completion and release commit together. |
| US-13 | `listTaskEvidence` · `GET /tasks/{taskId}/evidence` → `200 EvidenceSubmission[]`. `getEvidencePhoto` · `GET /tasks/{taskId}/evidence/{evidenceId}/photos/{photoId}` → `200` JPEG or PNG bytes. | Participant-only gallery. Send the session bearer token for metadata and photo requests. | AC01–04. Owner and assigned taker can read metadata and photos. No token, unselected applicant, unrelated account and mismatched task/photo ID disclose neither content nor private metadata. |

The existing Turkish routes live in the [React router](../../frontend/src/router.tsx).
Use shared HTTP request/response fixtures derived from the reviewed OpenAPI.
The mock store is useful for prototype navigation and fixture design. The
submission demo uses real API requests and persisted PostgreSQL state.

For the live acceptance run, create two separate sessions and use a fresh
database. Register an employer and task taker. Confirm profile data persists,
post one task and find it by city, apply, select the applicant and record the
hold. Upload a synthetic photo, request a revision, read the reason as the
task taker, resubmit and approve. Reload both sessions and verify `COMPLETED`
and `RELEASED_SIMULATED`. Use a third, unrelated account to prove metadata and
photo access are denied. Record the tested commit and exact command or browser run.

## Decisions for the upfront review

| Area and affected issues | Proposed decision and contract work |
| --- | --- |
| Identity and profile · US-01/02 | One-hour signed JWT and sign-in again after expiry. Use the current account role from PostgreSQL. Normalize email consistently at signup and login, and enforce case-insensitive uniqueness in the DB. Unsupported registration role returns `400`. Verify reusable role enforcement in US-01 and show the HTTP `403` in US-03. Omitted profile fields are preserved; explicit null clears nullable fields. Confirm city whitespace and which profile fields each role may update. [Identity review draft](US-01-identity.md) |
| Task creation and discovery · US-03/04 | Initialize `OPEN`, `NOT_HELD` and no assignee. Trim city and evidence instructions and reject blank values if the team approves those schema rules. Combine filters with AND. Confirm amount precision/display, optional deadline policy, and error behavior for unknown or server-owned fields. Keep text search and pagination out of the assessed demo unless the existing story requires them. |
| Dashboards and caller application · US-04/05 | Propose employer listing scoped to own tasks. Give the task taker an open discovery list and a personal list of applied/assigned tasks. Review `scope=mine` on `listTasks` and a caller-only application summary on personal task results and detail. The current OpenAPI lacks a task-taker application read model and makes `listTaskApplications` employer-only. Define exactly which task fields an unselected applicant may see after assignment. Evidence stays private. |
| Assignment and hold · US-05–07 | Require a declared city and allow application across cities. Propose `400` for missing city, `404` for absent or mispaired application, and `409` for duplicate application or a closed state. Restrict applicant listing, assignment and hold to the task owner. Keep unselected applications and derive selection status from the assignment. Document ownership and error precedence in OpenAPI. Use a unique worker/task constraint and one transaction for competing selections. |
| Private media · US-08/13 | Propose JPEG/PNG, at most 10 MiB per photo and 50 MiB in image bytes per submission. Validate actual type and request bounds. For the Compose demo, consider storing bounded photo bytes and metadata in private PostgreSQL tables so a failed upload transaction leaves no orphaned files. Settle worker permission acknowledgement, limits while reading bodies, expiry for abandoned tasks and the proposed 30-day terminal retention of photos and notes. Confirm how expired rows are purged and tested. |
| Viewing and revision · US-08/09/13 | Restrict metadata and photos to the task owner and assigned taker. Propose opaque photo IDs on private evidence metadata and an authenticated `GET /tasks/{taskId}/evidence/{evidenceId}/photos/{photoId}` with `200` image bytes and `401/403/404` errors. Check the task/submission/photo association on every read. Propose owner-only revision while `EVIDENCE_SUBMITTED` with `HELD_SIMULATED`, a trimmed nonblank reason up to 500 characters and an optional approval note. Add the reason to the relevant submission's private metadata so revision works when history is deferred. |
| Evidence state and approval · US-08–10 | First upload from a held `ASSIGNED` task and resubmission from `REVISION_REQUESTED` set `EVIDENCE_SUBMITTED`. Review the latest submission and confirm whether the request should identify it so stale approvals fail. Accept only one state change in competing reviews. Return `409` for invalid transitions and terminal repeats. Commit approval and simulated release together. [Sprint 2 evidence rules](../sprint-2-evidence-decisions.md) |
| Shared client and failure contract | Agree on the browser API base URL and same-origin proxy or CORS setup, session handling, stable error codes and which mutations require a refresh on uncertain outcomes. Keep submitted form data on validation errors. Refresh on a conflict or timeout before deciding whether to retry a write. Disable duplicate submissions while pending. |

Elif confirms the product rules and acceptance mapping. Emmanuel reconciles and
records OpenAPI changes. Özgür checks that the response fields support both live
journeys. Jumanah checks the acceptance matrix and rejected cases. Record the
decisions against the existing issues and review the affected contract before
implementing each operation. [Contract reconciliation](../contract-reconciliation.md) ·
[SDD workflow](../templates/SDD_WORKFLOW.md)

## Parallel execution and review

1. **Emmanuel** owns Alembic ordering, API operations and transaction boundaries.
   Build identity/profile, task creation/discovery, application/assignment/hold,
   then evidence/review/completion. Share the reviewed schema and representative
   success and failure responses with frontend and QA before coding each slice.
2. **Özgür** maps routes and prepares the client against those fixtures, then
   connects completed operations to the existing screens. Use separate browser
   sessions for the two roles. Exercise pending, empty, invalid and forbidden
   states as well as the normal journey.
3. **Jumanah** prepares fixtures and tests in parallel. Use backend unit tests for
   domain rules, PostgreSQL integration for authorization, migration and racing
   writes, and a browser test for the full live journey. For rejected writes,
   assert the relevant rows and state are unchanged. Use synthetic photos.
4. **Emir** enables sprint branch CI and publishes the reports for the reviewed
   candidate. Keep the coverage source and test type explicit. The required
   threshold is at least 50% unit-test code coverage. Run the Compose smoke test
   and link CI, coverage and the assessed tag for Aslı's submission index.

Review the full set of contract decisions together at kickoff so each person can
prepare their work in parallel. Use small issue-linked branches for changes.
Validate each integrated slice against the same fixtures before advancing along
the dependency chain. The technical lead reviews his backend handoffs and the
team records actual teammate review and passing CI for the submitted revision.
[Development checks](../development.md) · [Branch process](../branch-process.md)
