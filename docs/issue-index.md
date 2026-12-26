# Issue traceability

The [final candidate reconciliation](submissions/final.md#reconciled-acceptance-criteria) links the December 25 decisions on #60, #11 and #61. Earlier issue states remain historical evidence.

Sprint 1 repository closeout is complete at the reviewed and tested
[sprint-1 baseline](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-1),
commit `39dccc7`. Existing
[#20](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/20) is closed with
the publication receipt; [#27](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/27)
records the completed SDD setup. See the
[current evidence index](submissions/README.md) and
[course criteria](sprint-1-requirements.md).

The status column records what shipped in Sprint 3 and what carries forward.
US-01–15 retain their original GitHub administrative closure. Original
assignees and legacy IDs preserve story traceability.
[Sprint 3 publication record](submissions/README.md#sprint-3-final-submission-and-release-verification) ·
[Sprint 4 carryover](sprint-4-handoff.md#sprint-4-work)

| Story | Issue | Planning status | Legacy correspondence | Canonical operation IDs |
| --- | --- | --- | --- | --- |
| US-01 | [#1](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/1) | Delivered in Sprint 3, including D9 | A-01, A-02, A-04 | registerUser, createSession, getMyProfile |
| US-02 | [#2](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/2) | Delivered in Sprint 3 | A-03 (partial) | getMyProfile, updateMyProfile |
| US-03 | [#3](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/3) | Delivered in Sprint 3 | B-01 | createTask |
| US-04 | [#4](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/4) | Delivered in Sprint 3 | B-02, B-03 | listTasks, getTask |
| US-05 | [#5](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/5) | Delivered in Sprint 3. My Applications is a follow-up in #60. | C-01 (application phase changes direct acceptance) | applyForTask |
| US-06 | [#6](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/6) | Delivered in Sprint 3 | C-01 (selection phase) | listTaskApplications, assignTask |
| US-07 | [#7](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/7) | Simulated hold delivered in Sprint 3. Milestones in develop through #63. | C-02 | simulatePaymentHold at the tag, fundTaskPayment on develop |
| US-08 | [#8](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/8) | Delivered in Sprint 3 | C-03 | submitTaskEvidence, listTaskEvidence |
| US-09 | [#9](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/9) | Delivered in Sprint 3 | C-04, C-06 | reviewTaskEvidence, submitTaskEvidence |
| US-10 | [#10](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/10) | Delivered in Sprint 3. Simulated second-half release in develop through #63. | C-04, C-05 | reviewTaskEvidence |
| US-11 | [#11](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11) | Sprint 4 carryover. Cancellation and held-remainder refund need implementation. | B-05 (changed cancellation policy) | cancelTask |
| US-12 | [#12](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/12) | Sprint 4 carryover. Review event visibility and the read contract. | C-06 (partial) | getTaskHistory |
| US-13 | [#13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13) | Participant-only evidence access delivered in Sprint 3 | C-07 | listTaskEvidence, getEvidencePhoto |
| US-14 | [#14](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/14) | Deferred (outside MVP) | D-02, D-03 | No feature operation |
| US-15 | [#15](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/15) | Deferred (outside MVP) | No original equivalent | No feature operation |
| T-05 | [#16](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/16) | Sprint 1 contract foundation complete | T-05 | No feature operation |

See [issues #60 and #61 in the Sprint 4 milestone](https://github.com/ozgurfuruncu/SENG-CuckooApp/milestone/1)
for the accepted UI follow-ups and post-tag simulated-payment work.

Post-approval bootstrap: [T-06 / #18](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/18). Stack A accepted on 2026-11-02; business implementation still requires its reviewed acceptance/contract slice.

Confirmed ownership: US-01..15 are assigned to Elif / `elfn0909` as initial backlog
and acceptance owner, matching PO accountability in RACI. This is not a future
implementation commitment; code-task delegation happens during actual sprint planning.
US-14/15 remain deferred. Technical #16/#18 are assigned to Emmanuel / `anyx05`;
closeout #20 is assigned to Aslı / `asliarikoglu` and Emir / `lilemiv` for process
accountability and DevOps responsibility. See [confirmed accounts](team-accounts.json).

Sprint 1 repository/release closeout: [T-02/T-03 / #20](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/20).
The [historical Project manifest](archive/release-preparation/project-items.json)
records the original issue import preparation. Original consolidation is recorded
in [#24](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/24), final closeout
in #20 and the reusable SDD workflow in #27. Routine documentation follow-ups
reuse those references rather than duplicating issues or reopening the sprint.

## Sprint 2 Submission Document

The standalone Sprint 2 submission document was added to the repository through [PR #43](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/43).

- Document: [Cuckoo-Sprint-2-Submission.md](submissions/Cuckoo-Sprint-2-Submission.md)
- PR status: Merged
- Reviewer approval: j7766n
- Merge commit: `ea539f8`
- Assessed Sprint 2 baseline: `cb34a676e083d561ff780bd07840c6f7ac2c093c`

This documentation update consolidates Sprint 2 evidence and does not indicate that planned business features have been implemented.
