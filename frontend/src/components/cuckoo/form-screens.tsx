import { Link, useNavigate } from "@tanstack/react-router";
import { ArrowLeft, Check, Plus } from "lucide-react";
import { useState } from "react";
import { MESSAGES, toUiError } from "@/api/errors";
import { profileToUser } from "@/api/identity";
import { LIVE_IDENTITY, identityClient, sessionStore } from "@/api/live";
import type { ProfileUpdate } from "@/api/types";
import { workflow } from "@/api/workflow";
import { createTask, updateMyProfile, type CreateTaskInput } from "@/mock/api";
import { CITIES } from "@/mock/seed";
import { useDemo } from "@/mock/store";
import { Feedback, useFeedback } from "./form-feedback";
import { useLiveSession } from "./live-session";
import { AppShell, PageHeader, backLinkClass } from "./shell";
import { Button, Field, inputClass } from "./ui";

export function CreateTaskScreen() {
  const { actor, run } = useDemo();
  const navigate = useNavigate();
  const feedback = useFeedback();
  const [pending, setPending] = useState(false);
  const [form, setForm] = useState<CreateTaskInput>({
    title: "",
    description: "",
    city: "",
    category: "VEHICLE_PHOTO_CHECK",
    proposedCompensation: "",
    requiredEvidence: "",
    permissionConfirmed: false,
    requestedBy: "",
  });
  const fields = feedback.error?.fields;
  function control(key: keyof CreateTaskInput) {
    return {
      id: key,
      className: inputClass,
      value: String(form[key]),
      "aria-invalid": !!fields?.[key],
      "aria-describedby": fields?.[key] ? `${key}-error` : undefined,
      onChange: (
        e: React.ChangeEvent<
          HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement
        >,
      ) => setForm((f) => ({ ...f, [key]: e.target.value })),
    };
  }
  return (
    <AppShell role="EMPLOYER" title="Görev oluştur">
      <PageHeader
        title="Görev oluştur"
        back={
          <Link
            to="/employer"
            className={backLinkClass}
            aria-label="Görevlerime dön"
          >
            <ArrowLeft />
          </Link>
        }
      />
      <form
        noValidate
        className="mx-auto max-w-xl space-y-5"
        onSubmit={async (e) => {
          e.preventDefault();
          if (!actor || pending) return;
          if (LIVE_IDENTITY) {
            if (form.category !== "VEHICLE_PHOTO_CHECK") {
              feedback.accept({ ok: false, error: {
                code: "VALIDATION_ERROR", message: MESSAGES.fixFields,
                fields: { category: "Görev kategorisini seçin." },
              } });
              return;
            }
            if (form.proposedCompensation.trim() === "") {
              feedback.accept({ ok: false, error: {
                code: "VALIDATION_ERROR", message: MESSAGES.fixFields,
                fields: { proposedCompensation: "Önerilen tutarı girin." },
              } });
              return;
            }
            setPending(true);
            try {
              const result = await workflow.create({
                ...form,
                category: form.category,
                proposedCompensation: Number(form.proposedCompensation),
                requestedBy: form.requestedBy ? new Date(form.requestedBy).toISOString() : null,
              });
              if (!result.ok) {
                feedback.accept({ ok: false, error: toUiError(result.failure) });
                return;
              }
              void navigate({ to: "/employer/tasks/$taskId", params: { taskId: result.data.id } });
            } finally {
              setPending(false);
            }
            return;
          }
          const result = run((s) => createTask(s, actor.id, form));
          feedback.accept(result);
          if (result.ok)
            navigate({
              to: "/employer/tasks/$taskId",
              params: { taskId: result.data.id },
            });
        }}
      >
        <Feedback {...feedback} />
        <Field id="title" label="Görev başlığı" error={fields?.["title"]}>
          <input
            {...control("title")}
            maxLength={150}
            placeholder="Beyaz sedanın dış görünüm fotoğrafları"
          />
        </Field>
        <Field
          id="description"
          label="Açıklama"
          error={fields?.["description"]}
        >
          <textarea
            {...control("description")}
            rows={4}
            maxLength={2000}
            placeholder="Araç, park yeri ve kaydedilmesi istenen görünür ayrıntılar"
          />
        </Field>
        <div className="grid gap-5 sm:grid-cols-2">
          <Field id="city" label="Şehir" error={fields?.["city"]}>
            <select {...control("city")}>
              <option value="">Şehir seçin</option>
              {CITIES.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </Field>
          <Field id="category" label="Kategori" error={fields?.["category"]}>
            <select {...control("category")}>
              <option value="VEHICLE_PHOTO_CHECK">
                Araç dış görünüm fotoğrafları
              </option>
            </select>
          </Field>
        </div>
        <Field
          id="proposedCompensation"
          label="Önerilen tutar (₺)"
          hint="Bu tutar örnektir. Gerçek para transferi yapılmaz."
          error={fields?.["proposedCompensation"]}
        >
          <input
            {...control("proposedCompensation")}
            type="number"
            min="0"
            step="0.01"
          />
        </Field>
        <Field
          id="requiredEvidence"
          label="İstenen kanıtlar"
          error={fields?.["requiredEvidence"]}
        >
          <textarea
            {...control("requiredEvidence")}
            rows={3}
            maxLength={1000}
            placeholder="Ön, arka ve yan fotoğraflar ile görünür izlere dair notlar"
          />
        </Field>
        <Field
          id="requestedBy"
          label="İstenen tamamlanma tarihi"
          optional
          error={fields?.["requestedBy"]}
        >
          <input {...control("requestedBy")} type="datetime-local" />
        </Field>
        <div className="rounded-xl border bg-card p-4">
          <label
            className="flex items-start gap-3 text-sm"
            htmlFor="permissionConfirmed"
          >
            <input
              id="permissionConfirmed"
              type="checkbox"
              className="mt-1 size-4 shrink-0 accent-primary"
              checked={form.permissionConfirmed}
              onChange={(e) =>
                setForm((f) => ({
                  ...f,
                  permissionConfirmed: e.target.checked,
                }))
              }
              aria-invalid={!!fields?.["permissionConfirmed"]}
              aria-describedby={
                fields?.["permissionConfirmed"]
                  ? "permissionConfirmed-error"
                  : undefined
              }
            />
            <span>
              Dış görünüm fotoğrafları çekilmeden önce araç sahibinden ve çekim
              yapılacak yerin yetkilisinden izin alınması gerektiğini kabul
              ediyorum.
            </span>
          </label>
          {fields?.["permissionConfirmed"] && (
            <p
              id="permissionConfirmed-error"
              className="mt-2 text-sm text-destructive"
            >
              {fields["permissionConfirmed"]}
            </p>
          )}
        </div>
        <Button type="submit" className="w-full" disabled={pending}>
          <Plus /> {pending ? "Gönderiliyor…" : "Görevi yayınla"}
        </Button>
      </form>
    </AppShell>
  );
}

export function ProfileScreen({
  role = "TASK_TAKER",
}: {
  role?: "EMPLOYER" | "TASK_TAKER";
}) {
  const { actor } = useDemo();
  return (
    <AppShell role={role} title="Profil">
      <PageHeader title="Profil" />
      {actor && <ProfileForm key={actor.id} />}
    </AppShell>
  );
}
function ProfileForm() {
  const { actor, run, adoptUser, setActorId } = useDemo();
  const live = useLiveSession();
  const navigate = useNavigate();
  const feedback = useFeedback();
  const [pending, setPending] = useState(false);
  const [form, setForm] = useState({
    operatingCity: actor?.operatingCity ?? "",
    occupation: actor?.occupation ?? "",
    skills: actor?.skills ?? "",
  });
  const fields = feedback.error?.fields;
  const cityControl = {
    id: "operatingCity",
    className: inputClass,
    value: form.operatingCity,
    "aria-invalid": !!fields?.["operatingCity"],
    "aria-describedby": fields?.["operatingCity"] ? "operatingCity-error" : "operatingCity-hint",
    onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
      setForm((f) => ({ ...f, operatingCity: e.target.value }));
    },
  };

  async function saveLiveProfile() {
    if (!actor) return;
    const session = sessionStore.read();
    if (!session) {
      setActorId(null);
      await navigate({ to: "/signin", replace: true });
      return;
    }
    const update: ProfileUpdate = {};
    const errors: Record<string, string> = {};
    if (form.operatingCity !== (actor.operatingCity ?? "")) {
      const city = form.operatingCity.trim();
      if (form.operatingCity && (city.length < 2 || city.length > 100))
        errors["operatingCity"] = "Çalışma şehri 2–100 karakter olmalı.";
      update.operatingCity = city || null;
    }
    if (form.occupation !== (actor.occupation ?? "")) {
      const occupation = form.occupation.trim();
      if (occupation.length > 100) errors["occupation"] = "Meslek alanı en fazla 100 karakter olmalı.";
      update.occupation = occupation || null;
    }
    if (form.skills !== (actor.skills ?? "")) {
      const skills = form.skills.split(/[,\n]/u).map((skill) => skill.trim()).filter(Boolean);
      if (skills.length > 10 || skills.some((skill) => skill.length > 60))
        errors["skills"] = "En fazla 10 beceri girin. Her beceri en fazla 60 karakter olmalı.";
      update.skills = skills;
    }
    if (Object.keys(errors).length) {
      feedback.accept({ ok: false, error: { code: "VALIDATION_ERROR", message: MESSAGES.fixFields, fields: errors } });
      return;
    }

    setPending(true);
    try {
      const result = await identityClient.updateMyProfile(session.accessToken, update);
      if (sessionStore.read()?.accessToken !== session.accessToken) return;
      if (!result.ok) {
        feedback.accept({ ok: false, error: toUiError(result.failure) });
        if (result.failure.kind === "http" && result.failure.status === 401) live.retry();
        return;
      }
      const updated = profileToUser(result.data, session.email);
      adoptUser(updated);
      setForm({
        operatingCity: updated.operatingCity ?? "",
        occupation: updated.occupation ?? "",
        skills: updated.skills ?? "",
      });
      feedback.accept({ ok: true }, "Profil kaydedildi.");
    } finally {
      setPending(false);
    }
  }

  return (
    <form
      className="mx-auto max-w-xl space-y-5"
      noValidate
      aria-busy={pending}
      onSubmit={(e) => {
        e.preventDefault();
        if (pending) return;
        if (LIVE_IDENTITY) {
          void saveLiveProfile();
          return;
        }
        if (actor)
          feedback.accept(
            run((s) => updateMyProfile(s, actor.id, form)),
            "Profil kaydedildi.",
          );
      }}
    >
      <div className="border-b pb-5">
        <h2 className="text-lg font-bold">{actor?.displayName}</h2>
        <p className="mt-1 break-all text-sm text-muted-foreground">
          {actor?.email}
        </p>
        <p className="mt-2 text-xs font-semibold text-info">
          {actor?.role === "EMPLOYER" ? "İşveren" : "Görev Alan"}
        </p>
      </div>
      <Feedback {...feedback} />
      <Field
        id="operatingCity"
        label="Çalışma şehri"
        tag="Kendi beyanı"
        optional
        hint="Başvuru yapabilmek için çalışma şehrinizi belirtin."
        error={fields?.["operatingCity"]}
      >
        {LIVE_IDENTITY ? (
          <input {...cityControl} type="text" maxLength={100} autoComplete="address-level2" />
        ) : (
          <select {...cityControl}>
            <option value="">Belirtilmedi</option>
            {CITIES.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        )}
      </Field>
      <Field
        id="occupation"
        label="Meslek"
        tag="Kendi beyanı"
        optional
        error={fields?.["occupation"]}
      >
        <input
          id="occupation"
          maxLength={100}
          aria-invalid={!!fields?.["occupation"]}
          aria-describedby={
            fields?.["occupation"] ? "occupation-error" : undefined
          }
          className={inputClass}
          value={form.occupation}
          onChange={(e) =>
            setForm((f) => ({ ...f, occupation: e.target.value }))
          }
        />
      </Field>
      <Field
        id="skills"
        label="Beceriler"
        tag="Kendi beyanı"
        optional
        hint="En fazla 10 beceri yazın. Becerileri virgülle veya yeni satırla ayırın. Her beceri en fazla 60 karakter olabilir."
        error={fields?.["skills"]}
      >
        <textarea
          id="skills"
          aria-invalid={!!fields?.["skills"]}
          aria-describedby={fields?.["skills"] ? "skills-error" : "skills-hint"}
          className={inputClass}
          rows={3}
          value={form.skills}
          onChange={(e) => setForm((f) => ({ ...f, skills: e.target.value }))}
        />
      </Field>
      <Button type="submit" disabled={pending}>
        <Check /> {pending ? "Gönderiliyor…" : "Profili kaydet"}
      </Button>
    </form>
  );
}
