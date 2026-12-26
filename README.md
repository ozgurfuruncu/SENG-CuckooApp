# Cuckoo

SENG 321 · Team 5 · MIT

[Sprint 4 submission](docs/submissions/final.md) · [Latest tests and SonarQube results](docs/evidence/sprint-4-followup.md)

**Reviewing this candidate?** Start with the [teammate walkthrough](docs/teammate-review.md)
for Docker, invitations, profile registration, sign-in and the two-person demo.
See the [course readiness assessment](docs/course-readiness.md) for the rubric,
test results and outstanding review work. The [pilot requirements](docs/pilot-requirements.md)
and [architecture diagrams](docs/diagrams/pilot.md) cover the current candidate.

Cuckoo is a Turkish-first marketplace for local tasks. The invitation pilot supports
permitted storefront, product and vehicle exterior photography in Ankara, İstanbul,
İzmir, Bursa and Antalya. One email and password can serve two separately
registered profiles sharing a name, city and photo. Select **Görev veren** to publish tasks or **Görev alan**
to apply to other people's listings. Selected participants coordinate privately
and share photographic evidence for review. Budgets are set by the creator.
Cuckoo handles no payments. Profiles and skills are self-declared.

See [ADR-004](docs/decisions/ADR-004-photo-pilot.md), [ADR-005](docs/decisions/ADR-005-shared-identity-and-revisions.md), the [pilot API](api/openapi.yaml)
and the [operations guide](docs/pilot-operations.md). Read the [local verification record](docs/pilot-verification.md) before release. Course records below
describe the previous sprint states.

## Project status

[Sprint 4](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-4) was published at `ac00a42` through
[PR #73](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/73). The [follow-up verification](docs/evidence/sprint-4-followup.md)
covers the later local database, skill picker and photo preview changes at `a50b519`.
The [assessed Sprint 3 snapshot](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-3) stays available from the `sprint-3` tag.

| Sprint | What it delivered | Where to look |
| --- | --- | --- |
| 1 | Project scope, team roles, architecture, initial API contract, and a tested health endpoint. | [Submission and evidence](docs/submissions/README.md) |
| 2 | Requirements, design, and a Turkish browser prototype for both roles using fictional data. | [Sprint 2 submission](docs/submissions/sprint-2.md) |
| 3 | Live signup and profiles, task discovery and applications, assignment, private evidence and revisions, and simulated hold and release. Task takers choose a city at signup and can edit it in Profile. GitHub Actions verified the live browser workflow and the 50% backend unit-test coverage gate. | [Assessed version](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-3) · [Submission report](docs/submissions/sprint-3.md) |
| 4 | Invitation-only photo pilot with two separately enrolled roles, My Applications, private applicant profiles and messages, cancellation, task history, and versioned photo evidence. Budgets use integer kuruş. | [Sprint 4 submission](docs/submissions/final.md) · [Requirements traceability](docs/submissions/final-traceability.md) · [Sprint 4 handoff](docs/sprint-4-handoff.md) · [Milestone](https://github.com/ozgurfuruncu/SENG-CuckooApp/milestone/1) |

## Run the pilot locally

Compose generates independent owner and application passwords in two private
project volumes. For an existing local database, follow the
[one-time credential transition](docs/local-database.md) before upgrading.

Use Docker Desktop with the Linux engine. Choose a fresh project name and free
ports. Never point a rehearsal at a valued development or production database.
The application migrates the selected database automatically.

```sh
docker compose -f docker-compose.yml -p cuckoo-course-review up --build -d --wait --wait-timeout 240
docker compose -f docker-compose.yml -p cuckoo-course-review exec -T backend python -m app.identity.cli invite person@example.com
```

Open [the local app](http://127.0.0.1:5173) and sign up with that email and
the one-time code. Use synthetic data locally. Stop the project with
`docker compose -f docker-compose.yml -p cuckoo-course-review down`. The named database volume persists.
For alternate ports and checks see [development](docs/development.md).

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
