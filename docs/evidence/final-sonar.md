# Cuckoo technical debt report

Team 5 · [Source 2ad335b](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/2ad335bf08c39e29c7288d75bcfc9e17ed1cd8da) · API 0.6.0 · 25 December 2026, 00:11 Istanbul time

[Machine-readable results](final-sonar.json) · [Integration PR #71](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71) · [Course submission index](../submissions/final.md)

SonarQube Community Build 26.12.0.136340, CLI 8.5.0.16571, project `cuckoo-final`, analysis `0a49ea64-ea43-4358-a21c-5b2c9757c4ae`. The server returned **OK with zero evaluated conditions** on its first baseline. This gives no assurance about new code or security. All 11 findings were open at this baseline. The [Sprint 4 rescan](sprint-4-followup.md) records both database findings as fixed and nine UI findings still open.

| Measure | Observed |
| --- | --- |
| Index and size | 90 files indexed including tests. The server counted 64 files and 6,774 non-comment lines in its project measures. |
| Security | E, 2 blocker vulnerabilities and 0 hotspots |
| Reliability | C, 6 major bugs |
| Maintainability | A, 3 major code smells, 15 minutes of maintainability debt, 0.0% reported debt ratio |
| Duplication | 0 duplicated blocks, 0.0% duplicated lines |
| Remediation | 60 minutes for the database findings, 12 for buttons and 15 for smells. The sum of issue estimates is 87 minutes. Only the last 15 appear in the maintainability debt metric. |

## Triage against the reviewed build

The technical lead chose on 25 December to preserve the team-reviewed application for the course. The following are recorded for follow-up. No suppressions, exclusions of reported files, issue dismissals or production clearances were applied.

| Priority and owner | Evidence | Decision and verification needed |
| --- | --- | --- |
| Before external operation · Emmanuel and Emir · #13 | `secrets:S6698` in [database.py line 9](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/2ad335bf08c39e29c7288d75bcfc9e17ed1cd8da/backend/app/foundation/database.py#L9) and [development Compose line 20](https://github.com/ozgurfuruncu/SENG-CuckooApp/blob/2ad335bf08c39e29c7288d75bcfc9e17ed1cd8da/docker-compose.yml#L20) | The fallback URL and the interpolated local URL include predictable development credentials. The local database has no published host port. [Production Compose](../../docker-compose.production.yml) requires separate secrets. Keep the course stack isolated and synthetic. Remove the application fallback and provision a per-project development credential without breaking one-command startup. Check missing credentials fail closed, fresh and existing volumes, and least-privilege migration. |
| Next UI maintenance · Özgür and Jumanah · #60 | `typescript:S9011` in Account 529–530, Evidence 209, Messages 183, TaskView 209 and shared 150 | These buttons currently rely on the form submit default, including dialog dismissal. Use explicit types matching the handlers. Verify cancel, role change, approval acknowledgement, sending and confirmation by keyboard and pointer, including duplicate submission prevention. |
| Next accessibility pass · Özgür and Jumanah · #60 | `typescript:S9379` in Account 288 and ProfileDetails 77. `typescript:S6848` in Shell 94. | Focus moves on token entry and adding a skill. The menu wrapper observes activation of native links and buttons. Test focus order and restoration with a keyboard and screen reader, move close handling to actionable children and verify touch dismissal. Avoid making the wrapper a second interactive control. |

## Reproduce and interpret

Export the exact Git tree using `git archive` and expand it into an empty scan directory. Use a fresh local server and a short-lived token. Pass the server URL and token in the scanner environment. Run from the export root with these settings.

```properties
sonar.projectKey=cuckoo-final
sonar.projectName=Cuckoo Team 5
sonar.projectVersion=0.6.0
sonar.scm.revision=2ad335bf08c39e29c7288d75bcfc9e17ed1cd8da
sonar.scm.disabled=true
sonar.python.version=3.12
sonar.sources=backend/app,backend/migrations,backend/migrate.py,frontend/src,frontend/public,frontend/vite.config.js,scripts,backend/Dockerfile,frontend/Dockerfile,.github/workflows,docker-compose.yml,docker-compose.production.yml
sonar.tests=backend/tests,frontend/tests
sonar.sourceEncoding=UTF-8
sonar.qualitygate.wait=true
```

The local container images were `sonarqube@sha256:823d10b1fb7b1524c9abd339f13caefbe52a5d1e26f5b3d436099b0aa7e941dc` and `sonarsource/sonar-scanner-cli@sha256:8bb84373f00346f9a579adb7ccb2999f8cd050ab7167fa9ae08a16069de03c84`. Export the latest analysis, project status, measures and unresolved issue list from the server. The JSON keeps the reported revision, metrics, conditions, file locations and effort without credentials. The scanner warned that text detection outside a Git checkout was limited to associated language files. This was a source scan, with no SCM attribution or coverage import. Coverage comes from Actions. OpenAPI lint and browser checks are separate. A repeat on an existing project may evaluate a different new-code period.
