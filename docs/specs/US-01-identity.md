# US-01 registration and sign-in

**Draft for Product Owner and QA review · P0 · 5 points**

Emmanuel Alabi prepares the backend increment. Elif Nur Akbaş reviews acceptance
criteria and Jumanah Almodaen reviews the contract and test cases. Record their
decisions and the agreed implementation scope against the existing story.
[US-01 issue](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/1) ·
[Sprint 2 refinement](../sprint-2-backlog.md#us-01--register-sign-in-and-enforce-roles)

## First backend increment

An employer or task taker registers, signs in and retrieves their own profile.
Registration accepts an optional self-declared operating city. Email confirmation
is deferred for Sprint 3. Profile editing belongs to US-02. The first handoff
demonstrates both roles against the bundled PostgreSQL database with API requests.
Özgür can coordinate the React integration against the reviewed API.

Contract baseline `08b64371558db2b506abc9ef5d3ad8f3b6daf454`, API `0.2.1-draft`.
All paths below are relative to `/api/v1`. Error responses use
`application/problem+json` with `title`, `status` and `code`.
[OpenAPI contract](../../api/openapi.yaml)

| Operation | Access and response |
| --- | --- |
| `registerUser` · `POST /auth/register` | Public. Valid email, password of at least eight characters and a supported role return `201 Profile`. Invalid input returns `400`. Duplicate email returns `409`. |
| `createSession` · `POST /auth/login` | Public. Valid credentials return `200` with `accessToken` and `tokenType: bearer`. Invalid request fields return `400`. Incorrect credentials return `401`. |
| `getMyProfile` · `GET /me` | Both roles can read their own profile. The API resolves the caller from the verified token and returns `200 Profile` with `selfDeclared: true`. Missing or invalid credentials return `401`. |

## Decisions for review

1. **Role-denial evidence.** Issue #1 calls for `403` for a forbidden actor.
   All three identity operations are public or available to both signed-in
   roles. Propose testing the reusable role check in US-01 and recording the
   HTTP `403` with US-03, where an authenticated task taker is forbidden from
   creating a task. Elif and Jumanah need to agree on this acceptance mapping.
2. **Session policy.** OpenAPI identifies the Bearer token as a JWT. Propose a
   signed access token valid for one hour, with sign-in again after expiration.
   Agree on the lifetime and client session handling with Özgür before wiring
   the frontend. Resolve each request's current role from the account record.
3. **Registration boundaries.** Confirm `400` for unsupported role values and
   a consistent email normalization rule for registration and login. Propose
   case-insensitive email uniqueness enforced by a PostgreSQL constraint, with
   password hashes stored by the identity module.

## Acceptance tests to review

| Criterion | Planned evidence |
| --- | --- |
| US-01-AC01 · Register | Both roles receive `201` and a self-declared profile. The account survives a new database session. The profile response contains no credentials. |
| US-01-AC02 · Reject invalid or duplicate registration | Invalid fields and unsupported roles return `400` with zero account writes. Two concurrent registrations for one canonical email yield one account, one `201` and one `409`. |
| US-01-AC03 · Sign in | Valid credentials return a Bearer token. Invalid credentials return `401`. Missing or malformed fields return the contracted `400`. |
| US-01-AC04 · Retrieve own profile | Each token resolves to the correct account. Missing, malformed, invalid or expired tokens return `401` and leave account data intact. |
| US-01-AC05 · Enforce roles | Unit-test the reusable role check for both roles. Record the rejected task creation and zero task writes with US-03 if the acceptance mapping is approved. |

After Elif and Jumanah review, reconcile any contract changes and implement the
identity migration, endpoints and pytest cases as one local review increment.
Verify the tested diff against PostgreSQL before moving to the next story.
[SDD workflow](../templates/SDD_WORKFLOW.md) · [Verification guide](../development.md)
