# Cuckoo invitation pilot operations

Use this runbook after teammate review of [ADR-004](decisions/ADR-004-photo-pilot.md), the contract, deployment and migration evidence. Assign a named operator for invitations, recovery, content reports, backups and alerts before admitting anyone. Record the support channel and exercise recovery and restore with synthetic data first. The web app records user-defined budgets and never processes funds.

## Registering and accessing both profiles

An operator controls admission by inviting an email address once. The server generates an account ID automatically on successful registration and creates the selected profile only. To add the other profile, sign in with the registered role, open **Hesabım → Profilim** and choose **Görev veren profili oluştur** or **Görev alan profili oluştur**. A page requiring the other role also offers registration. Both profiles use the same name, city and photo. A creator must save a short introduction before adding the taker profile. Direct taker registration remains available. No second invitation is needed.

The two profiles share one email, password and recovery process. After both are registered, **Hesabım** offers switching. Switching changes all tabs of that browser session. Other browsers retain their chosen roles.

Deploy the 0.6.0 client and API together. Back up before upgrading. Rehearse on a restored copy with writes paused. Migration `0011_shared` consolidates matching personal data and stages conflicting identities privately until the user chooses one in Profilim. Never pick a role on their behalf. Verify that the number of accounts, enrolled roles, applications and assignments is unchanged. Migration `0012_revisions` groups deliveries into versions. Each legacy photo should have one version link immediately after upgrade. Verify that the pending version is last and that a correction can keep the original photos. Check the migration head, both dashboards, avatar permissions and an authenticated review before resuming traffic. In case of failure restore the previous database snapshot and images together before accepting writes.

## Development and release rehearsal

Use a distinct Docker Compose project for every rehearsal. Local `docker compose up -d --build --wait` uses the existing `cuckoo-bootstrap` project and volume, migrates automatically and binds only loopback. Back up any valued local database before starting. The UI is at `http://127.0.0.1:5173` and proxies `/api/` to the same application available on port 8000. Use `BOOTSTRAP_WEB_PORT` and `BOOTSTRAP_API_PORT` to avoid collisions. Set `CUCKOO_ORIGIN` to the actual UI origin for a custom hostname. Use a fresh volume when switching to the pilot. Never import developer accounts, media or seed data into a live pilot.

The production file stands alone. Use a dedicated host running Docker Compose v2 or later, encrypted storage, firewall access to HTTPS only, and a protected operator shell. Never attach additional containers to the trusted proxy or database networks. The database and API have no published ports. nginx terminates TLS, overwrites forwarded headers, serves the compiled client and proxies same-origin API traffic.

1. Create a protected env file outside the checkout with mode 0600. Use distinct random values from `openssl rand -hex 32` for `CUCKOO_DB_PASSWORD` and `CUCKOO_APP_PASSWORD`. Keep both out of logs, Git and command histories. Protect Docker daemon access, which can disclose environment variables.
2. Set `CUCKOO_ORIGIN=https://pilot.example.com` to the exact browser origin without a trailing slash. Include the external port if different from 443 and set `CUCKOO_HTTPS_PORT` accordingly. Set `CUCKOO_TLS_DIR` to the absolute directory containing a trusted full chain in `fullchain.pem` and private key in `privkey.pem`. Allow only the operator and nginx UID/GID 101 to read the key. After renewal run `pilot exec frontend nginx -t` and `pilot exec frontend nginx -s reload`, then verify the public certificate and hostname.
3. Run these commands from the checkout on a POSIX shell. Keep the public listener behind a maintenance gate until verification finishes. For upgrades, first stop the existing frontend and backend, take the backup below, and save the previous commit and image digests.

```sh
pilot() { docker compose --env-file /etc/cuckoo/pilot.env -f docker-compose.production.yml -p cuckoo-pilot "$@"; }
pilot config --quiet
pilot up -d --build --wait --wait-timeout 180
pilot ps -a
curl -fsS https://pilot.example.com/api/v1/health
```

The one-shot migration receives the owner credentials and provisions the restricted `cuckoo_app` role. It must exit successfully. The API verifies the expected Alembic head at readiness. Confirm the landing page, a deep link, invitation, session continuity, publishing, selection, messaging, evidence, completion and logout with controlled QA accounts in rehearsal. Verify blocked third-party reads, missing CSRF rejection, absence of payment UI, and private response headers. Local browser cookies use the development name only on HTTP. Production requires `__Host-cuckoo`, Secure, HttpOnly and SameSite=Lax.

## Account operations and reports

From a private terminal with session recording disabled, run exactly one command per request. For development replace `pilot` with `docker compose`.

