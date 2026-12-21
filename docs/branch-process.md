# Branch and review process

## Integrating changes

Start from `develop` for feature work. Use short-lived branches and group related
commits into a reviewable PR to `develop`. Link each covered issue and show how
its acceptance criteria were tested. Use a separate PR when a change can ship
independently or grouping it would make the review harder.

Promote a reviewed sprint candidate in one PR from `develop` to `main`.
A correction to published documentation can target `main`, then be synced back
to `develop`. Both long-lived branches require a PR and passing status checks.

The [supplied course criteria](sprint-1-requirements.md), especially PDF pages
14–17, require teammate review, branch protection, and a sprint submission tag.
Separate release/hotfix branches, a GitHub Release page and Project board remain
optional.

## Review and verification

Use individual contributor accounts. Every change links to its existing issue;
record the actual teammate review and relevant test evidence. Conversation
approval authorizes the work but does not prove a separate teammate reviewed it.
A GitHub approving review is an easy verifiable record; another real documented
teammate review can be evaluated. Never manufacture either form of evidence.

Every behavior change requires tests. Include negative cases for authorization
and state transitions. Reconcile [OpenAPI](../api/openapi.yaml) with the linked
issue before implementation. Use the [development guide](development.md) for
the live MVP setup and verification commands. Record assumptions and trade-offs
in the PR and preserve contributor history.

Existing CI contexts: backend, Stack A backend, OpenAPI 3.1 validation, Stack A
frontend and Stack A Compose smoke. Owner configuration must use the actual
contexts. Respect all enforced rules; do not bypass a missing review or failed
check. See the completed [Sprint 1 closeout record](submissions/manual-closeout.md).

## Publishing and retiring branches

Tag the assessed sprint commit after teammate review and required checks pass.
Keep assessed tags fixed when publishing follow-up documentation.
[Publication guidance](release/README.md) covers the evidence to retain.

Retire short-lived branches once their work is incorporated and linked PRs are
accounted for. Keep dated audits in the archive and link current setup from
the development guide.
