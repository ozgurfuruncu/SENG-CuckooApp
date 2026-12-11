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
The web demo uses fictional state in memory. See the [frontend integration record](sprint-2-lovable-integration.md).

Stop with `docker compose down`; do not add `-v` when preserving data. The Compose
project/volume names remain compatible with the previously tested foundation.
Optional overrides are in `.env.example`. The default password is for the local
course demo; a custom value must be URL-safe because it appears in DATABASE_URL.

### Test the live identity endpoints from a local frontend

Set `VITE_API_BASE_URL=http://localhost:8000/api/v1` in the ignored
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

The smoke script uses a separate Compose project, builds both images, checks the
API and built frontend, reruns migrations, recreates containers and verifies a DB
marker survives. It stops its containers and preserves its named volume. This is
database persistence proof, not evidence-upload implementation.

One CI workflow runs four workloads: backend/PostgreSQL, OpenAPI validation,
frontend build and Compose smoke. Existing status names are retained; Stack A
backend mirrors the backend job result without running the suite twice.

The contract is `api/openapi.yaml`. The first identity revision creates the
accounts table. The later stories follow their own contract and acceptance review.
[Contract reconciliation](contract-reconciliation.md)
