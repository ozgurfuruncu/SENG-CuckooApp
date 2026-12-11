# Sprint 3 QA test plan

**QA owner** Jumanah Almodaen  
**Scope** US-01–10 and US-13, WBS 1.2, 3.1 and 4.1  
**Reference** [MVP implementation definition](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/docs/sprint-3-mvp-definition/docs/specs/sprint-3-mvp.md) · [OpenAPI 0.2.1-draft](../../api/openapi.yaml) · [Sprint 3 kickoff plan](../sprint-3-plan.md)

## Acceptance mapping

The [pytest acceptance suite](../../backend/tests/test_sprint3_acceptance.py) uses real HTTP requests and unique synthetic account and task data. Run it against the Sprint 3 API on disposable PostgreSQL. Expected responses follow the draft contract. Review them against the agreed contracts for each slice before submission.

| Story | Automated HTTP checks prepared | Evidence to add with the implementation |
| --- | --- | --- |
| [US-01](US-01-identity.md), AC01–05 | Both roles register, sign in and read their own profiles. Invalid signup returns `400`, concurrent duplicate signup yields `201` and `409`, malformed login returns `400`, invalid credentials and missing/invalid tokens return `401`. The winning account remains readable. | Check the account count and password hash with PostgreSQL. Test expired tokens with a controlled clock after agreement on session policy. Review with Elif whether the HTTP `403` in US-03 also counts as US-01 AC05. |
| [US-02](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/2), AC01–04 | Update a task taker's profile and reread the saved fields. | Unit-test bounds and optional fields. Verify auth and the no-city application precondition with zero writes after the error mapping is reviewed. |
| [US-03](US-03-create-task.md), AC01–04 | The employer owns a new `OPEN` task. Missing auth, a task taker, and `permissionConfirmed: false` are rejected. The rejected task title is absent from open discovery. | Check exact database row count and cover field bounds, category, omissions and the reviewed extra-field policy. |
| [US-04](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/4), AC01–05 | Discover the created task with explicit city, category and `OPEN` filters. | Cover empty and invalid filters, missing detail, access by role and field visibility after contract review. |
| [US-05](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/5), AC01–04 | Two concurrent submissions from one worker yield `201` and `409`. The owner's list shows one application for that worker. | Assert the database count. Cover missing city, wrong actor, missing and non-open tasks, and note limits. |
| [US-06](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/6), AC01–05 | Two concurrent selections of different applicants yield `200` and `409`. The task rereads with the winning worker assigned. | Check the losing transaction leaves no partial records. Cover owner/non-owner, wrong-role and mismatched application/task pairs. |
| [US-07](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/7), AC01–04 | The employer records `HELD_SIMULATED`, and a repeat returns `409`. | Unit-test eligibility. Assert untouched task and payment records for a wrong actor or ineligible state. |
| [US-08](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/8), AC01–04 | Reject short notes and verify the owner's evidence list stays empty. Accept a synthetic PNG from the assigned worker under the simulated hold. | Review the media and storage rules. Unit-test 0, 1, 5 and 6 photos and 9, 10, 2,000 and 2,001 character notes. Check uploaded objects and database rows after rejected requests. |
| [US-09](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/9) and [US-10](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/10), AC01–04 each | Reject premature approval. Request a revision under the same hold, resubmit, approve, reject repeated approval and reread `COMPLETED` with `RELEASED_SIMULATED`. | Test invalid/repeated decisions and forbidden reviewers. Prove atomicity with a forced persistence failure using the real PostgreSQL transaction path and inspect the state after rollback. |
| [US-13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13), AC01–04 | The owner and assigned worker can read submitted metadata. Unauthenticated requests and those from the unselected applicant are rejected. The unselected applicant's response omits the submitted ID and notes. | Verify both participants can read photos. Cover unrelated accounts and mismatched task/photo IDs after the authenticated photo route is reviewed. |

## US-01 contract review for Elif and Emmanuel

- Count the task taker's `403` on task creation under US-03 and cross-link it to US-01 AC05 once Elif agrees. The three US-01 routes are public or available to both authenticated roles, so direct role denial belongs on the task route. Verify that the denied action leaves the task table unchanged.
- Confirm email normalization for both registration and login before adding a mixed-case duplicate assertion. The prepared race uses the exact same email twice. After the identity migration lands, verify one row after the race and inspect the stored credential for a password hash.
- Confirm token lifetime and how tests can control the clock. Test an expired token on `GET /me` without waiting for a real expiration. The prepared HTTP checks already cover missing and malformed credentials.

## Live browser acceptance

Use the existing [Playwright configuration](../../frontend/playwright.config.ts). Once live routes replace the mock state, run the journey in two isolated browser contexts. Register an employer and a task taker. Declare the worker's city, post a permitted task, find it, apply, select the worker, record the simulated hold, submit a synthetic photo, request a revision, resubmit and approve. Verify the revision reason in the worker's view, the final task and simulated payment status after reload, and the matching API read after a fresh sign-in. Confirm that no demo account picker or mocked business responses participate in the run. Keep [the existing mock regression](../../frontend/tests/browser/journey.spec.ts) as prototype evidence while live UI integration is pending.

## Running and reporting

From `backend`, with the project's pinned dependencies installed:

```powershell
python -m pytest tests/test_api.py --cov=app --cov-report=term-missing --cov-fail-under=50
$env:CUCKOO_MVP_API_URL = 'http://127.0.0.1:8000/api/v1'
python -m pytest tests/test_sprint3_acceptance.py -ra
```

Run the second command against a disposable, migrated Sprint 3 environment. The suite creates persistent accounts, tasks and evidence. Without `CUCKOO_MVP_API_URL`, the acceptance tests are skipped by the regular backend suite. The HTTP tests check persisted behavior through subsequent requests. Database-level proof uses independent SQL reads against the same disposable PostgreSQL database. For the database foundation test, set `BOOTSTRAP_TEST_DATABASE_URL` to a disposable PostgreSQL database as described in the [development guide](../development.md).

### Baseline results

- The backend suite collected 25 tests. Thirteen foundation tests passed and twelve tests were skipped. The skips cover eleven opt-in live acceptance cases and one PostgreSQL foundation test. Coverage was 97.87% for the 47 executable statements in the current `app` source, which contains the health foundation.
- With the acceptance suite enabled against the local foundation API, `pytest -x -q tests/test_sprint3_acceptance.py` stopped at the first registration request. `/api/v1/health` returned `200` and `POST /api/v1/auth/register` returned `404`. The remaining live cases require the business routes. The synthetic PNG was decoded and its chunk checksums were verified independently.

Record the candidate commit, commands, test results and coverage scope with the submission. Measure Sprint 3 unit-test coverage on the implemented candidate before applying the course's 50% target. Live acceptance, PostgreSQL business assertions and the two-account browser result remain pending. Obtain actual teammate review before using the results as submission evidence.
