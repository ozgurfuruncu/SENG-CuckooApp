# US-01 registration and sign-in

**Sprint 3 backend increment · P0 · 5 points**

Emmanuel Alabi prepares the backend increment. Elif Nur Akbaş reviews acceptance
criteria and Jumanah Almodaen reviews the contract and test cases. Record their
decisions and the agreed implementation scope against the existing story.
[US-01 issue](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/1) ·
[Sprint 2 refinement](../sprint-2-backlog.md#us-01--register-sign-in-and-enforce-roles)

Emmanuel authorized implementation in the Sprint 3 conversation after reporting
that Jumanah agreed to the proposed acceptance mapping. Elif and Aslı's MVP
verification was also reported in that conversation. The merged Sprint 3 branch
at `ff4b42c` contained the definition and UI mapping. Teammate review of the
implementation is pending.

## First backend increment

An employer or task taker registers, signs in and retrieves their own profile.
A task taker declares an operating city at signup and can change it in their
existing profile. The field is optional for employers. Email confirmation
is deferred for Sprint 3. Profile editing belongs to US-02. The first handoff
demonstrates both roles against the bundled PostgreSQL database with API requests.
Özgür can coordinate the React integration against the reviewed API.

Contract baseline `08b64371558db2b506abc9ef5d3ad8f3b6daf454`, API `0.2.1-draft`.
All paths below are relative to `/api/v1`. Error responses use
`application/problem+json` with `title`, `status` and `code`.
[OpenAPI contract](../../api/openapi.yaml)

| Operation | Access and response |
| --- | --- |
| `registerUser` · `POST /auth/register` | Public. Requires a valid email, a password of at least eight characters and a supported role. `TASK_TAKER` requires a self-declared city with 2–100 characters after trimming. Success returns `201 Profile`. Invalid input returns `400`. Duplicate email returns `409`. |
| `createSession` · `POST /auth/login` | Public. Valid credentials return `200` with `accessToken` and `tokenType: bearer`. Invalid request fields return `400`. Incorrect credentials return `401`. |
| `getMyProfile` · `GET /me` | Both roles can read their own profile. The API resolves the caller from the verified token and returns `200 Profile` with `selfDeclared: true`. Missing or invalid credentials return `401`. |

## Implementation decisions

1. **Role-denial evidence.** US-01 tests the reusable role check. The HTTP
   `403` is demonstrated in US-03 when a task taker attempts to create a task.
2. **Session policy.** The signed JWT lasts one hour, with sign-in again after
   expiration. Özgür's integration uses `sessionStorage` and local logout.
   The API resolves the current role from the account record.
3. **Registration boundaries.** Unsupported roles return `400`. Registration
   and sign-in normalize and case-fold emails consistently. PostgreSQL enforces
   uniqueness on the canonical email. The identity module stores password hashes.

## Acceptance tests

| Criterion | Planned evidence |
| --- | --- |
| US-01-AC01 · Register | Both roles receive `201` and a self-declared profile. The account survives a new database session. The profile response contains no credentials. |
| US-01-AC02 · Reject invalid or duplicate registration | Invalid fields and unsupported roles return `400` with zero account writes. Task-taker signup rejects an absent, null, empty or whitespace-only city. Two concurrent registrations for one canonical email yield one account, one `201` and one `409`. |
| US-01-AC03 · Sign in | Valid credentials return a Bearer token. Invalid credentials return `401`. Missing or malformed fields return the contracted `400`. |
| US-01-AC04 · Retrieve own profile | Each token resolves to the correct account. Missing, malformed, invalid or expired tokens return `401` and leave account data intact. |
| US-01-AC05 · Enforce roles | Unit-test the reusable role check for both roles. Record the rejected task creation and zero task writes with US-03. |

## Backend implementation

1. Use the acceptance mapping reported above. The kickoff and MVP definition
   were merged into `sprint-3` before the backend work.
   [MVP definition PR](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/48)
2. Add a reversible Alembic revision after `0001_foundation` and persist the
   account ID, role, normalized unique email, password hash and optional city.
   Check the duplicate-email constraint in PostgreSQL so competing requests
   cannot create two accounts. Return only the contracted profile fields.
3. Mount an identity router in the existing `/api/v1` app and use the app-owned
   SQLAlchemy engine. Implement signup, sign-in, and caller-only profile lookup.
   Use signed tokens with the agreed expiration, resolve the principal from
   the account record, and map validation errors to `400 Problem` for this slice.
   Use generic credential failures and keep credential material out of responses.
4. Verify the reversible migration, persistence across requests, response schema
   and errors, rejected signup with zero writes, and competing registrations in
   PostgreSQL. Hand Özgür and Jumanah the tested contract, examples and exact
   test results before the next backend slice.

Backend work belongs in `backend/app/identity`, the API wiring, Alembic and
the backend test suite. D9 requires a city when creating a task-taker account.
Profile settings save a different valid city through `PATCH /me` on the
existing account. Legacy accounts remain usable and the city prerequisite
continues to apply before submitting a task application.
[Elif's D9 decision](https://github.com/ozgurfuruncu/SENG-CuckooApp/pull/47#issuecomment-7674634125) ·
[Identity HTTP examples](#representative-http-examples)

## Representative HTTP examples

`POST /api/v1/auth/register` with `Content-Type: application/json`. These
examples use fictional values and the existing response schemas.

```json
{"email":"taker@example.com","password":"demo-passphrase","role":"TASK_TAKER","operatingCity":"Ankara"}
```

`201 application/json` with a `Profile`. `GET /api/v1/me` also returns a
`Profile` as `200 application/json` when sent a valid Bearer token.

```json
{"id":"USER-202","role":"TASK_TAKER","operatingCity":"Ankara","selfDeclared":true}
```

`POST /api/v1/auth/login` with `Content-Type: application/json`.

```json
{"email":"taker@example.com","password":"demo-passphrase"}
```

`200 application/json` with an `AccessToken`. Replace the placeholder with the
actual token before using the `Authorization: Bearer <accessToken>` header.
A `201` takes the browser to sign-in with a success message. On sign-in,
fetch `GET /api/v1/me` before redirecting by role.

```json
{"accessToken":"<signed JWT>","tokenType":"bearer"}
```

An incorrect password or an unknown account has `401 application/problem+json`.
The browser shows one Turkish message for this status.

```json
{"title":"Invalid credentials","status":401,"code":"INVALID_CREDENTIALS"}
```

[SDD workflow](../templates/SDD_WORKFLOW.md) · [Verification guide](../development.md)

## Verification

From `backend`, `python -m pytest -p no:cacheprovider --basetemp <temporary-dir> --cov=app --cov-report=term-missing --cov-fail-under=50`
passed all 28 cases with `BOOTSTRAP_TEST_DATABASE_URL` set to an isolated Docker
PostgreSQL 16 database. Combined backend suite coverage was 98.97%. The run
included the competing-registration test, migration upgrade and rollback,
contract parity, negative requests and an allowlisted browser preflight. It
reported the existing Starlette TestClient deprecation warning.

From `tools/contract`, `npm run lint` passed and `npm test` passed all seven
contract verification cases. The five JSON examples above validate against
their OpenAPI schemas. The live React signup flow belongs to frontend integration.

From the repository root, `python scripts/compose_smoke.py` passed in the
isolated project `cuckoo-us01-smoke-4fcab610`. The run checked the locked builds,
Alembic rerun at `0002_identity`, API and frontend readiness, and PostgreSQL
volume persistence across container recreation.
