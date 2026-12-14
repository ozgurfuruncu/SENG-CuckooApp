import { Link } from "@tanstack/react-router";
import { ArrowRight, Plus, Search } from "lucide-react";
import { useCallback, useState } from "react";
import { LIVE_IDENTITY } from "@/api/live";
import { workflow } from "@/api/workflow";
import mascot from "@/assets/mascot.png";
import { employerPaymentStats, listTasks, type PaymentStatsView } from "@/mock/api";
import { formatMoney, PAYMENT_LABEL } from "@/mock/format";
import { CITIES } from "@/mock/seed";
import { useDemo } from "@/mock/store";
import type { PaymentStatus, Task, User } from "@/mock/types";
import { AppShell, PageHeader } from "./shell";
import { TaskCard } from "./task-bits";
import { Button, EmptyState, Field, inputClass } from "./ui";
import { toTaskView, useWorkflowQuery, WorkflowResult } from "./workflow-ui";

export function EmployerDashboard() {
  return (
    <AppShell role="EMPLOYER" title="İşveren paneli">
      {LIVE_IDENTITY ? <LiveEmployerDashboard /> : <DemoEmployerDashboard />}
    </AppShell>
  );
}

function LiveEmployerDashboard() {
  const { actor } = useDemo();
  const query = useWorkflowQuery(workflow.listTasks);
  const stats = useWorkflowQuery(workflow.paymentStats);
  return (
    <>
      <EmployerIntro actor={actor} />
      <WorkflowResult {...stats}>{(data) => <PaymentStats stats={data} />}</WorkflowResult>
      <WorkflowResult {...query}>
        {(data) => <EmployerTasks tasks={data.map(toTaskView)} />}
      </WorkflowResult>
    </>
  );
}

function DemoEmployerDashboard() {
  const { actor, state } = useDemo();
  const tasks = listTasks(state, { ownerId: actor?.id ?? "signed-out" });
  return (
    <>
      <EmployerIntro actor={actor} />
      <PaymentStats stats={employerPaymentStats(tasks)} />
      <EmployerTasks tasks={tasks} />
    </>
  );
}

function EmployerIntro({ actor }: { actor: User | null }) {
  return (
    <>
      <div className="mb-7 flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold">
            Hoş geldiniz{actor ? `, ${actor.displayName.split(" ")[0]}` : ""}!
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Araç fotoğrafı görevleriniz
          </p>
        </div>
        <img src={mascot} alt="" className="size-16 object-contain" />
      </div>
      <Link
        to="/employer/tasks/new"
        className="mb-7 flex items-center gap-4 rounded-2xl bg-primary px-5 py-6 text-primary-foreground shadow-soft"
      >
        <span className="grid size-12 shrink-0 place-items-center rounded-full bg-card text-primary">
          <Plus />
        </span>
        <div className="min-w-0 flex-1">
          <h2 className="text-lg font-bold">Görev oluştur</h2>
          <p className="mt-1 text-sm text-primary-foreground/80">
            Dış görünüm fotoğrafları ve görülebilen ayrıntılar
          </p>
        </div>
        <ArrowRight className="size-5 shrink-0" />
      </Link>
    </>
  );
}

const PAYMENT_ORDER: PaymentStatus[] = ["NOT_FUNDED", "FIRST_HALF_RELEASED", "FULLY_RELEASED", "REMAINDER_REFUNDED"];

/** ADR-003 employer payment totals. Amounts come from the payment ledger in live mode. */
function PaymentStats({ stats }: { stats: PaymentStatsView }) {
  const totals: [string, number][] = [
    ["Toplam ödenen", stats.totalFunded],
    ["Görev alanlara aktarılan", stats.releasedToTakers],
    ["Onay bekleyen (tutulan)", stats.currentlyHeld],
    ["Size iade edilen", stats.refundedToEmployer],
  ];
  return (
    <section aria-labelledby="payment-stats-title" className="mb-7 rounded-2xl border bg-card p-5">
      <h2 id="payment-stats-title" className="text-lg font-bold">Ödeme özeti</h2>
      <dl className="mt-4 grid grid-cols-2 gap-4">
        {totals.map(([label, amount]) => (
          <div key={label}>
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className="text-xl font-bold">{formatMoney(amount)}</dd>
          </div>
        ))}
      </dl>
      <ul className="mt-4 flex flex-wrap gap-x-4 gap-y-1 border-t pt-3 text-xs text-muted-foreground">
        {PAYMENT_ORDER.map((status) => (
          <li key={status}>
            {PAYMENT_LABEL[status]}: <span className="font-semibold text-foreground">{stats.tasksByPaymentStatus[status]}</span>
          </li>
        ))}
      </ul>
      <p className="mt-3 text-xs text-muted-foreground">Gerçek para transferi yapılmaz.</p>
    </section>
  );
}

