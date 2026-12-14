import { createApiRequest, type ApiOptions, type ClientResult } from "./client.ts";
import { API_BASE_URL, sessionStore } from "./live.ts";
import type { SessionStore } from "./session.ts";

const statuses = ["OPEN", "ASSIGNED", "EVIDENCE_SUBMITTED", "REVISION_REQUESTED", "COMPLETED", "CANCELLED"] as const;
const paymentStates = ["NOT_FUNDED", "FIRST_HALF_RELEASED", "FULLY_RELEASED", "REMAINDER_REFUNDED"] as const;

export interface NewTask {
  title: string;
  description: string;
  city: string;
  category: "VEHICLE_PHOTO_CHECK";
  proposedCompensation: number;
  requiredEvidence: string;
  permissionConfirmed: boolean;
  requestedBy?: string | null;
}

export interface TaskSummary extends NewTask {
  id: string;
  employerId: string;
  assignedWorkerId?: string | null;
  status: (typeof statuses)[number];
  paymentStatus: (typeof paymentStates)[number];
  createdAt: string;
}

export interface TaskApplication {
  id: string;
  taskId: string;
  workerId: string;
  note?: string | null;
  submittedAt: string;
}

interface EvidencePhoto {
  id: string;
  mediaType: "image/jpeg" | "image/png";
}

export interface EvidenceSubmission {
  id: string;
  taskId: string;
  workerId: string;
  notes: string;
  submittedAt: string;
  photoCount: number;
  revisionReason: string | null;
  photos: EvidencePhoto[];
}

interface EvidenceUpload {
  photos: File[];
  notes: string;
  permissionConfirmed: boolean;
}

interface EvidenceReview {
  decision: "APPROVE" | "REQUEST_REVISION";
  evidenceId: string;
  note?: string;
}

export type PaymentStatus = (typeof paymentStates)[number];

/** ADR-003 milestone payment. The MVP provider is SIMULATED: no real money is moved. */
export interface TaskPayment {
  taskId: string;
  status: PaymentStatus;
  provider: "SIMULATED";
  totalAmount: number;
  releasedToTaker: number;
  heldAmount: number;
  refundedToEmployer: number;
}

