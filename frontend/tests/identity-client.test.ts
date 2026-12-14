import assert from "node:assert/strict";
import test from "node:test";

import { createIdentityClient } from "../src/api/client.ts";
import { MESSAGES, toUiError } from "../src/api/errors.ts";
import {
  profileToUser,
  restoreSession,
  signIn,
  signOut,
  signUp,
} from "../src/api/identity.ts";
import {
  SESSION_KEY,
  createSessionStore,
  type KeyValueStorage,
} from "../src/api/session.ts";

const BASE = "http://api.test/api/v1";
const taker = {
  id: "USER-202",
  role: "TASK_TAKER",
  operatingCity: "Ankara",
  occupation: null,
  skills: [],
  selfDeclared: true,
};
const employer = { ...taker, id: "USER-101", role: "EMPLOYER", operatingCity: null };
const token = { accessToken: "jwt-abc", tokenType: "bearer" };
const problem = (status: number, code: string) => ({
  title: "Server title",
  status,
  code,
  detail: "Server detail",
});

interface Call {
  url: string;
  method: string;
  headers: Record<string, string>;
  body: unknown;
}

type Reply = { status: number; body?: unknown; type?: string } | "network";

/** Fake fetch answering each call from a queue of replies, in order. */
function fakeServer(...replies: Reply[]) {
  const calls: Call[] = [];
  const fetch = (async (input: string | URL | Request, init?: RequestInit) => {
    calls.push({
      url: String(input),
      method: init?.method ?? "GET",
      headers: { ...(init?.headers as Record<string, string>) },
      body: init?.body ? JSON.parse(String(init.body)) : undefined,
    });
    const reply = replies.shift();
    if (!reply) throw new Error(`unexpected request ${String(input)}`);
    if (reply === "network") throw new TypeError("fetch failed");
    const type =
      reply.type ??
      (reply.status >= 400 ? "application/problem+json" : "application/json");
    return new Response(
      reply.body === undefined ? null : JSON.stringify(reply.body),
      { status: reply.status, headers: { "Content-Type": type } },
    );
  }) as typeof globalThis.fetch;
  return { calls, client: createIdentityClient({ baseUrl: `${BASE}/`, fetch }) };
}

function memoryStorage(initial: Record<string, string> = {}) {
  const data = new Map(Object.entries(initial));
  const storage: KeyValueStorage = {
    getItem: (k) => data.get(k) ?? null,
    setItem: (k, v) => void data.set(k, v),
    removeItem: (k) => void data.delete(k),
  };
  return { data, store: createSessionStore(storage) };
}

const signUpInput = {
  email: "  new@cuckoo.test ",
  password: "long-enough",
  role: "TASK_TAKER" as const,
  operatingCity: "Ankara",
};

// ---------- client ----------

test("client posts JSON to the contract paths and sends the bearer token to /me", async () => {
  const { calls, client } = fakeServer(
    { status: 201, body: taker },
    { status: 200, body: token },
    { status: 200, body: taker },
  );
  const reg = await client.registerUser({
    email: "a@b.co",
    password: "12345678",
    role: "TASK_TAKER",
    operatingCity: "Ankara",
  });
  const login = await client.createSession({ email: "a@b.co", password: "x" });
  const me = await client.getMyProfile("jwt-abc");

  assert.deepEqual([reg.ok, login.ok, me.ok], [true, true, true]);
  assert.deepEqual(
    calls.map((c) => `${c.method} ${c.url}`),
    [
      `POST ${BASE}/auth/register`,
      `POST ${BASE}/auth/login`,
      `GET ${BASE}/me`,
    ],
  );
  assert.equal(calls[0]?.headers["Content-Type"], "application/json");
  assert.equal(calls[2]?.headers["Authorization"], "Bearer jwt-abc");
  assert.equal(calls[2]?.body, undefined);
});

test("profile update preserves omitted fields and sends explicit clears to PATCH /me", async () => {
  const profile = { ...taker, operatingCity: null, skills: [] };
  const { calls, client } = fakeServer({ status: 200, body: profile });
  const result = await client.updateMyProfile("jwt-abc", { operatingCity: null, skills: [] });
  assert.deepEqual(result, { ok: true, data: profile });
  assert.deepEqual(calls, [{
    url: `${BASE}/me`,
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      Authorization: "Bearer jwt-abc",
    },
    body: { operatingCity: null, skills: [] },
  }]);
});

