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
- On Windows, `python -m pytest -p no:cacheprovider --basetemp <temporary-dir> --cov=app --cov-report=term-missing --cov-fail-under=50 -ra` with the sprint's pinned dependencies returned 30 passed and 13 skipped, including a pass for each newly added identity case. Coverage was 98.45% (191 of 194 backend application lines). Two PostgreSQL tests and 11 live HTTP tests were skipped in this run.
- The sprint baseline `5e85a1b94c10336c0d59c029a61204b5d805fc8d` mounts the identity routes. The task creation route and the rest of the live task journey are pending, and the frontend still uses its demo provider. The live two-account demo and the US-03 database-level denial check remain pending.

For the assessed candidate, record its SHA, the exact commands and results, and the measured coverage scope. Confirm the course's frontend coverage rule and obtain teammate review before submitting the evidence.
