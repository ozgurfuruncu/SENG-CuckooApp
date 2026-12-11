// US-01 sign-up, sign-in and session restore against the live API.
// Assumptions pending the decisions in docs/specs/US-01-ui-mapping.md:
// - D7: sign-up signs in immediately with the same credentials (the API returns no token).
// - D8: the role comes from GET /me, never from the login response or the form.
// - D5: client checks give field errors; a server 400 is shown as one form-level message.
import type { ApiError, User } from "../mock/types.ts";
import type { IdentityClient } from "./client.ts";
import { MESSAGES, toUiError } from "./errors.ts";
import type { SessionStore, StoredSession } from "./session.ts";
import type { Profile, Role } from "./types.ts";

export type IdentityResult<T> =
  | { ok: true; data: T }
  | { ok: false; error: ApiError };

export interface SignedIn {
  profile: Profile;
  session: StoredSession;
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/u;
const MIN_PASSWORD = 8;

export interface SignUpInput {
  email: string;
  password: string;
  role: Role | "";
  operatingCity: string;
}

export function validateSignUp(input: SignUpInput): Record<string, string> {
  const fields: Record<string, string> = {};
  const city = input.operatingCity.trim();
  if (!EMAIL_RE.test(input.email.trim()))
    fields["email"] = "Geçerli bir e-posta adresi girin.";
  if (input.password.length < MIN_PASSWORD)
    fields["password"] = "En az 8 karakter kullanın.";
  if (input.role !== "EMPLOYER" && input.role !== "TASK_TAKER")
    fields["role"] = "İşveren veya Görev Alan rolünü seçin.";
  if (city && (city.length < 2 || city.length > 100))
    fields["operatingCity"] = "Çalışma şehri 2–100 karakter olmalı.";
  return fields;
}

export function validateSignIn(input: {
  email: string;
  password: string;
}): Record<string, string> {
  const fields: Record<string, string> = {};
  if (!EMAIL_RE.test(input.email.trim()))
    fields["email"] = "Geçerli bir e-posta adresi girin.";
  if (!input.password) fields["password"] = "Parolanızı girin.";
  return fields;
}

const invalid = (fields: Record<string, string>): IdentityResult<never> => ({
  ok: false,
  error: { code: "VALIDATION_ERROR", message: MESSAGES.fixFields, fields },
});

export async function signIn(
  client: IdentityClient,
  store: SessionStore,
  input: { email: string; password: string },
): Promise<IdentityResult<SignedIn>> {
  const fields = validateSignIn(input);
  if (Object.keys(fields).length) return invalid(fields);
  const email = input.email.trim();
  const token = await client.createSession({ email, password: input.password });
  if (!token.ok)
    return { ok: false, error: toUiError("createSession", token.failure) };
  const me = await client.getMyProfile(token.data.accessToken);
  if (!me.ok) return { ok: false, error: toUiError("getMyProfile", me.failure) };
  const session = { accessToken: token.data.accessToken, email };
  store.write(session);
  return { ok: true, data: { profile: me.data, session } };
}

export async function signUp(
  client: IdentityClient,
  store: SessionStore,
  input: SignUpInput,
): Promise<IdentityResult<SignedIn>> {
  const fields = validateSignUp(input);
  if (Object.keys(fields).length) return invalid(fields);
  const email = input.email.trim();
  const city = input.operatingCity.trim();
  const created = await client.registerUser({
    email,
    password: input.password,
    role: input.role as Role,
    operatingCity: city || null,
  });
  if (!created.ok)
    return { ok: false, error: toUiError("registerUser", created.failure) };
  const signedIn = await signIn(client, store, {
    email,
    password: input.password,
  });
  return signedIn.ok
    ? signedIn
    : {
        ok: false,
        error: {
          code: signedIn.error.code,
          message: MESSAGES.registeredButSignInFailed,
        },
      };
}

/**
 * What a page load found in the stored session. `expired` (401) has already cleared the
 * record; `unavailable` (network, server or malformed response) keeps it for a retry.
 */
export type RestoreOutcome =
  | { status: "none" }
  | { status: "signed-in"; signedIn: SignedIn }
  | { status: "expired" }
  | { status: "unavailable"; error: ApiError };

/** Re-reads the stored session on page load. An expired or rejected token is discarded. */
export async function restoreSession(
  client: IdentityClient,
  store: SessionStore,
): Promise<RestoreOutcome> {
  const session = store.read();
  if (!session) return { status: "none" };
  const me = await client.getMyProfile(session.accessToken);
  if (me.ok)
    return { status: "signed-in", signedIn: { profile: me.data, session } };
  if (me.failure.kind === "http" && me.failure.status === 401) {
    store.clear();
    return { status: "expired" };
  }
  return {
    status: "unavailable",
    error: toUiError("getMyProfile", me.failure),
  };
}

export function signOut(store: SessionStore): void {
  store.clear();
}

/** Adapts a live profile to the prototype's User view model used by the shell and screens. */
export function profileToUser(profile: Profile, email: string): User {
  return {
    id: profile.id,
    email,
    role: profile.role,
    displayName: email.split("@")[0] || email,
    operatingCity: profile.operatingCity ?? null,
    occupation: profile.occupation ?? null,
    skills: profile.skills?.length ? profile.skills.join(", ") : null,
  };
}
