import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  ArrowLeftRight,
  BriefcaseBusiness,
  ChevronDown,
  ClipboardList,
  Compass,
  LogOut,
  Menu,
  MessageCircle,
  Moon,
  Plus,
  Sun,
  UserRound,
  X,
} from "lucide-react";
import mascot from "@/assets/mascot.png";
import { landing, roleLabels, useSession, type Role } from "./client";

const publicLinks = [
  ["/#nasil", "Nasıl çalışır?"],
  ["/#gorevler", "Görev türleri"],
  ["/#yardim", "Sıkça sorulanlar"],
] as const;
const navigation = [
  ["/tasks", "Görev bul", Compass],
  ["/mine", "Görevlerim", BriefcaseBusiness],
  ["/applications", "Başvurularım", ClipboardList],
  ["/messages", "Mesajlar", MessageCircle],
] as const;
const titles: Record<string, string> = {
  "": "Şehrindeki görevleri keşfet",
  signin: "Giriş yap",
  signup: "Kayıt ol",
  recover: "Parolayı yenile",
  profile: "Profilim",
  create: "Görev oluştur",
  ...Object.fromEntries(navigation.map(([href, label]) => [href.slice(1), label])),
};

export function Logo() {
  const { activeRole } = useSession();
  return (
    <a href={activeRole ? landing(activeRole) : "/"} className="logo" aria-label="Cuckoo ana sayfa">
      <span>
        <img src={mascot} alt="" />
      </span>
      Cuckoo
    </a>
  );
}

function Popover({
  label,
  icon,
  children,
  extra = "",
}: {
  label: string;
  icon: ReactNode;
  children: ReactNode;
  extra?: string;
}) {
  const ref = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    const dismiss = (event: Event) => {
      const element = ref.current;
      if (element?.open && !element.contains(event.target as Node)) element.open = false;
    };
    document.addEventListener("pointerdown", dismiss);
    document.addEventListener("focusin", dismiss);
    return () => {
      document.removeEventListener("pointerdown", dismiss);
      document.removeEventListener("focusin", dismiss);
    };
  }, []);
  function close() {
    if (ref.current) {
      ref.current.open = false;
      ref.current.querySelector("summary")?.focus();
    }
  }
  return (
    <details
      className={"popover " + extra}
      ref={ref}
      onKeyDown={(e) => {
        if (e.key === "Escape") close();
      }}
    >
      <summary aria-label={label} title={label}>
        {icon}
      </summary>
      <div
        onClick={(e) => {
          if ((e.target as Element).closest("a,button")) close();
        }}
      >
        {children}
      </div>
    </details>
  );
}

function Theme() {
  const root = document.documentElement;
  const [system] = useState(() => window.matchMedia("(prefers-color-scheme: dark)"));
  const [systemDark, setSystemDark] = useState(system.matches);
  const [theme, setTheme] = useState(root.dataset.theme ?? "system");
  const dark = theme === "dark" || (theme === "system" && systemDark);
  const label = dark ? "Açık temaya geç" : "Koyu temaya geç";
  useEffect(() => {
    const updateSystem = () => setSystemDark(system.matches);
    function sync(e: StorageEvent) {
      if (e.key === "cuckoo.theme" || e.key === null) {
        const current = e.newValue === "dark" || e.newValue === "light" ? e.newValue : "system";
        root.dataset.theme = current;
        setTheme(current);
      }
    }
    system.addEventListener("change", updateSystem);
    window.addEventListener("storage", sync);
    return () => {
      system.removeEventListener("change", updateSystem);
      window.removeEventListener("storage", sync);
    };
  }, [root, system]);
  function toggle() {
    const value = dark ? "light" : "dark";
    root.dataset.theme = value;
    setTheme(value);
    try {
      localStorage.setItem("cuckoo.theme", value);
    } catch {
      /* Keep this tab's selection. */
    }
  }
  return (
    <button type="button" className="theme-toggle" aria-label={label} title={label} onClick={toggle}>
      {dark ? <Sun aria-hidden="true" /> : <Moon aria-hidden="true" />}
    </button>
  );
}

