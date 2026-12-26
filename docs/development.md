# Pilot development and verification

Use Docker Desktop with Linux containers or Python 3.12, Node 24 and PostgreSQL 16.
Start with [ADR-004](decisions/ADR-004-photo-pilot.md) and the
[OpenAPI 0.6 contract](../api/openapi.yaml). See the [shared identity and versioned evidence decision](decisions/ADR-005-shared-identity-and-revisions.md). Earlier prototypes and the
assessed Sprint 3 workflow remain available from their original tags.

## Start an isolated live project

For a Docker-only review, follow the [teammate walkthrough](teammate-review.md).
The developer commands below use a separate project name and port pair.

The pilot uses a single same-origin API and real database. Select an unused
Compose project name, ports and volumes. Follow the [credential transition guide](local-database.md) before reusing existing data. Outside Compose, set `DATABASE_URL` explicitly for the API and Alembic. These commands use PowerShell.

```powershell
$env:PILOT_PROJECT="cuckoo-local"
$env:BOOTSTRAP_WEB_PORT="15174"
$env:BOOTSTRAP_API_PORT="18094"
$env:CUCKOO_WEB_URL="http://127.0.0.1:15174"
$env:CUCKOO_ORIGIN=$env:CUCKOO_WEB_URL
docker compose -p $env:PILOT_PROJECT up --build -d --wait
docker compose -p $env:PILOT_PROJECT exec -T backend python -m app.identity.cli invite person@example.com --link
```

Open the private link and use the matching address to register. Omit `--link` for a code instead.
Use another browser context for a different person. Tabs share one session.
The backend accepts a local HTTP cookie only in development. Start Vite on
127.0.0.1 port 5173 for hot reload. Its proxy defaults to http://localhost:8000
and supports CUCKOO_API_PROXY_TARGET. Use the [operations runbook](pilot-operations.md)
for recovery, production, retention and restoration.

## Verification

Run the following with the project above active. The acceptance suite creates
disposable accounts through the operator CLI, publishes tasks, uploads synthetic
images and tests both desktop and mobile. Never point it at real user data.

```powershell
Set-Location frontend
npm ci
npm test
npm run build
npx playwright install chromium
npm run test:browser
Set-Location ../tools/contract
npm ci
npm run lint
npm test
Set-Location ../../backend
python -m pip install --require-hashes -r requirements.lock
python -m pytest tests/unit --cov=app --cov-fail-under=50
python -m pytest -rs --cov=app --cov-fail-under=50
Set-Location ..
docker compose -p $env:PILOT_PROJECT down
python scripts/compose_smoke.py
```

For full backend verification, configure BOOTSTRAP_TEST_DATABASE_URL for a
dedicated test PostgreSQL database and CUCKOO_ACCEPTANCE_DATABASE_URL for a
second isolated PostgreSQL database. Run Alembic and app.main:app against the
second database and set CUCKOO_MVP_API_URL to its URL ending in /api/v1/.
The HTTP tests issue invitations directly against that database. See
[CI](../.github/workflows/ci.yml) for a complete setup. A local run with skipped
PostgreSQL or HTTP tests is insufficient for release. The smoke test uses a
separate project, rebuilds and restarts the stack, and retains its test volume.
Never reuse an assessed tag volume or downgrade across the pilot migration.
