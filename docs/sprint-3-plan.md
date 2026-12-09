# Cuckoo Sprint 3 plan

**SENG 321 · Team 5 · Sprint 3 kickoff plan**

Sprint 3 delivers the first working Cuckoo MVP, automated GitHub Actions CI and
unit tests with at least 50% code coverage. The proposed MVP demonstrates one
vehicle photo-check task from posting through completion. The Turkish React UI
will use FastAPI and PostgreSQL for the two-role journey. The starting point is
the Sprint 2 mock frontend and the live backend health endpoint.
[Sprint 3 handoff](sprint-3-handoff.md) · [MVP boundary](decisions/ADR-002-mvp-boundary.md)

## Proposed MVP and delivery order

| Order | What to deliver | Existing stories |
| --- | --- | --- |
| 1. Accounts and tasks | An employer and a task taker can register and sign in. The task taker declares an operating city and can add optional self-declared occupation and skills. The employer posts a vehicle photo-check task with permission confirmed. The task taker finds it through discovery. | [US-01](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/1), [US-02](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/2), [US-03](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/3), [US-04](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/4) |
| 2. Applications and assignment | The task taker applies, the employer selects exactly one applicant and the employer records a simulated hold. | [US-05](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/5), [US-06](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/6), [US-07](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/7) |
| 3. Evidence and completion | The assigned task taker submits photo evidence. The task owner can request a revision and review the resubmission, or approve the evidence to complete the task and record simulated release. Participant access controls ship with evidence. | [US-08](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/8), [US-09](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/9), [US-10](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/10), [US-13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13) |
| 4. Candidate and submission | Run both roles through the integrated app using two accounts and a fresh database. Verify persisted results, rejected actions, CI, coverage and real teammate review. Record the assessed commit and tag after the reviewed candidate passes. | [Verification guide](development.md), [branch process](branch-process.md), [publication guidance](release/README.md) |

The core proposal totals 45 existing story points, including evidence privacy.
Schedule cancellation and participant history if the team confirms capacity and
readiness. Ratings and suggestions remain deferred in the product backlog.
[US-11](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11) ·
[US-12](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/12) ·
[Backlog and estimates](product-backlog.md)

## WBS 1.1 Kickoff decision for review

**9 December 2026 · Proposed · Facilitator Aslı Arıkoğlu**

The team is planning one live employer and task-taker journey through
registration, task posting and discovery, application, single assignment,
simulated hold, private evidence, owner review and simulated completion.
Participant-only access ships with evidence. Prioritize US-01–10 and US-13.
Cancellation and history are capacity-dependent. Email confirmation is deferred.
The 14 December deadline, bundled PostgreSQL, automated GitHub Actions CI and
at least 50% unit-test code coverage are the planning baseline.

| Decision | Proposal for Aslı or Elif to confirm |
| --- | --- |
| Scope and delivery | Accept the core journey and its verification as the sprint target. Aim for a working demo by Day 4 and use Day 5 for final review, checks and submission. Raise any core scope risk at the daily check-in. |
| Ownership and capacity | Confirm the six proposed owners below and flag any availability gap. Emmanuel coordinates the backend and its migrations. If capacity requires a second backend owner, name the teammate and slice in the review before assigning it. |
| First reviewers | Elif reviews the US-01 acceptance criteria and Jumanah reviews the OpenAPI behavior and test cases. Name an independent teammate reviewer for each later slice when assigning it. |
| First handoff | Review `POST /auth/register`, `POST /auth/login` and `GET /me` against Compose PostgreSQL with both roles and the relevant negative cases. Özgür can map screens, Jumanah can prepare tests and Emir can prepare CI in parallel. |

WBS 1.1 is complete when Aslı or Elif records approval of these kickoff
decisions in the PR into `sprint-3`, with any ownership or capacity adjustments
captured there. WBS 1.2 reviews the full MVP definition upfront, with Elif and
Jumanah's US-01 review recorded against the story before its implementation.
[MVP implementation definition](specs/sprint-3-mvp.md) ·
[US-01 review draft](specs/US-01-identity.md) · [US-01 issue](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/1) ·
[SDD workflow](templates/SDD_WORKFLOW.md)

