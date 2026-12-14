import { Link, useNavigate, useRouterState } from "@tanstack/react-router";
import {
  ClipboardList,
  Home,
  LogOut,
  PlusCircle,
  RotateCcw,
  Search,
  UserRound,
} from "lucide-react";
import type { ReactNode } from "react";
import mascot from "@/assets/mascot.png";
import { signOut } from "@/api/identity";
import { MESSAGES } from "@/api/errors";
import { LIVE_IDENTITY, sessionStore } from "@/api/live";
import { cn } from "@/lib/utils";
import { DEMO_ACCOUNTS, useDemo } from "@/mock/store";
import type { Role } from "@/mock/types";
import { useLiveSession } from "./live-session";
import { Button, Card, Notice } from "./ui";

export function Logo({
  light,
  size = "md",
}: {
  light?: boolean;
  size?: "md" | "lg";
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-2 font-extrabold",
        light ? "text-sidebar-foreground" : "text-primary",
        size === "lg" ? "text-3xl" : "text-xl",
      )}
    >
      <img
        src={mascot}
        alt=""
        width={1024}
        height={1024}
        className={size === "lg" ? "size-12" : "size-8"}
      />
      Cuckoo
    </span>
  );
}

const NAV = {
  EMPLOYER: [
    { to: "/employer", label: "Görevlerim", icon: Home, exact: true },
    {
      to: "/employer/tasks/new",
      label: "Görev oluştur",
      icon: PlusCircle,
      exact: true,
    },
    { to: "/employer/profile", label: "Profil", icon: UserRound },
  ],
  TASK_TAKER: [
    { to: "/taker", label: "Görevlerim", icon: ClipboardList, exact: true },
    { to: "/taker/find", label: "Görev bul", icon: Search },
    { to: "/taker/profile", label: "Profil", icon: UserRound },
  ],
} as const satisfies Record<
  Role,
  readonly { to: string; label: string; icon: typeof Home; exact?: boolean }[]
>;

/** Maps the current screen to the equivalent screen for the other role so one task can be played from both sides. */
function taskIdFromPath(path: string): string | null {
  const m = path.match(/^\/(employer|taker)\/tasks\/([^/]+)/);
  return m && m[2] && m[2] !== "new" ? m[2] : null;
}

export function DemoBar() {
  const { actor, state, setActorId, reset } = useDemo();
  const navigate = useNavigate();
  const path = useRouterState({ select: (s) => s.location.pathname });
  return (
    <div className="border-b border-warning/30 bg-warning-soft text-sm">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2">
        <span className="rounded-md bg-warning px-2 py-0.5 text-xs font-bold uppercase tracking-wide text-primary-foreground">
          {LIVE_IDENTITY ? "Canlı API" : "Demo"}
        </span>
        {/* Live identity mode: the API session decides the actor, so mock account switching is off. */}
        {!LIVE_IDENTITY && (
          <label className="flex min-w-0 items-center gap-2 font-medium">
            <span className="shrink-0">Görüntüleyen hesap</span>
            <select
              aria-label="Demo hesabı seç"
              className="min-w-0 rounded-lg border border-input bg-card px-2 py-1.5 text-sm"
              value={actor?.id ?? ""}
              onChange={(e) => {
                const id = e.target.value || null;
                setActorId(id);
                const u = state.users.find((x) => x.id === id);
                const taskId = taskIdFromPath(path);
                if (!u) navigate({ to: "/" });
                else if (taskId)
                  navigate(
                    u.role === "EMPLOYER"
                      ? { to: "/employer/tasks/$taskId", params: { taskId } }
                      : { to: "/taker/tasks/$taskId", params: { taskId } },
                  );
                else
                  navigate({
                    to: u.role === "EMPLOYER" ? "/employer" : "/taker",
                  });
              }}
            >
              <option value="">Oturum kapalı</option>
              {state.users.map((u) => (
                <option key={u.id} value={u.id}>
                  {DEMO_ACCOUNTS.find((d) => d.id === u.id)?.label ??
                    `${u.role === "EMPLOYER" ? "İşveren" : "Görev Alan"} · ${u.email}`}
                </option>
              ))}
            </select>
          </label>
        )}
        {!LIVE_IDENTITY && (
          <Button variant="ghost" size="sm" onClick={reset}>
            <RotateCcw /> Demoyu sıfırla
          </Button>
        )}
        {!LIVE_IDENTITY && (
          <span className="ml-auto text-xs font-semibold text-warning">
            Sprint 2 prototipi · Örnek veriler
          </span>
        )}
      </div>
    </div>
  );
}

