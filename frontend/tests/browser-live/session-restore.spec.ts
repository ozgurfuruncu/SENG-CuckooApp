import { expect, test } from "@playwright/test";
import { fakeIdentityApi, signInLive, storedSession } from "./fake-api";

test("a valid session survives a dashboard reload", async ({ page }) => {
  const api = await fakeIdentityApi(page, "EMPLOYER");
  await signInLive(page);
  await expect(page).toHaveURL(/\/employer$/);

  await page.reload();
  await expect(page).toHaveURL(/\/employer$/);
  await expect(
    page.getByRole("main").getByRole("heading", { name: /Hoş geldiniz/ }),
  ).toBeVisible();
  expect(api.meCalls).toBe(2);
});

test("an expired session on reload returns to sign-in with an expiry notice", async ({
  page,
}) => {
  const api = await fakeIdentityApi(page, "TASK_TAKER");
  await signInLive(page);
  await expect(page).toHaveURL(/\/taker$/);

  api.me = "expired";
  await page.reload();
  await expect(page).toHaveURL(/\/signin$/);
  await expect(page.getByText("Oturumunuzun süresi doldu")).toBeVisible();
  expect(await storedSession(page)).toBeNull();

  api.me = "TASK_TAKER";
  await page.getByLabel("E-posta adresi").fill("live@example.test");
  await page.getByLabel("Parola", { exact: true }).fill("Parola1234");
  await page.getByRole("button", { name: "Giriş yap" }).click();
  await expect(page).toHaveURL(/\/taker$/);
});

test("a temporary network failure on reload keeps the session and offers a retry", async ({
  page,
}) => {
  const api = await fakeIdentityApi(page, "EMPLOYER");
  await signInLive(page);
  await expect(page).toHaveURL(/\/employer$/);

  api.me = "network";
  await page.reload();
  const main = page.getByRole("main");
  await expect(main.getByText("Oturumunuz doğrulanamadı")).toBeVisible();
  await expect(page).toHaveURL(/\/employer$/);
  expect(await storedSession(page)).not.toBeNull();

  api.me = "EMPLOYER";
  await main.getByRole("button", { name: "Tekrar dene" }).click();
  await expect(main.getByRole("heading", { name: /Hoş geldiniz/ })).toBeVisible();
});
