import { expect, test, type Page, type Route } from "@playwright/test";
import type { TaskSummary } from "../../src/api/workflow";
import { fakeIdentityApi, signInLive, type FakeRole } from "./fake-api";

const TASK_ID = "TASK-303";
const EMPLOYER_PATH = `/employer/tasks/${TASK_ID}`;
const TAKER_PATH = `/taker/tasks/${TASK_ID}`;
const API_PATH = `/api/v1/tasks/${TASK_ID}`;
const TITLE = "Exterior evidence check";
const NOTE = "The front exterior is visible.";
const REVISED_NOTE = "The rear exterior is visible.";
const REASON = "Please include the rear exterior.";
const PNG = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNQMnYBAAEUAJrDMPi0AAAAAElFTkSuQmCC", "base64");

function fixture(assignedWorkerId = "USER-202") {
  const task: TaskSummary = {
    id: TASK_ID,
    employerId: "USER-101",
    assignedWorkerId,
    title: TITLE,
    description: "A vehicle exterior photo task.",
    city: "Ankara",
    category: "VEHICLE_PHOTO_CHECK",
    proposedCompensation: 0,
    requiredEvidence: "Front and rear photographs",
    permissionConfirmed: true,
    requestedBy: null,
    status: "ASSIGNED",
    paymentStatus: "NOT_FUNDED",
    createdAt: "2026-12-13T00:00:00Z",
  };
  const submissions: ReturnType<typeof submission>[] = [];
  return { task, submissions, photoReads: 0, privateRequests: 0 };
}

function submission(index: number, notes: string) {
  return {
    id: `EVD-${index}`,
    taskId: TASK_ID,
    workerId: "USER-202",
    notes,
    photoCount: 1,
    photos: [{ id: `PHOTO-${index}`, mediaType: "image/png" }],
    submittedAt: "2026-12-13T01:00:00Z",
    revisionReason: null as string | null,
  };
}

function forbid(route: Route) {
  return route.fulfill({
    status: 403,
    contentType: "application/problem+json",
    json: { title: "Forbidden", status: 403, code: "FORBIDDEN" },
  });
}

async function stubTaskApi(page: Page, role: FakeRole, state: ReturnType<typeof fixture>) {
  await fakeIdentityApi(page, role);
  const employer = role === "EMPLOYER";
  const participant = employer || state.task.assignedWorkerId === "USER-202";
  await page.route(/\/api\/v1\/tasks(?:\/|\?|$)/u, async (route) => {
    const request = route.request();
    const pathname = new URL(request.url()).pathname;
    expect(request.headers()["authorization"]).toBe("Bearer jwt-live");
    if (pathname === "/api/v1/tasks") return route.fulfill({ json: participant ? [state.task] : [] });
    if (pathname === API_PATH) return participant ? route.fulfill({ json: state.task }) : forbid(route);
    if (pathname === `${API_PATH}/payment`) {
      expect(employer && request.method() === "POST").toBe(true);
      state.task.paymentStatus = "FIRST_HALF_RELEASED";
      return route.fulfill({ json: { taskId: TASK_ID, status: "FIRST_HALF_RELEASED", provider: "SIMULATED", totalAmount: 0, releasedToTaker: 0, heldAmount: 0, refundedToEmployer: 0 } });
    }

    state.privateRequests += 1;
    if (!participant) return forbid(route);
    if (pathname === `${API_PATH}/evidence` && request.method() === "GET") {
      return route.fulfill({ json: state.submissions });
    }
    if (pathname === `${API_PATH}/evidence`) {
      expect(employer).toBe(false);
      expect(request.method()).toBe("POST");
      expect(state.task.paymentStatus).toBe("FIRST_HALF_RELEASED");
      expect(["ASSIGNED", "REVISION_REQUESTED"]).toContain(state.task.status);
      const contentType = request.headers()["content-type"];
      expect(contentType).toMatch(/^multipart\/form-data; boundary=/u);
      const data = await new Response(request.postDataBuffer(), {
        headers: { "Content-Type": contentType },
      }).formData();
      const notes = state.submissions.length === 0 ? NOTE : REVISED_NOTE;
      expect(data.get("notes")).toBe(notes);
      expect(data.get("permissionConfirmed")).toBe("true");
      const file = data.get("photos");
      expect(file).toBeInstanceOf(File);
      expect((file as File).type).toBe("image/png");
      expect(data.getAll("photos")).toHaveLength(1);
      const created = submission(state.submissions.length + 1, notes);
      state.submissions.unshift(created);
      state.task.status = "EVIDENCE_SUBMITTED";
      return route.fulfill({ status: 201, json: created });
    }
    if (pathname === `${API_PATH}/review`) {
      expect(employer && request.method() === "POST").toBe(true);
      expect(state.task.status).toBe("EVIDENCE_SUBMITTED");
      const latest = state.submissions[0]!;
      if (state.submissions.length === 1) {
        expect(request.postDataJSON()).toEqual({
          evidenceId: latest.id, decision: "REQUEST_REVISION", note: REASON,
        });
        latest.revisionReason = REASON;
        state.task.status = "REVISION_REQUESTED";
      } else {
        expect(request.postDataJSON()).toMatchObject({ evidenceId: latest.id, decision: "APPROVE" });
        state.task.status = "COMPLETED";
        state.task.paymentStatus = "FULLY_RELEASED";
      }
      return route.fulfill({ json: state.task });
    }
    const validPhoto = state.submissions.some((item) =>
      pathname === `${API_PATH}/evidence/${item.id}/photos/${item.photos[0]!.id}`,
    );
    expect(validPhoto && request.method() === "GET").toBe(true);
    state.photoReads += 1;
    return route.fulfill({ contentType: "image/png", body: PNG });
  });
}