test("client returns the problem body on an error status", async () => {
  const { client } = fakeServer({ status: 409, body: problem(409, "EMAIL_TAKEN") });
  const result = await client.registerUser({
    email: "a@b.co",
    password: "12345678",
    role: "EMPLOYER",
  });
  assert.deepEqual(result, {
    ok: false,
    failure: { kind: "http", status: 409, problem: problem(409, "EMAIL_TAKEN") },
  });
});

test("client tolerates a non-problem error body and reports network failures", async () => {
  const { client } = fakeServer(
    { status: 502, body: "<html>Bad gateway</html>", type: "text/html" },
    "network",
  );
  assert.deepEqual(await client.getMyProfile("t"), {
    ok: false,
    failure: { kind: "http", status: 502, problem: null },
  });
  assert.deepEqual(await client.getMyProfile("t"), {
    ok: false,
    failure: { kind: "network" },
  });
});

test("client rejects a success body that does not match the contract", async () => {
  const { client } = fakeServer(
    { status: 200, body: { accessToken: "", tokenType: "bearer" } },
    { status: 200, body: { id: "USER-1", role: "ADMIN" } },
  );
  const login = await client.createSession({ email: "a@b.co", password: "x" });
  const me = await client.getMyProfile("t");
  assert.deepEqual(login, {
    ok: false,
    failure: { kind: "invalid-response", status: 200 },
  });
  assert.equal(me.ok, false);
});

test("client rejects a malformed profile instead of passing it to the adapter", async () => {
  const malformed = [
    { ...taker, skills: "plumbing" },
    { ...taker, skills: ["ok", 3] },
    { ...taker, selfDeclared: false },
    { id: "USER-1", role: "TASK_TAKER" },
    { ...taker, operatingCity: 42 },
    { ...taker, occupation: ["x"] },
  ];
  const { client } = fakeServer(
    ...malformed.map((body) => ({ status: 200, body })),
    { status: 200, body: { id: "USER-3", role: "EMPLOYER", selfDeclared: true } },
  );
  for (const body of malformed)
    assert.deepEqual(
      await client.getMyProfile("t"),
      { ok: false, failure: { kind: "invalid-response", status: 200 } },
      JSON.stringify(body),
    );
  const minimal = await client.getMyProfile("t");
  assert.equal(minimal.ok, true, "optional fields may be omitted");
});

// ---------- error mapping ----------

test("maps known Problem codes to Turkish UI errors without exposing server text", () => {
  const http = (status: number, code: string) =>
    ({ kind: "http", status, problem: problem(status, code) }) as const;
  assert.equal(toUiError(http(401, "INVALID_CREDENTIALS")).message, MESSAGES.badCredentials);
  assert.equal(toUiError(http(401, "AUTHENTICATION_REQUIRED")).message, MESSAGES.sessionExpired);
  assert.equal(toUiError(http(400, "INVALID_INPUT")).code, "VALIDATION_ERROR");
  assert.deepEqual(toUiError(http(409, "EMAIL_ALREADY_REGISTERED")), {
    code: "CONFLICT",
    message: MESSAGES.duplicateEmail,
    fields: { email: MESSAGES.duplicateEmailField },
  });
  assert.equal(toUiError(http(403, "FORBIDDEN")).code, "FORBIDDEN");
  assert.equal(toUiError({ kind: "network" }).message, MESSAGES.network);
  for (const status of [400, 401, 403, 409, 422, 500])
    assert.equal(toUiError(http(status, "UNKNOWN")).message, MESSAGES.unexpected);
  assert.equal(toUiError({ kind: "http", status: 500, problem: null }).message, MESSAGES.unexpected);
});

// ---------- sign-in ----------

