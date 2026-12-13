// Browser wiring for the live identity API. Off by default: the Sprint 2 mock stays
// in charge until VITE_IDENTITY_API=live. VITE_API_BASE_URL defaults to same-origin
// /api/v1, which vite.config.js proxies to the backend (see docs/development.md).
import { createIdentityClient } from "./client.ts";
import { createSessionStore } from "./session.ts";

export const LIVE_IDENTITY = import.meta.env?.VITE_IDENTITY_API === "live";
export const API_BASE_URL = import.meta.env?.VITE_API_BASE_URL || "/api/v1";

export const identityClient = createIdentityClient({
  baseUrl: API_BASE_URL,
});

export const sessionStore = createSessionStore(
  typeof window === "undefined" ? null : window.sessionStorage,
);
