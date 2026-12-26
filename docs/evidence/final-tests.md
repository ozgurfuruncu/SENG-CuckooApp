# Integration and end-to-end test report

Team 5 · 25 December 2026, Istanbul · [Source 2ad335b](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/2ad335bf08c39e29c7288d75bcfc9e17ed1cd8da) · [Actions run 51667528747](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51667528747)

For the later database and UI changes, see [Sprint 4 follow-up verification](sprint-4-followup.md).

All five jobs passed. The [pull request run](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51667761421) also passed on this head. This durable summary uses the push job logs. The downloadable artifacts require GitHub access and can expire.

| Job | Result |
| --- | --- |
| [backend](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51667528747/job/159711550128) | 165 passed, no skips, one deprecation warning, 97.59% Python application line coverage. The separate unit run passed all 82 at 59.30% against the 50% minimum. |
| [Stack A backend](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51667528747/job/159712267477) | Passed the required status check by verifying the backend job. No additional tests counted. |
| [OpenAPI 3.1 validation](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51667528747/job/159711550007) | Lint passed and 7 of 7 contract tests passed. |
| [Stack A frontend](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51667528747/job/159711550115) | 39 tests passed, 0 failed. TypeScript and the Vite production build passed. |
| [Stack A Compose smoke](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51667528747/job/159711549683) | Fresh stack and smoke check passed. A single worker ran all 16 Playwright cases successfully in 3.2 minutes. |

[Backend JUnit and coverage artifact](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51667528747/artifacts/17801861730) · [Browser JUnit artifact](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51667528747/artifacts/17800838092) · [Workflow](../../.github/workflows/ci.yml)

## API and integration breakdown

The complete backend run includes the 82 unit tests. The other 83 tests were reported across these modules. The job uses PostgreSQL 16 and starts an HTTP acceptance server. Some cases use in-process clients or isolated databases.

| Test module | Passed |
| --- | ---: |
| [test_api.py](../../backend/tests/test_api.py) | 18 |
| [test_applications.py](../../backend/tests/test_applications.py) | 3 |
| [test_dual_participation.py](../../backend/tests/test_dual_participation.py) | 6 |
| [test_evidence.py](../../backend/tests/test_evidence.py) | 13 |
| [test_identity.py](../../backend/tests/test_identity.py) | 13 |
| [test_payments.py](../../backend/tests/test_payments.py) | 2 |
| [test_privacy.py](../../backend/tests/test_privacy.py) | 6 |
| [test_profile.py](../../backend/tests/test_profile.py) | 9 |
| [test_sprint3_acceptance.py](../../backend/tests/test_sprint3_acceptance.py) | 6 |
| [test_tasks.py](../../backend/tests/test_tasks.py) | 7 |

## End-to-end breakdown

The same cases ran on desktop and emulated mobile Chromium. See the [journeys](../../frontend/tests/pilot/journey.spec.ts) and [public-page accessibility checks](../../frontend/tests/pilot/accessibility.spec.ts).

| Recorded scenario | Desktop | Mobile |
| --- | --- | --- |
| public pages pass automated accessibility rules in light | Pass | Pass |
| public pages pass automated accessibility rules in dark | Pass | Pass |
| theme, one account across tabs, revocation and profile persistence | Pass | Pass |
| PRODUCT_PHOTO · publication, private messages, revision and completion | Pass | Pass |
| VEHICLE_PHOTO_CHECK · publication, private messages, revision and completion | Pass | Pass |
| storefront activity resurfaces an older listing and assigned cancellation closes its thread | Pass | Pass |
| stale edits cannot overwrite terms, withdrawal and cancellation keep history | Pass | Pass |
| a failed session read offers retry, while recovery revokes the existing browser | Pass | Pass |

The browser checks cover the local Docker path. They cannot establish a human usability score, physical-device support, external uptime or production capacity. The Starlette test client warning remains maintenance work. See the [local verification](../pilot-verification.md) for additional rehearsals and the [upgrade report](final-upgrade.md) for the historical schema test.
