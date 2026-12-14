# Sprint 3 technical confirmations

As approved by Elif and Jumanah, these decisions govern the Sprint 3 backend
for US-01–10 and US-13. Use the canonical OpenAPI for the integration payloads.
[OpenAPI](../../api/openapi.yaml) · [MVP definition](sprint-3-mvp.md) · [QA plan](sprint-3-qa-test-plan.md)

## US-01 identity and UI decisions

The API uses `application/problem+json` with stable `code` values. The frontend
maps the codes to Turkish messages and uses a generic fallback for an unknown
code. [Identity routes](../../backend/app/identity/routes.py) · [UI error mapping](../../frontend/src/api/errors.ts)

| Status and code | When the caller receives it |
| --- | --- |
| `400 INVALID_INPUT` | The request fails validation, including an unsupported registration role. |
| `401 INVALID_CREDENTIALS` | Sign-in rejected for an unknown email or an incorrect password. Both use the same response. |
| `401 AUTHENTICATION_REQUIRED` | A protected operation receives a missing, invalid or expired token. The response challenges with `WWW-Authenticate: Bearer`. |
| `403 FORBIDDEN` | A signed-in caller lacks the role or ownership required by the operation. Elif's US-01 acceptance maps the HTTP role denial to a task taker attempting employer task creation under US-03. |
| `409 EMAIL_ALREADY_REGISTERED` | Registration conflicts with an existing normalized email. Email matching is case-insensitive. |

