# Development and verification

The repository root is the project root. `frontend/` is the active web demo.
The [19 November evidence index](archive/sprint-2/design-snapshot.md) links
the archived design prototype.
Use Docker Desktop's Linux engine, or Python 3.12 and Node 24 for native development.

## Docker

```sh
docker compose up --build --wait
```

Open http://localhost:5173, http://localhost:8000/api/v1/health or
http://localhost:8000/api/v1/docs. The public health operation returns 200 with
`{"status":"ok","database":"up"}` after SELECT 1, or a fixed 503 body with
status unavailable/database down. Connection errors and credentials are not exposed.
By default Compose builds the web app in mock mode (`VITE_IDENTITY_API`
defaults to `mock`). The browser then uses fictional state in memory and does not
call the API. See the [frontend integration record](sprint-2-lovable-integration.md).
To use the live API instead, build with `VITE_IDENTITY_API=live` as described in
[Run the live Sprint 3 checkpoint in Compose](#run-the-live-sprint-3-checkpoint-in-compose).

Stop with `docker compose down`; do not add `-v` when preserving data. The Compose
project/volume names remain compatible with the previously tested foundation.
Optional overrides are in `.env.example`. The default password is for the local
course demo; a custom value must be URL-safe because it appears in DATABASE_URL.

### Test the live identity endpoints from a local frontend

The web demo keeps the in-memory mock for sign-up and sign-in unless it is
built or served with `VITE_IDENTITY_API=live`. In live mode the demo account
selector and demo entry buttons are hidden; the API session decides the role.

Recommended (same origin, no CORS): start the backend, for example with
`docker compose up --build --wait backend`, then from `frontend/` run

```sh
VITE_IDENTITY_API=live npm run dev
```

(PowerShell: `$env:VITE_IDENTITY_API="live"; npm run dev`) and open
http://localhost:5173 (stop the Compose `frontend` service first if it holds that port).
The browser calls `/api/v1`, and the Vite dev and preview servers proxy `/api`
to `http://localhost:8000`. Set `CUCKOO_API_PROXY_TARGET` to proxy elsewhere,
such as a different `BOOTSTRAP_API_PORT`.
After `npm run build`, `npm run test:browser` also builds a live bundle and checks
sign-in gating and session restore against a stubbed `/api/v1` (`live-desktop`).

Alternative (direct cross-origin calls): set
`VITE_API_BASE_URL=http://localhost:8000/api/v1` in the ignored
`frontend/.env` before starting Vite. For a browser served at
`http://localhost:5173`, set `CUCKOO_CORS_ORIGINS=http://localhost:5173` in the
repository-root `.env` or shell and recreate the backend. For native FastAPI,
pass the same variable in the backend process environment. CORS is opt-in and
the configured origins must match the actual browser origin, including port.

Set `CUCKOO_JWT_SECRET` to a random secret of at least 32 bytes to preserve
token validity across backend restarts. With no configured secret the local
backend uses an ephemeral signing key and users sign in again after restart.

## Native tests/build

Create and activate a Python 3.12 virtual environment, then from the root:

```sh
python -m pip install --require-hashes -r backend/requirements.lock
cd backend
python -m pytest --cov=app --cov-report=term-missing --cov-fail-under=50
python -m pytest tests/unit --cov=app --cov-report=term-missing --cov-fail-under=50
cd ../frontend
npm ci
npm test
npm run build
cd ../tools/contract
npm ci
npm run lint
npm test
cd ../..
python scripts/compose_smoke.py
```

On Windows, the environment's Python can be called directly as
`.venv/Scripts/python.exe`; after entering backend the path is
`../.venv/Scripts/python.exe`. If the sandbox's default temp directory is restricted,
pass pytest `--basetemp` pointing at a task-owned directory inside the workspace.

The backend suite tests the actual app: health success/failure, contract parity,
database-engine lifecycle, signup, sign-in, own-profile reads and repeatable
migrations. PostgreSQL integration runs when BOOTSTRAP_TEST_DATABASE_URL names an
isolated test database; CI provides it. Local SQLite is not PostgreSQL evidence.
CI also runs the live HTTP acceptance suite against FastAPI backed by a second
PostgreSQL database. To run it locally, set `CUCKOO_MVP_API_URL` to the API's
`/api/v1/` URL on a disposable Compose stack.
The `tests/unit` selection verifies contract and domain rules without a database
or network and measures coverage across `app`. CI publishes its JUnit and
coverage XML alongside the combined reports in `backend-test-reports`.

The smoke script uses a separate Compose project, builds both images, checks the
API and built frontend, reruns migrations, recreates containers and verifies a DB
marker survives. It stops its containers and preserves its named volume. This is
database persistence proof, not evidence-upload implementation.

One CI workflow runs four workloads: backend/PostgreSQL, OpenAPI validation,
frontend build and Compose smoke. Existing status names are retained; Stack A
backend mirrors the backend job result without running the suite twice.

The contract is `api/openapi.yaml`. The first identity revision creates the
accounts table. Revision `0003_profiles_tasks` preserves those accounts and adds
profile fields, tasks, applications and simulated hold state. Revision
`0004_private_evidence` adds private evidence and linked photo storage in the
assessed Sprint 3 tag. On `develop`, revision `0005_payment_milestones` adds
the simulated payment ledger and maps the previous payment states. Use
different Compose projects for the tag and the current development branch to
give each schema its own database volume.
[Contract reconciliation](contract-reconciliation.md)

### Run the live Sprint 3 checkpoint in Compose

Set `VITE_IDENTITY_API=live` in the repository-root `.env` or shell, then run
`docker compose up --build --wait`. The browser uses `/api/v1` through the
frontend container's internal proxy. Use separate employer and task-taker
browser contexts to exercise signup, tasks, assignment, simulated hold,
private evidence, revision, resubmission and approval at the assessed tag.
On `develop`, record simulated funding after assignment and verify the
second-half release on approval. Follow the contract at that checkout.
[Sprint 3 evidence handoff](specs/sprint-3-technical-confirmations.md#approved-evidence-behavior-and-frontend-handoff) ·
[Current payment specification](specs/payment-milestones.md)

To verify the complete journey, start an isolated live-mode Compose project
and set `CUCKOO_WEB_URL` to its web URL, for example `http://127.0.0.1:5173`.
From `frontend`, install the pinned dependencies and Chromium, then run:

```sh
npm ci
npx playwright install chromium
npx playwright test --config playwright.acceptance.config.ts
```

The test creates disposable employer, assigned task taker and unrelated
accounts and uploads a synthetic image. It checks the signup city requirement,
editing that city on the same account, denied evidence reads, the reviewer's
image display, revision readback and persisted completion. The Compose CI job
publishes its JUnit output as `sprint3-browser-report`.
