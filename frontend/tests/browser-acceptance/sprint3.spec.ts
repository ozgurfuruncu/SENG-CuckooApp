import { randomUUID } from "node:crypto";
import { expect, test, type Page } from "@playwright/test";

const password = "Sprint3-browser-fixture-only!";
const photo = {
  name: "synthetic.png",
  mimeType: "image/png",
  buffer: Buffer.from(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNQMnYBAAEUAJrDMPi0AAAAAElFTkSuQmCC",
    "base64",
  ),
};

async function apiResponse(
  page: Page, method: string, path: string, status: number, action: () => Promise<unknown>,
) {
  const [response] = await Promise.all([
    page.waitForResponse(
      (candidate) => candidate.request().method() === method
        && new URL(candidate.url()).pathname === `/api/v1${path}`,
      { timeout: 15_000 },
    ),
    action(),
  ]);
  expect(response.status(), `${method} ${path}`).toBe(status);
  return response.json();
}

async function signUp(page: Page, role: "EMPLOYER" | "TASK_TAKER") {
  const email = `${randomUUID()}@example.com`;
  await page.goto("/signup");
  await page.locator("#email").fill(email);
  await page.locator("#password").fill(password);
  await page.locator("#role").selectOption(role);
  const city = role === "TASK_TAKER" ? "İzmir" : null;
  if (city) {
    const cityField = page.locator("#registration-city");
    let submissions = 0;
    page.on("request", (request) => {
      if (request.method() === "POST" && new URL(request.url()).pathname === "/api/v1/auth/register") {
        submissions++;
      }
    });
    await page.locator("button[type=submit]").click();
    await expect(cityField).toHaveAttribute("aria-invalid", "true");
    await expect(page).toHaveURL(/\/signup$/u);
    expect(submissions).toBe(0);
    await cityField.fill(city);
  }
  const profile = await apiResponse(page, "POST", "/auth/register", 201,
    () => page.locator("button[type=submit]").click());
  expect(profile.operatingCity).toBe(city);
  await expect(page).toHaveURL(/\/signin$/u);
  await page.locator("#email").fill(email);
  await page.locator("#password").fill(password);
  const session = await apiResponse(page, "POST", "/auth/login", 200,
    () => page.locator("button[type=submit]").click());
  await expect(page).toHaveURL(role === "EMPLOYER" ? /\/employer$/u : /\/taker$/u);
  return { id: profile.id as string, token: session.accessToken as string };
}

async function submitEvidence(page: Page, path: string, notes: string, resubmission = false) {
  await page.getByLabel("Kanıt fotoğrafları").setInputFiles(photo);
  await page.getByLabel("Gözle görülen ayrıntılar").fill(notes);
  await page.getByLabel("Fotoğraf çekme ve paylaşma iznini doğruluyorum").check();
  return apiResponse(page, "POST", `${path}/evidence`, 201,
    () => page.getByRole("button", { name: resubmission ? "Kanıtı yeniden gönder" : "Kanıt gönder", exact: true }).click());
}