## Team assignments at kickoff

These are proposed work-package assignments based on the team's existing roles.
Aslı confirms capacity and any changes with the team at kickoff.
[Team RACI](team-raci.md)

| Team member | First task | Sprint responsibility |
| --- | --- | --- |
| Elif Nur Akbaş (`elfn0909`) | Review the US-01 acceptance criteria and agree with Jumanah where the `403` is demonstrated. | Confirm scope, refine existing issues and accept the two-role demo. |
| Aslı Arıkoğlu (`asliarikoglu`) | Confirm availability and story owners, and plan backward from the submission deadline on the 14th. | Maintain the schedule and decisions, track dependencies and assemble the submission index. |
| Emmanuel Alabi (`anyx05`) | Lead the US-01 contract review and prepare the first backend increment once the decisions are recorded. | Own FastAPI, OpenAPI and Alembic changes. Coordinate the backend slices and their review. |
| Özgür Furuncuoğlu (`ozgurfuruncu`) | Map the Turkish signup and sign-in screens to the three US-01 operations and identify UI decisions. | Connect reviewed API slices to both role journeys and handle loading, validation and error states. |
| Jumanah Almodaen (`j7766n`) | Review the US-01 test matrix, especially role denial, duplicate registration and invalid credentials. | Own acceptance-to-test mapping, unit coverage evidence and the live demo check. |
| Emir Dizman (`lilemiv`) | Verify the existing Actions setup and prepare sprint-branch triggers and report publishing. | Own CI, Compose verification, demo environment coordination and assessed tag verification. |

## Work breakdown structure

| WBS | Work package and owner | Depends on | Review evidence or exit condition |
| --- | --- | --- | --- |
| 1.1 | Kickoff and scope confirmation · Aslı with Elif | Sprint 3 handoff | Aslı or Elif records scope, capacity, owners and first reviewers in the kickoff PR. |
| 1.2 | Full MVP definition and OpenAPI review · Elif and Emmanuel with Jumanah and Özgür | 1.1 for commitments. Review can start at kickoff. | Review the full [MVP implementation definition](specs/sprint-3-mvp.md) together. Record agreement on criteria, operations, UI handoff and tests in the existing issues before coding the affected work. |
| 2.1 | Identity and profile · Emmanuel and Özgür · US-01/02 | Approved criteria for each story | Two accounts can register, sign in and retrieve their profiles. US-02 adds self-declared profile editing. Verify the migration, invalid credentials and duplicate-account behavior. |
| 2.2 | Task posting and discovery · Emmanuel and Özgür · US-03/04 | Identity from 2.1 | Employer posts a bounded task, task taker finds it and wrong-role creation returns `403` without writing a task. |
| 2.3 | Applications, assignment and simulated hold · Emmanuel and Özgür · US-05–07 | Profile and tasks from 2.1–2.2 | One application per worker/task, atomic single-worker assignment and a valid simulated hold. Rejected actions leave state intact. |
| 2.4 | Private evidence, review and completion · Emmanuel and Özgür · US-08–10/13 | 2.3 and reviewed evidence decisions from 1.2 | Assigned worker submits photos, owner can request revision or approve, and approval completes the task with simulated release. Prove participant-only access and rejection of invalid transitions. |
| 3.1 | Tests and coverage evidence · Jumanah with developers | Start alongside 1.2 and test each slice | Map criteria to unit and PostgreSQL tests. Publish unit-test coverage with its measured scope and exercise the two-role browser journey against the API. |
| 3.2 | GitHub Actions and Compose · Emir | Existing CI and Compose baseline | Sprint branch checks, reports and the isolated Compose smoke run. Preserve the existing required job names. |
| 4.1 | Candidate review and demo · Elif and Jumanah with the team | Core 2.1–2.4, 3.1 and 3.2 | Live two-account demo, real teammate review, passing checks and at least 50% unit-test code coverage. Confirm how the course counts frontend code. |
| 4.2 | Submission · Aslı and Emir | 4.1 and protected integration | Link the reviewed commit, assessed tag, PRs, test reports, CI and working URL where applicable. |

