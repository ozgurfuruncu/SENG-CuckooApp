# Cuckoo pilot implementation and verification

## 23 December 2026 · Shared profiles and revisions · API 0.6.0

Local results for `feature/60-pilot-marketplace` at Alembic `0012_revisions`. See the [walkthrough](teammate-review.md) and [ADR-005](decisions/ADR-005-shared-identity-and-revisions.md). The older results below belong to API 0.5.0.

| Check | Result |
| --- | --- |
| Contract | In `tools/contract`, `npm.cmd run lint` passed and `npm.cmd test` passed all 7 checks. |
| Frontend | In `frontend`, `npm.cmd test` passed 39 tests. `npm.cmd run build` passed TypeScript and the Vite production build. |
| Backend | Python 3.12.16 and PostgreSQL 16. The unit-only run passed 82 tests at 59.30% application line coverage. The full run passed 165 with zero skips and 97.59% coverage, including concurrent corrections, stale versions, private profile access and migration tests. Starlette emitted one httpx TestClient deprecation warning. |
| Browser | In `frontend`, `npm.cmd run test:browser -- --workers=2 --reporter=line` passed 16 of 16 Chrome cases in 2.4 minutes on the final run. Checked invited registration, direct taker signup, gated second role, shared profile edits, applicant details, typing, pasting and dropping budget values, conversation links, retained and replaced photos, note edits, version history, approval and cancellation. Mobile checks used emulation, including visual inspection at 375 px. |
| HTTPS | Production Compose ran on loopback with a temporary trusted test certificate and distinct credentials. Health returned 200 and registration 201. Checked cookie flags. Adding a role without CSRF returned 403 and without an introduction returned 409. Saving the introduction returned 200, adding the role returned 201, logout returned 204 and a subsequent session check returned 401. |
| Migration | Restored a `pg_dump -Fc` backup of the empty 0010 demo with `pg_restore --exit-on-error` to a scratch database. Added synthetic matching and conflicting profile data and two submissions with identical timestamps. After `alembic upgrade head`, matching details were consolidated, both conflicting choices survived for private selection, and each version referenced its own photos. |

Ran the Python suites with the current backend, frontend source and API contract mounted read-only in the disposable Docker test environment described below. Used a fresh test database separate from HTTP acceptance data.

```sh
python -m pytest -q -p no:cacheprovider --tb=short --cov=app --cov-report=term:skip-covered --cov-fail-under=50 tests/unit
python -m pytest -q -p no:cacheprovider --tb=short --cov=app --cov-report=term:skip-covered --cov-fail-under=50
```

The upgraded local demo on port 15178 passed its database health check. The temporary verification stacks were removed. Live hosting, remote CI, SonarQube and human teammate sign-off remain outstanding.

## 23 December 2026 · Consolidation candidate

Local working tree on `feature/60-pilot-marketplace`, based on `4319c30`. No remote run or teammate sign-off is implied. The [requirements supplement](pilot-requirements.md) and [architecture views](diagrams/pilot.md) describe this revision. The December 21 numbers further down belong to the earlier snapshot.

| Check | Local result |
| --- | --- |
| Contract | `npm.cmd run lint` and `npm.cmd test` in `tools/contract` passed, including 7 contract checks. |
| UI | `npm.cmd test` in `frontend` passed 38 tests. `npm.cmd run build` passed TypeScript and the Vite production build. |
| Unit-only Python coverage | 82 passed, 60.87% of application lines, above the 50% course gate. |
| Integrated Python suite | 157 passed with no skips, 97.53% line coverage. The first offline run skipped 13 integration cases. The complete run used PostgreSQL 16 and a running API. Starlette reported a deprecated httpx TestClient integration. |
| Desktop and mobile | 16 Chrome cases passed with two workers, including the vehicle and product journeys through revision and approval, a storefront assignment and cancellation, reporting, role isolation, theme preferences and automated public-page accessibility checks. Mobile used emulation. The final rerun passed all 16 in 2.2 minutes using the CLI-generated invitation and recovery links, invalid range, past deadline and visible short-password checks. |
| Diagrams | All six Mermaid blocks in the architecture supplement rendered in Chrome with Mermaid 11.12.1. |
| Production configuration | Built the production Compose project on loopback with a temporary local certificate and distinct migration and runtime credentials. HTTPS health returned 200. Registered an invited identity, checked session cookie flags, received 403 without CSRF, added a second profile with CSRF, logged out and confirmed a 401 session response. |
| Restore | A custom-format `pg_dump` restored with `pg_restore --exit-on-error --no-acl --no-owner` to an empty scratch database. The restored schema was `0010_profiles`, with one account and two profiles for that account. The running application role lacked ledger insert and schema version update privileges. This checks the role migration, not a full disaster recovery exercise. |

