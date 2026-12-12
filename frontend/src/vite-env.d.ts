/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** "live" switches sign-up, sign-in and session to the real US-01 API. */
  readonly VITE_IDENTITY_API?: string;
  /** API root, default "/api/v1". */
  readonly VITE_API_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
