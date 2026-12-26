# Security testing and CI hardening

Draft for team review · 26 December 2026 · DevOps lead proposed for this work — Emir Dizman

The [pilot traceability record](submissions/final-traceability.md) links private
messages to [US-13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13).
That issue is closed. Use it for historical context. Confirm the test scope with
Jumanah and Emmanuel before implementation. Track a distinct CI rollout separately
if the team adopts it. No reviewer approval or change to required checks is implied.

## First priority before external use

The [SonarQube report](evidence/final-sonar.md) at 2ad335b records two
S6698 findings for local database credentials. Its first quality gate evaluated
zero conditions. Emir and Emmanuel should verify both findings against the
candidate and record the disposition of each. Keep local data synthetic.

1. Review the [application fallback](../backend/app/foundation/database.py#L9)
   and [local Compose configuration](../docker-compose.yml#L20) together.
   Plan for a project-specific credential and preserve one-command local startup.
2. In isolated Compose projects, verify startup on an empty volume and on a
   disposable populated volume. Confirm a synthetic record survives restart.
   Document the transition for existing volumes before changing defaults.
3. Verify the application fails safely without required credentials, migration
   precedes API readiness and the runtime role has only necessary privileges.
   Keep production secrets separate. Record outcomes without credentials or URLs
   containing passwords. Recheck both findings before claiming closure.

## Private message test design

Use the [API contract](../api/openapi.yaml) and the existing
[QA template](templates/07-qa-test-plan.md). Run only against isolated test data.
The [backend](../backend/app/applications/conversations.py) passes message values
to SQLAlchemy. The [React view](../frontend/src/pilot/Messages.tsx) renders the
body as text. Preserve both properties during review.

| ID | Given and action | Expected result | Evidence or proposed test |
| --- | --- | --- | --- |
| M1 | Submit empty, whitespace-only, NUL-containing or 2,001-character text | Model rejects each value | Existing [unit tests](../backend/tests/unit/test_contract_rules.py) |
| M2 | A nonparticipant requests or sends messages in an assigned task | Both operations return 403 | Existing [API tests](../backend/tests/test_sprint3_acceptance.py) |
| M3 | A participant retries the same client ID, then changes the text with that ID | Original message returned once, conflicting reuse returns 409 | Existing [integration tests](../backend/tests/test_evidence.py) |
| M4 | Send a note containing Turkish letters, an apostrophe and literal angle brackets. Retrieve it as the other participant | Exact text survives storage and retrieval. Check valid lengths 1 and 2,000 separately | Proposed API round-trip test |
| M5 | Send the harmless string `<b>İzmir</b>` and reload the recipient's conversation | The bubble contains the exact visible string and no child HTML element | Proposed extension of [browser journey](../frontend/tests/pilot/journey.spec.ts) |

M4 checks data integrity. It cannot prove SQL parameterization. Review query
construction alongside the tests. M5 covers the message bubble only.

## CI rollout proposal

The [workflow](../.github/workflows/ci.yml) runs pytest, unit coverage, contract
checks, frontend tests and a Compose browser journey. It uses read-only repository
contents access. Keep existing check names and triggers. M4 belongs in the backend
suite and M5 in the existing Playwright job. Verify both appear in test reports.

No dedicated scan step was identified in that workflow. GitHub repository
settings and organization-wide scans were not verified. Check those first.

| Order | Proposed work | Acceptance evidence |
| --- | --- | --- |
| 1 | Inventory dependency alerts for [Python](../backend/requirements.lock), [web](../frontend/package-lock.json) and [contract tooling](../tools/contract/package-lock.json). Fill uncovered areas with pip-audit or npm audit after reviewing registry access. | Record each manifest, tool version, completed scan, triage owner and remediation date. Distinguish unavailable services from clean results. |
| 2 | Check existing secret scanning and static analysis coverage before adding tools. Review the Sonar baseline with the team. | Record coverage and redacted finding identifiers. Keep tokens, private messages and raw credentials out of logs. |
| 3 | Evaluate Trivy on the locally built backend and frontend images without pushing them. | Record image digests, scanner version, database date and reviewed findings. |

Use the [DevOps template](templates/08-devops-change.md) for rollout. Begin
with a separate informational job. Pin external actions to reviewed revisions,
avoid privileged PR execution and supply no production secrets. Propose a
blocking threshold only after reviewing the baseline and agreeing on exception
owners and expiry dates. Roll back a failed rollout by reverting the new job
through a reviewed PR. Preserve existing tests and branch protections.

## Local verification record

Tested the combined code at `8727bd9` against base `42b4cef`. The local
credential change in `ccef722` removes the fallback and separates the application
role from the migration owner. See the [transition guide](local-database.md).
An isolated database created with the old Compose configuration retained the
synthetic value 42 in local_probe after the owner password transition and
startup of the new backend. Existing user databases were excluded.

The following commands ran inside their respective project directories.
The API run used Python 3.12, PostgreSQL 16, separate cuckoo_tests and
cuckoo_acceptance databases, Alembic head and a local Uvicorn server.
Both coverage measurements used the same test suite checkout.

| Area | Command | Result |
| --- | --- | --- |
| Backend | `python -m pytest -q -p no:cacheprovider --cov=app --cov-fail-under=50 --tb=short` | 169 passed, 97.60% coverage |
| Unit subset | `python -m pytest tests/unit -q -p no:cacheprovider --cov=app --cov-fail-under=50 --tb=short` | 86 passed, 59.87% coverage |
| API contract | `npm run lint` and `npm test` in tools/contract | Valid, 7 passed after mounting all repository YAML files |
| Frontend | `npm test` in frontend with Node 24 | 39 passed |
| Compose | `python scripts/compose_smoke.py` in cuckoo-qa-smoke on ports 18003 and 15175 | Passed build, restricted role checks, migration rerun, readiness and persistence |
| Browser | `node node_modules/playwright/cli.js test --config playwright.acceptance.config.ts --reporter=list --workers=1` in frontend | 16 passed in Chrome on desktop and mobile viewports, including accessibility, profile suggestions (#2), evidence and revisions (#8, #9) |

The backend emitted warnings for Starlette TestClient using httpx and a Pydantic
identitySource alias. Neither warning was addressed here. No SonarQube rescan
or human review is claimed. The proposed message and scanner work remains open.
