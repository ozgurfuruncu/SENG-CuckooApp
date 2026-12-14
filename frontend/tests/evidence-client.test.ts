import assert from "node:assert/strict";
import test from "node:test";

import { toUiError } from "../src/api/errors.ts";
import { createWorkflow } from "../src/api/workflow.ts";

const baseUrl = "https://api.test/api/v1";
const submission = {
  id: "submission/1",
  taskId: "task/1",
  workerId: "worker-1",
  notes: "The front and rear are visible.",
  submittedAt: "2026-12-14T10:00:00Z",
  photoCount: 2,
  revisionReason: null,
  photos: [
    { id: "photo#1", mediaType: "image/png" },
    { id: "photo#2", mediaType: "image/jpeg" },
  ],
};
const task = {
  id: submission.taskId,
  employerId: "employer-1",
  assignedWorkerId: submission.workerId,
  title: "Photograph the vehicle",
  description: "Take permitted exterior photographs.",
  city: "Ankara",
  category: "VEHICLE_PHOTO_CHECK",
  proposedCompensation: 250,
  requiredEvidence: "Front and rear views",
  permissionConfirmed: true,
  createdAt: "2026-12-14T09:00:00Z",
  status: "REVISION_REQUESTED",
  paymentStatus: "FIRST_HALF_RELEASED",
};

function fakeWorkflow(responses: Response[], signedIn = true) {
  const calls: { url: string; init?: RequestInit }[] = [];
  const workflow = createWorkflow({
    baseUrl,
    session: { read: () => signedIn ? { accessToken: "test-token", email: "test@example.test" } : null },
    async fetch(input, init) {
      calls.push({ url: String(input), init });
      const response = responses.shift();
      assert.ok(response, "Unexpected fetch");
      return response;
    },
  });
  return { calls, workflow };
}

function problem(status: number, code: string) {
  return Response.json({ status, code, title: "Internal title", detail: "Internal detail" }, {
    status,
    headers: { "Content-Type": "application/problem+json" },
  });
}

test("evidence upload sends the bearer token and repeated multipart photos with an automatic boundary", async () => {
  const files = [new File(["first photo bytes"], "front.png", { type: "image/png" }),
    new File(["second photo bytes"], "rear.jpg", { type: "image/jpeg" })];
  const { calls, workflow } = fakeWorkflow([Response.json(submission, { status: 201 })]);

  const result = await workflow.submitEvidence(submission.taskId, {
    photos: files,
    notes: submission.notes,
    permissionConfirmed: true,
  });

  assert.deepEqual(result, { ok: true, data: submission });
  const [{ url, init }] = calls;
  assert.equal(url, `${baseUrl}/tasks/task%2F1/evidence`);
  assert.equal(init?.method, "POST");
  assert.equal(new Headers(init?.headers).get("Authorization"), "Bearer test-token");
  assert.equal(new Headers(init?.headers).has("Content-Type"), false);
  assert.ok(init?.body instanceof FormData);
  assert.deepEqual(init.body.getAll("photos"), files);
  assert.equal(init.body.get("notes"), submission.notes);
  assert.equal(init.body.get("permissionConfirmed"), "true");
  assert.match(new Request(url, init).headers.get("Content-Type") ?? "", /multipart\/form-data; boundary=/u);
});

test("evidence list preserves revision reasons and rejects malformed photo metadata", async () => {
  const revised = { ...submission, revisionReason: "Show the rear in better light." };
  const inconsistent = { ...submission, photoCount: 1 };
  const { calls, workflow } = fakeWorkflow([Response.json([revised]), Response.json([inconsistent])]);

  assert.deepEqual(await workflow.listEvidence(submission.taskId), { ok: true, data: [revised] });
  assert.equal(calls[0].url, `${baseUrl}/tasks/task%2F1/evidence`);
  assert.equal(calls[0].init?.method, "GET");
  assert.equal(new Headers(calls[0].init?.headers).get("Authorization"), "Bearer test-token");
  assert.deepEqual(await workflow.listEvidence(submission.taskId), {
    ok: false, failure: { kind: "invalid-response", status: 200 },
  });
});

test("evidence photo returns authenticated image bytes and forwards the abort signal", async () => {
  const signal = new AbortController().signal;
  const bytes = new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10]);
  const { calls, workflow } = fakeWorkflow([new Response(bytes, { headers: { "Content-Type": "image/png" } })]);

  const result = await workflow.getEvidencePhoto(submission.taskId, submission.id, submission.photos[0].id, signal);

  assert.ok(result.ok);
  assert.equal(result.data.type, "image/png");
  assert.deepEqual(new Uint8Array(await result.data.arrayBuffer()), bytes);
  assert.equal(calls[0].url, `${baseUrl}/tasks/task%2F1/evidence/submission%2F1/photos/photo%231`);
  assert.equal(calls[0].init?.signal, signal);
  const headers = new Headers(calls[0].init?.headers);
  assert.equal(headers.get("Authorization"), "Bearer test-token");
  assert.equal(headers.get("Accept"), "image/jpeg, image/png");
});