async function sendEvidence(page: Page, notes: string, resubmission = false) {
  await page.getByLabel("Kanıt fotoğrafları").setInputFiles({ name: "exterior.png", mimeType: "image/png", buffer: PNG });
  await page.getByLabel("Gözle görülen ayrıntılar").fill(notes);
  await page.getByRole("checkbox", { name: /fotoğraf çekme ve paylaşma iznini doğruluyorum/i }).check();
  await page.getByRole("button", { name: resubmission ? "Kanıtı yeniden gönder" : "Kanıt gönder" }).click();
  await expect(page).toHaveURL(new RegExp(`${TAKER_PATH}$`, "u"));
}

test("both live roles complete the authenticated evidence and revision journey", async ({ page: employer, context }) => {
  const taker = await context.newPage();
  const state = fixture();
  await stubTaskApi(employer, "EMPLOYER", state);
  await stubTaskApi(taker, "TASK_TAKER", state);
  await signInLive(employer);
  await signInLive(taker);
  await employer.getByRole("link", { name: TITLE, exact: false }).click();
  await taker.getByRole("link", { name: TITLE, exact: false }).click();

  await expect(taker.getByText("İşverenin ödemesi bekleniyor")).toBeVisible();
  await expect(taker.getByRole("link", { name: "Kanıt gönder" })).toHaveCount(0);
  await employer.getByRole("button", { name: "Ödemeyi yap" }).click();
  await expect(employer.getByText("Kanıt bekleniyor")).toBeVisible();
  await taker.getByRole("button", { name: "Yenile" }).click();
  await taker.getByRole("link", { name: "Kanıt gönder" }).click();
  await sendEvidence(taker, NOTE);
  await expect(taker.getByText("İnceleme bekleniyor")).toBeVisible();
  await expect(taker.getByRole("link", { name: "Kanıt gönder" })).toHaveCount(0);

  await employer.getByRole("button", { name: "Yenile" }).click();
  await employer.getByRole("link", { name: "Kanıtları incele" }).click();
  await expect(employer.getByText(NOTE)).toBeVisible();
  const photo = employer.getByRole("img", { name: "Kanıt fotoğrafı 1" }).first();
  await expect(photo).toBeVisible();
  await expect.poll(() => photo.evaluate((image: HTMLImageElement) => image.naturalWidth)).toBe(1);
  await employer.getByLabel("İnceleme notu").fill(REASON);
  await employer.getByRole("button", { name: "Düzeltme iste" }).click();
  await expect.poll(() => state.task.status).toBe("REVISION_REQUESTED");

  await taker.getByRole("button", { name: "Yenile" }).click();
  await expect(taker.getByText(REASON, { exact: true })).toBeVisible();
  await taker.getByRole("link", { name: "Kanıtı düzelt" }).click();
  await expect(taker.getByText(REASON, { exact: false }).first()).toBeVisible();
  await sendEvidence(taker, REVISED_NOTE, true);

  await employer.goto(EMPLOYER_PATH);
  await employer.getByRole("link", { name: "Kanıtları incele" }).click();
  await expect(employer.getByText(REVISED_NOTE)).toBeVisible();
  await employer.getByRole("button", { name: "Onayla ve tamamla" }).click();
  await expect(employer).toHaveURL(new RegExp(`${EMPLOYER_PATH}/completed$`, "u"));
  await expect(employer.getByRole("heading", { name: "Görev tamamlandı" }).first()).toBeVisible();
  await taker.getByRole("button", { name: "Yenile" }).click();
  await expect(taker.getByText("Kalan yarı da size ödendi.", { exact: true })).toBeVisible();
  expect(state.photoReads).toBeGreaterThan(0);
});

