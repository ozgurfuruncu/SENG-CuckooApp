# Sprint 4 task distribution (proposed)

**25 December update** · The [final course record](submissions/final.md) maps the six responsibility lanes to the reviewed pilot and links individual work. The original proposal below describes the earlier payment contract.

**20 December 2026 · Proposal for team confirmation at Sprint 4 kickoff**

This splits the Sprint 4 carryover across all six team members. The order and
pairings follow the proposed table in the Sprint 4 handoff (PR #68), and each
person's lane follows their [team role](team-raci.md). It is a proposal: the
team confirms or changes it at kickoff and records the decision in the linked
issue. Nobody's review, approval or acceptance is implied by appearing here.

| Person | Role | Sprint 4 task | Issue | Done when |
| --- | --- | --- | --- | --- |
| **Özgür Furuncuoğlu** | Frontend and Integration | The UI follow-ups using the existing API merged in [PR #69](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/69). Integrate *My Applications* and applicant names once their contract is approved. | [#60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60) | Remaining UI changes reviewed by Jumanah and merged to `develop` with green CI. |
| **Jumanah Almodaen** | QA and Test Automation | Reviewed PR #69 and [recorded the payment CI results](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61#issuecomment-7894843600). Complete the ADR-003 acceptance review and design negative tests for cancellation (US-11). | [#60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60), [#61](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61), [#11](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11) | QA decision recorded in #61 and US-11 test design linked from its spec. |
| **Emmanuel Alabi** | Technical Lead | Give technical acceptance of ADR-003 against the merged revision. Draft the OpenAPI change for a caller-only *My Applications* list and the applicant-name fields. Implement `cancelTask` with the PAY-8 refund after the policy is settled. | [#61](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61), [#60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60), [#11](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11) | Contract PR reviewed by Elif; cancellation PR with owner-only and repeat-attempt negative tests. |
| **Elif Nur Akbaş** | Product Owner | Record PO acceptance of ADR-003. Write acceptance criteria for *My Applications* (#60 item 4) and signup names (#60 item 5), including the legacy-account fallback. Settle the cancellation policy and eligible states for US-11. | [#61](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61), [#60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60), [#11](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11) | Decisions recorded in the issues before Emmanuel starts the contract work. |
| **Emir Dizman** | DevOps / CI-CD | Keep the five CI jobs green on every Sprint 4 PR. Verify that migration `0005_payment_milestones` upgrades a database created from the `sprint-3` tag, using separate Compose projects. | [#61](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61) | Upgrade check and its exact commands recorded in #61. |
| **Aslı Arıkoğlu** | Scrum Master | Run Sprint 4 kickoff, confirm this distribution and the Sprint 4 milestone, and track review pairings. Schedule the data-retention decision (abandoned tasks, backup copies) with Elif, Emmanuel, Emir and Jumanah before any real photos are used. | [Sprint 4 milestone](https://github.com/ozgurfuruncu/SENG-CuckooApp/milestone/1), [#8](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/8), [#13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13) | Kickoff decision and retention decision recorded in the issues. |

## Review pairings

Each change needs a real teammate review before it merges, as the course
requires. The proposed pairings are:

- Özgür's frontend PRs are reviewed by Jumanah.
- Emmanuel's contract and backend PRs are reviewed by Elif for scope and by
  Jumanah for tests.
- Emir's CI or Compose changes are reviewed by Emmanuel.
- Documentation and decision records are reviewed by Aslı.

## Out of scope

Real payments, ratings, recommendations, email confirmation and other product
proposals stay deferred, as in [ADR-002](decisions/ADR-002-mvp-boundary.md)
and [ADR-003](decisions/ADR-003-payment-milestones.md).
