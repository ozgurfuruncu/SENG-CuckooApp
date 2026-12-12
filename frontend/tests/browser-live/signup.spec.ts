import { expect, test } from "@playwright/test";
import { storedSession } from "./fake-api";

test("live signup shows success on sign-in and starts no session", async ({ page }) => {
  const operations: string[] = [];
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    operations.push(`${request.method()} ${path}`);
    if (path !== "/api/v1/auth/register") return route.abort();
    expect(request.postDataJSON()).toMatchObject({
      email: "taker@example.com",
      role: "TASK_TAKER",
      operatingCity: "Ürgüp",
    });
    await route.fulfill({
      status: 201,
      json: { id: "USER-202", role: "TASK_TAKER", operatingCity: "Ürgüp", selfDeclared: true },
    });
  });

  await page.goto("/signup");
  await page.getByLabel("E-posta adresi").fill("taker@example.com");
  await page.getByLabel("Parola", { exact: true }).fill("Parola1234");
  await page.getByLabel("Hesap türü").selectOption("TASK_TAKER");
  const city = page.getByRole("textbox", { name: /Çalışma şehri/ });
  await expect(city).toHaveAttribute("maxlength", "100");
  await city.fill("Ürgüp");
  await page.getByRole("button", { name: "Kayıt ol", exact: true }).click();

  await expect(page).toHaveURL(/\/signin$/);
  await expect(page.getByRole("status").getByText("Hesabınız oluşturuldu. Giriş yapabilirsiniz.")).toBeVisible();
  expect(operations).toEqual(["POST /api/v1/auth/register"]);
  expect(await storedSession(page)).toBeNull();
});