export interface EmployerPaymentStats {
  totalFunded: number;
  releasedToTakers: number;
  currentlyHeld: number;
  refundedToEmployer: number;
  tasksByPaymentStatus: Record<PaymentStatus, number>;
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function hasStrings(value: Record<string, unknown>, keys: string[]) {
  return keys.every((key) => typeof value[key] === "string");
}

function optionalString(value: unknown) {
  return value === undefined || value === null || typeof value === "string";
}

function isTask(value: unknown): value is TaskSummary {
  return isObject(value)
    && hasStrings(value, ["id", "employerId", "title", "description", "city", "requiredEvidence", "createdAt"])
    && optionalString(value.assignedWorkerId) && optionalString(value.requestedBy)
    && value.permissionConfirmed === true && typeof value.proposedCompensation === "number"
    && value.category === "VEHICLE_PHOTO_CHECK"
    && statuses.some((status) => status === value.status)
    && paymentStates.some((status) => status === value.paymentStatus);
}

function isApplication(value: unknown): value is TaskApplication {
  return isObject(value) && hasStrings(value, ["id", "taskId", "workerId", "submittedAt"])
    && optionalString(value.note);
}

function hasNumbers(value: Record<string, unknown>, keys: string[]) {
  return keys.every((key) => typeof value[key] === "number");
}

function isPayment(value: unknown): value is TaskPayment {
  return isObject(value) && typeof value.taskId === "string"
    && paymentStates.some((status) => status === value.status)
    && value.provider === "SIMULATED"
    && hasNumbers(value, ["totalAmount", "releasedToTaker", "heldAmount", "refundedToEmployer"]);
}

function isPaymentStats(value: unknown): value is EmployerPaymentStats {
  if (!isObject(value) || !hasNumbers(value, ["totalFunded", "releasedToTakers", "currentlyHeld", "refundedToEmployer"])) {
    return false;
  }
  const counts = value.tasksByPaymentStatus;
  return isObject(counts) && hasNumbers(counts, [...paymentStates]);
}

function isPhotoMediaType(value: unknown): value is EvidencePhoto["mediaType"] {
  return value === "image/jpeg" || value === "image/png";
}

function isEvidence(value: unknown): value is EvidenceSubmission {
  return isObject(value)
    && hasStrings(value, ["id", "taskId", "workerId", "notes", "submittedAt"])
    && (value.revisionReason === null || typeof value.revisionReason === "string")
    && Array.isArray(value.photos) && value.photos.length >= 1 && value.photos.length <= 5
    && value.photoCount === value.photos.length
    && value.photos.every((photo: unknown) => isObject(photo)
      && typeof photo.id === "string" && isPhotoMediaType(photo.mediaType));
}

const taskPath = (id: string) => `/tasks/${encodeURIComponent(id)}`;
const evidencePath = (id: string) => `${taskPath(id)}/evidence`;

function postJson(body: unknown): RequestInit {
  return { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
}

export function createWorkflow({ session, ...options }: ApiOptions & { session: Pick<SessionStore, "read"> }) {
  const request = createApiRequest(options);

  async function authenticated<T>(
    path: string,
    guard: (value: unknown) => value is T,
    init: RequestInit = {},
    readBody?: (response: Response) => Promise<unknown>,
  ): Promise<ClientResult<T>> {
    const current = session.read();
    if (!current) {
      return { ok: false, failure: { kind: "http", status: 401, problem: {
        status: 401, code: "AUTHENTICATION_REQUIRED", title: "Authentication required",
      } } };
    }
    const headers = new Headers(init.headers);
    if (!headers.has("Accept")) headers.set("Accept", "application/json");
    headers.set("Authorization", `Bearer ${current.accessToken}`);
    return request(path, { method: "GET", ...init, headers }, guard, readBody);
  }

  return {
    create: (body: NewTask) => authenticated("/tasks", isTask, postJson(body)),
    listTasks(filters: { city?: string; status?: string } = {}) {
      const query = new URLSearchParams();
      if (filters.city) query.set("city", filters.city);
      if (filters.status) query.set("status", filters.status);
      const suffix = query.size ? `?${query.toString()}` : "";
      return authenticated(`/tasks${suffix}`, (value): value is TaskSummary[] => Array.isArray(value) && value.every(isTask));
    },
    getTask: (id: string) => authenticated(taskPath(id), isTask),
    apply: (id: string, note?: string) => authenticated(`${taskPath(id)}/applications`, isApplication, postJson(note ? { note } : {})),
    applications: (id: string) => authenticated(`${taskPath(id)}/applications`, (value): value is TaskApplication[] =>
      Array.isArray(value) && value.every(isApplication)),
    assign: (id: string, applicationId: string) => authenticated(`${taskPath(id)}/assignment`, isTask, postJson({ applicationId })),
    fund: (id: string) => authenticated(`${taskPath(id)}/payment`, isPayment, { method: "POST" }),
    paymentStats: () => authenticated("/me/payment-stats", isPaymentStats),
    submitEvidence(id: string, { photos, notes, permissionConfirmed }: EvidenceUpload) {
      const body = new FormData();
      for (const photo of photos) body.append("photos", photo);
      body.set("notes", notes);
      body.set("permissionConfirmed", String(permissionConfirmed));
      return authenticated(evidencePath(id), isEvidence, { method: "POST", body });
    },
    listEvidence: (id: string) => authenticated(evidencePath(id), (value): value is EvidenceSubmission[] =>
      Array.isArray(value) && value.every(isEvidence)),
    getEvidencePhoto(id: string, evidenceId: string, photoId: string, signal?: AbortSignal) {
      const path = `${evidencePath(id)}/${encodeURIComponent(evidenceId)}/photos/${encodeURIComponent(photoId)}`;
      return authenticated(
        path,
        (value): value is Blob => value instanceof Blob && value.size > 0 && isPhotoMediaType(value.type),
        { headers: { Accept: "image/jpeg, image/png" }, signal },
        (response) => response.blob(),
      );
    },
    reviewEvidence: (id: string, body: EvidenceReview) => authenticated(`${taskPath(id)}/review`, isTask, postJson(body)),
  };
}

export const workflow = createWorkflow({ baseUrl: API_BASE_URL, session: sessionStore });