export function AppShell({
  role,
  title,
  children,
}: {
  role: Role;
  title: string;
  children: ReactNode;
}) {
  const { actor, setActorId } = useDemo();
  const live = useLiveSession();
  const navigate = useNavigate();
  const items: readonly {
    to: (typeof NAV)[Role][number]["to"];
    label: string;
    icon: typeof Home;
    exact?: boolean;
  }[] = NAV[role];
  const logout = () => {
    // No logout endpoint in the contract: signing out clears the client session only.
    signOut(sessionStore);
    setActorId(null);
    navigate({ to: "/" });
  };
  return (
    <div className="flex min-h-screen flex-col" data-screen={title}>
      <DemoBar />
      <div className="flex flex-1">
        <aside className="sticky top-0 hidden h-screen w-56 shrink-0 flex-col bg-sidebar p-4 text-sidebar-foreground md:flex">
          <Link to="/" className="mb-8 px-2">
            <Logo light />
          </Link>
          <nav aria-label="Ana gezinme" className="flex flex-1 flex-col gap-1">
            {items.map((it) => (
              <Link
                key={it.to}
                to={it.to}
                activeOptions={{ exact: it.exact ?? false }}
                className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-sidebar-foreground/80 hover:bg-sidebar-accent data-[status=active]:bg-sidebar-accent data-[status=active]:text-sidebar-foreground"
              >
                <it.icon className="size-4" aria-hidden /> {it.label}
              </Link>
            ))}
          </nav>
          {actor && (
            <p className="mb-2 truncate px-3 text-xs text-sidebar-foreground/70">
              {actor.displayName}
            </p>
          )}
          <Button
            variant="ghost"
            onClick={logout}
            className="justify-start text-sidebar-foreground/80 hover:bg-sidebar-accent hover:text-sidebar-foreground"
          >
            <LogOut className="size-4" aria-hidden /> Çıkış yap
          </Button>
        </aside>
        <div className="flex min-w-0 flex-1 flex-col pb-20 md:pb-0">
          <header className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 border-b bg-card px-4 py-3 md:hidden">
            <Logo />
            <Button
              variant="ghost"
              onClick={logout}
              className="px-2 text-muted-foreground"
              aria-label="Çıkış yap"
            >
              <LogOut className="size-5" />
            </Button>
          </header>
          <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-6 md:px-8 md:py-8">
            {!actor && live.status === "restoring" ? (
              <Card className="mx-auto max-w-md text-center">
                <p role="status">Oturumunuz kontrol ediliyor…</p>
              </Card>
            ) : !actor && live.status === "unavailable" ? (
              <Notice
                tone="error"
                title="Oturumunuz doğrulanamadı"
                className="mx-auto max-w-md"
                action={
                  <Button variant="outline" size="sm" onClick={live.retry}>
                    Tekrar dene
                  </Button>
                }
              >
                {MESSAGES.network}
              </Notice>
            ) : !actor ? (
              <SignedOutGate />
            ) : actor.role !== role ? (
              <WrongRole role={role} />
            ) : (
              children
            )}
          </main>
        </div>
      </div>
      <nav
        aria-label="Mobil ana gezinme"
        className="fixed inset-x-0 bottom-0 z-20 flex border-t bg-card md:hidden"
      >
        {items.map((it) => (
          <Link
            key={it.to}
            to={it.to}
            activeOptions={{ exact: it.exact ?? false }}
            className="flex flex-1 flex-col items-center gap-0.5 py-2.5 text-xs font-medium text-muted-foreground data-[status=active]:text-primary"
          >
            <it.icon className="size-5" aria-hidden /> {it.label}
          </Link>
        ))}
      </nav>
    </div>
  );
}

