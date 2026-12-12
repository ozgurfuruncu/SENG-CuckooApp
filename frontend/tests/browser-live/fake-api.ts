import type { Page, Route } from "@playwright/test";

export type FakeRole = "EMPLOYER" | "TASK_TAKER";

/** GET /me answers: a profile role, an expired token (401) or a network failure. */
export type MeReply = FakeRole | "expired" | "network";

const SESSION_KEY = "cuckoo.session";

const profile = (role: FakeRole) => ({
  id: role === "EMPLOYER" ? "USER-101" : "USER-202",
  role,
  operatingCity: role === "EMPLOYER" ? null : "Ankara",
  occupation: null,
  skills: [],
  selfDeclared: true,
});

const json = (route: Route, status: number, body: unknown) =>
  route.fulfill({
    status,
    contentType:
      status >= 400 ? "application/problem+json" : "application/json",
    body: JSON.stringify(body),
  });

/**
 * Stubs the live sign-in, profile and initial dashboard requests.
 * `me` is read on every GET /me, so a test can change it between page loads.
 */
export async function fakeIdentityApi(page: Page, initial: MeReply) {
  const api = { me: initial, meCalls: 0 };
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/auth/login"))
      return json(route, 200, { accessToken: "jwt-live", tokenType: "bearer" });
    if (path.endsWith("/me")) {
      api.meCalls += 1;
      if (api.me === "network") return route.abort("connectionrefused");
      if (api.me === "expired")
        return json(route, 401, {
          title: "Unauthorized",
          status: 401,
          code: "UNAUTHORIZED",
        });
      return json(route, 200, profile(api.me));
    }
    if (path.endsWith("/tasks") && route.request().method() === "GET")
      return json(route, 200, []);
    return json(route, 404, { title: "Not Found", status: 404, code: "NOT_FOUND" });
  });
  return api;
}

export async function signInLive(page: Page, email = "live@example.test") {
  await page.goto("/signin");
  await page.getByLabel("E-posta adresi").fill(email);
  await page.getByLabel("Parola", { exact: true }).fill("Parola1234");
  await page.getByRole("button", { name: "Giriş yap" }).click();
}

export async function storedSession(page: Page) {
  return page.evaluate((key) => sessionStorage.getItem(key), SESSION_KEY);
}