Use the existing GitHub stories for work-package traceability. The API contract
and the existing acceptance criteria govern each slice.
[Issue index](issue-index.md) · [OpenAPI](../api/openapi.yaml) ·
[Contract questions](contract-reconciliation.md)

## Implementation timeline

**Hard submission deadline: 14 December 2026.** The timeline uses five working
days from kickoff, with Day 5 reserved for final checks and submission. The
windows are rough elapsed-time estimates. The 45-point scope is ambitious for
this timebox and depends on prompt reviews and parallel work.

![Sprint 3 Gantt chart showing estimated work-package windows across five relative working days, with submission on Day 5](diagrams/sprint-3-gantt.svg)

| WBS | Target window | Approximate duration | Checkpoint |
| --- | --- | --- | --- |
| 1.1 | Day 1 | ½ day | Confirm owners and capacity. |
| 1.2 | Days 1–3 | 3 days rolling | Define and review the full MVP upfront. Make US-01 ready first and close later contract decisions before their affected work starts. |
| 2.1 | Days 1–2 | 1 day | Demo register, sign-in and own-profile read first. Follow with profile editing. |
| 2.2 | Days 2–3 | 1½ days | Integrate posting and discovery after identity. Demonstrate wrong-role rejection. |
| 2.3 | Days 2–3 | 1½ days | Prepare in parallel with tasks. Integrate application, assignment and hold in dependency order. |
| 2.4 | Days 2–4 | 2 days | Resolve the evidence rules early and prepare tests and integration. Wire private uploads, review and simulated completion after assignment and hold. |
| 3.1 | Days 1–5 | Throughout | Test each slice as it lands and record unit-test coverage for the candidate. |
| 3.2 | Days 1–5 | Throughout | Enable sprint checks early and run the final Compose smoke test. |
| 4.1 | Days 4–5 | 1 day | Demo the integrated journey by the end of Day 4. Reserve time for fixes, teammate review and final CI. |
| 4.2 | Day 5 | ½ day | Submit the evidence and assessed tag after review and checks pass. |

At each daily check-in, review the smallest working increment, surface blockers
and replan the remaining work. Prepare reviewed API mappings, tests and CI in
parallel. Integrate dependent slices in order. If a checkpoint slips, protect
the Day 4 demo and Day 5 submission window by deferring optional cancellation
and history first. If a core criterion is at risk, Elif and Aslı record the
decision in the existing issue and report any gap in the submission.

## Parallel work and implementation readiness

- Elif, Emmanuel, Özgür and Jumanah review the whole MVP definition together.
  Agree on shared request and response fixtures, each story's acceptance tests
  and the product choices that affect more than one slice. Record decisions in
  the existing issues and reconcile disagreements before the affected work.
  [MVP implementation definition](specs/sprint-3-mvp.md) ·
  [SDD workflow](templates/SDD_WORKFLOW.md) · [OpenAPI](../api/openapi.yaml) ·
  [Contract questions](contract-reconciliation.md) · [Issue index](issue-index.md)
- Özgür maps the existing screens to the reviewed API while Emmanuel works on
  the corresponding slice. Jumanah plans unit tests for domain rules, PostgreSQL
  tests for atomic assignment and completion, and a browser run through the live
  journey. Cover wrong-role access, duplicate actions, invalid transitions and
  unauthorized evidence reads. Use synthetic photos in the verification run.
- Emir and Jumanah can work on CI and reports alongside story review. The
  existing workflow checks backend/PostgreSQL, OpenAPI, frontend build and
  Compose, with a 50% backend suite coverage gate. Enable CI for `sprint-3`
  pushes and story PRs targeting it in Emir's first increment. Publish the
  unit-test result and coverage report with the measured source scope, and
  confirm how the course counts frontend code before using the backend threshold
  as submission evidence.
  [Existing CI workflow](../.github/workflows/ci.yml)

## Technical lead review checkpoints

Use issue-linked increments from `sprint-3`. The coordinating agent
handles changes that share a contract, migration or file. Use a subagent when
an independent task can run alongside that work, such as reviewing the contract
and rejection cases or preparing tests in separate files. Keep small or tightly
coupled changes with one agent. The coordinating agent integrates the work and
runs the relevant checks before handing it to Emmanuel for review.

