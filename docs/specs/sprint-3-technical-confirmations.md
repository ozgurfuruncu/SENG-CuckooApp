# Sprint 3 technical confirmations

These responses record the US-01–07 behavior for the consolidation review and
the proposed technical decisions for the remaining evidence stories. Elif's
recorded product decisions and the reviewed OpenAPI govern the implementation.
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
- **D9 city.** The current contract allows an omitted or null city at signup
  for either role. US-05 requires a nonblank declared city before a task taker
  applies. The Sprint 3 brief's wording about mandatory task-taker signup city
  remains open with Elif. [D9 discussion](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/47#issuecomment-7652008688)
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

## US-08 through US-10 and US-13 proposals for Elif and Jumanah

- **Upload and storage.** Allow only the assigned task taker to upload from
  `ASSIGNED` or `REVISION_REQUESTED` while payment is `HELD_SIMULATED`. A valid
  submission sets `EVIDENCE_SUBMITTED` under the same hold. Keep the current
  bounds of 1–5 photos and 10–2,000 characters of notes. Verify actual decoded
  JPEG or PNG data and bound the multipart read before persisting. For the
  Compose demo, propose private PostgreSQL storage for bounded bytes and
  metadata so the evidence rows, bytes and task transition commit together.
  Elif and Jumanah still need to confirm the live limits, worker photo-permission
  acknowledgement and retention policy. The prototype used 10 MiB per image,
  50 MiB of image bytes per submission and 30 days after completion or
  cancellation. Retention for abandoned tasks and deletion from backups need an
  explicit decision. [US-08 issue](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/8) · [Sprint 2 design rules](../sprint-2-evidence-decisions.md)
- **Revision and approval.** Require the owning employer, state
  `EVIDENCE_SUBMITTED`, an active simulated hold and the current evidence ID for
  both decisions. Propose a trimmed nonblank revision reason of up to 500
  characters and an optional approval note. Expose the revision reason through
  authorized evidence metadata so the assigned worker can resubmit. Bind the
  decision to the current submission and return `409` on a stale ID, ineligible
  state or repeat. Serialize competing reviews on the task row. Approval records
  the review, `COMPLETED` and `RELEASED_SIMULATED` in one transaction. Confirm
  the live review request fields, revision note policy and response codes with
  Elif and Jumanah. [US-09 issue](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/9) · [US-10 issue](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/10)
- **Evidence access.** Propose metadata and photo access for the task owner and
  the assigned task taker. Use opaque photo IDs and an authenticated
  `GET /tasks/{taskId}/evidence/{evidenceId}/photos/{photoId}`. Check the caller
  and all three identifiers before returning bytes. Return `401` for an invalid
  session, `403` for a caller outside the participant rule and `404` for an
  absent or mismatched photo in an authorized task. Keep evidence content and
  revision notes out of task list and detail responses. Confirm the participant
  matrix, route, identifiers and exact errors with Elif and Jumanah before
  implementation. [US-13 issue](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13) · [Contract reconciliation](../contract-reconciliation.md)
