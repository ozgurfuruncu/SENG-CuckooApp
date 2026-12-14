# Cuckoo

SENG 321 · Team 5 · MIT

Cuckoo's first-release design is a bounded, permitted vehicle-photo-check journey:
workers apply, the employer selects one and funds the full price (half is paid
to the worker at once, half after approval), then reviews photos/notes. Payments
run through a replaceable provider; the MVP provider is **simulated** and moves no
real money ([ADR-003](docs/decisions/ADR-003-payment-milestones.md)). City,
occupation and skills are self-declared.
Real payments, custody/driving, professional verification and legal representation
are outside the MVP. Ratings, full messaging and recommendations are deferred.

Sprint 1 delivered the proposal, system boundary, roles/RACI, approved
architecture, draft API contract, backlog and a tested application foundation.
Sprint 2 added a Turkish web demo with fictional data in the browser.

The Sprint 3 live mode connects both roles to FastAPI and PostgreSQL. The
employer posts a task, selects an applicant and records a simulated hold. The
assigned task taker submits private evidence and can resubmit after revision.
Employer approval records completion and simulated release.
After Sprint 3, [ADR-003](docs/decisions/ADR-003-payment-milestones.md) replaces the
single hold with milestone payments (`POST /tasks/{taskId}/payment`) and adds
employer payment stats (`GET /me/payment-stats`).
[MVP definition](docs/specs/sprint-3-mvp.md) ·
[Sprint 3 submission evidence](docs/submissions/README.md#sprint-3-final-submission-and-release-verification) ·
[Sprint 4 handoff](docs/sprint-4-handoff.md)

## Run

With Docker Desktop's Linux engine running, from the repository root:

```sh
docker compose up --build --wait
```

This default starts the API and PostgreSQL, but builds the web app in **mock
mode** (`VITE_IDENTITY_API` defaults to `mock`). The browser then uses fictional
in-memory data and the demo account picker, and does not call the API.

To run the web app against the live API (live mode):

```sh
VITE_IDENTITY_API=live docker compose up --build --wait
```

In PowerShell: `$env:VITE_IDENTITY_API="live"; docker compose up --build --wait`.
You can also set `VITE_IDENTITY_API=live` in the repository-root `.env`. Keep
`--build` when switching modes, because the value is fixed when the frontend
image is built. In live mode the demo account picker is hidden. Use two separate
browser contexts for the employer and task-taker roles.
[Live Compose setup](docs/development.md#run-the-live-sprint-3-checkpoint-in-compose)

- Web: http://localhost:5173
- Health: http://localhost:8000/api/v1/health
- API docs: http://localhost:8000/api/v1/docs

Stop with `docker compose down`. PostgreSQL data remains in its named volume.
The project/volume identifiers are retained from the working foundation so existing
local data is not deleted by this cleanup. Optional overrides are in `.env.example`.

## Repository

| Path | Purpose |
| --- | --- |
| `api/openapi.yaml` | The single current OpenAPI 3.1 contract |
| `backend/app/main.py` | The single API entry point |
| `backend/app/{identity,tasks,applications,evidence,payments}` | Agreed monolith boundaries for later stories |
| `backend/migrations`, `backend/tests` | Alembic foundation and active API tests |
| `frontend/src/main.tsx` | The single React/TypeScript entry point |
| `docker-compose.yml`, backend/frontend `Dockerfile` | The single supported deployment |
| `.github/workflows/ci.yml` | Backend/PostgreSQL, contract, frontend and Compose checks |
| `docs/submissions` | Current submission and evidence index |
| `docs/archive` | Clearly dated historical records; not current setup |

Stack: React/TypeScript/Vite, FastAPI/Pydantic, PostgreSQL/SQLAlchemy/Alembic,
Docker Compose, GitHub Actions and pytest. See [development/testing](docs/development.md).

Sprint 1 submission: [Markdown document](docs/submissions/Cuckoo_Sprint1_Submission.md),
[evidence index](docs/submissions/README.md),
[roles/RACI](docs/team-raci.md), [system context](docs/diagrams/system-context.png),
[accepted ADR-001](docs/decisions/ADR-001-architecture.md),
[backlog](docs/product-backlog.md), [issues](docs/issue-index.md),
[Sprint 1 checklist](docs/sprint-1-checklist.md).

Sprint 1 repository closeout is complete. The
[published sprint-1 baseline](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-1)
is the reviewed and tested commit `39dccc7`; the
[closeout record](docs/submissions/manual-closeout.md) links the actual approval,
CI, tag verification and issue closure. Post-publication documentation updates
preserve that tag. GitHub Releases, separate release branches and Project boards
are not additional gates under the [supplied criteria](docs/sprint-1-requirements.md).
Later sprint work
uses the [canonical SDD workflow](docs/templates/SDD_WORKFLOW.md), shared Ready/Done
gates and [US-03 documentation example](docs/specs/US-03-create-task.md).

See [submission evidence](docs/submissions/README.md) for the validation results
and publication records. Historical planning and preparation files are kept in
`docs/archive`; the supported setup is documented here and in the development guide.

## Sprint 2 design prototype

The demo at `http://localhost:5173` uses the Lovable UI. In the default mock
mode, switch demo accounts to try the employer and task-taker journeys in one
session. The [Sprint 2 submission](docs/submissions/Cuckoo-Sprint-2-Submission.md)
links the SRS, refined backlog, quality specification, flows, architecture,
and review record. See the [frontend
integration record](docs/sprint-2-lovable-integration.md) for native setup and
checks. The [19 November evidence index](docs/archive/sprint-2/design-snapshot.md)
links the earlier prototype snapshot.
