# Sprint 3 database upgrade check

25 December 2026 · Team 5 · [#61](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/61#issuecomment-8046540642) · [PR #71](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/71)

**Passed** on Docker Desktop with PostgreSQL 16. The Sprint 3 Compose project created a clean database from the [assessed tag](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-3). The candidate project restored that dump to a separate empty volume. Both used the database service only, with transient migration containers. No existing demo database was modified.

| Query after step | Actual version |
| --- | --- |
| Run the tagged backend migrations | `0004_private_evidence` |
| Restore and run the historical milestone migration at the candidate revision | `0005_payment_milestones` |
| Upgrade to the pilot head | `0012_revisions` |

This checks schema compatibility across the historical payment boundary. For populated rows see the [ledger preservation tests](../../backend/tests/test_payments.py) and [identity and photo history rehearsal](../pilot-verification.md). Emir owns the DevOps evidence lane. This run was an agent-assisted local verification under the technical lead’s account.

## PowerShell reproduction

Run from [2ad335b](https://github.com/ozgurfuruncu/SENG-CuckooApp/commit/2ad335bf08c39e29c7288d75bcfc9e17ed1cd8da) with the sprint tags available. Use an empty scratch folder under `.tools` and unused project names. If the names below already exist, substitute fresh names throughout. The helper stops on a failed native process.

```powershell
$ErrorActionPreference='Stop'
function Invoke-CuckooStep { & $args[0] $args[1..($args.Length-1)]; if ($LASTEXITCODE -ne 0) { throw "Step failed: $($args[0])" } }
Invoke-CuckooStep git archive --format=zip --output=.tools/s3-2512.zip sprint-3 backend docker-compose.yml
Expand-Archive -LiteralPath .tools/s3-2512.zip -DestinationPath .tools/s3-2512
$old = '.tools/s3-2512/docker-compose.yml'
Invoke-CuckooStep docker compose -f $old -p cuckoo-s3-2512 up -d --wait db
Invoke-CuckooStep docker compose -f $old -p cuckoo-s3-2512 run --rm --build --no-deps backend alembic upgrade head
Invoke-CuckooStep docker compose -f $old -p cuckoo-s3-2512 exec -T db psql -U cuckoo -Atc 'SELECT version_num FROM alembic_version'
Invoke-CuckooStep docker compose -f $old -p cuckoo-s3-2512 exec -T db pg_dump -U cuckoo -Fc -f /tmp/s3.dump cuckoo
Invoke-CuckooStep docker compose -f $old -p cuckoo-s3-2512 cp db:/tmp/s3.dump .tools/s3-2512.dump
Invoke-CuckooStep docker compose -p cuckoo-upgrade-2512 up -d --wait db
Invoke-CuckooStep docker compose -p cuckoo-upgrade-2512 cp .tools/s3-2512.dump db:/tmp/s3.dump
Invoke-CuckooStep docker compose -p cuckoo-upgrade-2512 exec -T db pg_restore --exit-on-error -U cuckoo -d cuckoo /tmp/s3.dump
Invoke-CuckooStep docker compose -p cuckoo-upgrade-2512 run --rm --build --no-deps migrate alembic upgrade 0005_payment_milestones
Invoke-CuckooStep docker compose -p cuckoo-upgrade-2512 exec -T db psql -U cuckoo -Atc 'SELECT version_num FROM alembic_version'
Invoke-CuckooStep docker compose -p cuckoo-upgrade-2512 run --rm --no-deps migrate alembic upgrade head
Invoke-CuckooStep docker compose -p cuckoo-upgrade-2512 exec -T db psql -U cuckoo -Atc 'SELECT version_num FROM alembic_version'
```

Keep dumps out of Git. Remove only the two disposable projects and their volumes after verifying the results.
