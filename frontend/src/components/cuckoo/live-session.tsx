// Live identity mode only: restores a stored session after a page load and tells the
// screens what happened. 401 → back to sign-in with an expiry notice; a network or
// server failure keeps the stored session and offers a retry.
import { useNavigate } from "@tanstack/react-router";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { MESSAGES } from "@/api/errors";
import { profileToUser, restoreSession } from "@/api/identity";
import { LIVE_IDENTITY, identityClient, sessionStore } from "@/api/live";
import { useDemo } from "@/mock/store";

export type LiveRestoreStatus = "idle" | "restoring" | "unavailable";

interface LiveSessionCtx {
  status: LiveRestoreStatus;
  /** Shown on the sign-in screen, e.g. after an expired session. */
  notice: string | null;
  clearNotice: () => void;
  retry: () => void;
}

const Ctx = createContext<LiveSessionCtx>({
  status: "idle",
  notice: null,
  clearNotice: () => {},
  retry: () => {},
});

export function LiveSessionProvider({ children }: { children: ReactNode }) {
  const { adoptUser } = useDemo();
  const navigate = useNavigate();
  const navigateRef = useRef(navigate);
  navigateRef.current = navigate;
  const [status, setStatus] = useState<LiveRestoreStatus>(
    LIVE_IDENTITY ? "restoring" : "idle",
  );
  const [notice, setNotice] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!LIVE_IDENTITY) return;
    let active = true;
    setStatus("restoring");
    void restoreSession(identityClient, sessionStore).then((outcome) => {
      if (!active) return;
      switch (outcome.status) {
        case "signed-in":
          adoptUser(
            profileToUser(
              outcome.signedIn.profile,
              outcome.signedIn.session.email,
            ),
          );
          setStatus("idle");
          break;
        case "none":
          setStatus("idle");
          break;
        case "expired":
          setNotice(MESSAGES.sessionExpired);
          setStatus("idle");
          void navigateRef.current({ to: "/signin", replace: true });
          break;
        case "unavailable":
          setStatus("unavailable");
          break;
      }
    });
    return () => {
      active = false;
    };
  }, [adoptUser, attempt]);

  const clearNotice = useCallback(() => setNotice(null), []);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  const value = useMemo(
    () => ({ status, notice, clearNotice, retry }),
    [status, notice, clearNotice, retry],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useLiveSession() {
  return useContext(Ctx);
}