### Reproduction notes

Use [development setup](development.md) with separate disposable data. The local test project was `cuckoo-final-2312`, web port 15237 and API port 18237. Set `CUCKOO_ORIGIN` and `CUCKOO_WEB_URL` to the same browser origin before startup. The browser test process needs Docker access for operator commands. Run from `frontend` with Chrome available via `CUCKOO_CHROME_PATH`, or use the installed Playwright Chromium.

```sh
npm run test:browser -- --workers=2 --reporter=line
```

The backend suite used the built Python 3.12 image with read-only mounts for `backend`, `api` and `frontend/src`, and `COVERAGE_FILE=/tmp/.coverage`. Run these commands from the mounted backend directory. The first command can run offline. For the second set `BOOTSTRAP_TEST_DATABASE_URL` to a scratch PostgreSQL database, `CUCKOO_ACCEPTANCE_DATABASE_URL` to the separate live test database and `CUCKOO_MVP_API_URL` to the running test API including `/api/v1/`. The [CI workflow](../.github/workflows/ci.yml) shows the database setup.

```sh
python -m pytest -q -p no:cacheprovider --tb=short --cov=app --cov-report=term:skip-covered --cov-fail-under=50 tests/unit
python -m pytest -q -p no:cacheprovider --tb=short --cov=app --cov-report=term:skip-covered --cov-fail-under=50
```

For production configuration follow [the operations guide](pilot-operations.md). The rehearsal used `docker compose -f docker-compose.production.yml -p cuckoo-tls-final2312 up --build -d --wait --wait-timeout 180` on loopback port 15466. It does not validate public DNS, public certificate trust, offsite backups, monitoring or on-call coverage.

## 21 December 2026 · Earlier baseline

Local evidence from 21 December 2026 on `feature/60-pilot-marketplace`, based on `develop` at `4319c30`. The user approved the invitation-only pilot and requested implementation. [ADR-004](decisions/ADR-004-photo-pilot.md) records the product decisions and their relationship to earlier issue criteria. [OpenAPI](../api/openapi.yaml) is version 0.5.0.

## Acceptance coverage

