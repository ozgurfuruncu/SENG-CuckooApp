# Sprint 4 verification after publication

Team 5 · 26 December 2026 · [Source `a50b519`](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/a50b5191334b61895b37d4c0c908503edb1d4e64) · [CI run 51940720425](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51940720425) · [SonarQube results](sprint-4-sonar.json)

The [published `sprint-4` snapshot](../submissions/final.md#publication) remains at `ac00a42`. This report covers the [later changes](https://github.com/ozgurfuruncu/SENG-CuckooApp/compare/ac00a42...a50b519) integrated on `develop`. OpenAPI 0.6.0 and the schema at `0012_revisions` are unchanged.

## Changes and review

Emir Dizman authored all three PRs. Emmanuel Alabi approved each reviewed head. The links below lead to the reviews and the subsequent runs on `develop`.

| Change | Approval | Merge and checks |
| --- | --- | --- |
| Self-declared skill suggestions filter as the user types and omit selected entries. | [#77](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/77#pullrequestreview-6514080915) | [`3c4dbc2`](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51940537536) |
| Delivery and correction support photo previews, batch selection and removal. Retained photos count toward the limit. | [#76](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/76#pullrequestreview-6514083370) | [`4de6cda`](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51940607652) |
| [Local credentials](../local-database.md) separate the migration owner from the restricted API role. [Configuration tests](../../backend/tests/unit/test_database_configuration.py) cover missing or invalid settings. | [#75](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/75#pullrequestreview-6514087543) | [`a50b519`](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51940720425) |

## Integrated test results

All five jobs passed on `a50b519`. Counts come from the [workflow](../../.github/workflows/ci.yml) logs and test reports. The two downloaded artifacts matched the SHA-256 digests recorded by Actions.

| Job | Result |
| --- | --- |
| [Backend](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51940720425/job/160590414836) | 169 passed. Line coverage 1,384/1,418 (97.60%). The separate unit run covers 86 of those tests and 849/1,418 lines (59.87%) against a 50% minimum. |
| [Frontend](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51940720425/job/160590414850) | 39 tests passed. |
| [OpenAPI](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51940720425/job/160590414878) | Lint passed and 7 contract tests passed. |
| [Compose](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51940720425/job/160590414591) | Smoke checks and 16 Playwright cases passed across desktop and mobile. |

See the [walkthrough](../teammate-review.md) for the updated steps and the [security test plan](../security-test-plan.md#local-verification-record) for the separate local volume transition test.

## SonarQube reconciliation

**Quality gate passed with coverage imported.** Both analyses used the [baseline configuration](final-sonar.md#reproduce-and-interpret), project `cuckoo-final`, version 0.6.0 and the same 414-file Git export at `a50b519`. The previous-version period starts at the [original analysis](final-sonar.json) on 24 December at 21:11:54 UTC. No thresholds, exclusions or issue dispositions were changed manually.

| Analysis on 26 December UTC | New coverage ≥80% | New duplication ≤3% | New issues ≤0 | Gate |
| --- | --- | --- | --- | --- |
| 19:03:59 · source only | 0.0% | 0.0% | 0 | Failed |
| 19:14:20 · coverage imported | 87.4% | 0.0% | 0 | Passed |

The first run had no test reports. Once reports were imported, SonarQube counted 62 of 69 new executable lines and 28 of 34 new conditions as covered. It measured 85.3% coverage overall. These measures combine Python line coverage with browser line and condition coverage and differ from the backend-only CI figures.

- **Security A.** SonarQube marked both `secrets:S6698` blockers in `database.py` and `docker-compose.yml` fixed. It reported zero vulnerabilities and zero hotspots. The scanner limited text detection to language-associated files outside Git and skipped dependency analysis. External use still requires [separate checks](../pilot-operations.md).
- **Reliability C.** Six existing `typescript:S9011` findings concern implicit button types. Preserve submit and cancel behavior when fixing them.
- **Maintainability A.** Three existing findings cover autofocus (`S9379`) and an interactive wrapper (`S6848`). Check keyboard navigation and focus restoration. Estimated maintainability debt is 15 minutes. The [JSON export](sprint-4-sonar.json) gives current file locations.

## Measurement method

1. Export `a50b5191334b61895b37d4c0c908503edb1d4e64` with `git archive`. Set `sonar.scm.revision` to that SHA and run the baseline scanner against the existing project. Both scans indexed 92 files. SonarQube measured 63 files and 6,925 non-comment lines.
2. Use `coverage.xml` from [backend-test-reports](https://github.com/ozgurfuruncu/SENG-CuckooApp/actions/runs/51940720425/artifacts/17909670621). In a separate copy with a fresh Compose project, run `python -m coverage run --source=scripts scripts/compose_smoke.py` and `python -m coverage xml -o smoke.xml`. With the database running, run `python -m coverage run --data-file=/tmp/.coverage migrate.py` and `python -m coverage xml --data-file=/tmp/.coverage --include=migrate.py -o -` inside the migration service. Both checks passed. Map the XML source root to `/usr/src` and class filenames to repository paths.
3. For browser coverage only, instrument `frontend/src` TypeScript and TSX before Vite transforms with Istanbul (`istanbul-lib-instrument` 6.0.3). Serve the instrumented build through Vite preview with the Compose API proxy. Run `node node_modules/playwright/cli.js test --config playwright.acceptance.config.ts --reporter=list,junit --workers=1` in `frontend`. All 16 cases passed in Chrome with zero skips. Merge the last captured counters per page into LCOV with repository-relative paths. This local run supplements the uninstrumented Compose CI run.
4. Place the reports in `.measure` beside the exported source and rerun the scanner with these additional properties. The local quality gate is separate from GitHub branch protection.

```properties
sonar.python.coverage.reportPaths=.measure/backend.xml,.measure/migration.xml,.measure/smoke.xml
sonar.javascript.lcov.reportPaths=.measure/lcov.info
```
