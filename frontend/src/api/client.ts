// HTTP client for the three US-01 operations. `fetch` is injectable so tests run without a server.
import type {
  AccessToken,
  LoginRequest,
  Problem,
  Profile,
  RegisterRequest,
} from "./types.ts";

export type Operation = "registerUser" | "createSession" | "getMyProfile";

export type ClientFailure =
  | { kind: "http"; status: number; problem: Problem | null }
  | { kind: "network" }
  | { kind: "invalid-response"; status: number };

export type ClientResult<T> =
  | { ok: true; data: T }
  | { ok: false; failure: ClientFailure };

export interface IdentityClient {
  registerUser(body: RegisterRequest): Promise<ClientResult<Profile>>;
  createSession(body: LoginRequest): Promise<ClientResult<AccessToken>>;
  getMyProfile(accessToken: string): Promise<ClientResult<Profile>>;
}

const isObject = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null;

const isOptionalNullableString = (v: unknown): boolean =>
  v === undefined || v === null || typeof v === "string";

/** Checks every Profile field the UI reads, so a malformed 2xx body is rejected before adaptation. */
export function isProfile(v: unknown): v is Profile {
  if (!isObject(v)) return false;
  const skills = v["skills"];
  return (
    typeof v["id"] === "string" &&
    (v["role"] === "EMPLOYER" || v["role"] === "TASK_TAKER") &&
    v["selfDeclared"] === true &&
    isOptionalNullableString(v["operatingCity"]) &&
    isOptionalNullableString(v["occupation"]) &&
    (skills === undefined ||
      (Array.isArray(skills) && skills.every((s) => typeof s === "string")))
  );
}

export function isAccessToken(v: unknown): v is AccessToken {
  return (
    isObject(v) &&
    typeof v["accessToken"] === "string" &&
    v["accessToken"] !== "" &&
    typeof v["tokenType"] === "string" &&
    v["tokenType"].toLowerCase() === "bearer"
  );
}

function asProblem(v: unknown): Problem | null {
  return isObject(v) &&
    typeof v["title"] === "string" &&
    typeof v["status"] === "number" &&
    typeof v["code"] === "string"
    ? (v as unknown as Problem)
    : null;
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return undefined;
  }
}

export function createIdentityClient({
  baseUrl,
  fetch: fetchImpl = (input, init) => globalThis.fetch(input, init),
}: {
  baseUrl: string;
  fetch?: typeof fetch;
}): IdentityClient {
  const root = baseUrl.replace(/\/+$/u, "");

  async function request<T>(
    path: string,
    init: RequestInit,
    guard: (v: unknown) => v is T,
  ): Promise<ClientResult<T>> {
    let response: Response;
    try {
      response = await fetchImpl(`${root}${path}`, init);
    } catch {
      return { ok: false, failure: { kind: "network" } };
    }
    const body = await readJson(response);
    if (!response.ok)
      return {
        ok: false,
        failure: {
          kind: "http",
          status: response.status,
          problem: asProblem(body),
        },
      };
    return guard(body)
      ? { ok: true, data: body }
      : {
          ok: false,
          failure: { kind: "invalid-response", status: response.status },
        };
  }

  const post = (body: unknown): RequestInit => ({
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(body),
  });

  return {
    registerUser: (body) => request("/auth/register", post(body), isProfile),
    createSession: (body) => request("/auth/login", post(body), isAccessToken),
    getMyProfile: (accessToken) =>
      request(
        "/me",
        {
          headers: {
            Accept: "application/json",
            Authorization: `Bearer ${accessToken}`,
          },
        },
        isProfile,
      ),
  };
}
