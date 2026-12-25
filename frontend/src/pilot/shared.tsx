import { useEffect, useState, useRef, type ReactNode } from "react";
import { api, ApiError } from "./client";

export function useResource<T>(url: string | null, interval = 15000) {
  const [result, setResult] = useState<{ url: string; data?: T; error?: string }>();
  const [tick, refresh] = useState(0);
  useEffect(() => {
    if (!url) return;
    let alive = true,
      busy = false;
    const controller = new AbortController();
    async function load() {
      if (busy || !url) return;
      busy = true;
      try {
        const data = await api<T>(url, { signal: controller.signal });
        if (alive) setResult({ url, data });
      } catch (e) {
        const invalid = e instanceof ApiError && [401, 403, 404].includes(e.status);
        if (alive)
          setResult((prev) => ({
            url,
            data: !invalid && prev?.url === url ? prev.data : undefined,
            error: (e as Error).message,
          }));
      } finally {
        busy = false;
      }
    }
    function wake() {
      if (!document.hidden) void load();
    }
    void load();
    const timer = interval ? window.setInterval(wake, interval) : undefined;
    window.addEventListener("focus", wake);
    window.addEventListener("online", wake);
    document.addEventListener("visibilitychange", wake);
    return () => {
      alive = false;
      controller.abort();
      clearInterval(timer);
      window.removeEventListener("focus", wake);
      window.removeEventListener("online", wake);
      document.removeEventListener("visibilitychange", wake);
    };
  }, [url, interval, tick]);
  const value = result?.url === url ? result : undefined;
  const retry = () => refresh((n) => n + 1);
  const state = value?.error ? (
    <div className="notice error row" role="alert">
      {value.error}
      <button className="btn secondary small" onClick={retry}>
        Tekrar dene
      </button>
    </div>
  ) : !value && url ? (
    <p role="status" className="notice">
      Yükleniyor…
    </p>
  ) : null;
  return { data: value?.data, retry, state };
}

export function useAction(refresh?: () => void) {
  const lock = useRef(false);
  const [busy, setBusy] = useState(false),
    [feedback, setFeedback] = useState<ReactNode>(null);
  async function run(action: () => Promise<void>, success?: string) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setFeedback(null);
    try {
      await action();
      if (success)
        setFeedback(
          <div role="status" className="notice success">
            {success}
          </div>,
        );
      refresh?.();
    } catch (e) {
      setFeedback(
        <div className="notice error" role="alert">
          {(e as Error).message}
        </div>,
      );
      if (e instanceof ApiError && e.status === 409) refresh?.();
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  return { run, busy, feedback };
}
export function Confirm({
  label,
  title,
  description,
  confirm,
  danger = false,
  reason = false,
  disabled = false,
  subtle = false,
  confirmLabel = "Onayla",
}: {
  label: string;
  title: string;
  description: string;
  confirm: (reason: string) => void;
  danger?: boolean;
  reason?: boolean;
  disabled?: boolean;
  subtle?: boolean;
  confirmLabel?: string;
}) {
  const modal = useRef<HTMLDialogElement>(null);
  const [text, setText] = useState("");
  return (
    <>
      <button
        type="button"
        className={subtle ? "report-action" : "btn small " + (danger ? "secondary" : "")}
        disabled={disabled}
        onClick={() => modal.current?.showModal()}
      >
        {label}
      </button>
      <dialog ref={modal} aria-label={title}>
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            modal.current?.close();
            confirm(text.trim());
          }}
        >
          <h2>{title}</h2>
          <p>{description}</p>
          {reason && (
            <label className="field">
              Gerekçe
              <textarea required maxLength={500} value={text} onChange={(e) => setText(e.target.value)} />
            </label>
          )}
          <div className="row">
            <button type="button" className="btn secondary" onClick={() => modal.current?.close()}>
              Vazgeç
            </button>
            <button className={"btn " + (danger ? "danger" : "")} disabled={disabled || (reason && !text.trim())}>
              {confirmLabel}
            </button>
          </div>
        </form>
      </dialog>
    </>
  );
}
export const post = (path: string, data?: unknown) =>
  api(path, { method: "POST", body: data ? JSON.stringify(data) : undefined });
export function Empty({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="panel stack empty">
      <h2>{title}</h2>
      <div className="muted">{children}</div>
    </section>
  );
}