function SignedOutGate() {
  if (LIVE_IDENTITY)
    return (
      <Card className="mx-auto max-w-md space-y-3 text-center">
        <p className="text-lg font-bold">Giriş yapmanız gerekiyor</p>
        <p className="text-sm text-muted-foreground">
          Bu ekranı görmek için hesabınızla giriş yapın.
        </p>
        <Link to="/signin" className="font-bold text-primary underline">
          Giriş yap
        </Link>
      </Card>
    );
  return (
    <Card className="mx-auto max-w-md space-y-3 text-center">
      <p className="text-lg font-bold">Bir demo hesabı seçin</p>
      <p className="text-sm text-muted-foreground">
        Oturumunuz kapalı. Üstteki listeden bir hesap seçin veya aşağıdaki
        seçeneklerden biriyle demoyu başlatın.
      </p>
      <DemoEntryButtons />
    </Card>
  );
}

function WrongRole({ role }: { role: Role }) {
  if (LIVE_IDENTITY)
    return (
      <Card className="mx-auto max-w-md space-y-3 text-center">
        <p className="text-lg font-bold">
          {role === "EMPLOYER"
            ? "Bu ekran işverenlere yöneliktir"
            : "Bu ekran görev alanlara yöneliktir"}
        </p>
        <p className="text-sm text-muted-foreground">
          Giriş yaptığınız hesabın rolü bu ekranı kullanamaz.
        </p>
        <Link
          to={role === "EMPLOYER" ? "/taker" : "/employer"}
          className="font-bold text-primary underline"
        >
          Kendi panelinize dönün
        </Link>
      </Card>
    );
  return (
    <Card className="mx-auto max-w-md space-y-3 text-center">
      <p className="text-lg font-bold">
        {role === "EMPLOYER"
          ? "Bu ekran işverenlere yöneliktir"
          : "Bu ekran görev alanlara yöneliktir"}
      </p>
      <p className="text-sm text-muted-foreground">
        Devam etmek için üstteki listeden uygun bir demo hesabı seçin.
      </p>
      <DemoEntryButtons />
    </Card>
  );
}

export function DemoEntryButtons({ className }: { className?: string }) {
  const { setActorId } = useDemo();
  const navigate = useNavigate();
  // Demo accounts would set a mock actor without a verified API session.
  if (LIVE_IDENTITY) return null;
  return (
    <div className={cn("flex flex-wrap justify-center gap-2", className)}>
      <Button
        variant="outline"
        onClick={() => {
          setActorId("u-deniz");
          navigate({ to: "/employer" });
        }}
      >
        İşveren demosunu dene
      </Button>
      <Button
        variant="outline"
        onClick={() => {
          setActorId("u-sarah");
          navigate({ to: "/taker" });
        }}
      >
        Görev Alan demosunu dene
      </Button>
    </div>
  );
}

export const backLinkClass =
  "grid size-10 shrink-0 place-items-center rounded-xl text-primary hover:bg-accent";

/** `back` is a typed <Link> rendered by the page, e.g. <Link to="/employer" className={backLinkClass} aria-label="Back"><ArrowLeft /></Link>. */
export function PageHeader({
  title,
  back,
  children,
}: {
  title: string;
  back?: ReactNode;
  children?: ReactNode;
}) {
  return (
    <div className="mb-6 grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3">
      <div className="flex min-w-0 items-center gap-2">
        {back}
        <h1 className="text-xl font-extrabold md:text-2xl">{title}</h1>
      </div>
      {children}
    </div>
  );
}
