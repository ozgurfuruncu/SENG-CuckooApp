import { expect, test } from "@playwright/test";
import { fakeIdentityApi, signInLive } from "./fake-api";

const task = {
  id: "TASK-001",
  employerId: "USER-101",
  assignedWorkerId: null,
  title: "Exterior photo check",
  description: "A vehicle exterior photo task.",
  city: "Ankara",
  category: "VEHICLE_PHOTO_CHECK",
  proposedCompensation: 0,
  requiredEvidence: "Front and rear photographs",
  permissionConfirmed: true,
  requestedBy: null,
  status: "OPEN",
  paymentSimulationStatus: "NOT_HELD",
  createdAt: "2026-12-13T00:00:00Z",
};

const application = {
  id: "APP-001",
  taskId: task.id,
  workerId: "USER-202",
  note: "Available today",
  submittedAt: task.createdAt,
};

test("the employer loads applicants, selects one, and places the simulated hold", async ({ page }) => {
  await fakeIdentityApi(page, "EMPLOYER");
  let current: { status: string; assignedWorkerId: string | null; paymentSimulationStatus: string } = task;
  await page.route(/\/api\/v1\/tasks(?:\/|\?|$)/u, async (route) => {
    const request = route.request();
    const { pathname } = new URL(request.url());
    expect(request.headers()["authorization"]).toBe("Bearer jwt-live");
    if (pathname.endsWith("/assignment")) {
      expect(request.method()).toBe("POST");
      expect(request.postDataJSON()).toEqual({ applicationId: application.id });
      current = { ...current, status: "ASSIGNED", assignedWorkerId: application.workerId };
      return route.fulfill({ json: { ...task, ...current } });
    }
    if (pathname.endsWith("/hold")) {
      expect(request.method()).toBe("POST");
      current = { ...current, paymentSimulationStatus: "HELD_SIMULATED" };
      return route.fulfill({ json: { taskId: task.id, status: "HELD_SIMULATED" } });
    }
    if (pathname.endsWith("/applications")) return route.fulfill({ json: [application] });
    const item = { ...task, ...current };
    return route.fulfill({ json: pathname.endsWith("/tasks") ? [item] : item });
  });

  await signInLive(page);
  await page.getByRole("link", { name: /Exterior photo check/ }).click();
  await expect(page.getByText(application.note)).toBeVisible();
  await page.getByRole("button", { name: /görevi ata/ }).click();
  await expect(page.getByText("Görev atandı.")).toBeVisible();
  await page.getByRole("button", { name: "Bekletmeyi kaydet" }).click();
  await expect(page.getByText("Simüle ödeme bekletmeye alındı.")).toBeVisible();
  await expect(page.getByRole("link", { name: /kanıtları incele/i })).toHaveCount(0);
});

test("the task taker filters open tasks and applies using the authenticated API", async ({ page }) => {
  await fakeIdentityApi(page, "TASK_TAKER");
  await page.route(/\/api\/v1\/tasks(?:\/|\?|$)/u, async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    expect(request.headers()["authorization"]).toBe("Bearer jwt-live");
    if (url.pathname.endsWith("/applications")) {
      expect(request.method()).toBe("POST");
      expect(request.postDataJSON()).toEqual({ note: application.note });
      return route.fulfill({ status: 201, json: application });
    }
    if (url.pathname.endsWith("/tasks")) {
      const matched = url.searchParams.get("city") === task.city
        && url.searchParams.get("status") === "OPEN";
      return route.fulfill({ json: matched ? [task] : [] });
    }
    return route.fulfill({ json: task });
  });

  await signInLive(page);
  await page.getByRole("link", { name: "Görev bul" }).last().click();
  await expect(page.getByText("Bu şehirde başvuruya açık görev yok")).toBeVisible();
  await page.getByLabel("Şehir", { exact: true }).fill(task.city);
  await page.getByRole("button", { name: "Ara", exact: true }).click();
  await page.getByRole("link", { name: /Exterior photo check/ }).click();
  await page.getByLabel("Başvuru notu").fill(application.note);
  await page.getByRole("button", { name: "Göreve başvur" }).click();
  await expect(page.getByText("Başvuru gönderildi")).toBeVisible();
});
