# Cuckoo · Team 5 final course candidate

25 December 2026 · BM 321 Software Engineering · Week 10

[Repository](https://github.com/ozgurfuruncu/SENG-CuckooApp) · [Implementation 2ad335b](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/2ad335bf08c39e29c7288d75bcfc9e17ed1cd8da) · [Integration PR #71](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71) · [Test report](../evidence/final-tests.md) · [SonarQube report](../evidence/final-sonar.md) · [Upgrade evidence](../evidence/final-upgrade.md)

**Integrated into develop on 25 December 2026 UTC.** API 0.6.0 and Alembic 0012. Promotion to main and the assessed tag are pending. See the [requirements and contribution record](final-traceability.md).

## Integration evidence

- **Review.** On [81e7631](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/81e7631ca9d629d0cb6390edaf3b188d2510915d), Jumanah recorded [QA findings](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71#pullrequestreview-6508534510) and [approved](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71#pullrequestreview-6508550039). Elif [approved integration into develop](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71#pullrequestreview-6510382475) for the budget-only pilot. Final acceptance of ADR-003 remains separate and pending.
- **Merge.** After [PR checks](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51668637888), Elif merged #71 at [d931fae](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/d931fae7e08b11858db370118596d688554ae3ab). All five [post-merge checks](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51848774101) passed. The merged tree matches the reviewed tree.

## One-command demonstration

From the root of a fresh copy of the reviewed source with Docker running, use a new project name and available default ports.

```sh
docker compose -p cuckoo-final-demo up --build -d --wait --wait-timeout 240
```

Open [the local application](http://127.0.0.1:5173) and [database health](http://127.0.0.1:5173/api/v1/health). The prepared laptop uses [port 15178](http://127.0.0.1:15178) and project `cuckoo-demo-2312` instead. Use the same project name when issuing private registration links. Use different browser profiles and synthetic data.

```sh
docker compose -p cuckoo-final-demo exec -T backend python -m app.identity.cli invite creator@example.com --link
docker compose -p cuckoo-final-demo exec -T backend python -m app.identity.cli invite taker@example.com --link
```

Follow the [walkthrough](../teammate-review.md) for activation, sign-in, role enrollment, completion and recovery. Show the creator posting a permitted photo task, the taker applying, selection, private coordination, a correction with retained photos, and approval. Demonstrate a denied action and a reload from persisted state. The course rubric (BM 321 v2, pp. 2–3) asks for one-command operation and an in-class defense. The linked deployment is local. Public DNS, external monitoring and admission of real users remain outside this submission. [Operational prerequisites](../pilot-operations.md) still apply before any real use.

## Review and responsibility record

The technical lead reported on 25 December that all six members reviewed the running local application together and finished the usability review. The 23 December archive had SHA-256 `a2e917cd38d6c86e77ac992cf3942b83df4b05282d59d86b8e7ff916d316c844`. All 214 archived files matched the working copy before the implementation commit. No running-image digest, individual votes, timed usability measurements or independent PR approvals were supplied with that report. Keep GitHub reviews and private course peer assessments distinct.

The [RACI](../team-raci.md), [original work allocation](../sprint-4-task-distribution.md) and [PO role record](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11#issuecomment-8045897064) establish the responsibility lanes. The integration was agent-assisted through Emmanuel’s account. Each link in the last column shows a separate attributable contribution. The lane describes accountability for the candidate and does not reassign authorship.

| Team member | Responsibility in this delivery | Individual evidence |
| --- | --- | --- |
| Elif Nur Akbaş · elfn0909 | Requirements, pilot boundaries and acceptance criteria | [My Applications](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60#issuecomment-8045515412), [names](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60#issuecomment-8045699102), [payments](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61#issuecomment-8045311415) and [cancellation](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11#issuecomment-8045897064) |
| Aslı Arıkoğlu · asliarikoglu | Coordination, review tracking and submission traceability | [Submission evidence tracking](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/5e85a1b) |
| Emmanuel Alabi · anyx05 | Architecture, OpenAPI, backend authorization, data migrations and integration | [Evidence review](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/d6a4720), [candidate integration](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/2ad335b) |
| Özgür Furuncuoğlu · ozgurfuruncu | UI, role journeys, application views and API integration | [UI follow-ups](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/35d68ad) |
| Jumanah Almodaen · j7766n | QA, negative paths, browser and integration verification | [QA record](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/4ac286d), [historical CI verification](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61#issuecomment-7894843600) |
| Emir Dizman · lilemiv | Compose, CI, upgrades and delivery evidence | [DevOps report](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/39742e1), [submission verification](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/639bfcc) |

## Reconciled acceptance criteria

The technical lead confirmed on 25 December that the reviewed application governs conflicts for this course candidate. This decision leaves historical issues, assessed tags and Elif’s original comments intact. It does not assert independent acceptance of the old payment ADR or of every changed criterion by the PO.

| Trace | Applicable acceptance decision |
| --- | --- |
| [#60 reconciliation](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60#issuecomment-8046540368) · #1–6, #13 | Shared editable name, surname, city and picture, with separate role enrollment and introductions. Both new roles require names and pilot city. Eligible applicants use a private filterable dashboard with richer cards and withdrawal. The reviewed labels, limited display of submission dates and generic missing-name fallback supersede the older minimal list specification. |
| [#11 reconciliation](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11#issuecomment-8046540115) · #5, #6, #12 | Only the owner can cancel before first delivery, with a reason. The task retains the assignment. Previously pending or selected applicants see cancellation, while withdrawal and non-selection remain distinct. |
| [#61 reconciliation](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61#issuecomment-8046540642) · #7–11, #60 item 6 | Budget-only pilot with integer kuruş, three permitted photo categories, direct delivery after assignment, versioned corrections and approval without payments. No simulator, stats, refunds, provider failure status or real settlement. The old ledger is retained. |

[Requirements and tests](../pilot-requirements.md) · [OpenAPI](../../api/openapi.yaml) · [Architecture diagrams](../diagrams/pilot.md) · [ADR-004](../decisions/ADR-004-photo-pilot.md) · [ADR-005](../decisions/ADR-005-shared-identity-and-revisions.md) · [Backlog](../product-backlog.md) · [Earlier submissions](README.md)

## Defense and publication

Elif explains permission and budget scope. Aslı follows a requirement to its issue and test. Emir starts Compose and explains the two-database restore. Özgür demonstrates the role journeys. Emmanuel explains assignment races and versioned evidence. Jumanah shows a denied request and the difference between unit coverage and end-to-end results. Discuss why the initial SonarQube gate evaluated no conditions and why predictable development credentials keep this stack local.

Use the [protected branch process](../branch-process.md). Promote via a reviewed develop-to-main PR. Verify main CI and compare the assessed source with the analyzed tree, repeating analysis if it changed. Publish and verify a new annotated sprint tag only on the approved commit. Record the actual promotion, checks, review and tag links in the submission receipt. The in-class demonstration, defense and individual peer assessment remain human deliverables.
