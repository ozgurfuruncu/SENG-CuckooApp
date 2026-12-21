# Cuckoo

SENG 321 · Team 5 · MIT

Cuckoo is a marketplace for permitted vehicle photo-check tasks. Employers post
tasks, select applicants, and review private photo evidence. Task takers apply
and submit evidence through a Turkish web app. The workflow uses simulated payments.
City, occupation, and skills are self-declared.

## Project status

`main` contains the Sprint 3 MVP. Check out the `sprint-3` tag to reproduce the
assessed version. `develop` is the Sprint 4 development baseline.

| Sprint | What it delivered | Where to look |
| --- | --- | --- |
| 1 | Project scope, team roles, architecture, initial API contract, and a tested health endpoint. | [Submission and evidence](docs/submissions/README.md) |
| 2 | Requirements, design, and a Turkish browser prototype for both roles using fictional data. | [Sprint 2 submission](docs/submissions/sprint-2.md) |
| 3 | Live signup and profiles, task discovery and applications, assignment, private evidence and revisions, and simulated hold and release. Task takers choose a city at signup and can edit it in Profile. GitHub Actions verified the live browser workflow and the 50% backend unit-test coverage gate. | [Assessed version](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-3) · [Submission report](docs/submissions/sprint-3.md) |
| 4 | In progress on `develop`. Simulated milestone payments, employer statistics, and the task creation, refresh, and payment display updates are integrated. My Applications, applicant names, cancellation, and task history are pending. | [Sprint 4 handoff](docs/sprint-4-handoff.md) · [Proposed assignments](docs/sprint-4-task-distribution.md) · [Milestone](https://github.com/ozgurfuruncu/SENG-CuckooApp/milestone/1) |

The [Sprint 3 MVP](docs/specs/sprint-3-mvp.md) uses a single simulated hold.
On `develop`, funding releases half the amount to the assigned task taker
and approval releases the balance. [Payment decision and API changes](docs/decisions/ADR-003-payment-milestones.md)

## Run locally

Start Docker Desktop with the Linux engine. From the repository root:

```sh
docker compose up --build --wait
```

This starts the API and PostgreSQL and builds the frontend in mock mode. The
web app uses fictional browser data and includes a demo account picker.

For the live API, set `VITE_IDENTITY_API=live` in the repository-root `.env` and
rerun the command with `--build`. See [.env.example](.env.example) for configuration
and the [development guide](docs/development.md) for demo and test commands.
Use separate browser sessions for the employer and task taker.

- Web app: http://localhost:5173
- API health: http://localhost:8000/api/v1/health
- API docs: http://localhost:8000/api/v1/docs

Stop the stack with `docker compose down`. PostgreSQL data stays in its named volume.

## Repository guide

| Path | Purpose |
| --- | --- |
| [frontend/](frontend) | React, TypeScript, and Vite app |
| [backend/](backend) | FastAPI, SQLAlchemy, Alembic migrations, and pytest |
| [api/openapi.yaml](api/openapi.yaml) | Versioned API contract |
| [docker-compose.yml](docker-compose.yml) | Local app and PostgreSQL stack |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | Contract, backend, frontend, and Compose checks |
| [docs/](docs/README.md) | Setup, architecture decisions, backlog, and submission evidence |

See the [branch and review process](docs/branch-process.md) and
[development workflow](docs/templates/SDD_WORKFLOW.md) before contributing.