| Checkpoint | What Emmanuel reviews |
| --- | --- |
| Compose database baseline | Start the bundled PostgreSQL, FastAPI and React containers with Docker Compose. Verify the Alembic migration, API readiness and persistence across container recreation. Record the commands and results. |
| Identity | After US-01 contract review, verify registration, login and `GET /me` against PostgreSQL, including duplicate registration and invalid credentials. Review the migration, API behavior and test results. [US-01 review draft](specs/US-01-identity.md) |
| Remaining backend slices | Review profile and tasks, then applications/assignment and simulated hold, then private evidence and completion. Split a slice further when a migration or contract decision needs its own review. |

Each handoff includes the diff, exact check results, a short demo or reproduction
and any unresolved decisions. Pause for Emmanuel's feedback before starting his
next dependent increment. Independent team work can continue. Record teammate
review for the submission candidate through the team's normal review process.
[SDD workflow](templates/SDD_WORKFLOW.md) · [Branch process](branch-process.md)

## Database and signup decisions

- **PostgreSQL.** Use the bundled Docker Compose database for Sprint 3
  development and the local demo. FastAPI connects to the `db` service through
  the Compose network and runs Alembic at startup. The named volume preserves
  the database across container recreation. Keep the GitHub Actions tests on
  their isolated PostgreSQL instance. [Stack A](decisions/ADR-001-architecture.md) ·
  [Compose configuration](../docker-compose.yml) · [Development guide](development.md)
- **Signup.** The Sprint 3 implementation discussion deferred email
  confirmation. The identity increment follows the current registration,
  sign-in and profile contract. If the team revisits email confirmation, agree
  on activation, resend, expiry and login behavior in US-01 and update OpenAPI
  before building it. Resend is a candidate for delivery if the team has a
  verified sending domain. Mailpit can capture messages during local tests.
  [US-01](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/1) ·
  [OpenAPI](../api/openapi.yaml) · [Resend pricing](https://resend.com/pricing) ·
  [Resend sending domain](https://resend.com/docs/knowledge-base/403-error-resend-dev-domain) ·
  [Mailpit](https://github.com/axllent/mailpit)

### Database baseline verification

- `docker compose config --quiet` passed for the Compose configuration.
- With `BOOTSTRAP_TEST_DATABASE_URL` set to a disposable local PostgreSQL 18
  database, `python -m pytest --cov=app --cov-report=term-missing --cov-fail-under=50`
  passed 14 tests, including repeatable Alembic migrations and API readiness.
  Coverage was 100% for the current backend foundation.
- `.\.venv\Scripts\python.exe scripts/compose_smoke.py` passed on Docker Desktop's
  Linux engine 29.5.3 with `BOOTSTRAP_COMPOSE_PROJECT=cuckoo-sprint3-smoke-ae64e3a6`,
  API port `53293` and web port `53294`. It verified PostgreSQL connectivity,
  an Alembic rerun, API readiness, the built frontend and volume persistence
  after container recreation. The script removed the test containers and
  retained their named volume.

## Submission evidence

Aslı assembles one submission index for SENG 321 Team 5. Start collecting links
with the first implementation slice and verify they identify the assessed version
at closeout.

- Team names and responsibilities and the [Cuckoo repository](https://github.com/ozgurfuruncu/SENG-CuckooApp).
- Assessed tag and exact commit SHA after real teammate review and passing CI.
- Relevant story issues, PRs and reviews, unit-test and coverage reports, GitHub
  Actions run, and relevant specification, OpenAPI and setup documentation.
- Working MVP URL when applicable, with Compose startup and demo instructions for
  reproducing the assessed version. [Development guide](development.md)

Use `sprint-3`, based on `docs/sprint-3-handoff` at `08b6437`, as the shared
sprint branch and cut issue-linked feature branches for implementation.
Keep kickoff publication on `sprint-3`. At submission, follow the protected
integration process and use a
distinct assessed tag, provisionally `sprint-3-mvp`, once the team confirms the
required naming. [Branch process](branch-process.md) · [Publication guidance](release/README.md)