function EmployerTasks({ tasks }: { tasks: Task[] }) {
  return (
    <>
      <div className="mb-7 grid grid-cols-3 gap-3 border-y py-4">
        {[
          ["Başvuruya açık", tasks.filter((t) => t.status === "OPEN").length],
          [
            "Devam eden",
            tasks.filter((t) =>
              ["ASSIGNED", "EVIDENCE_SUBMITTED", "REVISION_REQUESTED"].includes(
                t.status,
              ),
            ).length,
          ],
          ["Tamamlanan", tasks.filter((t) => t.status === "COMPLETED").length],
        ].map(([label, count]) => (
          <div key={label}>
            <p className="text-2xl font-bold">{count}</p>
            <p className="text-xs text-muted-foreground">{label}</p>
          </div>
        ))}
      </div>
      <h2 className="mb-4 text-lg font-bold">
        Görevlerim{" "}
        <span className="text-sm font-normal text-muted-foreground">
          ({tasks.length})
        </span>
      </h2>
      <div className="space-y-3">
        {tasks.map((task) => (
          <TaskCard
            key={task.id}
            task={task}
            role="EMPLOYER"
            extra={
              <span className="text-xs font-semibold">
                {formatMoney(task.proposedCompensation)}
              </span>
            }
          />
        ))}
        {!tasks.length && <EmptyState title="Henüz görev yok" />}
      </div>
    </>
  );
}

export function TakerDashboard() {
  return (
    <AppShell role="TASK_TAKER" title="Görev Alan paneli">
      {LIVE_IDENTITY ? <LiveTakerDashboard /> : <DemoTakerDashboard />}
    </AppShell>
  );
}

function LiveTakerDashboard() {
  const { actor } = useDemo();
  const query = useWorkflowQuery(workflow.listTasks);
  return (
    <>
      <PageHeader title="Görevlerim">
        <Button variant="outline" size="sm" onClick={query.refresh}>Yenile</Button>
        <Button asChild size="sm">
          <Link to="/taker/find"><Search /> Görev bul</Link>
        </Button>
      </PageHeader>
      <WorkflowResult {...query}>
        {(data) => {
          const assigned = data.filter((task) => task.assignedWorkerId === actor?.id);
          return (
            <div className="space-y-3">
              {assigned.map((task) => (
                <TaskCard key={task.id} task={toTaskView(task)} role="TASK_TAKER" />
              ))}
              {!assigned.length && <EmptyState title="Henüz atanmış görev yok" />}
            </div>
          );
        }}
      </WorkflowResult>
    </>
  );
}

function DemoTakerDashboard() {
  const { actor, state } = useDemo();
  const [tab, setTab] = useState("all");
  const my = state.tasks.filter(
    (t) =>
      t.assignedTaskTakerId === actor?.id ||
      state.applications.some(
        (a) => a.taskId === t.id && a.applicantId === actor?.id,
      ),
  );
  const tasks = my.filter(
    (t) =>
      tab === "all" ||
      (tab === "applications"
        ? t.assignedTaskTakerId !== actor?.id && t.status === "OPEN"
        : tab === "completed"
          ? t.status === "COMPLETED"
          : t.assignedTaskTakerId === actor?.id &&
            ["ASSIGNED", "EVIDENCE_SUBMITTED", "REVISION_REQUESTED"].includes(
              t.status,
            )),
  );
  return (
    <>
      <PageHeader title="Görevlerim">
        <Button asChild size="sm">
          <Link to="/taker/find">
            <Search /> Görev bul
          </Link>
        </Button>
      </PageHeader>
      <div
        role="group"
        aria-label="Görev filtreleri"
        className="mb-5 flex flex-wrap gap-2"
      >
        {(
          [
            ["all", "Tümü"],
            ["applications", "Başvurular"],
            ["active", "Devam eden"],
            ["completed", "Tamamlanan"],
          ] as const
        ).map(([value, label]) => (
          <Button
            key={value}
            aria-pressed={tab === value}
            variant={tab === value ? "primary" : "soft"}
            size="sm"
            onClick={() => setTab(value)}
          >
            {label}
          </Button>
        ))}
      </div>
      <div className="space-y-3">
        {tasks.map((task) => (
          <TaskCard
            key={task.id}
            task={task}
            role="TASK_TAKER"
            extra={
              <span className="text-xs">
                {task.status === "CANCELLED"
                  ? "Görev iptal edildi"
                  : task.assignedTaskTakerId === actor?.id
                    ? "Size atandı"
                    : task.assignedTaskTakerId
                      ? "Başka bir kişiye atandı"
                      : "Başvuru gönderildi"}
              </span>
            }
          />
        ))}
        {!tasks.length && (
          <EmptyState
            title="Bu filtreye uygun görev yok"
            action={
              <Button asChild variant="outline">
                <Link to="/taker/find">
                  Görev bul <ArrowRight />
                </Link>
              </Button>
            }
          />
        )}
      </div>
    </>
  );
}

