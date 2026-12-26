# Cuckoo documentation

## Current pilot

- [Final course submission](submissions/final.md) links the reviewed scope, contributor records, test results, and technical debt. The [Sprint 4 follow-up](evidence/sprint-4-followup.md) records the later CI and SonarQube results. The [traceability matrix](submissions/final-traceability.md) maps requirements to tests and open criteria.
- [Teammate walkthrough](teammate-review.md) covers local startup, invitations and the two-account workflow. [Development and Compose setup](development.md) covers the tools and verification commands. Compose runs the web app, FastAPI and PostgreSQL together.
- [Pilot requirements](pilot-requirements.md), [architecture diagrams](diagrams/pilot.md), [OpenAPI 0.6.0](../api/openapi.yaml) and the [shared identity and revision decision](decisions/ADR-005-shared-identity-and-revisions.md) describe the current budget-only photo workflow.
- [Course readiness](course-readiness.md), the [verification record](pilot-verification.md) and the [project backlog](product-backlog.md) record the evidence and remaining work.

## Earlier sprint submissions

The [Sprint 4 handoff](sprint-4-handoff.md) records the work identified before the
pilot integration. The [Sprint 3 publication record](submissions/README.md#sprint-3-final-submission-and-release-verification)
links the assessed tag, tests and demo instructions.

For Sprint 1 repository closeout, see the
[submission and verified evidence index](submissions/README.md), the
[published sprint-1 snapshot](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-1)
and [closeout record](submissions/manual-closeout.md). The
[course requirements](sprint-1-requirements.md) record the supplied criteria and
the [completed checklist](sprint-1-checklist.md) points to actual final evidence.

## Development and later sprints

- [Sprint 3 kickoff plan](sprint-3-plan.md) for team assignments, the work breakdown and the implementation timeline.
- [Sprint 3 handoff](sprint-3-handoff.md) for the delivered baseline and where to start the next story.
- [Sprint 2 submission index](submissions/sprint-2.md) for the team's artifacts, verification and publication status.
- [Sprint 2 prototypes](../prototypes/sprint-2/README.md), [diagrams](diagrams/sprint-2) and [verification logs](logs/sprint-2).
- [Lovable frontend integration](sprint-2-lovable-integration.md), [quality specification](sprint-2-quality.md) and [evidence design decisions](sprint-2-evidence-decisions.md).
- [Sprint 2 planning brief](sprint-2-plan.md) for deliverables, proposed RACI and the Lovable-to-Figma workflow.
- [19 November design snapshot](archive/sprint-2/design-snapshot.md) and [requirements audit](archive/sprint-2/requirements-audit.md) preserve the earlier prototype record.
- [Figma/Lovable handoff](sprint-2-figma-handoff.md) explains the design workflow and draft API mappings.
- [Development/testing](development.md): the one supported application and deployment.
- [Canonical SDD workflow, Ready/Done gates](templates/SDD_WORKFLOW.md), [traceability template](templates/10-requirements-traceability.md) and [US-03 documentation example](specs/US-03-create-task.md).
- [Product backlog](product-backlog.md) and [existing issue mapping](issue-index.md).
- [Roles/RACI](team-raci.md) and [confirmed accounts](team-accounts.json).
- [Labelled system context](diagrams/system-context.svg), [accepted architecture](decisions/ADR-001-architecture.md) and [MVP boundary](decisions/ADR-002-mvp-boundary.md).
- [Contract reconciliation](contract-reconciliation.md) and [draft API examples](api-examples.md).
- [Branch process](branch-process.md) and [publication guidance](release/README.md).

## Historical evidence

- [Final pre-publication audit and course matrix](audits/sprint1-final-audit.md), with its [sanitized inspection snapshot](audits/sprint1-final-evidence.json).
- [Earlier remote audit](audits/sprint1-remote-verification.md), [inspection snapshot](audits/sprint1-remote-evidence.json) and [command/result log](audits/sprint1-verification-commands.md).
- [Archive](archive/README.md): original submissions and superseded starter/preparation records.

These records describe their inspection dates and commits. Their historical
PARTIAL, missing-tag or pending-review findings are not current closeout status;
use the evidence index and final #20 receipt above. Preserve their original test
results and exceptions. They are not alternate setup instructions or new sprint
gates. Official instructor acceptance is not asserted.
