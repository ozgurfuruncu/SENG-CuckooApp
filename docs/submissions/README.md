# Sprint 1 submission and verified evidence

For Week 10 see the [Sprint 4 submission and publication receipt](final.md) and [follow-up verification](../evidence/sprint-4-followup.md).

**Status: Sprint 1 repository closeout completed on 3 November 2026.**
The final correction was independently approved and merged, all five checks on
the assessed main commit passed, and the annotated sprint-1 tag was published
and remotely verified. [The final receipt](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/20)
records completion. Official instructor acceptance is a separate decision.

Current submission: [Cuckoo_Sprint1_Submission.md](Cuckoo_Sprint1_Submission.md).
The [final audit and full compliance matrix](../audits/sprint1-final-audit.md)
records the pre-publication inspection against the original 17-page course PDF,
whose hash matches the
[requirements record](../sprint-1-requirements.md). The assessed artifact is
Markdown, as requested by the author; the course pack does not specify a Word or
PDF export requirement. Supplied submission date: **5 November 2026**.

## Required evidence

| Item | Verified evidence / current state |
| --- | --- |
| Repository and assessed main | [SENG-CuckooApp](https://github.com/ozgurfuruncu/SENG-CuckooApp); [`39dccc709d518a2124f4b5a52d36138a84f3856b`](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/39dccc709d518a2124f4b5a52d36138a84f3856b), the reviewed/tested sprint-1 baseline |
| Proposal, vision and scope | [Submission](Cuckoo_Sprint1_Submission.md) §§1–9; permitted vehicle-photo-check journey, self-declared attributes, simulated payments. Author confirmed informal observations on 3 November; no raw observation log or frequency data supplied. §7 records planned validation rather than invented findings |
| MIT license | [Complete license](../../LICENSE), original attribution preserved; rationale in submission §8 |
| System boundary | [Labelled SVG](../diagrams/system-context.svg) and [PNG](../diagrams/system-context.png), visually inspected; physical permission/visit and excluded services remain outside software responsibility |
| Architecture and setup | [Accepted ADR-001](../decisions/ADR-001-architecture.md), [MVP boundary](../decisions/ADR-002-mvp-boundary.md), [development guide](../development.md); actual code implements health and a typed web shell only |
| Roles and RACI | [Six named responsibilities](../team-raci.md), [confirmed accounts](../team-accounts.json); one accountable owner per activity |
| Backlog | [Epics, priorities, estimates, dependencies and planning owners](../product-backlog.md), [issue mapping](../issue-index.md). US-01..15 are administratively closed; US-01..13 remain future implementation and US-14/15 deferred |
| OpenAPI draft | [Canonical OpenAPI 3.1](../../api/openapi.yaml), 17 operations; [schema-compatible request/success/error examples](../api-examples.md). Business endpoints are not deployed |
| Assessed main CI | [Run 41630981575](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/41630981575): all five required jobs completed successfully at **39dccc7** |
| Final evidence correction | [PR #34](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/34), authored by **ozgurfuruncu**, [approved by anyx05](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/34#pullrequestreview-5751704339) at head **23e904d5** before protected merge to **39dccc7**. The Copilot COMMENTED response is not counted as approval |
| Earlier genuine review | [PR #23 approval by anyx05](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/23#pullrequestreview-5737268346), for f5f91a1a7377c4d52ab7dc657508a6938116f9c0 only |
| PR #32 history | [#32](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/32), merged at [e323091](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/e323091cd7efbbe8d114acff46ba4d85e44a0440), **zero submitted reviews**. Subsequent reviews do not retroactively supply its missing pre-merge approval |
| Independent submission review | [Emir / lilemiv’s Issue #20 comment](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/20#issuecomment-6600227590), 3 November 2026 09:40 UTC: he reviewed the requested document/topics and reported no missing, incorrect or outdated information. This is a documented independent review, not a PR #32 approval object |
| PR #33 formal approval | [#33](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/33), authored by **lilemiv**; [APPROVED by ozgurfuruncu](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/33#pullrequestreview-5750118359) at head **5bc8693**, before merge. [PR CI #45](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/41614298696) and resulting main CI #46 succeeded. Merge commit **72a522d7** |
| main/develop protection | Both branches report protected. The [reviewed owner-authenticated audit snapshot](../audits/sprint1-final-evidence.json) records PR/one approval/five required checks, admins included, force pushes/deletions disabled; strict up-to-date checks and stale-review dismissal false. No setting was bypassed for publication |
| Required check names | `backend`; `Stack A backend`; `OpenAPI 3.1 validation`; `Stack A frontend`; `Stack A Compose smoke`. `Stack A backend` mirrors the actual backend test job |
| Sprint tag | Published annotated [sprint-1](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-1); tag object **fc145f7c79d43e861d14b5d721fef5c7a0e57e23**, remotely dereferenced to **39dccc709d518a2124f4b5a52d36138a84f3856b** |
| Routine closeout | [Issue #20](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/20) is closed as completed, with the final approval/merge/CI/tag receipt. All repository issues were confirmed closed at publication |
| Remaining actions | No Sprint 1 publication/closeout actions remain. Further document changes follow the normal protected PR process; business stories remain future work |

## Verification and preserved artifacts

The [final audit](../audits/sprint1-final-audit.md) records commands, actual results,
link/rendering checks and historical limitations before final approval/tagging.
Its then-pending gates are completed by the receipt above. Earlier
[remote audit](../audits/sprint1-remote-verification.md) and
[command log](../audits/sprint1-verification-commands.md) are dated historical
observations, not current branch/protection/tag state.
Their JSON inspection snapshots are preserved unchanged; the publication receipt
above supersedes their then-pending actions without rewriting the original data.

The [previous DOCX](Cuckoo_Sprint1_Submission.docx) is a superseded format.
The [supplied original](../archive/submissions/Cuckoo_Sprint1_Submission_Original.docx)
remains unchanged, SHA-256
`04C3B14CFA8DA58B6A0C06BF98A01B5EADE8EF82BB6BDBC3A3ED2B931F012E86`.
No Word-layout verification is claimed for this Markdown submission.

Later implementation follows the [SDD workflow](../templates/SDD_WORKFLOW.md),
[traceability template](../templates/10-requirements-traceability.md) and
[US-03 documentation example](../specs/US-03-create-task.md). Its planned tests
are not executed business-feature tests. GitHub Releases, separate release
branches and Project boards remain optional under the actual course pack.

## Post-publication document update

The current submission incorporates the author's streamlined proposition and the
actual closeout links. It records completed publication rather than the earlier
pending-review/tag state. This is a post-closeout narrative update; the original
assessed snapshot remains [sprint-1](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-1)
at 39dccc7 and is not moved or rewritten. Historical review exceptions remain in
the evidence records; later reviews are not presented as retroactive approval.
The same documentation follow-up reconciles the checklist, requirements, issue
mapping, navigation and closeout guidance. It adds no business implementation or
new Sprint 1 gate. Its final-head checks and teammate review belong in the PR
record, without a further commit solely to record that commit's own evidence.
# Sprint 3 submission and evidence tracking

**Release verified on 14 December 2026.** D9 is included in the assessed
`sprint-3` tag on `main`. Final CI passed, and Emir verified the published
tag. Elif recorded Product Owner acceptance. Shared team confirmation and
official course submission remain pending in the repository record.
[D9 PR #59](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/59) ·
[Promotion PR #58](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58) ·
[Product Owner acceptance](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58#issuecomment-7701114135)

## Required evidence

| Item | Current evidence / state |
|---|---|
| Team and repository | SENG 321 Team 5. [Team responsibilities](../team-raci.md) · [SENG-CuckooApp](https://github.com/ozgurfuruncu/SENG-CuckooApp). Integrate into protected `develop` and promote the reviewed candidate to protected `main`. |
| Sprint plan and scope | [Sprint 3 plan](../sprint-3-plan.md) records the proposed MVP scope, WBS, ownership and schedule. |
| Kickoff and ownership | [PR #46](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/46), merged at `c535a42`. Scrum Master kickoff approval was recorded in a PR comment. This is not a formal GitHub Approved review. |
| MVP definition | [PR #48](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/48), merged at `ff4b42c`. [MVP scope](../specs/sprint-3-mvp.md) · [Technical decisions](../specs/sprint-3-technical-confirmations.md) |
| US-01 UI/API mapping | [PR #47](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/47), merged at `da2f7dd`. [Elif's final D9 decision](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/47#issuecomment-7674634125) requires a signup city for task takers and permits editing it through Profile. |
| US-01 frontend implementation | [PR #49](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/49), merged into `sprint-3` on 13 December 2026. Its head `f18125c` is in `develop` through [PR #52](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/52). |
| CI and test reporting | [PR #50](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/50), merged into `sprint-3` on 13 December 2026. Its head `df187d8` is in `develop` through [PR #52](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/52). |
| US-01 QA verification | [PR #51](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/51), closed without merging on 13 December 2026 after [anyx05's approval](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/51#pullrequestreview-6320335953). As [recorded in the PR](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/51#issuecomment-7673900055), its head `94a5f8d` and both changed files are already in `develop` through [PR #52](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/52). |
| Backend and frontend implementation | [PR #52](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/52) covers the workflow through simulated hold. [PR #53](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/53) adds the evidence backend. [PR #57](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/57) merged the live upload, revision and completion screens into `develop` at `ce91ccc`. [OpenAPI](../../api/openapi.yaml) |
| Test and coverage evidence | Before D9, [PR #57 CI](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49166943883) passed all five checks. The [backend report](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49166943883/artifacts/16698322742) recorded 112 passes and 37 unit tests at 58.30% line coverage. The [live browser report](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49166943883/artifacts/16698203458) recorded the full evidence journey. [CI on the merged develop commit](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49233875186) also passed. |
| Assessed commit and tag | [PR #58](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58) merged into main at `2b2177c6be2c1323937d5be0e17a15b0768ac5b4`. The annotated [sprint-3 tag](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-3) was published and remotely verified. [Final CI](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49286040163) passed. |
| Working application and demo | The Compose web app runs at `http://localhost:5173` with the [live-mode configuration](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/2b2177c6be2c1323937d5be0e17a15b0768ac5b4/docs/development.md#run-the-live-sprint-3-checkpoint-in-compose). Use synthetic images for the assessment. |
| Final submission review | [Browser integration review](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/57) · [D9 review](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/59) · [Promotion review on `b69100f`](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58#pullrequestreview-6330324230) · [Review of the QA documentation added before promotion](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/64#pullrequestreview-6330460723) · [Release evidence PR #65](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/65) |

The assessed tag passed 125 backend tests against PostgreSQL and the live API.
Its 37 backend unit tests measured 58.23% line coverage. The live Compose
browser test verified the required signup city, profile city updates, and the
evidence and completion journey. The D9 candidate also recorded 43 frontend
unit tests and 26 browser tests. [Assessed CI](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49286040163) ·
[QA evidence for the candidate](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/64) ·
[Reproduction commands](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/2b2177c6be2c1323937d5be0e17a15b0768ac5b4/docs/development.md#run-the-live-sprint-3-checkpoint-in-compose)

## Submission closeout status

- [x] D9 resolved and merged through PR #59.
- [x] Final QA evidence recorded through PR #64.
- [x] Reviewed candidate promoted to main through PR #58.
- [x] Final CI and annotated sprint-3 tag verified.
- [x] Final release evidence documented through PR #65.
- [x] Product Owner recorded [WBS 1.2 closure](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58#issuecomment-7701070505) and [WBS 4.1 acceptance](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58#issuecomment-7701114135).
- [ ] Shared team confirmation recorded.
- [ ] Official course submission confirmed.

## 13 December consolidation review

The following checkpoints describe the state of their tested revisions.

The candidate combines the four Sprint 3 branches into `978803a` while retaining
all source commits. At the time of review, protected `develop` was at `8d6b84f`
and protected `main` was at `e713829`. Both were ancestors of the candidate.

| Source | Verified contribution | Review and CI evidence |
| --- | --- | --- |
| `sprint-3` · `5e85a1b` | Kickoff, MVP definition, UI mapping, US-01 FastAPI/PostgreSQL, and QA and submission tracking. | [#46](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/46), [#47](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/47) and [#48](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/48) are merged. [Aslı's kickoff approval](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/46#issuecomment-7621018315) and [Elif's scope confirmation](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/46#issuecomment-7622660092) are in the discussion. |
| `feature/us-01-frontend-client` · `f18125c` | Live identity client, role-specific navigation, session restoration, demo control gating, and a Vite API proxy. | [#49](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/49) was open at this review and later merged into `sprint-3`. [QA commented on an earlier head](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/49#pullrequestreview-6306788350). [Exact-head CI](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/48889852812) passed five jobs. |
| `feature/sprint-3-ci-reports` · `df187d8` | Runs CI for sprint pushes and PRs and uploads backend JUnit and coverage reports. | [#50](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/50) was open at this review and later merged into `sprint-3`. [QA reviewed with comments](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/50#pullrequestreview-6306345726). [Exact-head CI and reports](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/48396268094) passed five jobs and published `backend-test-reports`. |
| `feature/us-01-qa-verification` · `94a5f8d` | Missing-field and JWT expiry tests, story decision records and verification cases. | [#51](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/51) was open at this review and later closed without merging, as its content was already in `develop`. [Exact-head CI](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49026868469) passed five jobs. |

### Sprint 3 requirement status

- **Working MVP is incomplete.** The combined build starts with Docker Compose.
  Both roles completed signup, automatic sign-in, `GET /me` and session restore
  in Chrome using the Vite proxy, real FastAPI and an isolated PostgreSQL database.
  An independent PostgreSQL read found both new accounts. The rest of the live
  workflow from profile editing through evidence and simulated completion is
  still pending. The deployed MVP link and assessed tag are pending.
- **GitHub Actions is configured.** The combined workflow preserves all five
  existing job names and publishes test and coverage reports. The default backend
  CI suite skips the live HTTP acceptance tests unless `CUCKOO_MVP_API_URL` is set.
- **Coverage threshold still needs the course evidence.** With both
  `BOOTSTRAP_TEST_DATABASE_URL` and `CUCKOO_MVP_API_URL` set to isolated PostgreSQL
  environments, `python -m pytest -p no:cacheprovider --basetemp <temporary-dir> --cov=app --cov-report=term-missing --cov-fail-under=50 -q -ra`
  ran 43 tests. It recorded 41 passes, two failures and 98.97% combined backend
  line coverage. `PATCH /api/v1/me` returned `405` and `POST /api/v1/tasks` returned
  `404`. The combined figure covers unit and integration tests of the current
  backend and does not establish unit-only or complete MVP code coverage.
  Frontend `npm test` passed 33 cases and `npm run build` passed. In the contract
  tools, `npm run lint` and all seven `npm test` cases passed.

### Product decisions and develop integration

- D7 and D10 differ from the latest Product Owner record. The candidate signs
  in automatically after signup and maps messages by HTTP status. Elif records
  a successful signup redirect to sign-in and Turkish messages from stable
  API codes. D9, the task-taker city requirement at signup, remains open.
  [Product Owner decisions](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/47#issuecomment-7635884535) ·
  [Open D9 discussion](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/47#issuecomment-7652008688)
- Review the consolidation into protected `develop` as a partial checkpoint.
  Preserve the source branch history, obtain teammate review and pass required
  checks before merging. Retire the sprint and feature branches only after
  confirming that their current tips are included in `develop` and their open
  PRs have been accounted for. Reserve the assessed tag for a reviewed submission.

### PR #52 follow-up

[PR #52](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/52) now carries
US-02–07. The live API and browser support profile edits, task posting and
discovery, applications, assignment and simulated holds. D7 redirects
successful live signup to sign-in, and D10 maps stable API error codes to
Turkish messages. The city is optional at signup and required before a task
taker applies under the current contract. D9 remains open with Elif.
[Technical confirmations](../specs/sprint-3-technical-confirmations.md) ·
[Live Compose setup](../development.md)

| Verification | Result |
| --- | --- |
| Backend unit tests | `python -m pytest tests/unit --cov=app --cov-report=term-missing --cov-fail-under=50 -q` ran 13 tests without a database or network and measured 56.32% line coverage across the current backend. CI checks the 50% threshold for this selection and publishes a separate report. |
| Backend and live HTTP with isolated PostgreSQL | 81 passed, 1 failed, 97.93% backend line coverage across the combined suite. The remaining acceptance case reaches the unimplemented review route and receives `404`. |
| Backend command | `python -m pytest -p no:cacheprovider --basetemp <temporary-dir> --cov=app --cov-report=term-missing --cov-fail-under=50 -q -ra` with both `BOOTSTRAP_TEST_DATABASE_URL` and `CUCKOO_MVP_API_URL` set. |
| Live browser and persistence | In separate Chrome sessions against Docker Compose, both roles registered and signed in. The task taker updated their city, found a posted task and applied. The employer selected the applicant and recorded the simulated hold. Reloading the task-taker page showed their assignment. A PostgreSQL query confirmed `ASSIGNED`, `HELD_SIMULATED` and one application. |
| Frontend and contract | `npm test` passed 34 frontend tests and the frontend build passed. All 22 Playwright tests passed with separate local Vite preview processes. OpenAPI lint and all 7 contract tests passed. |

The unit coverage result applies to the current backend. Re-run the gate on the
final implementation and verify the full live MVP journey.
US-08–10 and US-13 need agreement on the live evidence contract before the
remaining routes can ship. Final teammate review, the assessed tag and the
submission links remain open.

### Evidence backend and browser candidate

Elif and Jumanah approved the evidence behavior (DEC-01–03).
[Jumanah approved the backend PR](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/53#pullrequestreview-6322255890)
at `d6a4720`, and it merged into `develop` at `194411b`. Özgür's
[live-mode documentation](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/55)
and Emir's [DevOps baseline report](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/56)
were also reviewed and merged. The DevOps report captures the state before the
browser evidence integration.

The browser acceptance uses synthetic uploads and a separate account to verify
private reads. Jumanah's [exact-head review](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/57#pullrequestreview-6326063886)
verified the browser report and identified D9 as the remaining acceptance gap.

## Sprint 3 final submission and release verification

**Date:** 14 December 2026

**Status:** Repository release and DevOps verification completed.

### Final assessed version

- Branch: `main`
- Commit SHA: `2b2177c6be2c1323937d5be0e17a15b0768ac5b4`
- Annotated tag: [sprint-3](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-3)
- Final promotion: [PR #58](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58)
- QA acceptance documentation: [PR #64](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/64)
- DevOps verification report: [PR #56](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/56)
- [Sprint 3 submission report](sprint-3.md) with team contributions, scope, and demo steps

### Final CI and test evidence

All five required CI checks passed on the assessed main commit.

- [Final GitHub Actions run](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49286040163)
- [Backend test and coverage reports](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49286040163/artifacts/16751017541)
- [Live browser acceptance report](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/49286040163/artifacts/16750213268)

### Demo environment

The application can be run locally using Docker Compose and the documented live-mode configuration.

- Frontend: http://localhost:5173
- Backend health: http://localhost:8000/api/v1/health
- [Development and demo instructions](../development.md)

A publicly hosted deployment URL has not been verified.

### Release verification

The final promotion was merged into main. The annotated sprint-3 tag was created, pushed, and remotely verified against the assessed commit by Emir Dizman.

This documentation update records the completed release without modifying the assessed tag.

Official instructor submission and acceptance remain separate from repository release verification.
