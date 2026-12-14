# US-01 UI mapping: signup, sign-in and own profile

**Draft analysis for review · Özgür Furuncuoğlu · WBS 1.2 input · 9 December 2026**

The live signup decision for D9 is recorded in the
[current technical confirmations](sprint-3-technical-confirmations.md#us-01-identity-and-ui-decisions).
The mapping below records the original prototype and its review questions.

This maps the Sprint 2 Turkish mock screens to the three US-01 operations and
lists the UI decisions to settle before the React wiring. It changes no code
and does not approve the contract.

Sources: `sprint-3` at `c535a42`; [OpenAPI](../../api/openapi.yaml) `0.2.1-draft`;
[US-01 review draft](US-01-identity.md); [Sprint 3 plan](../sprint-3-plan.md);
[contract reconciliation](../contract-reconciliation.md);
[issue #1](https://github.com/ozgurfuruncu/SENG-CuckooApp/issues/1) (closed, no comments).
No backend identity code exists yet, so **runtime behavior is unknown** and
everything below is from the contract and the specs.

Email confirmation is deferred. Profile editing (`PATCH /me`, occupation,
skills) belongs to US-02 and is out of scope here.

## Screens

| Screen | Route · file | Form fields | Mock data and behavior today |
| --- | --- | --- | --- |
| Signup "Hesap oluştur" | `/signup` · [auth-screen.tsx](../../frontend/src/components/cuckoo/auth-screen.tsx) (`signup`) | E-posta adresi (`email`), Parola (`password`), Hesap türü (`role` select, İşveren / Görev Alan), Çalışma şehri (`registration-city` select, optional, "Kendi beyanı") | `registerUser` in [mock/api.ts](../../frontend/src/mock/api.ts) writes to the in-memory `DemoState`. City options come from the fixed `CITIES` list in [seed.ts](../../frontend/src/mock/seed.ts). On success it sets the actor id and navigates by role. |
| Sign-in "Tekrar hoş geldiniz" | `/signin` · same component | E-posta adresi, Parola | `createSession` finds the user by email. It rejects only an empty password and **never compares the password**. It returns a `User`, not a token. |
| Profile "Profil" | `/employer/profile`, `/taker/profile` · `ProfileScreen` in [form-screens.tsx](../../frontend/src/components/cuckoo/form-screens.tsx) | Header shows `displayName`, `email` and role. The form (city, occupation, skills) is US-02. | Reads `actor` from the `DemoProvider` context ([store.tsx](../../frontend/src/mock/store.tsx)). Does not call `getMyProfile`. |
| Shell, role gate, logout | [shell.tsx](../../frontend/src/components/cuckoo/shell.tsx) `AppShell`, `DemoBar` | — | Logout clears the actor id and goes to `/`. Signed-out shows `SignedOutGate`, wrong role shows `WrongRole`. `DemoBar` and `DemoEntryButtons` switch to seeded accounts without a password. |
| Router | [router.tsx](../../frontend/src/router.tsx) | — | TanStack Router. No route guards or loaders; access is checked in `AppShell` at render time. |

Session state lives only in React state (`actorId`). Nothing is persisted, and
there is no HTTP client, token or `Authorization` header in `frontend/src`.

## Operation mapping

| Operation | Form field → request | Response → screen |
| --- | --- | --- |
| `registerUser` · `POST /auth/register` | `email` → `email`; `password` → `password`; `role` → `role` (`EMPLOYER` / `TASK_TAKER`); city select → `operatingCity` (the mock sends `""` and stores `null`; proposal: send `null` for "Belirtilmedi") | `201 Profile`: `id` and `role` are used for the role redirect. Nothing else is shown. **No token is returned**, so the user is not signed in yet (see D7). |
| `createSession` · `POST /auth/login` | `email` → `email`; `password` → `password` | `200 AccessToken`: `accessToken` is stored per D6 and `tokenType` is always `bearer`. The response has no role, so the UI must call `GET /me` before redirecting. |
| `getMyProfile` · `GET /me` | none · `Authorization: Bearer <accessToken>` | `200 Profile`: `role` drives the redirect, nav and role gate; `operatingCity` is shown with the "Kendi beyanı" tag; `selfDeclared` is always `true`. `occupation` and `skills` are US-02. |

## Error/state mapping

Errors are `application/problem+json` with `title`, `status`, `code` and an
optional `detail`. **The contract lists no `code` values for identity** and has
no field-level error structure, so the codes below are unknown.

| Status | Operation | Meaning (contract) | Proposed UI state |
| --- | --- | --- | --- |
| `201` / `200` | all | Success | Clear the password and redirect (D7, D8). |
| `400` | register, login | Invalid fields, unsupported role | Form-level error. Field-level only if the API returns field info (D5). |
| `401` | login | Wrong email or password | One generic form message that does not say which field was wrong (D2). |
| `401` | `GET /me` | Missing, invalid or expired token | Clear the session and go to `/signin` with an "oturum süresi doldu" message (D6). |
| `403` | none in US-01 | Not used by the three operations; US-01 spec proposes showing it with US-03 | Reuse the `WrongRole` card when a later API returns `403` (D3). |
| `409` | register | Email already registered | Error on the email field with a link to `/signin` (D1). |
| `422` | — | **Not in the contract.** FastAPI returns `422` by default for validation errors. | Treat as `400` until Emmanuel confirms the backend maps it to `400`. |
| `5xx` / network | all | Not in the contract | Generic "try again" form error; keep the input (D4). |
| pending | all | — | Unknown; the mock is synchronous (D4). |

## Mismatches

| # | Kind | UI / mock | API contract | Note |
| --- | --- | --- | --- | --- |
| M1 | UI only | Profile header shows `displayName` | `Profile` has no name field | The mock derives it from the email. Drop it, or add a field via a contract change. |
| M2 | UI only | Profile header shows `email` | `Profile` has no `email` | The UI can keep the email typed at sign-in, but it will not survive a reload. |
| M3 | UI only | `skills` is a comma-separated string | `skills` is `string[]` | US-02; listed for the shared `Profile` type. |
| M4 | UI only | Sign-in returns a `User` and sets `actorId` | Login returns `AccessToken` only | Needs a login → `GET /me` sequence. |
| M5 | UI only | Seeded demo accounts and passwordless `DemoBar` switching | No equivalent | Keep, hide or remove for the live MVP (D6). |
| M6 | API only | — | `Profile.selfDeclared` | Already conveyed by the "Kendi beyanı" tag; no change needed. |
| M7 | API only | — | `id` format (`USER-101`) | Mock uses `u-deniz`; the UI should not rely on the format. |
| M8 | Validation | Login rejects an empty password and a malformed email | `LoginRequest.password` has no `minLength`; `email` is `format: email` | Small. Keep the client checks as UX only. |
| M9 | Validation | Mock login succeeds with any non-empty password | Wrong password → `401` | The mock is too permissive; the `401` path is untested in the UI. |
| M10 | Validation | Email trimmed and lowercased | Normalization unknown; US-01 proposes case-insensitive uniqueness | Needs Emmanuel's decision (US-01 decision 3). |
| M11 | Validation | City limited to 5 cities in a select | Free string, 2–100 characters | The select can never trigger the length rule. |
| M12 | Validation | Mock returns a city field error, but the signup city `Field` has no `error` prop | — | The error would not show; fix during wiring. |
| M13 | Rule | City optional for both roles at signup | OpenAPI: "required before a worker applies; optional for an employer". US-01: optional at registration. | The Sprint 3 brief says task takers must enter a city. **Conflicting sources**; see D9. |
| M14 | Error shape | Mock returns `fields` per input | `Problem` has no field-level errors | See D5. |
| M15 | Status | — | No `422`; FastAPI default is `422` | Backend must map to `400` or the contract must change. |
| M16 | Session | Logout only clears React state | No logout or revoke endpoint | Logout is client-side only (D6). |

## Open UI decisions

Owners: **Elif** (acceptance criteria), **Emmanuel** (API), **Jumanah** (tests).

| # | Question | Options | Decides |
| --- | --- | --- | --- |
| D1 | What does signup show for a duplicate email (`409`)? | a) Field error "Bu e-posta adresi kayıtlı." plus a sign-in link (current mock); b) form-level message only; c) neutral message that hides whether the account exists | Elif; Emmanuel confirms the `409` `code`; Jumanah tests it |
| D2 | What does sign-in show for wrong credentials (`401`)? | a) One generic "E-posta veya parola hatalı." (does not reveal whether the account exists); b) separate messages for unknown email and wrong password | Elif; Jumanah tests that both cases give the same message |
| D3 | What does the UI show on a wrong-role screen or a `403`? | a) Reuse the `WrongRole` card with a link to the user's own dashboard; b) redirect to the user's dashboard with a toast; c) a generic "Bu işlem için yetkiniz yok" page. Also confirm where the `403` is demonstrated (US-01 decision 1 proposes US-03). | Elif and Jumanah (acceptance mapping); Emmanuel for the `403` `code` |
| D4 | What does a pending request look like? | a) Disable the submit button and show "Gönderiliyor…" with `aria-busy`; b) a full-form overlay. Also decide the network-failure and timeout message. | Elif for the copy; Jumanah for a test of double-submit prevention |
| D5 | How are validation errors shown? | a) Client-side checks per field plus the server `400` as one form-level message; b) the contract adds field errors to `Problem` (e.g. an `errors` list) so the UI maps them to fields; c) map `Problem.code` values to fields | Emmanuel (contract change if b or c); Elif for the copy |
| D6 | Where is the token stored, and how does logout work? | a) Memory only (lost on reload); b) `sessionStorage`; c) `localStorage`; d) an httpOnly cookie (needs a contract change). Logout clears the token client-side since there is no endpoint. Expired token → `401` → back to `/signin`. US-01 proposes a one-hour JWT. Also decide whether the demo account switcher stays. | Emmanuel (token lifetime, cookie option); Özgür proposes the client handling; Jumanah tests reload, logout and expiry |
| D7 | What happens after a successful registration? | a) Go to `/signin` with a success message (the API returns no token); b) call `POST /auth/login` automatically with the same credentials and redirect; c) the API returns a token from register (contract change) | Elif; Emmanuel if c |
| D8 | Where does the user go after sign-in? | a) Call `GET /me` and redirect `EMPLOYER` → `/employer`, `TASK_TAKER` → `/taker` (current mock behavior); b) return to the page that sent them to sign-in, if it fits the role | Elif; Jumanah tests both roles |
| D9 | Is the operating city required for task takers at signup? | a) Optional at signup, required before applying (OpenAPI and US-01 draft; current UI); b) required for `TASK_TAKER` at signup (Sprint 3 brief). Option b needs a contract and acceptance change. Also: keep the five-city select or allow free text (2–100 characters)? | Elif (criteria); Emmanuel (contract) |
| D10 | Which language and source are used for error text? | a) The UI maps each `Problem.code` to Turkish text and never shows the server `title`/`detail`; b) the API returns Turkish `title`/`detail`. Needs the list of identity `code` values (unknown today). | Emmanuel (codes); Elif (Turkish copy); Jumanah (tests assert on the codes) |
