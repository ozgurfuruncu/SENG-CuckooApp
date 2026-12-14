import { expect, test } from "@playwright/test";
import { signInLive } from "./fake-api";

test("live profile saves partial updates and restores cleared values on sign-in", async ({ page }) => {
  let profile = {
    id: "USER-202",
    role: "TASK_TAKER",
    operatingCity: "Ankara",
    occupation: "Fotoğrafçı",
    skills: ["Fotoğrafçılık"],
    selfDeclared: true,
  };
  const patches: unknown[] = [];
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path === "/api/v1/auth/login") {
      await route.fulfill({ json: { accessToken: "jwt-live", tokenType: "bearer" } });
      return;
    }
    if (path !== "/api/v1/me") return route.abort();
    expect(request.headers()["authorization"]).toBe("Bearer jwt-live");
    if (request.method() === "PATCH") {
      const update = request.postDataJSON();
      patches.push(update);
      profile = { ...profile, ...update };
    }
    await route.fulfill({ json: profile });
  });

  await signInLive(page);
  await expect(page).toHaveURL(/\/taker$/);
  await page.goto("/taker/profile");
  const city = page.getByRole("textbox", { name: /Çalışma şehri/ });
  const occupation = page.getByRole("textbox", { name: /Meslek/ });
  const skills = page.getByRole("textbox", { name: /Beceriler/ });
  const save = page.getByRole("button", { name: "Profili kaydet" });
  await expect(city).toHaveValue("Ankara");
  await expect(occupation).toHaveValue("Fotoğrafçı");

  await city.fill("   ");
  await save.click();
  await expect(page.getByText("Çalışma şehri 2–100 karakter olmalı.")).toBeVisible();
  expect(patches).toEqual([]);

  await city.fill("Ankara");
  await occupation.fill("");
  await save.click();
  await expect(page.getByText("Profil kaydedildi.")).toBeVisible();
  expect(patches).toEqual([{ occupation: null }]);
  await expect(skills).toHaveValue("Fotoğrafçılık");

  await city.fill("");
  await skills.fill("");
  await save.click();
  await expect.poll(() => patches).toEqual([{ occupation: null }, { operatingCity: null, skills: [] }]);

  await page.evaluate(() => sessionStorage.clear());
  await signInLive(page);
  await expect(page).toHaveURL(/\/taker$/);
  await page.goto("/taker/profile");
  await expect(city).toHaveValue("");
  await expect(occupation).toHaveValue("");
  await expect(skills).toHaveValue("");
  expect(patches).toHaveLength(2);
});