test("sign-in stores the session and takes the role from GET /me", async () => {
  const { calls, client } = fakeServer(
    { status: 200, body: token },
    { status: 200, body: employer },
  );
  const { data, store } = memoryStorage();
  const result = await signIn(client, store, {
    email: " deniz@cuckoo.test ",
    password: "secret",
  });
  assert.ok(result.ok);
  assert.equal(result.data.profile.role, "EMPLOYER");
  assert.deepEqual(calls[0]?.body, { email: "deniz@cuckoo.test", password: "secret" });
  assert.deepEqual(JSON.parse(data.get(SESSION_KEY) ?? ""), {
    accessToken: "jwt-abc",
    email: "deniz@cuckoo.test",
  });
});

test("sign-in with wrong credentials shows one generic message and stores nothing", async () => {
  const { calls, client } = fakeServer({
    status: 401,
    body: problem(401, "INVALID_CREDENTIALS"),
  });
  const { data, store } = memoryStorage();
  const result = await signIn(client, store, { email: "x@y.co", password: "nope" });
  assert.deepEqual(result, {
    ok: false,
    error: { code: "UNAUTHORIZED", message: MESSAGES.badCredentials },
  });
  assert.equal(calls.length, 1);
  assert.equal(data.size, 0);
});

test("sign-in does not store a token when GET /me fails", async () => {
  const { client } = fakeServer({ status: 200, body: token }, "network");
  const { data, store } = memoryStorage();
  const result = await signIn(client, store, { email: "x@y.co", password: "p" });
  assert.equal(result.ok, false);
  assert.equal(data.size, 0);
});

test("sign-in validates fields locally without calling the API", async () => {
  const { calls, client } = fakeServer();
  const { store } = memoryStorage();
  const result = await signIn(client, store, { email: "not-an-email", password: "" });
  assert.equal(result.ok, false);
  assert.deepEqual(Object.keys(result.ok ? {} : result.error.fields ?? {}), [
    "email",
    "password",
  ]);
  assert.equal(calls.length, 0);
});

// ---------- sign-up ----------

test("employer sign-up registers without calling sign-in and sends a null city when empty", async () => {
  const { calls, client } = fakeServer({ status: 201, body: employer });
  const result = await signUp(client, { ...signUpInput, role: "EMPLOYER", operatingCity: "  " });
  assert.ok(result.ok);
  assert.equal(result.data.role, "EMPLOYER");
  assert.deepEqual(calls[0]?.body, {
    email: "new@cuckoo.test",
    password: "long-enough",
    role: "EMPLOYER",
    operatingCity: null,
  });
  assert.deepEqual(
    calls.map((c) => c.url.replace(BASE, "")),
    ["/auth/register"],
  );
});

test("task taker sign-up requires a nonblank city before calling the API", async () => {
  const { calls, client } = fakeServer();
  for (const operatingCity of ["", " \t\n "]) {
    assert.deepEqual(await signUp(client, { ...signUpInput, operatingCity }), {
      ok: false,
      error: {
        code: "VALIDATION_ERROR",
        message: MESSAGES.fixFields,
        fields: { operatingCity: "Görev Alan hesabı için çalışma şehrinizi girin." },
      },
    });
  }
  assert.deepEqual(calls, []);
});

test("duplicate email marks the email field and does not sign in", async () => {
  const { calls, client } = fakeServer({
    status: 409,
    body: problem(409, "EMAIL_ALREADY_REGISTERED"),
  });
  const result = await signUp(client, signUpInput);
  assert.equal(result.ok, false);
  assert.equal(result.ok ? "" : result.error.fields?.["email"], MESSAGES.duplicateEmailField);
  assert.equal(calls.length, 1);
});

test("a server 400 on sign-up is one form-level error", async () => {
  const { client } = fakeServer({ status: 400, body: problem(400, "INVALID_INPUT") });
  const result = await signUp(client, signUpInput);
  assert.deepEqual(result, {
    ok: false,
    error: { code: "VALIDATION_ERROR", message: MESSAGES.rejected },
  });
});

test("sign-up rejects invalid input before any request", async () => {
  const { calls, client } = fakeServer();
  const result = await signUp(client, {
    email: "bad",
    password: "short",
    role: "",
    operatingCity: "A",
  });
  assert.equal(result.ok, false);
  assert.deepEqual(Object.keys(result.ok ? {} : result.error.fields ?? {}).sort(), [
    "email",
    "operatingCity",
    "password",
    "role",
  ]);
  assert.equal(calls.length, 0);
});

