import { createApiRequest, type ClientResult } from "./client.ts";
import { sessionStore } from "./live.ts";

const statuses = ["OPEN", "ASSIGNED", "EVIDENCE_SUBMITTED", "REVISION_REQUESTED", "COMPLETED", "CANCELLED"] as const;
const paymentStates = ["NOT_HELD", "HELD_SIMULATED", "RELEASED_SIMULATED", "VOIDED_SIMULATED"] as const;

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
  paymentSimulationStatus: (typeof paymentStates)[number];
  createdAt: string;
}

export interface TaskApplication {
  id: string;
  taskId: string;
  workerId: string;
  note?: string | null;
  submittedAt: string;
}

interface PaymentSimulation {
  taskId: string;
  status: (typeof paymentStates)[number];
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
    && paymentStates.some((status) => status === value.paymentSimulationStatus);
}

function isApplication(value: unknown): value is TaskApplication {
  return isObject(value) && hasStrings(value, ["id", "taskId", "workerId", "submittedAt"])
    && optionalString(value.note);
}

function isPayment(value: unknown): value is PaymentSimulation {
  return isObject(value) && typeof value.taskId === "string"
    && paymentStates.some((status) => status === value.status);
}

const request = createApiRequest({ baseUrl: import.meta.env.VITE_API_BASE_URL || "/api/v1" });

async function authenticated<T>(
  path: string, parse: (value: unknown) => value is T, method: "GET" | "POST" = "GET", body?: unknown,
): Promise<ClientResult<T>> {
  const session = sessionStore.read();
  if (!session) {
    return { ok: false, failure: { kind: "http", status: 401, problem: {
      status: 401, code: "AUTHENTICATION_REQUIRED", title: "Authentication required",
    } } };
  }
  const headers = new Headers({ Accept: "application/json", Authorization: `Bearer ${session.accessToken}` });
  if (body !== undefined) headers.set("Content-Type", "application/json");
  return request(path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) }, parse);
}

const taskPath = (id: string) => `/tasks/${encodeURIComponent(id)}`;

export const workflow = {
  create: (body: NewTask) => authenticated("/tasks", isTask, "POST", body),
  listTasks(filters: { city?: string; status?: string } = {}) {
    const query = new URLSearchParams();
    if (filters.city) query.set("city", filters.city);
    if (filters.status) query.set("status", filters.status);
    const suffix = query.size ? `?${query.toString()}` : "";
    return authenticated(`/tasks${suffix}`, (value): value is TaskSummary[] => Array.isArray(value) && value.every(isTask));
  },
  getTask: (id: string) => authenticated(taskPath(id), isTask),
  apply: (id: string, note?: string) => authenticated(`${taskPath(id)}/applications`, isApplication, "POST", note ? { note } : {}),
  applications: (id: string) => authenticated(`${taskPath(id)}/applications`, (value): value is TaskApplication[] =>
    Array.isArray(value) && value.every(isApplication)),
  assign: (id: string, applicationId: string) => authenticated(`${taskPath(id)}/assignment`, isTask, "POST", { applicationId }),
  hold: (id: string) => authenticated(`${taskPath(id)}/payment-simulation/hold`, isPayment, "POST"),
};
