# Final submission traceability

Team 5 · Scrum Master record · Verified 2026-12-25 21:50 UTC

[Sprint 4 submission](final.md) · [Pilot requirements](../pilot-requirements.md) · [OpenAPI 0.6.0](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/d931fae7e08b11858db370118596d688554ae3ab/api/openapi.yaml) · [Role assignments](../team-raci.md)

## Evidence shared by the rows below

[PR #71](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71) covers the integrated pilot. The [review and merge record](final.md#integration-evidence) links both approvals, the reviewed head, the merge and CI. The [branch process](../branch-process.md) and [course requirements](../sprint-1-requirements.md) govern review and tagging. The [publication receipt](final.md#publication) records the subsequent review, main checks and annotated tag.

The [test report](../evidence/final-tests.md) records [run 51667528747](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51667528747) on `2ad335b`. Only documentation changed through `d931fae`. The following labels refer to that run, not a fresh execution or independent acceptance of every criterion.

- **API** — 165 backend tests passed with PostgreSQL 16 available. The separate unit run passed 82 tests. Seven contract tests passed.
- **Unit** — isolated backend rules from the separate unit run.
- **UI** — 39 frontend tests passed.
- **Browser** — 16 Playwright cases passed against local Compose across desktop and mobile layouts.
- **Open** — the cited evidence does not establish the full criterion.

## Sprint 4 updates after publication

The [verification record](../evidence/sprint-4-followup.md) covers the following additions at `a50b519`. The original test counts and open criteria below retain their original scope.

| Requirement | Change by Emir Dizman | Verification |
| --- | --- | --- |
| PIL-1 · #2 | [#77](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/77) filters self-declared skills and hides selected suggestions. | [Browser journey](../../frontend/tests/pilot/journey.spec.ts) |
| PIL-4 · #8, #9 | [#76](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/76) previews, appends and removes photos within the five-photo limit across delivery and revision. | [Browser journey](../../frontend/tests/pilot/journey.spec.ts) |
| PIL-6 · #13 | [#75](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/75) separates local migration and API credentials. | [Local database checks](../local-database.md) and [security test plan](../security-test-plan.md) |

## Requirements and checks

The identifiers follow the [pilot matrix](../pilot-requirements.md). Emmanuel owns API implementation, Özgür owns the client and Jumanah coordinates QA. Emir coordinates operations. These roles do not establish test authorship.

| Requirement and issues | Observable criterion | Operation or surface | Evidence and limits |
| --- | --- | --- | --- |
| PIL-1 · FR-001–004, 017 [#1](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/1) [#2](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/2) [#13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13) | Redeem an address-bound invitation once within 72 hours | `registerUser` | API · [identity](../../backend/tests/test_identity.py) · exact 72-hour boundary unverified |
| PIL-1 | Reject expired invitations and invalid signup data | `registerUser` | API · [identity](../../backend/tests/test_identity.py) |
| PIL-1 | Require enrollment for each login role | `registerRoleProfile` `createSession` | API · [dual_participation](../../backend/tests/test_dual_participation.py) |
| PIL-1 | Revoke sessions on password recovery (30-minute link) | `recoverPassword` | API · [identity](../../backend/tests/test_identity.py) · exact expiry boundary unverified |
| PIL-2 · FR-005–007 [#3](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/3) [#4](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/4) [#60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60) | Validate permission, city, photo requirements and deadline | `createTask` | API · [tasks](../../backend/tests/test_tasks.py) |
| PIL-2 | Use integer kuruş from 100 to 10,000,000 | `createTask` | API · [tasks](../../backend/tests/test_tasks.py), UI · [amounts](../../frontend/tests/pilot-domain.test.ts) |
| PIL-2 | Combine discovery filters | `listTasks` | API · [tasks](../../backend/tests/test_tasks.py) |
| PIL-2 | Restrict edits and deletion to eligible owner listings without application history | `updateTask` `deleteTask` | API · [tasks](../../backend/tests/test_tasks.py) |
| PIL-2 | Reject stale edits without changing terms | `updateTask` | Browser · [journey](../../frontend/tests/pilot/journey.spec.ts) |
| PIL-3 · FR-008–010, 015–016 [#5](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/5) [#6](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/6) [#11](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11) | Apply once and protect applicant data | `applyForTask` `listMyApplications` | API · [applications](../../backend/tests/test_applications.py) |
| PIL-3 | Block self-application across roles | `applyForTask` | API · [dual_participation](../../backend/tests/test_dual_participation.py) |
| PIL-3 | Keep withdrawal history | `withdrawApplication` | API · [applications](../../backend/tests/test_applications.py) |
| PIL-3 | Select one applicant under contention | `assignTask` | API · [applications](../../backend/tests/test_applications.py) |
| PIL-3 | Require an owner and a reason for cancellation | `cancelTask` | API · [applications](../../backend/tests/test_applications.py), [blank reason](../../backend/tests/test_tasks.py#L119) |
| PIL-3 | Close messaging on assigned cancellation | `cancelTask` | Browser · [journey](../../frontend/tests/pilot/journey.spec.ts) |
| PIL-3 | Disallow cancellation during revision | `cancelTask` | Open · no dedicated revision-state cancellation result verified |
| PIL-2 · FR-011 retired [#7](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/7) [#60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60) [#61](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61) | Remove public financial actions and preserve historical entries | No payment operation | API · [payments](../../backend/tests/test_payments.py) |
| PIL-2 | Allow delivery directly after assignment | `submitTaskEvidence` | API · [sprint3_acceptance](../../backend/tests/test_sprint3_acceptance.py) |
| PIL-4 · FR-012–014, 017 [#8](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/8) [#9](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/9) [#10](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/10) [#12](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/12) [#13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13) | Limit private thread access and track unread messages | `listMessages` `sendMessage` `readMessages` | API · [evidence](../../backend/tests/test_evidence.py) |
| PIL-4 | Restrict reports to recipients | `reportMessage` | API · [recipient and sender](../../backend/tests/test_evidence.py#L463-L465) |
| PIL-4 | Validate one to five JPEG or PNG photos and notes | `submitTaskEvidence` | API · [evidence](../../backend/tests/test_evidence.py) |
| PIL-4 | Preserve earlier evidence during corrections | `submitTaskEvidence` | API · [evidence](../../backend/tests/test_evidence.py) |
| PIL-4 | Complete after revision and approval | `reviewTaskEvidence` | Browser · [journey](../../frontend/tests/pilot/journey.spec.ts) |
| PIL-4 | Keep completed threads read-only | `sendMessage` | Open · verify a completed-thread write denial separately |
| PIL-5 · usability [#60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60) | Follow system appearance and persist manual choice | Theme | Browser · [journey](../../frontend/tests/pilot/journey.spec.ts) |
| PIL-5 | Focus invalid fields and preserve input | Forms | Browser · [journey](../../frontend/tests/pilot/journey.spec.ts) |
| PIL-5 | Offer retry after a failed session read | Session | Browser · [journey](../../frontend/tests/pilot/journey.spec.ts) |
| PIL-5 | Check public page accessibility | Keyboard and Axe | Browser · [accessibility](../../frontend/tests/pilot/accessibility.spec.ts) |
| PIL-5 | Verify human keyboard and touch use | Role journeys | Open · team walkthrough reported, no individual measurements |
| PIL-6 · availability and data protection [#13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13) | Return a safe response on database failure | `getHealth` | API · [api](../../backend/tests/test_api.py) |
| PIL-6 | Apply the 30-day cutoff to private evidence | Retention worker | Unit · [cutoff rule](../../backend/tests/unit/test_evidence_rules.py) · live purge unverified |
| PIL-6 | Warn at 60 days and expire inactive tasks at 90 days | Retention worker | Open · no timed operational observation verified |
| PIL-6 | Verify HTTPS, credential separation, backup expiry, restore and alerts | Deployment | Open · external operation requires separate evidence |

## Decisions and outstanding evidence

On 25 December 2026 the technical lead recorded the [profile and application differences](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60#issuecomment-8046540368), [cancellation rules](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11#issuecomment-8046540115) and [retired payment criteria](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61#issuecomment-8046540642). The [PO disposition](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71#issuecomment-8064861814) preceded the formal approval linked above. The pilot retains the original PIL-2 identifier for retired FR-011. Issue closure alone does not establish acceptance.

For [#60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60), keep human usability evidence separate from automated results. For [#13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13), see the [operations prerequisites](../pilot-operations.md) and [updated SonarQube results](../evidence/sprint-4-followup.md). External operation requires separate QA and operations evidence.

## Contribution evidence

The [team record](final.md#review-and-responsibility-record) links all six contributors. Aslı's earlier coordination records provide context for this submission.

| Aslı Arıkoğlu · Scrum Master | Evidence |
| --- | --- |
| Sprint 2 submission and traceability | [Submission PR](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/43) and [traceability PR](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/44) |
| Sprint 3 planning and escalation | [Kickoff comment](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/46#issuecomment-7621018315) and [D9 follow-up](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/47#issuecomment-7648947069) |
| Review coordination | [Frontend](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/49#issuecomment-7669212240), [CI](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/50#issuecomment-7669243297) and [QA](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/51#issuecomment-7669257863) follow-ups |
| Submission tracking | [Evidence update](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/5e85a1b9) and [release follow-up](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/58#issuecomment-7690920870) |

These comments document coordination. The #71 approvals belong to Jumanah and Elif. Course submission, instructor acceptance and individual peer assessments remain unverified here.
