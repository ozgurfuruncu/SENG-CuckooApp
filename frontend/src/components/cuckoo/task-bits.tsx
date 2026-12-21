import { Link } from "@tanstack/react-router";
import { ArrowLeft, CalendarClock, Clock3, Lock, MapPin } from "lucide-react";
import type { ReactNode } from "react";
import {
  CATEGORY_LABEL,
  formatDate,
  formatDateTime,
  formatMoney,
  PAYMENT_LABEL,
} from "@/mock/format";
import { paymentBreakdown, type PaymentBreakdown } from "@/mock/payment";
import { photoByRef, TASK_THUMB } from "@/mock/photos";
import type {
  DemoState,
  Evidence,
  HistoryEvent,
  PaymentStatus,
  Task,
} from "@/mock/types";
import { Card, Notice, PaymentBadge, StatusBadge } from "./ui";

export function TaskMeta({ task }: { task: Task }) {
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-muted-foreground">
      <span className="inline-flex items-center gap-1.5">
        <MapPin className="size-4" aria-hidden /> {task.city}
      </span>
      {task.requestedBy && (
        <span className="inline-flex items-center gap-1.5">
          <CalendarClock className="size-4" aria-hidden /> Son tarih{" "}
          {formatDate(task.requestedBy)}
        </span>
      )}
    </div>
  );
}

export function TaskCard({
  task,
  role,
  extra,
}: {
  task: Task;
  role: "EMPLOYER" | "TASK_TAKER";
  extra?: ReactNode;
}) {
  const inner = (
    <>
      <img
        src={TASK_THUMB}
        alt=""
        width={1024}
        height={768}
        loading="lazy"
        className="size-20 shrink-0 rounded-xl object-cover sm:size-24"
      />
      <div className="min-w-0 flex-1 space-y-2">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <p className="min-w-0 font-bold">{task.title}</p>
          <StatusBadge status={task.status} />
        </div>
        <TaskMeta task={task} />
        <div className="flex flex-wrap items-center gap-2">
          <PaymentBadge status={task.paymentStatus} />
          {extra}
        </div>
      </div>
    </>
  );
  const cls =
    "flex gap-4 rounded-2xl border bg-card p-4 shadow-card transition-colors hover:border-brand/40";
  return role === "EMPLOYER" ? (
    <Link
      to="/employer/tasks/$taskId"
      params={{ taskId: task.id }}
      className={cls}
    >
      {inner}
    </Link>
  ) : (
    <Link
      to="/taker/tasks/$taskId"
      params={{ taskId: task.id }}
      className={cls}
    >
      {inner}
    </Link>
  );
}

export function TaskSummary({ task }: { task: Task }) {
  return (
    <Card className="space-y-4">
      <div className="flex gap-4">
        <img
          src={TASK_THUMB}
          alt="Örnek araç fotoğrafı"
          width={1024}
          height={768}
          className="size-24 shrink-0 rounded-xl object-cover sm:size-28"
        />
        <div className="min-w-0 space-y-2">
          <h2 className="text-lg font-bold">{task.title}</h2>
          <TaskMeta task={task} />
          <div className="flex flex-wrap gap-2">
            <StatusBadge status={task.status} />
            <PaymentBadge status={task.paymentStatus} />
          </div>
        </div>
      </div>
      <dl className="grid gap-4 text-sm sm:grid-cols-2">
        <div className="sm:col-span-2">
          <dt className="font-semibold">Açıklama</dt>
          <dd className="text-muted-foreground">{task.description}</dd>
        </div>
        <div className="sm:col-span-2">
          <dt className="font-semibold">İstenen kanıtlar</dt>
          <dd className="text-muted-foreground">{task.requiredEvidence}</dd>
        </div>
        <div>
          <dt className="font-semibold">Kategori</dt>
          <dd className="text-muted-foreground">
            {CATEGORY_LABEL[task.category]}
          </dd>
        </div>
        <div>
          <dt className="font-semibold">Tutar</dt>
          <dd className="text-muted-foreground">
            {formatMoney(task.proposedCompensation)}
          </dd>
        </div>
      </dl>
      <PaymentPanel
        proposedCompensation={task.proposedCompensation}
        status={task.paymentStatus}
      />
      <p className="rounded-xl bg-muted p-3 text-xs text-muted-foreground">
        İşveren, gerekli izinlerin alınması gerektiğini beyan etti. Fotoğraf
        çekmeden önce araç sahibinden ve çekim yapılacak yerin yetkilisinden
        izin alın. Görev, aracın dış görünümünü fotoğraflamakla sınırlıdır.
      </p>
    </Card>
  );
}

function paymentExplanation(status: PaymentStatus, split: PaymentBreakdown) {
  const first = formatMoney(split.firstHalf);
  const second = formatMoney(split.secondHalf);
  switch (status) {
    case "NOT_FUNDED":
      return `İşveren görev alanı seçip ödemeyi yaptığında ${first} hemen görev alana aktarılır; ${second} kanıt onaylanınca ödenir.`;
    case "FIRST_HALF_RELEASED":
      return `${first} görev alana aktarıldı. ${second} kanıt onaylanana kadar tutuluyor.`;
    case "FULLY_RELEASED":
      return "Tutarın tamamı görev alana aktarıldı.";
    case "REMAINDER_REFUNDED":
      return `Görev iptal edildi. Görev alana aktarılan ${first} onda kaldı; ${second} işverene iade edildi.`;
  }
}

