# Local database credentials

For a fresh project use the [normal startup command](../README.md#run-the-pilot-locally).
The credentials service generates two independent 32-byte random values once.
Keep the project volumes local_owner, local_runtime and bootstrap_pgdata together.
Docker administrators can read these volumes. Never share them or print their
contents in CI. The old BOOTSTRAP_POSTGRES_PASSWORD setting is unused.
Outside Compose, supply DATABASE_URL explicitly to the API and Alembic.

## Existing development volumes only

The old owner password remains in PostgreSQL until explicitly rotated.
This procedure changes it and invalidates old connection settings. Use only on
your own local development stack with the standard local socket authentication.
Keep production separate. Stop writers, make a verified backup first and confirm
the project name. Use the same port settings as before. Replace PROJECT below.

    docker compose -p PROJECT stop frontend backend
    docker compose -p PROJECT up -d --wait db
    docker compose -p PROJECT cp scripts/adopt_local_db.sh db:/tmp/adopt.sh
    docker compose -p PROJECT exec -T db sh /tmp/adopt.sh
    docker compose -p PROJECT up --build -d --wait
    docker compose -p PROJECT ps

Run each command only if the preceding step succeeded. The script supplies the
generated owner password to psql through standard input. The prompts are expected.
The migration service updates the restricted application role. Verify the API
health response and a known record. Remove obsolete local password settings.
If a step fails, preserve all volumes and investigate before continuing.
Do not use down -v. To roll back after rotation, restore the old backup into a
separate project with its matching configuration and previous code.

## Verification

Run python scripts/compose_smoke.py with BOOTSTRAP_COMPOSE_PROJECT set to an
isolated project and free BOOTSTRAP_API_PORT and BOOTSTRAP_WEB_PORT values.
The check reruns migration as the owner, checks the API role and migration table
permissions, then verifies a synthetic marker after container recreation.
