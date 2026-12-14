import { Link, useNavigate } from "@tanstack/react-router";
import { ArrowLeft, LogIn } from "lucide-react";
import { useState } from "react";
import { MESSAGES } from "@/api/errors";
import { profileToUser, signIn, signUp } from "@/api/identity";
import { LIVE_IDENTITY, identityClient, sessionStore } from "@/api/live";
import { createSession, registerUser } from "@/mock/api";
import { CITIES } from "@/mock/seed";
import { useDemo } from "@/mock/store";
import type { Role } from "@/mock/types";
import { Feedback, useFeedback } from "./form-feedback";
import { useLiveSession } from "./live-session";
import { DemoBar, DemoEntryButtons, Logo, backLinkClass } from "./shell";
import { Button, Field, Notice, inputClass } from "./ui";

export function AuthScreen({ signup = false }: { signup?: boolean }) {
  const { run, setActorId, adoptUser } = useDemo();
  const navigate = useNavigate();
  const feedback = useFeedback();
  const live = useLiveSession();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<Role | "">("");
  const [city, setCity] = useState("");
  const [pending, setPending] = useState(false);
  const fields = feedback.error?.fields;
  const cityRequired = LIVE_IDENTITY && role === "TASK_TAKER";
  const cityDescription = [
    cityRequired ? "registration-city-hint" : undefined,
    fields?.["operatingCity"] ? "registration-city-error" : undefined,
  ].filter(Boolean).join(" ") || undefined;
  const cityProps = {
    id: "registration-city",
    className: inputClass,
    value: city,
    "aria-invalid": !!fields?.["operatingCity"],
    "aria-describedby": cityDescription,
  };
  const goToDashboard = (r: Role) =>
    navigate({ to: r === "EMPLOYER" ? "/employer" : "/taker" });

  async function submitLive() {
    setPending(true);
    try {
      if (signup) {
        const result = await signUp(identityClient, {
          email,
          password,
          role,
          operatingCity: city,
        });
        if (!result.ok) {
          feedback.accept(result);
          return;
        }
        feedback.clear();
        setPassword("");
        live.showRegistrationNotice();
        await navigate({ to: "/signin", replace: true });
        return;
      }
      const result = await signIn(identityClient, sessionStore, { email, password });
      if (!result.ok) {
        feedback.accept({ ok: false, error: result.error });
        return;
      }
      feedback.clear();
      live.clearNotice();
      setPassword("");
      adoptUser(
        profileToUser(result.data.profile, result.data.session.email),
      );
      goToDashboard(result.data.profile.role);
    } finally {
      setPending(false);
    }
  }
  return (
    <div
      className="min-h-screen"
      data-screen={signup ? "Kayıt ol" : "Giriş yap"}
    >
      <DemoBar />
      <main className="mx-auto max-w-md px-5 py-8">
        <div className="mb-6 flex items-center gap-4">
          <Link
            to="/"
            className={backLinkClass}
            aria-label="Karşılama ekranına dön"
          >
            <ArrowLeft />
          </Link>
          <Logo size="lg" />
        </div>
        <h1 className="mb-6 text-2xl font-extrabold">
          {signup ? "Hesap oluştur" : "Tekrar hoş geldiniz"}
        </h1>
        <form
          noValidate
          className="space-y-5"
          aria-busy={pending}
          onSubmit={(e) => {
            e.preventDefault();
            if (pending) return;
            if (LIVE_IDENTITY) {
              void submitLive();
              return;
            }
            const result = run((s) =>
              signup
                ? registerUser(s, {
                    email,
                    password,
                    role,
                    operatingCity: city,
                  })
                : createSession(s, { email, password }),
            );
            feedback.accept(result);
            if (result.ok) {
              setActorId(result.data.id);
              setPassword("");
              goToDashboard(result.data.role);
            }
          }}
        >
          {LIVE_IDENTITY && !signup && live.notice === "expired" && (
            <Notice tone="warning" title="Tekrar giriş yapın">
              {MESSAGES.sessionExpired}
            </Notice>
          )}
          {LIVE_IDENTITY && !signup && live.notice === "registered" && (
            <Notice tone="success" title={MESSAGES.registered} />
          )}
          {!LIVE_IDENTITY && (
            <Notice title="Demo hesabı">
              Bu demo için örnek e-posta adresi ve parola kullanın.
            </Notice>
          )}
          <Feedback {...feedback} />
          <Field id="email" label="E-posta adresi" error={fields?.["email"]}>
            <input
              id="email"
              type="email"
              autoComplete="off"
              className={inputClass}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              aria-invalid={!!fields?.["email"]}
              aria-describedby={fields?.["email"] ? "email-error" : undefined}
            />
          </Field>
          <Field id="password" label="Parola" error={fields?.["password"]}>
            <input
              id="password"
              type="password"
              autoComplete="off"
              className={inputClass}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              aria-invalid={!!fields?.["password"]}
              aria-describedby={
                fields?.["password"] ? "password-error" : undefined
              }
            />
          </Field>
          {signup && (
            <>
              <Field id="role" label="Hesap türü" error={fields?.["role"]}>
                <select
                  id="role"
                  className={inputClass}
                  value={role}
                  onChange={(e) => {
                    const v = e.target.value;
                    setRole(v === "EMPLOYER" || v === "TASK_TAKER" ? v : "");
                    if (LIVE_IDENTITY && fields?.["operatingCity"]) feedback.clear();
                  }}
                  aria-invalid={!!fields?.["role"]}
                  aria-describedby={fields?.["role"] ? "role-error" : undefined}
                >
                  <option value="">Hesap türü seçin</option>
                  <option value="EMPLOYER">İşveren</option>
                  <option value="TASK_TAKER">Görev Alan</option>
                </select>
              </Field>
              <Field
                id="registration-city"
                label={cityRequired ? "Çalışma şehri (zorunlu)" : "Çalışma şehri"}
                tag="Kendi beyanı"
                optional={!cityRequired}
                hint={cityRequired ? "Çalışma şehrinizi daha sonra profilinizden değiştirebilirsiniz." : undefined}
                error={fields?.["operatingCity"]}
              >
                {LIVE_IDENTITY ? (
                  <input
                    {...cityProps}
                    type="text"
                    required={cityRequired}
                    minLength={2}
                    maxLength={100}
                    autoComplete="address-level2"
                    onChange={(e) => setCity(e.target.value)}
                  />
                ) : (
                  <select {...cityProps} onChange={(e) => setCity(e.target.value)}>
                    <option value="">Belirtilmedi</option>
                    {CITIES.map((c) => (
                      <option key={c}>{c}</option>
                    ))}
                  </select>
                )}
              </Field>
            </>
          )}
          <Button type="submit" className="w-full" disabled={pending}>
            <LogIn />
            {pending ? "Gönderiliyor…" : signup ? "Kayıt ol" : "Giriş yap"}
          </Button>
        </form>
        <p className="my-5 text-center text-sm text-muted-foreground">
          {signup
            ? LIVE_IDENTITY
              ? "Hesabınız var mı?"
              : "Demo hesabınız var mı?"
            : "Cuckoo’ya yeni mi geldiniz?"}{" "}
          <Link
            to={signup ? "/signin" : "/signup"}
            className="font-bold text-primary"
          >
            {signup ? "Giriş yap" : "Kayıt ol"}
          </Link>
        </p>
        <DemoEntryButtons />
      </main>
    </div>
  );
}