/** #60: the simulated amount, released and held balances, always with the disclaimer. */
export function PaymentPanel({
  proposedCompensation,
  status,
}: {
  proposedCompensation: number;
  status: PaymentStatus;
}) {
  const split = paymentBreakdown(proposedCompensation, status);
  const rows: [string, number][] = [
    ["Toplam tutar", split.total],
    ["Görev alana aktarılan", split.releasedToTaker],
    ["Onay bekleyen (tutulan)", split.held],
    ["İşverene iade edilen", split.refundedToEmployer],
  ];
  return (
    <section
      aria-labelledby="payment-panel-title"
      className="rounded-xl border border-dashed p-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 id="payment-panel-title" className="text-sm font-semibold">
          Ödeme durumu
        </h3>
        <span className="text-xs font-medium text-muted-foreground">
          {PAYMENT_LABEL[status]}
        </span>
      </div>
      <dl
        aria-label="Ödeme dağılımı"
        className="mt-3 grid grid-cols-2 gap-3 text-sm sm:grid-cols-4"
      >
        {rows.map(([label, amount]) => (
          <div key={label}>
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className="font-bold">{formatMoney(amount)}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-3 text-xs text-muted-foreground">
        {paymentExplanation(status, split)}
      </p>
      <p className="mt-1 text-xs font-semibold">
        Simülasyon: gerçek para transferi yapılmaz.
      </p>
    </section>
  );
}

export function PhotoGrid({ refs }: { refs: string[] }) {
  return (
    <ul className="grid grid-cols-2 gap-3">
      {refs.map((r) => {
        const p = photoByRef(r);
        if (!p) return null;
        return (
          <li key={r} className="overflow-hidden rounded-xl border bg-muted">
            <img
              src={p.src}
              alt={p.label}
              width={1024}
              height={768}
              loading="lazy"
              className="aspect-[4/3] w-full object-cover"
            />
            <p className="px-3 py-1.5 text-xs font-medium text-muted-foreground">
              {p.label}
            </p>
          </li>
        );
      })}
    </ul>
  );
}

export function EvidenceBlock({
  evidence,
  title = "Son gönderilen kanıtlar",
}: {
  evidence: Evidence;
  title?: string;
}) {
  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="font-bold">{title}</h2>
        <span className="text-xs text-muted-foreground">
          Sürüm {evidence.version} · {formatDateTime(evidence.submittedAt)}
        </span>
      </div>
      <EvidencePolicy />
      <PhotoGrid refs={evidence.photoRefs} />
      <div className="rounded-xl border p-4">
        <p className="text-sm font-semibold">Görev alanın notları</p>
        <p className="mt-1 whitespace-pre-wrap text-sm text-muted-foreground">
          {evidence.notes}
        </p>
      </div>
    </Card>
  );
}

export function HistoryList({
  events,
  state,
}: {
  events: HistoryEvent[];
  state: DemoState;
}) {
  return (
    <Card as="section" className="space-y-3">
      <h2 className="font-bold">Görev geçmişi</h2>
      <ol
        className="space-y-3 border-l-2 border-border pl-4"
        aria-label="Görev geçmişi"
      >
        {events.map((e) => (
          <li key={e.id} className="relative">
            <span
              className="absolute top-1.5 -left-[1.4rem] size-2.5 rounded-full bg-brand"
              aria-hidden
            />
            <p className="text-sm font-medium">{e.message}</p>
            <p className="text-xs text-muted-foreground">
              {state.users.find((u) => u.id === e.actorId)?.displayName} ·{" "}
              {formatDateTime(e.at)}
            </p>
          </li>
        ))}
      </ol>
    </Card>
  );
}

/** Demo policy copy shown next to the private gallery. */
export function EvidencePolicy() {
  return (
    <ul className="space-y-1.5 rounded-xl bg-muted p-3 text-xs text-muted-foreground">
      <li className="flex items-start gap-2">
        <Lock className="mt-0.5 size-3.5 shrink-0" aria-hidden />
        Kanıtlar yalnızca uygulama içinde görüntülenir.
      </li>
      <li className="flex items-start gap-2">
        <Clock3 className="mt-0.5 size-3.5 shrink-0" aria-hidden />
        Kanıtlar ve gözlem notları, görev tamamlandıktan veya iptal edildikten
        30 gün sonra silinir.
      </li>
    </ul>
  );
}

export function UnavailablePrivate() {
  return (
    <Notice tone="locked" title="Bu görevin kanıtlarına erişiminiz yok.">
      Fotoğrafları ve gözlem notlarını yalnızca görevi yayınlayan işveren ve
      göreve atanan kişi görebilir.
    </Notice>
  );
}

export function TaskNotFound() {
  return (
    <Notice tone="error" title="Görev bulunamadı">
      Görev mevcut olmayabilir veya demo sıfırlanmış olabilir. Görevlerim
      sayfasına dönün.
    </Notice>
  );
}

export const BackIcon = () => <ArrowLeft className="size-5" />;