- **D6 session.** The access token is a one-hour JWT. Expiration requires a new
  sign-in. The technical agreement with Özgür is to keep the live session in
  `sessionStorage`, restore it by calling `GET /me` on reload, and clear it
  locally at logout. A rejected stored token sends the user to `/signin`.
  [UI review PR #47](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/47) · [Token implementation](../../backend/app/identity/security.py)
- **D7 signup.** Registration returns `201 Profile`. The live screen clears the
  password and redirects to `/signin` with a success notice. Sign-in then calls
  `GET /me` to select the dashboard using the server-resolved role. [Live signup screen](../../frontend/src/components/cuckoo/auth-screen.tsx) · [Elif's US-01 acceptance mapping](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/1#issuecomment-7623192484)
- **D9 city.** Task-taker signup requires a self-declared operating city of
  2–100 characters after trimming. An absent, null, empty, or whitespace-only
  city returns `400 INVALID_INPUT` with no account write. Employer signup
  keeps the city optional. Task takers can change their city in Profile
  through `PATCH /me` on the same account. US-05 still requires a declared city
  before applying, including for accounts created before D9.
  [Elif's final decision](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/47#issuecomment-7674634125)
- **D10 errors.** The browser selects localized text using the identity codes
  above. The frontend and QA can use the same codes for their mappings and
  assertions. [UI mapping](US-01-ui-mapping.md#open-ui-decisions)

## US-02 through US-07 behavior

| Story | Technical response |
| --- | --- |
| US-02 profile | Both roles can `PATCH /me` for their own account. Omitted fields keep their values. Explicit `null` clears city or occupation. `skills: []` clears skills and `skills: null` is invalid. Trim a supplied city before validating the 2–100-character bounds. Whitespace-only city returns `400 INVALID_INPUT` and the profile is unchanged. [Elif's US-02 decision](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/2#issuecomment-7652023626) |
| US-03 create task | Required text must contain a non-whitespace character. A whitespace-only value returns `400 INVALID_INPUT`. Unknown request fields, including incoming identifiers, ownership or lifecycle values, are ignored. The server records the signed-in employer, status `OPEN`, simulated payment `NOT_HELD` and a null assignee. Task taker creation is forbidden. [Elif's US-03 decision](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/3#issuecomment-7652042170) |
| US-04 list and detail | Employers see their own tasks. Task takers see open tasks and tasks assigned to them. Explicit filters are combined with AND, and city is trimmed and matched case-insensitively. Omitting status leaves the caller's visible statuses available. Discovery can specify `status=OPEN`. Detail uses the same visibility and returns `403 FORBIDDEN` for a forbidden caller or `404 TASK_NOT_FOUND` for an absent task. The contract has no `scope=mine` or task-taker application summary. [US-04 issue](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/4) · [Task routes](../../backend/app/tasks/routes.py) |
| US-05 apply | A task taker may apply to an open task in any city after declaring an operating city. The note is optional with a 500-character maximum. Missing city returns `400 OPERATING_CITY_REQUIRED`, an invalid note `400 INVALID_INPUT`, wrong role or self-application `403 FORBIDDEN`, and a missing task `404 TASK_NOT_FOUND`. A non-open task returns `409 TASK_NOT_OPEN` and a duplicate for an open task `409 APPLICATION_ALREADY_EXISTS`. A transaction and the unique worker/task constraint prevent duplicate rows. [US-05 issue](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/5) · [Application routes](../../backend/app/applications/routes.py) |
| US-06 assign | Only the owning employer lists applicants or selects one application for an open task. A missing task returns `404 TASK_NOT_FOUND`. An application absent from the open task, including one for a different task, returns `404 APPLICATION_NOT_FOUND`. The task locks during selection. The winner becomes the assigned worker in one transaction, unselected applications stay stored, and a repeated or losing selection receives `409 TASK_NOT_OPEN`. [US-06 issue](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/6) · [Assignment route](../../backend/app/applications/routes.py) |
| US-07 simulate hold | Only the owning employer can change the payment simulation from `NOT_HELD` to `HELD_SIMULATED` on an `ASSIGNED` task. The task stays assigned. A repeat, concurrent loser or ineligible state returns `409 PAYMENT_HOLD_CONFLICT`. A wrong role or non-owner returns `403 FORBIDDEN`, and a missing task returns `404 TASK_NOT_FOUND`. The response includes the simulation disclaimer. [US-07 issue](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/7) · [Hold route](../../backend/app/simulated_payment/routes.py) |

## Approved evidence behavior and frontend handoff

All paths are relative to `/api/v1`. Send the live session bearer token on each
request. Refresh the task and evidence list after a successful mutation or a
`409` so the user sees the persisted state.

| Operation | Frontend contract |
| --- | --- |
| Submit or resubmit | `POST /tasks/{taskId}/evidence` with `FormData`. Append each file under `photos`, the text under `notes`, and `permissionConfirmed` as `true`. The task taker attests that owner and location permission was obtained. The browser sets the multipart header and boundary. Accept 1–5 decoded JPEG/PNG files, up to 10 MiB per photo and 50 MiB of image bytes total, and notes of 10–2,000 characters. Allowed states are `ASSIGNED` and `REVISION_REQUESTED` under `HELD_SIMULATED`. A valid submission returns `201` and moves the task to `EVIDENCE_SUBMITTED` in the same transaction. Bad input returns `400 INVALID_INPUT`. A conflicting state or hold returns `409 EVIDENCE_SUBMISSION_CONFLICT`. |
| View submissions | `GET /tasks/{taskId}/evidence` returns submissions newest first with `photos` (each `id` and `mediaType`) and `revisionReason` (text or null). Only the owning employer and assigned task taker can read the private data. |
| View photos | `GET /tasks/{taskId}/evidence/{evidenceId}/photos/{photoId}` returns JPEG or PNG bytes. Fetch with the bearer token, render a blob object URL, and revoke it when the view is closed. Invalid auth returns `401`, a caller outside the participant rule gets `403`, and an absent, mismatched or expired photo returns `404` for an authorized participant. |
| Request revision or approve | `POST /tasks/{taskId}/review` with JSON `{decision, evidenceId, note?}`. Use the displayed submission ID. Only the owning employer can review in `EVIDENCE_SUBMITTED` under `HELD_SIMULATED`. A revision needs a trimmed nonblank reason and a note field of up to 500 characters. Approval notes are optional. Revision preserves the hold. Approval records the review, `COMPLETED`, and `RELEASED_SIMULATED` atomically. A stale, repeated or ineligible review returns `409 EVIDENCE_REVIEW_CONFLICT`. |

PostgreSQL stores evidence and media privately. Evidence is unavailable at the
30-day retention boundary after a terminal task transition. The API's hourly
cleanup removes the expired notes, review data and image bytes while preserving
the task's completed state. Use synthetic photos for the assessed demo.
Abandoned-task and backup retention still require a policy before using real
photos. [US-08](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/8) ·
[US-09](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/9) ·
[US-10](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/10) ·
[US-13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13)