| Criteria | Implementation | Local evidence |
| --- | --- | --- |
| PIL-1 · [#1](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/1), [#2](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/2), [#13](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/13) | Invitation and recovery redemption, cookie session, CSRF, one identity with separate role profiles and optional photos | Explicit second profile registration, denied access to unregistered roles, session rotation, isolated profile data and role checks alongside task permissions, plus browser checks for tab sharing, isolated contexts, logout, retry and recovery |
| PIL-2 · [#3](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/3), [#4](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/4), [#61](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61) | Exact kuruş budgets, combined filters, retired payment routes and protected historical entries | Task and retirement tests, catalog parity, frontend domain tests, live filtered discovery |
| PIL-3 · [#5](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/5), [#6](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/6), [#11](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/11) | Owner edit/delete before applications, withdrawal, assignment, cancellation before first delivery | Application tests, competing selection, stale versions and browser confirmation flows |
| PIL-4 · [#8](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/8), [#12](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/12), #13 | Private task instructions, text thread, receipts, reports, photographs, revision and lifecycle history | Evidence, privacy, rollback, concurrent review, private reads, cutoff and purge tests |
| PIL-5 · [#60](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/60) | Turkish landing, role choice at signup and login, role-specific navigation, automatic updates, personal applications, themes | Chrome desktop and mobile emulation, keyboard skip link, automated Axe scans on public pages in both themes |
| PIL-6 · #13 | Separate deployment configuration, health, migrations, logging, retention and [operations guide](pilot-operations.md) | Recreated Compose stack, TLS rehearsal and isolated backup restoration |

## Reproduction and results

On Windows, the local Python 3.12 environment needed the pre-existing `.tools/evidence-upload-test-packages` directory on PYTHONPATH for Pillow and multipart support. Docker installed the pinned hashed requirements. Node was 24.18.0. See [development](development.md) for environment setup. PostgreSQL 16 used separate disposable test and HTTP acceptance databases. The HTTP API ran at `http://127.0.0.1:18092/api/v1/`.

| Working directory | Command | Result |
| --- | --- | --- |
| backend | `python -m pytest -q --tb=short --cov=app --cov-report=term:skip-covered --cov-fail-under=50` with a unique scratch --basetemp | 148 passed, no skips, 97.48% line coverage. Starlette warned about its httpx TestClient adapter |
| tools/contract | `npm run lint` and `npm test` | Valid specification, 7 passed |
| frontend | `npm test` and `npm run build` | 21 passed. TypeScript and Vite production build passed. No demo photographs in the generated bundle |
| frontend | `npx playwright test --config playwright.acceptance.config.ts --reporter=line --workers=2` | 12 passed against an isolated Compose stack in desktop Chrome and mobile emulation. Covers numbered steps, unregistered role denial, second profile creation, cross-tab changes, profile isolation, both landing pages, recovery and failed-session retry |
| repository | `python scripts/compose_smoke.py` with unique project and ports | Health, built client, migration repeatability and volume persistence passed |

The role-profile browser run exposed a logout redirect race on both screen sizes. The explicit sign-out now unmounts protected screens during navigation. All 12 browser cases passed on the rerun. The independent review also led to hiding live profile names when an application loses access and checking thread visibility against the active role. Earlier TLS and backup rehearsal results predate the role-profile migrations.

The account refinement included a regression test for direct links after a deadline. It reproduced the unexpected 200 response and passed after the access check was aligned with discovery for unrelated users. Existing applicants keep their dashboard links until task closure.

Independent agent review found an edit form that could adopt a newer version while retaining old inputs, stale avatar permissions, a pagination gap, insufficient input sanitation and a session renewal gap. Corrections were integrated. Browser testing exposed duplicate evidence and history keys after a revision. The final browser journeys passed after separating these keys. Extra signed-in spot checks covered discovery, profile, creation and empty applications. A complete manual accessibility assessment remains outstanding.

A separate production rehearsal used `docker compose -p cuckoo-deploy-audit -f docker-compose.production.yml up --build -d --wait --wait-timeout 80` with Linux containers, local TLS and synthetic data. The rehearsal checked a trusted local certificate with an HTTPS client, Chrome using the test certificate pin, CSRF rejection, exact budgets, messaging, revision and completion. An isolated PostgreSQL restore retained two tasks, two accounts, two photos, one message and one application note. Credentials were invalidated, retention was exercised at 31 and 91 days, and runtime access to the retired ledger was denied. The HTTPS rehearsal preceded the final browser UI fixes. The final end-to-end browser suite used the local HTTP build.

## Remaining release work

The pilot defaults are ₺1–₺100,000, warning at 60 inactive days, expiry at 90 days, private content retention for 30 days after closure and a maximum 30-day backup lifetime. Use a clean pilot volume. Historical records with unsupported terms stay out of discovery and the private event timeline begins at cutover. Presence and last seen remain deferred.

Confirm the retention policy, operator, support and reporting process, and privacy communications before admitting real users. Verify the public domain, trusted certificate, external alerts and scheduled encrypted offsite backups and restoration. Real teammate review, protected-branch CI and any course submission remain outstanding. No remote issue modification, approval, merge, tag or public deployment is claimed.
