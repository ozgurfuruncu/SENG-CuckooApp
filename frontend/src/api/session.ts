// Client-side session record. Storage location is open decision D6 in
// docs/specs/US-01-ui-mapping.md; sessionStorage is the provisional choice.
// There is no logout endpoint, so signing out only clears this record.
export interface StoredSession {
  accessToken: string;
  /** Typed at sign-in; `Profile` has no email field. */
  email: string;
}

export interface KeyValueStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

export interface SessionStore {
  read(): StoredSession | null;
  write(session: StoredSession): void;
  clear(): void;
}

export const SESSION_KEY = "cuckoo.session";

export function createSessionStore(
  storage: KeyValueStorage | null,
): SessionStore {
  return {
    read() {
      const raw = storage?.getItem(SESSION_KEY);
      if (!raw) return null;
      try {
        const v: unknown = JSON.parse(raw);
        if (
          typeof v === "object" &&
          v !== null &&
          "accessToken" in v &&
          "email" in v &&
          typeof v.accessToken === "string" &&
          typeof v.email === "string" &&
          v.accessToken
        )
          return { accessToken: v.accessToken, email: v.email };
      } catch {
        // Corrupt record: treat as signed out.
      }
      storage?.removeItem(SESSION_KEY);
      return null;
    },
    write(session) {
      storage?.setItem(SESSION_KEY, JSON.stringify(session));
    },
    clear() {
      storage?.removeItem(SESSION_KEY);
    },
  };
}
