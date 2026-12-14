# Sprint 3 QA test plan

**QA owner** Jumanah Almodaen  
**Scope** US-01–10 and US-13, WBS 1.2, 3.1 and 4.1  
**Reference** [MVP implementation definition](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/docs/sprint-3-mvp-definition/docs/specs/sprint-3-mvp.md) · [OpenAPI 0.2.1-draft](../../api/openapi.yaml) · [Sprint 3 kickoff plan](../sprint-3-plan.md)

## Acceptance mapping

The [pytest acceptance suite](../../backend/tests/test_sprint3_acceptance.py) uses real HTTP requests and unique synthetic account and task data. Run it against the Sprint 3 API on disposable PostgreSQL. Expected responses follow the draft contract. Review them against the agreed contracts for each slice before submission.

| Story | Automated HTTP checks prepared | Evidence to add with the implementation |
| --- | --- | --- |
| [US-01](US-01-identity.md), AC01-05 | Identity tests cover both roles, signup validation, duplicate email, login, profile reads, expiry and the role guard. | Verify the US-03 HTTP denial and database-level absence of task writes. See the [US-01 QA confirmation](#us-01-qa-confirmation). |
| [US-02](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/2), AC01–04 | Update a task taker's profile and reread the saved fields. | Unit-test bounds and optional fields. Verify auth and the no-city application precondition with zero writes after the error mapping is reviewed. |
| [US-03](US-03-create-task.md), AC01–04 | The employer owns a new `OPEN` task. Missing auth, a task taker, and `permissionConfirmed: false` are rejected. The rejected task title is absent from open discovery. | Check exact database row count and cover field bounds, category, omissions and the reviewed extra-field policy. |
| [US-04](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/4), AC01–05 | Discover the created task with explicit city, category and `OPEN` filters. | Cover empty and invalid filters, missing detail, access by role and field visibility after contract review. |
| [US-05](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/5), AC01–04 | Two concurrent submissions from one worker yield `201` and `409`. The owner's list shows one application for that worker. | Assert the database count. Cover missing city, wrong actor, missing and non-open tasks, and note limits. |
| [US-06](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/6), AC01–05 | Two concurrent selections of different applicants yield `200` and `409`. The task rereads with the winning worker assigned. | Check the losing transaction leaves no partial records. Cover owner/non-owner, wrong-role and mismatched application/task pairs. |
| [US-07](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/7), AC01–04 | The employer records `HELD_SIMULATED`, and a repeat returns `409`. | Unit-test eligibility. Assert untouched task and payment records for a wrong actor or ineligible state. |
| [US-08](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/8), AC01–04 | Reject short notes and verify the owner's evidence list stays empty. Accept a synthetic PNG from the assigned worker under the simulated hold. | Review the media and storage rules. Unit-test 0, 1, 5 and 6 photos and 9, 10, 2,000 and 2,001 character notes. Check uploaded objects and database rows after rejected requests. |
| [US-09](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/9) and [US-10](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/10), AC01–04 each | Reject premature approval. Request a revision under the same hold, resubmit, approve, reject repeated approval and reread `COMPLETED` with `RELEASED_SIMULATED`. | Test invalid/repeated decisions and forbidden reviewers. Prove atomicity with a forced persistence failure using the real PostgreSQL transaction path and inspect the state after rollback. |
| [US-13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13), AC01–04 | The owner and assigned worker can read submitted metadata. Unauthenticated requests and those from the unselected applicant are rejected. The unselected applicant's response omits the submitted ID and notes. | Verify both participants can read photos. Cover unrelated accounts and mismatched task/photo IDs after the authenticated photo route is reviewed. |

## US-01 QA confirmation

Reviewed against [Elif's acceptance mapping](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/1#issuecomment-7623192484) and the identity implementation on `sprint-3`.

| Criterion | Evidence and remaining checks |
| --- | --- |
| AC01 | The identity tests register both roles, verify their stored password hashes and recover each profile through a new app and database session. Registration responses exclude credentials. |
| AC02 | Invalid email, short passwords, unsupported roles and omitted required fields return `400` with zero account rows. The PostgreSQL race verifies that simultaneous case variants yield one `201`, one `409` and one row. Surrounding whitespace is outside this confirmation. |
| AC03 | Both roles can sign in using a case variant of their registered email and receive a Bearer token. Malformed and missing input return `400`. Unknown accounts and wrong passwords return `401`. |
| AC04 | Both roles retrieve only their own profiles. Missing, malformed, invalid or expired tokens return `401`, with account rows unchanged. The controlled-clock test checks the second before expiry, the exact one-hour boundary and successful sign-in afterwards. |
| AC05 | The reusable guard is tested for both roles. With [US-03](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/3), verify that a valid task creation request with a `TASK_TAKER` token returns `403`, creates zero task rows and causes no task creation side effects. The prepared HTTP test also checks that the rejected task is absent from discovery. Task creation is not mounted on the reviewed sprint head. |

## QA responses to story and UI reviews

Each story reply records the acceptance scenarios and the evidence still to collect. The live HTTP assertions in this plan remain unexecuted, and the additional database and storage checks are test design.

| Story QA response | Decisions and verification still needed |
| --- | --- |
| [US-02 Profile PATCH semantics](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/2#issuecomment-7634995482) | Omitted fields, nullable clearing, empty skills, city trimming, and the US-05 no-city response. |
| [US-03 Task creation](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/3#issuecomment-7634996236) | Initial assignment/payment values, blank values, past dates, and the handling of unknown or server-owned fields. Cross-link the valid task-taker `403` and zero-write check to US-01 AC05. |
| [US-04 Discovery and detail](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/4#issuecomment-7634996872) | Omitted status, city normalization, personal list semantics, and list/detail role and field visibility. |
| [US-05 Applications](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/5#issuecomment-7634997560) | Cross-city eligibility and exact missing-city, self-application, and note error mappings. Verify one row after the duplicate race and an unchanged original after a retry. |
| [US-06 Assignment](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/6#issuecomment-7634998223) | Owner requirement, mismatched IDs, application eligibility, and history persistence. Verify the winning selection and absence of partial writes in PostgreSQL. |
| [US-07 Simulated hold](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/7#issuecomment-7634998913) | Owner requirement, exact race response statuses, unchanged task lifecycle, and disclaimer placement. Verify a single hold and unchanged rows after denial. |
| [US-08 Evidence uploads](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/8#issuecomment-7634999606) | Initial and resubmission transitions, concurrent retries, media/permission rules, and cleanup. Compare evidence and task rows and inspect storage independently. |
| [US-09 Revision and review](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/9#issuecomment-7635000182) | Evidence binding, revision eligibility and reason readback, competing-review responses, and history when included. |
| [US-10 Completion and release](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/10#issuecomment-7635000907) | Evidence binding, repeated and competing approvals, and a forced persistence failure to prove rollback. |
| [US-13 Evidence privacy](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13#issuecomment-7635001541) | Participant and field matrix, protected photo route and identifiers, retention, and no-disclosure results for unauthorized access. |

[WBS 1.2 UI QA response](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/47#issuecomment-7635002176) covers Turkish error messages, wrong-role navigation, pending and duplicate submissions, reload/logout/expiry, registration and role redirects, and city eligibility. Run these browser cases when the frontend is integrated and the UI decisions are recorded.


### US-02 and US-03 product decisions

[Elif's US-02 decision](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/2#issuecomment-7652023626) and [US-03 decision](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/3#issuecomment-7652042170) define the expected product behavior below. Reconcile the contract and run these cases against the integrated build.

| Case | Expected result and verification |
| --- | --- |
| US-02 partial update | Seed a profile with city, occupation and skills. Change one field at a time and verify omitted values remain unchanged in the response, a fresh `GET /me`, and an independent PostgreSQL read. |
| US-02 clearing | Explicit `null` clears nullable city or occupation. An empty skills array clears existing skills. Assert each result separately and confirm unrelated fields are preserved. `skills: null` remains invalid under the current schema. |
| US-01 D9 registration and US-02 edit | Reject absent, null, empty and whitespace-only cities for task-taker signup. Verify no reservation of the rejected email, retry with a valid city and verify the trimmed value. Exercise employer signup with the city omitted. In the live browser, change the task taker's city in Profile and reload to verify the same account and saved value. [Elif's decision](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/47#issuecomment-7674634125) |
| US-02 invalid city | Include a whitespace-only city with a valid change to another field. Verify rejection and compare all saved profile values before and after. |
| US-03 task creation | Create a permitted task as an employer. Verify the response and a fresh database read show one task owned by the authenticated employer, with `OPEN`, `NOT_HELD`, and no assigned worker. |
| US-03 rejected creation | Exercise whitespace-only required text and a separate valid payload submitted by an authenticated task taker. Check the reviewed validation response and the role-denial `403`. Independently verify that both leave no task or related creation rows. Link the role-denial result to US-01 AC05. |
| US-03 server-controlled fields | Once unknown-field handling is agreed, submit values for the owner and lifecycle fields. If the request is accepted, verify server-derived values in the response and database. If rejected, verify zero writes. |

Record the integrated candidate SHA and the HTTP and PostgreSQL results when executed.


## Live browser acceptance

Use the existing [Playwright configuration](../../frontend/playwright.config.ts). Once live routes replace the mock state, run the journey in two isolated browser contexts. Register an employer and a task taker. Declare the worker's city, post a permitted task, find it, apply, select the worker, record the simulated hold, submit a synthetic photo, request a revision, resubmit and approve. Verify the revision reason in the worker's view, the final task and simulated payment status after reload, and the matching API read after a fresh sign-in. Confirm that no demo account picker or mocked business responses participate in the run. Keep [the existing mock regression](../../frontend/tests/browser/journey.spec.ts) as prototype evidence while live UI integration is pending.

## Running and reporting

From `backend`, with the project's pinned dependencies installed:

```powershell
python -m pytest --cov=app --cov-report=term-missing --cov-fail-under=50
$env:CUCKOO_MVP_API_URL = 'http://127.0.0.1:8000/api/v1'
python -m pytest tests/test_sprint3_acceptance.py -ra
```

Run the second command against a disposable, migrated Sprint 3 environment. The suite creates persistent accounts, tasks and evidence. Without `CUCKOO_MVP_API_URL`, the acceptance tests are skipped by the regular backend suite. The HTTP tests check persisted behavior through subsequent requests. Database-level proof uses independent SQL reads against the same disposable PostgreSQL database. For the database foundation test, set `BOOTSTRAP_TEST_DATABASE_URL` to a disposable PostgreSQL database as described in the [development guide](../development.md).

### Verified evidence and submission status

- [CI run 48396268094](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/48396268094) on PR #50 head `df187d8d8accd653d7ea7cc4d54ed62aa06905d3` passed all five job types. The verified `backend-test-reports` artifact includes JUnit XML, coverage XML and HTML. JUnit records 28 passed and 11 skipped live HTTP cases. Backend application line coverage was 98.97% (192 of 194 lines). The PostgreSQL concurrent registration case passed.
- [CI run 48873530254](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/48873530254) on QA test commit `70511370d5885c147222d06e9f9baf10cba1e4ba` passed all five jobs. The backend suite recorded 32 passed and 11 skipped live HTTP tests, with 98.97% backend application line coverage. The run included PostgreSQL and the added identity checks.
- On Windows, `python -m pytest -p no:cacheprovider --basetemp <temporary-dir> --cov=app --cov-report=term-missing --cov-fail-under=50 -ra` with the sprint's pinned dependencies returned 30 passed and 13 skipped, including a pass for each newly added identity case. Coverage was 98.45% (191 of 194 backend application lines). Two PostgreSQL tests and 11 live HTTP tests were skipped in this run.
- The sprint baseline `5e85a1b94c10336c0d59c029a61204b5d805fc8d` mounts the identity routes. The task creation route and the rest of the live task journey are pending, and the frontend still uses its demo provider. The live two-account demo and the US-03 database-level denial check remain pending.

For the assessed candidate, record its SHA, the exact commands and results, and the measured coverage scope. Confirm the course's frontend coverage rule and obtain teammate review before submitting the evidence.
