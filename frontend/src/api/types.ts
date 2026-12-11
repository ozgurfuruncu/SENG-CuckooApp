// US-01 request/response shapes from api/openapi.yaml 0.2.1-draft (components/schemas).
// Keep these in step with the contract; they are not the mock view models in src/mock/types.ts.
export type Role = "EMPLOYER" | "TASK_TAKER";

export interface RegisterRequest {
  email: string;
  password: string;
  role: Role;
  operatingCity?: string | null;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface AccessToken {
  accessToken: string;
  tokenType: "bearer";
}

export interface Profile {
  id: string;
  role: Role;
  operatingCity?: string | null;
  occupation?: string | null;
  skills?: string[];
  selfDeclared: true;
}

/** `application/problem+json` error body. */
export interface Problem {
  title: string;
  status: number;
  code: string;
  detail?: string;
}