test("a stale review refreshes evidence and preserves the entered reason", async ({ page }) => {
  const state = fixture();
  state.task.status = "EVIDENCE_SUBMITTED";
  state.task.paymentStatus = "FIRST_HALF_RELEASED";
  state.submissions.push(submission(1, NOTE));
  await stubTaskApi(page, "EMPLOYER", state);
  let attempts = 0;
  await page.route(`**${API_PATH}/review`, async (route) => {
    attempts += 1;
    expect(route.request().postDataJSON()).toEqual({ evidenceId: "EVD-1", decision: "REQUEST_REVISION", note: REASON });
    state.submissions.unshift(submission(2, REVISED_NOTE));
    return route.fulfill({
      status: 409,
      contentType: "application/problem+json",
      json: { title: "Evidence changed", status: 409, code: "EVIDENCE_REVIEW_CONFLICT" },
    });
  });

  await signInLive(page);
  await page.getByRole("link", { name: TITLE, exact: false }).click();
  await page.getByRole("link", { name: "Kanıtları incele" }).click();
  await expect(page.getByText(NOTE)).toBeVisible();
  await page.getByLabel("İnceleme notu").fill(REASON);
  await page.getByRole("button", { name: "Düzeltme iste" }).click();
  await expect(page.getByText(REVISED_NOTE)).toBeVisible();
  await expect(page.getByLabel("İnceleme notu")).toHaveValue(REASON);
  await expect(page.getByRole("button", { name: "Düzeltme iste" })).toBeEnabled();
  expect(attempts).toBe(1);
});

test("an unassigned task taker cannot open the upload page or request private evidence", async ({ page }) => {
  const state = fixture("USER-303");
  state.task.status = "EVIDENCE_SUBMITTED";
  state.task.paymentStatus = "FIRST_HALF_RELEASED";
  state.submissions.push(submission(1, NOTE));
  await stubTaskApi(page, "TASK_TAKER", state);
  await signInLive(page);
  await expect(page).toHaveURL(/\/taker$/u);
  await page.goto(`${TAKER_PATH}/evidence`);
  await expect(page.getByRole("button", { name: "Tekrar dene" })).toBeVisible();
  await expect(page.getByLabel("Kanıt fotoğrafları")).toHaveCount(0);
  await expect(page.getByText(NOTE)).toHaveCount(0);
  expect(state.privateRequests).toBe(0);
});