test("live roles complete private evidence, revision and simulated release", async ({ browser, baseURL }) => {
  const [employer, taker, outsider] = await Promise.all([
    browser.newPage({ baseURL }), browser.newPage({ baseURL }), browser.newPage({ baseURL }),
  ]);
  try {
    const owner = await signUp(employer, "EMPLOYER");
    const worker = await signUp(taker, "TASK_TAKER");
    const unrelated = await signUp(outsider, "TASK_TAKER");
    await expect(employer.getByText("Canlı API", { exact: true })).toBeVisible();

    await taker.goto("/taker/profile");
    await taker.locator("#operatingCity").fill("Ankara");
    const updated = await apiResponse(taker, "PATCH", "/me", 200,
      () => taker.locator("button[type=submit]").click());
    expect(updated).toMatchObject({ id: worker.id, operatingCity: "Ankara" });
    await taker.reload();
    await expect(taker.locator("#operatingCity")).toHaveValue("Ankara");

    const taskTitle = `Sprint 3 exterior check ${randomUUID().slice(0, 8)}`;
    await employer.goto("/employer/tasks/new");
    await employer.locator("#title").fill(taskTitle);
    await employer.locator("#description").fill("Exterior photographs with permission at the agreed location.");
    await employer.locator("#city").selectOption("Ankara");
    await employer.locator("#proposedCompensation").fill("0");
    await employer.locator("#requiredEvidence").fill("Front and rear photographs");
    await employer.locator("#permissionConfirmed").check();
    const task = await apiResponse(employer, "POST", "/tasks", 201,
      () => employer.locator("button[type=submit]").click());
    const path = `/tasks/${task.id}`;
    expect(task.status).toBe("OPEN");
    await expect(employer).toHaveURL(`${baseURL}/employer${path}`);

    await taker.goto("/taker/find");
    await taker.locator("#filter-city").fill("Ankara");
    await taker.getByRole("button", { name: "Ara", exact: true }).click();
    await taker.getByRole("link", { name: new RegExp(taskTitle) }).click();
    const applicationNote = "Available for the exterior visit";
    await taker.getByLabel("Başvuru notu").fill(applicationNote);
    const application = await apiResponse(taker, "POST", `${path}/applications`, 201,
      () => taker.getByRole("button", { name: "Göreve başvur", exact: true }).click());
    expect(application.workerId).toBe(worker.id);

    await employer.reload();
    await expect(employer.getByText(applicationNote)).toBeVisible();
    const assigned = await apiResponse(employer, "POST", `${path}/assignment`, 200,
      () => employer.getByRole("button", { name: /görevi ata/iu }).click());
    expect(assigned.assignedWorkerId).toBe(worker.id);
    const held = await apiResponse(employer, "POST", `${path}/payment-simulation/hold`, 200,
      () => employer.getByRole("button", { name: "Bekletmeyi kaydet" }).click());
    expect(held.status).toBe("HELD_SIMULATED");

    await taker.reload();
    await taker.getByRole("link", { name: "Kanıt gönder", exact: true }).click();
    const first = await submitEvidence(taker, path, "The front exterior condition is visible.");
    expect(first).toMatchObject({ workerId: worker.id, photoCount: 1 });
    const photoPath = `/api/v1${path}/evidence/${first.id}/photos/${first.photos[0].id}`;
    const outsiderHeaders = { Authorization: `Bearer ${unrelated.token}` };
    expect((await outsider.request.get(`/api/v1${path}/evidence`, { headers: outsiderHeaders })).status()).toBe(403);
    expect((await outsider.request.get(photoPath, { headers: outsiderHeaders })).status()).toBe(403);

    await employer.reload();
    await employer.getByRole("link", { name: "Kanıtları incele", exact: true }).click();
    await expect(employer.getByAltText("Kanıt fotoğrafı 1").first()).toHaveJSProperty("naturalWidth", 1);
    const reason = "Please include the rear exterior.";
    await employer.getByLabel("İnceleme notu").fill(reason);
    const revised = await apiResponse(employer, "POST", `${path}/review`, 200,
      () => employer.getByRole("button", { name: "Düzeltme iste", exact: true }).click());
    expect(revised).toMatchObject({ status: "REVISION_REQUESTED", paymentSimulationStatus: "HELD_SIMULATED" });

    await taker.goto(`/taker${path}`);
    await taker.getByRole("link", { name: "Kanıtı düzelt", exact: true }).click();
    await expect(taker.getByText(reason, { exact: true })).toBeVisible();
    const second = await submitEvidence(taker, path, "The rear exterior condition is now visible.", true);
    expect(second.id).not.toBe(first.id);

    await employer.goto(`/employer${path}`);
    await employer.getByRole("link", { name: "Kanıtları incele", exact: true }).click();
    await expect(employer.getByText(second.notes, { exact: true }).first()).toBeVisible();
    const completed = await apiResponse(employer, "POST", `${path}/review`, 200,
      () => employer.getByRole("button", { name: "Onayla ve tamamla", exact: true }).click());
    expect(completed).toMatchObject({ status: "COMPLETED", paymentSimulationStatus: "RELEASED_SIMULATED" });

    await expect(employer).toHaveURL(`${baseURL}/employer${path}/completed`);
    await Promise.all([employer.reload(), taker.goto(`/taker${path}`)]);
    for (const [participant, token] of [[employer, owner.token], [taker, worker.token]] as const) {
      await expect(participant.getByText("Serbest bırakıldı", { exact: false }).first()).toBeVisible();
      const persisted = await participant.request.get(`/api/v1${path}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      expect(persisted.status()).toBe(200);
      expect(await persisted.json()).toMatchObject({ status: "COMPLETED", paymentSimulationStatus: "RELEASED_SIMULATED" });
    }
  } finally {
    await Promise.all([employer.close(), taker.close(), outsider.close()]);
  }
});
