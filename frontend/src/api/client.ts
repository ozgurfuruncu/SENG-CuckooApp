// HTTP client for identity and profile. `fetch` is injectable for tests.
import type {
  AccessToken,
  LoginRequest,
  Problem,
  Profile,
  ProfileUpdate,
  RegisterRequest,
} from "./types.ts";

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
  updateMyProfile(accessToken: string, body: ProfileUpdate): Promise<ClientResult<Profile>>;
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

export interface ApiOptions {
  baseUrl: string;
  fetch?: typeof fetch;
}

export function createApiRequest({
  baseUrl,
  fetch: fetchImpl = (input, init) => globalThis.fetch(input, init),
}: ApiOptions) {
  const root = baseUrl.replace(/\/+$/u, "");

  return async function request<T>(
    path: string,
    init: RequestInit,
    guard: (v: unknown) => v is T,
    readBody: (response: Response) => Promise<unknown> = readJson,
  ): Promise<ClientResult<T>> {
    let response: Response;
    try {
      response = await fetchImpl(`${root}${path}`, init);
    } catch {
      return { ok: false, failure: { kind: "network" } };
    }
    if (!response.ok)
      return {
        ok: false,
        failure: {
          kind: "http",
          status: response.status,
          problem: asProblem(await readJson(response)),
        },
      };
    try {
      const body = await readBody(response);
      if (guard(body)) return { ok: true, data: body };
    } catch {
      // A response body can fail to decode or be interrupted after fetch resolves.
    }
    return { ok: false, failure: { kind: "invalid-response", status: response.status } };
  };
}

export function createIdentityClient(options: ApiOptions): IdentityClient {
  const request = createApiRequest(options);

  const json = (method: "POST" | "PATCH", body: unknown) => ({
    method,
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(body),
  });

  return {
    registerUser: (body) => request("/auth/register", json("POST", body), isProfile),
    createSession: (body) => request("/auth/login", json("POST", body), isAccessToken),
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
    updateMyProfile(accessToken, body) {
      const options = json("PATCH", body);
      return request("/me", {
        ...options,
        headers: { ...options.headers, Authorization: `Bearer ${accessToken}` },
      }, isProfile);
    },
  };
}