```sh
pilot exec -T backend python -m app.identity.cli invite person@example.com --link
pilot exec -T backend python -m app.identity.cli recover person@example.com --link
```

Before recovery, confirm ownership of the existing account through the approved team channel. Verify that the generated link points to the configured `CUCKOO_ORIGIN`. Production requires HTTPS. Local development also accepts HTTP on localhost or 127.0.0.1. Send the link privately to the intended recipient through the trusted channel. The CLI does not send mail.

The link puts the one-time code in a URL fragment. The form reads the code and clears the fragment from the address bar. If users reload before submitting, have them reopen the link. For manual entry omit `--link` and share the code privately for `/signup` or `/recover`. Never put codes in URL queries, tickets, logs, recordings or screenshots. Reissue invalidates the previous code of that kind. Invitations last 72 hours, recovery codes 30 minutes. Successful recovery invalidates all account sessions. Only active use renews the 30-minute idle window, subject to an eight-hour absolute maximum.

Monitor the backend for `Conversation review required` and check open flags daily. An authorized moderator can list flagged IDs without reading unreported conversations.

```sh
pilot exec -T db psql -X -U cuckoo -d cuckoo -c 'SELECT id, created_at FROM task_messages WHERE report_reason IS NOT NULL ORDER BY id'
```

For a reported ID, review only that row's body and reason in a protected operator session. Record the ID, disposition and review time in restricted incident records. Keep message text and personal data out of tickets. Escalate to the designated operator if access must be suspended. Pause admissions or close the public listener for an unresolved safety incident. Moderation is manual and flagged content follows the same retention schedule. There is no automated email delivery or moderation console.

## Backups, purge and recovery

Schedule encrypted backups daily and before upgrades, with separate protected credentials and automatic rotation within 30 days. A backup contains sensitive accounts and private media. Exclude live session and code rows. On a Bash host with `age` and the approved recipient in `BACKUP_RECIPIENT`, use a new destination on protected storage.

```bash
set -euo pipefail
umask 077
archive="/secure-backups/cuckoo-$(date -u +%Y%m%dT%H%M%SZ).dump.age"
pilot exec -T db pg_dump -U cuckoo -d cuckoo -Fc --no-acl \
  --exclude-table-data=auth_sessions --exclude-table-data=auth_tokens |
  age -r "$BACKUP_RECIPIENT" -o "$archive"
```

Rehearse restoration on an isolated host with a fresh project, fresh secrets, no public traffic and the corresponding application version. Use a new empty volume. Never run these recovery commands against the serving database. For a pilot archive, first start just PostgreSQL. Restore with the owner role, migrate and reapply runtime grants, invalidate credentials and run retention **before** allowing reads.

```bash
rehearse() { docker compose --env-file /etc/cuckoo/restore.env -f docker-compose.production.yml -p cuckoo-restore "$@"; }
rehearse build
rehearse up -d --wait db
age -d -i /secure-keys/restore.key "$archive" |
  rehearse exec -T db pg_restore --exit-on-error --no-acl --no-owner -U cuckoo -d cuckoo
rehearse run --rm --no-deps migrate
rehearse exec -T db psql -X -v ON_ERROR_STOP=1 -U cuckoo -d cuckoo -c 'TRUNCATE auth_sessions, auth_tokens'
rehearse run --rm --no-deps backend python -c 'from app.foundation.database import create_database_engine; from app.evidence.retention import maintain_private_data; maintain_private_data(create_database_engine())'
rehearse up -d --wait backend
```

Validate schema, counts, expired-content absence and participant permissions. Reapply outstanding deletions since the backup. Then verify HTTPS on the isolated host before any cutover. If migration fails, keep traffic closed and restore the pre-upgrade backup with the previous release and its own schema procedure. Never downgrade over new writes. Reconcile post-backup changes with the incident owner before reopening.

## Monitoring

Configure external HTTPS checks including certificate verification for `/` and `/api/v1/health`. Alert on repeated failures, 5xx responses, high latency, sustained 429s, failed backups, approaching certificate expiry, low disk space, restarts, failed purges and flagged messages. nginx logs method, status, latency and byte count. Restrict and rotate logs. Never enable request-body, query, SQL parameter or cookie logging. Rate limits apply per client IP to credential requests and messaging. Check shared networks for false positives.

The hourly worker expires inactive tasks after 90 days and purges terminal private evidence, messages, application notes, private instructions and cancellation reasons after 30 days. Monitor the worker and verify cleanup after restarts. A failed cleanup, missing operator, untested restore or unverified external certificate blocks admission of real pilot users.