export function SwitchWorkspace({ role }: { role: Role }) {
  const { switchRole, registeredRoles } = useSession();
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  async function resume() {
    setPending(true);
    try {
      await switchRole(role);
    } catch (e) {
      setError((e as Error).message);
      setPending(false);
    }
  }
  if (!registeredRoles.includes(role))
    return (
      <section className="page narrow stack">
        <h1>{roleLabels[role]} profili gerekli</h1>
        <p>
          {role === "CREATE"
            ? "Görev yayınlamak ve başvuruları yönetmek için hesabına görev veren profili ekle."
            : "Görev bulmak ve başvurmak için hesabına görev alan profili ekle."}
          {" "}Yeni davet gerekmez.
        </p>
        <a className="btn" href={"/profile/new?next=" + encodeURIComponent(location.pathname + location.search)}>
          {roleLabels[role]} profili oluştur
        </a>
      </section>
    );
  return (
    <section className="page narrow stack">
      <h1>Bu işlem için rolünü değiştir</h1>
      <p>Aynı hesapla devam edebilirsin. Seçimin bu tarayıcıdaki tüm Cuckoo sekmelerinde geçerli olur.</p>
      {error && <p role="alert" className="notice error">{error}</p>}
      <button className="btn" onClick={resume} disabled={pending}>
        <ArrowLeftRight /> {pending ? "Geçiş yapılıyor…" : roleLabels[role] + " olarak devam et"}
      </button>
    </section>
  );
}

export function Shell({ children }: { children: ReactNode }) {
  const { profile, activeRole, registeredRoles, logout, switchRole, unread } = useSession();
  const creating = activeRole === "CREATE";
  const otherRole = creating ? "TAKE" : "CREATE";
  const nav = navigation.filter(([href]) => !creating || href === "/mine" || href === "/messages");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [segment, id] = location.pathname.split("/").slice(1);
  const authQuery = ["signin", "signup", "recover"].includes(segment) ? location.search : "";
  useEffect(() => {
    const title = segment === "tasks" && id ? "Görev ayrıntıları" : (titles[segment] ?? "Yerel görevler");
    document.title = title + " · Cuckoo";
  }, [segment, id]);

  async function signOut() {
    setError("");
    setBusy(true);
    try {
      await logout();
    } catch {
      setError("Çıkış yapılamadı. Bağlantını kontrol edip tekrar dene.");
      setBusy(false);
    }
  }
  async function changeRole() {
    setBusy(true);
    setError("");
    try {
      await switchRole(otherRole);
      location.replace(landing(otherRole));
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }
  const links = publicLinks.map(([href, label]) => (
    <a key={href} href={href}>
      {label}
    </a>
  ));
  return (
    <div className={profile ? "app signed" : "app"}>
      <a className="skip" href="#main">
        İçeriğe geç
      </a>
      <header className="topbar">
        <div className="wrap">
          <Logo />
          {profile ? (
            <nav aria-label="Ana gezinme" className="dock">
              {nav.map(([href, label, Icon]) => (
                <a key={href} href={href === "/mine" && !creating ? "/mine?scope=assigned" : href}
                  aria-current={"/" + segment === href ? "page" : undefined}>
                  <Icon />
                  {href === "/mine" && !creating ? "Üstlendiklerim" : label}
                  {href === "/messages" && unread > 0 && (
                    <span aria-label={unread + " okunmamış mesaj"}>{unread > 99 ? "99+" : unread}</span>
                  )}
                </a>
              ))}
            </nav>
          ) : (
            <nav className="public-nav" aria-label="Ana gezinme">
              {links}
            </nav>
          )}
          <div className="controls">
            <Theme />
            {profile ? (
              <>
                {creating && <a href="/create" className="btn create-link" aria-label="Görev oluştur">
                  <Plus />
                  <span>Görev oluştur</span>
                </a>}
                <Popover
                  label="Hesabım"
                  icon={
                    <>
                      <UserRound />
                      <ChevronDown size={14} />
                    </>
                  }
                >
                  <strong>{profile.firstName || "Hesabım"} · {creating ? "Görev veren" : "Görev alan"}</strong>
                  <a href="/profile">
                    <UserRound />
                    Profilim
                  </a>
                  {registeredRoles.includes(otherRole) && (
                    <button onClick={changeRole} disabled={busy}>
                      <ArrowLeftRight />
                      {roleLabels[otherRole]} olarak devam et
                    </button>
                  )}
                  <button onClick={signOut} disabled={busy}>
                    <LogOut />
                    Çıkış yap
                  </button>
                </Popover>
              </>
            ) : (
              <>
                <a className="btn ghost" href={"/signin" + authQuery}>
                  Giriş yap
                </a>
                <a className="btn" href={"/signup" + authQuery}>
                  Kayıt ol
                </a>
                <Popover
                  extra="compact-nav"
                  label="Menü"
                  icon={
                    <>
                      <Menu />
                      <X />
                    </>
                  }
                >
                  {links}
                </Popover>
              </>
            )}
          </div>
        </div>
      </header>
      {error && (
        <p className="notice error" role="alert">
          {error}
        </p>
      )}
      <main id="main" tabIndex={-1}>
        {profile?.identityChoices.length && segment !== "profile" ? (
          <div className="wrap notice warning" role="status">
            Profillerindeki kişisel bilgiler farklı.{" "}
            <a href="/profile" className="link">Ortak bilgilerini seç</a>
          </div>
        ) : null}
        {children}
      </main>
    </div>
  );
}