export function FindTasks() {
  return (
    <AppShell role="TASK_TAKER" title="Görev bul">
      {LIVE_IDENTITY ? <LiveFindTasks /> : <DemoFindTasks />}
    </AppShell>
  );
}

function LiveFindTasks() {
  const [city, setCity] = useState("");
  const [filter, setFilter] = useState("");
  const load = useCallback(() => workflow.listTasks({ status: "OPEN", city: filter || undefined }), [filter]);
  const query = useWorkflowQuery(load);
  return (
    <>
      <PageHeader title="Görev bul" />
      <form
        className="mb-6 flex flex-wrap items-end gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          if (filter === city.trim()) query.refresh();
          else setFilter(city.trim());
        }}
      >
        <Field id="filter-city" label="Şehir">
          <input
            id="filter-city"
            className={inputClass}
            value={city}
            onChange={(event) => setCity(event.target.value)}
          />
        </Field>
        <Button type="submit"><Search /> Ara</Button>
      </form>
      <WorkflowResult {...query}>
        {(data) => (
          <TaskSearchResults tasks={data.map(toTaskView)} clearFilter={() => {
            setCity("");
            setFilter("");
          }} />
        )}
      </WorkflowResult>
    </>
  );
}

function DemoFindTasks() {
  const { state } = useDemo();
  const [city, setCity] = useState("");
  const tasks = listTasks(state, {
    status: "OPEN",
    ...(city ? { city } : {}),
    category: "VEHICLE_PHOTO_CHECK",
  });
  return (
    <>
      <PageHeader title="Görev bul" />
      <div className="mb-6 grid gap-4 sm:grid-cols-2">
        <Field id="filter-city" label="Şehir">
          <select
            id="filter-city"
            className={inputClass}
            value={city}
            onChange={(e) => setCity(e.target.value)}
          >
            <option value="">Tüm şehirler</option>
            {CITIES.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </Field>
        <Field id="filter-category" label="Kategori">
          <select id="filter-category" className={inputClass}>
            <option value="VEHICLE_PHOTO_CHECK">
              Araç dış görünüm fotoğrafları
            </option>
          </select>
        </Field>
      </div>
      <TaskSearchResults tasks={tasks} clearFilter={() => setCity("")} />
    </>
  );
}

function TaskSearchResults({ tasks, clearFilter }: { tasks: Task[]; clearFilter: () => void }) {
  return (
    <>
      <p className="mb-3 text-sm text-muted-foreground">
        Başvuruya açık {tasks.length} görev
      </p>
      <div className="space-y-3">
        {tasks.map((task) => (
          <TaskCard
            key={task.id}
            task={task}
            role="TASK_TAKER"
            extra={
              <span className="text-sm font-bold">
                {formatMoney(task.proposedCompensation)}{" "}
                <span className="text-xs font-normal">örnek tutar</span>
              </span>
            }
          />
        ))}
        {!tasks.length && (
          <EmptyState
            title="Bu şehirde başvuruya açık görev yok"
            action={
              <Button variant="outline" onClick={clearFilter}>
                Şehir filtresini temizle
              </Button>
            }
          />
        )}
      </div>
    </>
  );
}
