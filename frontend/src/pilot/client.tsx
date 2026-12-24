import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { fieldHint } from "./validation";

export const cities = ["Ankara", "İstanbul", "İzmir", "Bursa", "Antalya"];
export const occupations = [
  "Fotoğrafçı",
  "Mağaza çalışanı",
  "E-ticaret uzmanı",
  "Saha çalışanı",
  "Öğrenci",
  "Diğer",
];
export const skills = [
  "Ürün fotoğrafçılığı",
  "Araç fotoğrafçılığı",
  "Mekân fotoğrafçılığı",
  "Mobil fotoğrafçılık",
  "Işık kullanımı",
  "Kadraj",
  "Detay çekimi",
  "Görsel düzenleme",
];
export type Role = "CREATE" | "TAKE";
export const roleLabels = { CREATE: "Görev veren", TAKE: "Görev alan" };
export const landing = (role: Role) => (role === "CREATE" ? "/mine" : "/tasks");
export function requiredRole(path: string): Role | null {
  const { pathname, searchParams } = new URL(path, location.origin);
  if (pathname === "/mine") return searchParams.get("scope") === "assigned" ? "TAKE" : "CREATE";
  if (pathname === "/create" || /^\/tasks\/[^/]+\/edit$/.test(pathname)) return "CREATE";
  if (pathname === "/tasks" || pathname === "/applications") return "TAKE";
  return null;
}
export interface Profile {
  id: string;
  email: string;
  firstName: string | null;
  lastName: string | null;
  preference: "CREATE" | "TAKE" | "BOTH";
  operatingCity: string | null;
  occupation: string | null;
  skills: string[];
  description: string;
  preferredTaskTypes: string[];
  identityChoices: IdentityChoice[];
  hasAvatar: boolean;
  selfDeclared: true;
}
type IdentityChoice = Pick<Profile, "firstName" | "lastName" | "operatingCity" | "hasAvatar"> & {
  activeRole: Role;
};
interface Session {
  registeredRoles: Role[];
  activeRole: Role;
  profile: Profile;
  csrfToken: string;
}
interface Context {
  registeredRoles: Role[];
  registerProfile(body: unknown): Promise<Profile>;
  activeRole: Role | null;
  switchRole(role: Role): Promise<void>;
  profile: Profile | null;
  unread: number;
  login(body: unknown): Promise<Profile>;
  register(body: unknown): Promise<Profile>;
  logout(): Promise<void>;
  updateProfile(profile: Profile): void;
  avatarRevision: number;
}
const SessionContext = createContext<Context | null>(null);
export const useSession = () => useContext(SessionContext)!;
// Discard the obsolete tab-local token when upgrading an existing development browser.
try {
  sessionStorage.removeItem("cuckoo.session");
} catch {
  /* Browser storage may be disabled. */
}
let csrf = "";
const channel = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("cuckoo-session") : null;
const messages: Record<string, string> = {
  ROLE_ALREADY_REGISTERED: "Bu profil zaten kayıtlı. Hesabım menüsünden geçiş yapabilirsin.",
  ROLE_NOT_REGISTERED:
    "Bu profil henüz kayıtlı değil. Kayıtlı profilinle giriş yapıp Profilim sayfasından diğer profili ekleyebilirsin.",
  ROLE_REQUIRED: "Bu işlem için ilgili profile geç. Henüz oluşturmadıysan Profilim sayfasından ekleyebilirsin.",
  PROFILE_INCOMPLETE:
    "Profilindeki eksik bilgileri tamamla. Görev alan profilini eklemek için önce görev veren profilinde kendini tanıt.",
  IDENTITY_CHOICE_REQUIRED: "Önce Profilim sayfasından ortak bilgilerini seç.",
  IDENTITY_ALREADY_RESOLVED: "Ortak bilgilerin başka bir oturumda seçilmiş. Güncel profilini kontrol et.",
  EVIDENCE_REVIEW_CONFLICT: "Bu teslim değişti veya daha önce incelendi. Son sürümü kontrol et.",
  EVIDENCE_SUBMISSION_CONFLICT: "Teslimin durumu değişti. Görevi açıp güncel düzeltme isteğini kontrol et.",
  TASK_CHANGED: "Görev değişti. Güncel koşulları kontrol et.",
  TASK_LOCKED: "Başvuru alan veya kapanan görevleri düzenleyemez ya da silemezsin.",
  APPLICATION_ALREADY_EXISTS: "Bu göreve daha önce başvurdun.",
  THREAD_READ_ONLY: "Tamamlanan görevlerde yeni mesaj gönderemezsin.",
  THREAD_CLOSED: "Bu konuşmaya artık erişilemiyor.",
  MESSAGE_NOT_FOUND: "Mesaj artık erişilebilir değil veya daha önce bildirildi.",
  INVALID_AVATAR: "2 MB veya daha küçük bir JPEG veya PNG seç.",
  INVALID_TOKEN: "Davet geçersiz veya süresi dolmuş. Davet edilen e-posta adresini ve kodunu kontrol et.",
  EMAIL_ALREADY_REGISTERED: "Bu e-posta adresi zaten kayıtlı.",
  INVALID_RECOVERY_TOKEN: "Bağlantı geçersiz veya süresi dolmuş.",
  INVALID_CREDENTIALS: "E-posta veya parola hatalı.",
};
export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
  }
}
export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const sessionAtStart = csrf;
  const headers = new Headers(options.headers);
  if (typeof options.body === "string") headers.set("Content-Type", "application/json");
  if (options.method && options.method !== "GET" && csrf) headers.set("X-CSRF-Token", csrf);
  let res: Response;
  try {
    res = await fetch("/api/v1" + path, {
      ...options,
      headers,
      credentials: "same-origin",
      cache: "no-store",
    });
  } catch {
    throw new Error(
      options.method
        ? "İşlemin sonucu doğrulanamadı. Yeniden denemeden önce durumu kontrol et."
        : "Bağlantı kurulamadı. İnternet bağlantını kontrol et.",
    );
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (sessionAtStart !== csrf) throw new Error("Oturum değişti.");
  if (!res.ok) {
    if (res.status === 401 && csrf && path !== "/auth/login") window.dispatchEvent(new Event("session-ended"));
    const fallback: Record<number, string> = {
      400: "Bilgileri kontrol edip yeniden dene.",
      401: path === "/auth/login" ? "E-posta veya parola hatalı." : "Oturumun sona erdi.",
      403: "Bu işlem için yetkin yok.",
      404: "Bu içerik artık erişilebilir değil.",
      409: "Kayıt değişti. Güncel bilgileri kontrol et.",
      413: "Dosya boyutu izin verilen sınırı aşıyor.",
      429: "Çok sık denedin. Lütfen biraz bekle.",
    };
    const field = data?.invalidFields?.[0];
    const profileIssue =
      (path === "/me" || path === "/auth/profiles") &&
      (field === "description"
        ? "Tanıtımını en fazla 1.000 karakterle yaz."
        : field === "skills"
          ? "Her biri en fazla 40 karakter olan 10 farklı beceri ekleyebilirsin."
          : field === "preferredTaskTypes"
            ? "Listeden geçerli görev türlerini seç."
            : "");
    throw new ApiError(
      res.status,
      data?.code,
      (data?.code === "INVALID_INPUT" && field && (profileIssue || fieldHint(field))) ||
        messages[data?.code] ||
        fallback[res.status] ||
        "İşlem doğrulanamadı. Lütfen güncel durumu kontrol et.",
    );
  }
  if (!data && res.status !== 204) throw new Error("Sunucudan geçerli bir yanıt alınamadı.");
  return data;
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [registeredRoles, setRegisteredRoles] = useState<Role[]>([]);
  const [activeRole, setActiveRole] = useState<Role | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [avatarRevision, setAvatarRevision] = useState(0);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const epoch = useRef(0);
  const [unread, setUnread] = useState(0);
  function adopt(session: Session | null) {
    ++epoch.current;
    csrf = session?.csrfToken || "";
    setActiveRole(session?.activeRole ?? null);
    setRegisteredRoles(session?.registeredRoles ?? []);
    setProfile(session?.profile || null);
    setUnread(0);
    setStatus("ready");
  }
  async function authenticate(path: string, body: unknown) {
    const session = await api<Session>(path, { method: "POST", body: JSON.stringify(body) });
    try {
      sessionStorage.removeItem("cuckoo.expired");
    } catch {
      /* storage disabled */
    }
    adopt(session);
    channel?.postMessage("changed");
    return session.profile;
  }
  useEffect(() => {
    async function verify() {
      const request = ++epoch.current;
      try {
        const session = await api<Session>("/auth/session");
        if (request !== epoch.current) return;
        if (csrf && session.csrfToken !== csrf) {
          location.reload();
          return;
        }
        if (!csrf) adopt(session);
        else {
          setRegisteredRoles(session.registeredRoles);
          setProfile(session.profile);
        }
      } catch (e) {
        if (request !== epoch.current) return;
        if (e instanceof ApiError && e.status === 401) adopt(null);
        else if (!csrf) setStatus("error");
      }
    }
    const ended = () => {
      try {
        sessionStorage.setItem("cuckoo.expired", "1");
      } catch {
        /* storage disabled */
      }
      adopt(null);
      channel?.postMessage("changed");
    };
    const changed = (event?: MessageEvent) => {
      if (event?.data === "profile") {
        setAvatarRevision((v) => v + 1);
        void verify();
        return;
      }
      adopt(null);
      setStatus("loading");
      window.setTimeout(() => location.reload(), 0);
    };
    const restored = (e: PageTransitionEvent) => {
      if (e.persisted) changed();
    };
    window.addEventListener("pageshow", restored);
    window.addEventListener("focus", verify);
    window.addEventListener("session-ended", ended);
    channel?.addEventListener("message", changed);
    void verify();
    return () => {
      ++epoch.current;
      window.removeEventListener("focus", verify);
      window.removeEventListener("pageshow", restored);
      window.removeEventListener("session-ended", ended);
      channel?.removeEventListener("message", changed);
    };
  }, []);
  useEffect(() => {
    if (!profile) return;
    let last = 0;
    function activity() {
      if (Date.now() - last < 60_000) return;
      last = Date.now();
      void api("/auth/refresh", { method: "POST" }).catch(() => {});
    }
    let live = true;
    async function count() {
      if (document.hidden) return;
      const threads = await api<{ unread: number }[]>("/me/conversations").catch(() => null);
      if (live && threads) setUnread(threads.reduce((n, t) => n + t.unread, 0));
    }
    void count();
    const timer = setInterval(count, 15000);
    window.addEventListener("read", count);
    window.addEventListener("keydown", activity);
    window.addEventListener("scroll", activity, { passive: true });
    window.addEventListener("pointerdown", activity);
    return () => {
      live = false;
      clearInterval(timer);
      window.removeEventListener("read", count);
      window.removeEventListener("keydown", activity);
      window.removeEventListener("scroll", activity);
      window.removeEventListener("pointerdown", activity);
    };
  }, [profile?.id, activeRole]);
  if (status === "loading")
    return (
      <div role="status" className="page muted">
        Yükleniyor…
      </div>
    );
  if (status === "error")
    return (
      <div className="page stack" role="alert">
        Oturuma ulaşılamadı.
        <button className="btn" onClick={() => location.reload()}>
          Tekrar dene
        </button>
      </div>
    );
  return (
    <SessionContext.Provider
      value={{
        registeredRoles,
        registerProfile: (body) => authenticate("/auth/profiles", body),
        activeRole,
        switchRole: async (activeRole) => {
          await authenticate("/auth/role", { activeRole });
        },
        profile,
        unread,
        updateProfile: (next) => {
          ++epoch.current;
          setProfile(next);
          setAvatarRevision((v) => v + 1);
          channel?.postMessage("profile");
        },
        avatarRevision,
        login: (body) => authenticate("/auth/login", body),
        register: (body) => authenticate("/auth/register", body),
        logout: async () => {
          await api("/auth/logout", { method: "POST" });
          adopt(null);
          // Unmount protected screens before their sign-in redirect can race the explicit logout.
          setStatus("loading");
          channel?.postMessage("changed");
          location.replace("/");
        },
      }}
    >
      {children}
    </SessionContext.Provider>
  );
}