test("evidence photo rejects unexpected success content and preserves the JSON problem on failure", async () => {
  const { workflow } = fakeWorkflow([Response.json({}), problem(404, "EVIDENCE_PHOTO_NOT_FOUND")]);
  const getPhoto = () => workflow.getEvidencePhoto(submission.taskId, submission.id, submission.photos[0].id);

  assert.deepEqual(await getPhoto(), { ok: false, failure: { kind: "invalid-response", status: 200 } });
  const missing = await getPhoto();
  assert.ok(!missing.ok);
  assert.deepEqual(toUiError(missing.failure), { code: "NOT_FOUND", message: "Kanıt fotoğrafı bulunamadı." });
});

test("evidence review sends the displayed ID and reason, and returns the updated task", async () => {
  const completed = { ...task, status: "COMPLETED", paymentStatus: "FULLY_RELEASED" };
  const { calls, workflow } = fakeWorkflow([Response.json(task), Response.json(completed)]);
  const revision = { decision: "REQUEST_REVISION", evidenceId: submission.id, note: "Show the rear." } as const;
  const approval = { decision: "APPROVE", evidenceId: "submission/2" } as const;

  assert.deepEqual(await workflow.reviewEvidence(submission.taskId, revision), { ok: true, data: task });
  assert.deepEqual(await workflow.reviewEvidence(submission.taskId, approval), { ok: true, data: completed });
  for (const [call, body] of [[calls[0], revision], [calls[1], approval]] as const) {
    assert.equal(call.url, `${baseUrl}/tasks/task%2F1/review`);
    assert.equal(call.init?.method, "POST");
    const headers = new Headers(call.init?.headers);
    assert.equal(headers.get("Authorization"), "Bearer test-token");
    assert.equal(headers.get("Content-Type"), "application/json");
    assert.deepEqual(JSON.parse(String(call.init?.body)), body);
  }
});

test("evidence state conflicts select stable friendly text without exposing server detail", async () => {
  const { calls, workflow } = fakeWorkflow([
    problem(409, "EVIDENCE_SUBMISSION_CONFLICT"),
    problem(409, "EVIDENCE_REVIEW_CONFLICT"),
  ]);
  const upload = await workflow.submitEvidence(submission.taskId, {
    photos: [], notes: submission.notes, permissionConfirmed: false,
  });
  const review = await workflow.reviewEvidence(submission.taskId, {
    decision: "APPROVE", evidenceId: submission.id,
  });

  const body = calls[0].init?.body;
  assert.ok(body instanceof FormData);
  assert.equal(body.get("permissionConfirmed"), "false");
  assert.ok(!upload.ok && !review.ok);
  assert.deepEqual(toUiError(upload.failure), { code: "CONFLICT", message: "Görevin mevcut durumunda kanıt gönderilemez." });
  assert.deepEqual(toUiError(review.failure), {
    code: "CONFLICT", message: "Kanıt veya görev durumu değişti. Güncel gönderimi kontrol edin.",
  });
});

test("evidence access without a stored session avoids the network", async () => {
  const { calls, workflow } = fakeWorkflow([], false);
  const result = await workflow.getEvidencePhoto(submission.taskId, submission.id, submission.photos[0].id);

  assert.ok(!result.ok);
  assert.equal(toUiError(result.failure).code, "UNAUTHORIZED");
  assert.deepEqual(calls, []);
});

test("funding posts to the payment endpoint and validates the milestone payment shape", async () => {
  const payment = {
    taskId: task.id, status: "FIRST_HALF_RELEASED", provider: "SIMULATED",
    totalAmount: 250, releasedToTaker: 125, heldAmount: 125, refundedToEmployer: 0,
    disclaimer: "No real money is moved.",
  };
  const { calls, workflow } = fakeWorkflow([Response.json(payment), Response.json({ ...payment, status: "HELD_SIMULATED" })]);
  assert.deepEqual(await workflow.fund(task.id), { ok: true, data: payment });
  assert.equal(calls[0].url, `${baseUrl}/tasks/task%2F1/payment`);
  assert.equal(calls[0].init?.method, "POST");
  assert.equal((await workflow.fund(task.id)).ok, false);
});

test("payment stats are read for the signed-in employer and provider failures get Turkish copy", async () => {
  const stats = {
    totalFunded: 151, releasedToTakers: 125.5, currentlyHeld: 25.5, refundedToEmployer: 0,
    tasksByPaymentStatus: { NOT_FUNDED: 1, FIRST_HALF_RELEASED: 1, FULLY_RELEASED: 1, REMAINDER_REFUNDED: 0 },
    disclaimer: "No real money is moved.",
  };
  const { calls, workflow } = fakeWorkflow([Response.json(stats), problem(502, "PAYMENT_PROVIDER_ERROR")]);
  assert.deepEqual(await workflow.paymentStats(), { ok: true, data: stats });
  assert.equal(calls[0].url, `${baseUrl}/me/payment-stats`);
  const failed = await workflow.fund(task.id);
  assert.equal(failed.ok, false);
  if (!failed.ok) assert.match(toUiError(failed.failure).message, /Ödeme sağlayıcısı/u);
});