test("sign-up accepts a bounded free-text city and trims surrounding whitespace", async () => {
  const { calls, client } = fakeServer({ status: 201, body: taker });
  assert.equal((await signUp(client, { ...signUpInput, operatingCity: "  Ürgüp  " })).ok, true);
  assert.deepEqual(calls[0]?.body, {
    email: "new@cuckoo.test",
    password: "long-enough",
    role: "TASK_TAKER",
    operatingCity: "Ürgüp",
  });
});

test("sign-up validates a supplied city's trimmed length for both roles", async () => {
  const { calls, client } = fakeServer();
  for (const role of ["TASK_TAKER", "EMPLOYER"] as const) {
    for (const operatingCity of [" A ", "A".repeat(101)]) {
      const result = await signUp(client, { ...signUpInput, role, operatingCity });
      assert.ok(!result.ok);
      assert.deepEqual(result.error.fields, { operatingCity: "Çalışma şehri 2–100 karakter olmalı." });
    }
  }
  assert.deepEqual(calls, []);
});

// ---------- session ----------

test("restoring an expired session clears it and reports expiry", async () => {
  const { client } = fakeServer({ status: 401, body: problem(401, "TOKEN_EXPIRED") });
  const { data, store } = memoryStorage({
    [SESSION_KEY]: JSON.stringify({ accessToken: "old", email: "a@b.co" }),
  });
  assert.deepEqual(await restoreSession(client, store), { status: "expired" });
  assert.equal(data.size, 0);
});

test("restoring keeps the session on a network failure and restores a valid one", async () => {
  const { calls, client } = fakeServer("network", { status: 200, body: taker });
  const { data, store } = memoryStorage({
    [SESSION_KEY]: JSON.stringify({ accessToken: "t1", email: "a@b.co" }),
  });
  assert.deepEqual(await restoreSession(client, store), {
    status: "unavailable",
    error: { code: "UNAVAILABLE", message: MESSAGES.network },
  });
  assert.equal(data.size, 1);
  const restored = await restoreSession(client, store);
  assert.equal(restored.status, "signed-in");
  assert.equal(
    restored.status === "signed-in" && restored.signedIn.profile.id,
    "USER-202",
  );
  assert.equal(calls[1]?.headers["Authorization"], "Bearer t1");
});

test("restoring keeps the session on a server error or malformed profile", async () => {
  const { client } = fakeServer(
    { status: 503, body: problem(503, "UNAVAILABLE") },
    { status: 200, body: { ...taker, skills: "x" } },
  );
  const { data, store } = memoryStorage({
    [SESSION_KEY]: JSON.stringify({ accessToken: "t1", email: "a@b.co" }),
  });
  assert.equal((await restoreSession(client, store)).status, "unavailable");
  assert.equal((await restoreSession(client, store)).status, "unavailable");
  assert.equal(data.size, 1);
});

test("restoring without a stored session makes no request", async () => {
  const { calls, client } = fakeServer();
  const { store } = memoryStorage();
  assert.deepEqual(await restoreSession(client, store), { status: "none" });
  assert.equal(calls.length, 0);
});

test("session store discards a corrupt record and sign-out clears it", () => {
  const { data, store } = memoryStorage({ [SESSION_KEY]: "{not json" });
  assert.equal(store.read(), null);
  assert.equal(data.size, 0);
  store.write({ accessToken: "t", email: "a@b.co" });
  signOut(store);
  assert.equal(store.read(), null);
  assert.equal(createSessionStore(null).read(), null);
});

test("profileToUser adapts the contract profile to the screen view model", () => {
  assert.deepEqual(
    profileToUser(
      { id: "USER-202", role: "TASK_TAKER", skills: ["Foto", "Not"], selfDeclared: true },
      "sarah@cuckoo.test",
    ),
    {
      id: "USER-202",
      email: "sarah@cuckoo.test",
      role: "TASK_TAKER",
      displayName: "sarah",
      operatingCity: null,
      occupation: null,
      skills: "Foto, Not",
    },
  );
});
