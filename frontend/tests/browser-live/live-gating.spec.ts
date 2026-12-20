import { expect, test } from "@playwright/test";
import { fakeIdentityApi, signInLive } from "./fake-api";

test("live mode hides demo account controls when signed out", async ({
  page,
}) => {
  await fakeIdentityApi(page, "EMPLOYER");
  for (const path of ["/signin", "/employer", "/taker"]) {
    await page.goto(path);
    await expect(page.getByLabel("Demo hesabı seç")).toHaveCount(0);
    await expect(
      page.getByRole("button", { name: /demosunu dene/ }),
    ).toHaveCount(0);
    await expect(
      page.getByRole("button", { name: "Demoyu sıfırla" }),
    ).toHaveCount(0);
  }
  const main = page.getByRole("main");
  await expect(main.getByText("Giriş yapmanız gerekiyor")).toBeVisible();
  await main.getByRole("link", { name: "Giriş yap" }).click();
  await expect(page).toHaveURL(/\/signin$/);
});

test("the employer dashboard requires an EMPLOYER API profile", async ({
  page,
}) => {
  await fakeIdentityApi(page, "EMPLOYER");
  await signInLive(page);
  await expect(page).toHaveURL(/\/employer$/);
  const main = page.getByRole("main");
  await expect(main.getByRole("heading", { name: /Hoş geldiniz/ })).toBeVisible();

  await page.goto("/taker");
  await expect(
    main.getByText("Bu ekran görev alanlara yöneliktir"),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: /demosunu dene/ }),
  ).toHaveCount(0);
  await main.getByRole("link", { name: "Kendi panelinize dönün" }).click();
  await expect(page).toHaveURL(/\/employer$/);
});

test("the task taker dashboard requires a TASK_TAKER API profile", async ({
  page,
}) => {
  await fakeIdentityApi(page, "TASK_TAKER");
  await signInLive(page);
  await expect(page).toHaveURL(/\/taker$/);

  await page.goto("/employer/tasks/new");
  const main = page.getByRole("main");
  await expect(main.getByText("Bu ekran işverenlere yöneliktir")).toBeVisible();
  await expect(main.getByLabel("Görev başlığı")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: /demosunu dene/ }),
  ).toHaveCount(0);
});
