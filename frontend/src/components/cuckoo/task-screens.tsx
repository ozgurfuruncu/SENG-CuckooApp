import { Link } from "@tanstack/react-router";
import { ArrowLeft, Check, CreditCard, Send, X } from "lucide-react";
import { useCallback, useRef, useState } from "react";
import type { ClientResult } from "@/api/client";
import { toUiError } from "@/api/errors";
import { LIVE_IDENTITY } from "@/api/live";
import { workflow, type TaskSummary as LiveTask } from "@/api/workflow";
import * as api from "@/mock/api";
import { useDemo } from "@/mock/store";
import type { Role } from "@/mock/types";
import { Feedback, useFeedback } from "./form-feedback";
import { LiveEvidenceViewer } from "./live-evidence-screens";
import { AppShell, PageHeader, backLinkClass } from "./shell";
import {
  EvidenceBlock,
  HistoryList,
  TaskNotFound,
  TaskSummary,
  UnavailablePrivate,
} from "./task-bits";
import { Button, EmptyState, Field, Notice, inputClass } from "./ui";
import { toTaskView, useWorkflowQuery, WorkflowResult } from "./workflow-ui";

export function TaskDetails({ taskId, role }: { taskId: string; role: Role }) {
  return (
    <AppShell
      role={role}
      title={`${role === "EMPLOYER" ? "İşveren" : "Görev Alan"} · Görev ayrıntıları`}
    >
      <PageHeader
        title="Görev ayrıntıları"
        back={
          <Link
            to={role === "EMPLOYER" ? "/employer" : "/taker"}
            className={backLinkClass}
            aria-label="Görevlerime dön"
          >
            <ArrowLeft />
          </Link>
        }
      />
      {LIVE_IDENTITY ? (
        <LiveTaskDetails key={taskId} taskId={taskId} role={role} />
      ) : (
        <TaskContent key={taskId} taskId={taskId} role={role} />
      )}
    </AppShell>
  );
}

function LiveTaskDetails({ taskId, role }: { taskId: string; role: Role }) {
  const { actor } = useDemo();
  const load = useCallback(() => workflow.getTask(taskId), [taskId]);
  const query = useWorkflowQuery(load);
  const feedback = useFeedback();
  const [note, setNote] = useState("");
  const [applied, setApplied] = useState(false);
  const [pending, setPending] = useState(false);
  const [applicantsVersion, setApplicantsVersion] = useState(0);
  const writing = useRef(false);

  /** #60: one control reloads both the task and, for its owner, the applicant list. */
  function reload() {
    query.refresh();
    setApplicantsVersion((previous) => previous + 1);
  }

  async function perform(action: () => Promise<ClientResult<unknown>>, message: string) {
    if (writing.current) return false;
    writing.current = true;
    setPending(true);
    feedback.clear();
    try {
      const result = await action();
      if (!result.ok && result.failure.kind === "http" && result.failure.problem?.code === "APPLICATION_ALREADY_EXISTS") {
        setApplied(true);
        return false;
      }
      return feedback.accept(result.ok ? result : { ok: false, error: toUiError(result.failure) }, message);
    } finally {
      writing.current = false;
      setPending(false);
      reload();
    }
  }

  return (
    <WorkflowResult {...query}>
      {(task) => (
        <div className="space-y-5">
          <TaskSummary task={toTaskView(task)} />
          <Feedback {...feedback} />
          {role === "EMPLOYER" && task.employerId === actor?.id && (
            <>
              {task.status === "OPEN" && (
                <LiveApplicants
                  task={task}
                  version={applicantsVersion}
                  pending={pending}
                  assign={(id) => perform(() => workflow.assign(task.id, id), "Görev atandı.")}
                />
              )}
              {task.status === "ASSIGNED" && task.paymentStatus === "NOT_FUNDED" && (
                <Notice
                  title="Görev alanı onayladınız: ödemeyi yapın"
                  action={
                    <Button disabled={pending} onClick={() => void perform(() => workflow.fund(task.id), "Ödeme yapıldı; tutarın yarısı görev alana aktarıldı.")}>
                      <CreditCard /> Ödemeyi yap
                    </Button>
                  }
                >
                  Tutarın tamamı tahsil edilir; yarısı hemen görev alana, kalan yarısı kanıtı onayladığınızda ödenir. Gerçek para transferi yapılmaz.
                </Notice>
              )}
            </>
          )}
          {role === "TASK_TAKER" && task.status === "OPEN" && (
            applied ? <Notice tone="success" title="Başvuru gönderildi" /> : (
              <form
                className="space-y-3"
                onSubmit={(event) => {
                  event.preventDefault();
                  if (!actor?.operatingCity?.trim()) return;
                  void perform(() => workflow.apply(task.id, note || undefined), "").then((ok) => {
                    if (ok) setApplied(true);
                  });
                }}
              >
                <h2 className="text-lg font-bold">Bu göreve başvur</h2>
                {!actor?.operatingCity?.trim() && (
                  <Notice
                    tone="warning"
                    title="Çalışma şehrinizi belirtin"
                    action={<Button asChild variant="outline"><Link to="/taker/profile">Profili düzenle</Link></Button>}
                  >
                    Başvuru yapmadan önce profilinizde çalışma şehrinizi belirtin.
                  </Notice>
                )}
                <Field id="application-note" label="Başvuru notu" optional>
                  <textarea
                    id="application-note"
                    rows={3}
                    maxLength={500}
                    className={inputClass}
                    value={note}
                    onChange={(event) => setNote(event.target.value)}
                  />
                </Field>
                <Button type="submit" disabled={pending || !actor?.operatingCity?.trim()}>
                  <Send /> Göreve başvur
                </Button>
              </form>
            )
          )}
          {task.assignedWorkerId && role === "EMPLOYER" && task.employerId === actor?.id && (
            <Notice title="Göreve atanan kişi">{task.assignedWorkerId}</Notice>
          )}
          {role === "TASK_TAKER" && actor && task.assignedWorkerId === actor.id && (
            <Notice title="Görev size atandı">Gerçek para transferi yapılmaz.</Notice>
          )}
          {actor && !query.pending && <LiveEvidenceActions task={task} role={role} actorId={actor.id} />}
          <Button variant="outline" disabled={query.pending} onClick={reload}>Yenile</Button>
        </div>
      )}
    </WorkflowResult>
  );
}

function LiveEvidenceActions({ task, role, actorId }: { task: LiveTask; role: Role; actorId: string }) {
  const taskId = task.id;
  const held = task.paymentStatus === "FIRST_HALF_RELEASED";
  if (role === "EMPLOYER" && task.employerId === actorId) {
    if (task.status === "ASSIGNED" && held) return <Notice title="Kanıt bekleniyor" />;
    if (task.status === "EVIDENCE_SUBMITTED" && held) {
      return (
        <Button asChild>
          <Link to="/employer/tasks/$taskId/review" params={{ taskId }}>
            <Check /> Kanıtları incele
          </Link>
        </Button>
      );
    }
    if (task.status === "REVISION_REQUESTED") {
      return (
        <Notice
          title="Düzeltilmiş kanıt bekleniyor"
          action={
            <Button asChild variant="outline">
              <Link to="/employer/tasks/$taskId/review" params={{ taskId }}>Gönderilen kanıtları gör</Link>
            </Button>
          }
        />
      );
    }
    if (task.status === "COMPLETED") {
      return (
        <Button asChild variant="outline">
          <Link to="/employer/tasks/$taskId/completed" params={{ taskId }}>Tamamlanan görevi gör</Link>
        </Button>
      );
    }
  }
  if (role !== "TASK_TAKER" || task.assignedWorkerId !== actorId) return null;

  return (
    <>
      {task.status === "ASSIGNED" && !held && (
        <Notice tone="warning" title="İşverenin ödemesi bekleniyor">
          İşveren ödemeyi yaptığında tutarın yarısı size aktarılır ve kanıt gönderebilirsiniz.
        </Notice>
      )}
      {held && (task.status === "ASSIGNED" || task.status === "REVISION_REQUESTED") && (
        <Button asChild>
          <Link to="/taker/tasks/$taskId/evidence" params={{ taskId }}>
            <Send /> {task.status === "REVISION_REQUESTED" ? "Kanıtı düzelt" : "Kanıt gönder"}
          </Link>
        </Button>
      )}
      {task.status === "EVIDENCE_SUBMITTED" && (
        <Notice title="İnceleme bekleniyor">Kanıtınız işverenin incelemesine gönderildi.</Notice>
      )}
      {task.status === "COMPLETED" && task.paymentStatus === "FULLY_RELEASED" && (
        <Notice tone="success" title="Görev tamamlandı">Kalan yarı da size ödendi.</Notice>
      )}
      {["EVIDENCE_SUBMITTED", "REVISION_REQUESTED", "COMPLETED"].includes(task.status) && (
        <LiveEvidenceViewer key={task.status} taskId={taskId} />
      )}
    </>
  );
}

function LiveApplicants({ task, version, pending, assign }: {
  task: LiveTask;
  /** Bumped by the page's single refresh control to reload this list too. */
  version: number;
  pending: boolean;
  assign: (applicationId: string) => Promise<boolean>;
}) {
  // `version` is only a reload signal: a new callback makes useWorkflowQuery fetch again.
  const load = useCallback(() => workflow.applications(task.id), [task.id, version]);
  const query = useWorkflowQuery(load);
  return (
    <section className="space-y-3">
      <h2 className="text-lg font-bold">Başvurular</h2>
      <WorkflowResult {...query}>
        {(applications) => (
          <>
            {applications.map((application, index) => (
              <article key={application.id} className="flex flex-wrap items-center justify-between gap-4 rounded-xl border bg-card p-4">
                <div className="min-w-0">
                  <h3 className="font-bold">Başvuru {index + 1}</h3>
                  {application.note && <p className="mt-2 text-sm">{application.note}</p>}
                </div>
                <Button
                  size="sm"
                  aria-label={`Başvuru ${index + 1} için görevi ata`}
                  disabled={pending}
                  onClick={() => void assign(application.id)}
                >
                  <Check /> Ata
                </Button>
              </article>
            ))}
            {!applications.length && <EmptyState title="Henüz başvuru yok" />}
          </>
        )}
      </WorkflowResult>
    </section>
  );
}

function TaskContent({ taskId, role }: { taskId: string; role: Role }) {
  const { actor, state, run } = useDemo();
  const feedback = useFeedback();
  const [note, setNote] = useState("");
  const [cancelConfirm, setCancelConfirm] = useState(false);
  const result = api.getTask(state, taskId, actor?.id);
  if (!actor) return null;
  if (!result.ok) return <TaskNotFound />;
  const task = result.data;
  const owner = task.ownerId === actor.id;
  const assigned = task.assignedTaskTakerId === actor.id;
  const applications = api.listTaskApplications(state, actor.id, taskId);
  const evidence = api.listTaskEvidence(state, actor.id, taskId);
  const history = api.getTaskHistory(state, actor.id, taskId);
  const applied = state.applications.some(
    (a) => a.taskId === taskId && a.applicantId === actor.id,
  );
  return (
    <div className="space-y-6">
      <TaskSummary task={task} />
      <Feedback {...feedback} />
      {role === "EMPLOYER" && owner && (
        <>
          {task.status === "OPEN" && (
            <section className="space-y-3">
              <h2 className="text-lg font-bold">
                Başvurular ({applications.ok ? applications.data.length : 0})
              </h2>
              {applications.ok &&
                applications.data.map((a) => {
                  const u = state.users.find(
                    (user) => user.id === a.applicantId,
                  );
                  return (
                    <article
                      key={a.id}
                      className="flex flex-wrap items-center justify-between gap-4 rounded-xl border bg-card p-4"
                    >
                      <div className="min-w-0">
                        <h3 className="font-bold">{u?.displayName}</h3>
                        <p className="text-xs text-muted-foreground">
                          {u?.operatingCity} · Kendi beyanı
                        </p>
                        {u?.occupation && (
                          <p className="mt-1 text-xs text-muted-foreground">
                            Meslek: {u.occupation} · Kendi beyanı
                          </p>
                        )}
                        {u?.skills && (
                          <p className="text-xs text-muted-foreground">
                            Beceriler: {u.skills} · Kendi beyanı
                          </p>
                        )}
                        {a.note && <p className="mt-2 text-sm">{a.note}</p>}
                      </div>
                      <Button
                        size="sm"
                        aria-label={`${u?.displayName ?? "Başvuran kişiyi"} ata`}
                        onClick={() =>
                          feedback.accept(
                            run((s) =>
                              api.assignTask(s, actor.id, taskId, {
                                applicationId: a.id,
                              }),
                            ),
                            "Görev atandı.",
                          )
                        }
                      >
                        <Check /> Ata
                      </Button>
                    </article>
                  );
                })}
              {applications.ok && !applications.data.length && (
                <EmptyState title="Henüz başvuru yok" />
              )}
            </section>
          )}
          {task.assignedTaskTakerId && (
            <section className="border-y py-4">
              <h2 className="text-sm font-semibold">Göreve atanan kişi</h2>
              <p className="mt-1 font-bold">
                {
                  state.users.find((u) => u.id === task.assignedTaskTakerId)
                    ?.displayName
                }
              </p>
            </section>
          )}
          {task.status === "ASSIGNED" &&
            task.paymentStatus === "NOT_FUNDED" && (
              <Notice
                title="Görev alanı onayladınız: ödemeyi yapın"
                action={
                  <Button
                    onClick={() =>
                      feedback.accept(
                        run((s) =>
                          api.fundTaskPayment(s, actor.id, taskId),
                        ),
                        "Ödeme yapıldı; tutarın yarısı görev alana aktarıldı.",
                      )
                    }
                  >
                    <CreditCard /> Ödemeyi yap
                  </Button>
                }
              >
                Tutarın tamamı tahsil edilir; yarısı hemen görev alana, kalan yarısı kanıtı onayladığınızda ödenir. Gerçek para transferi yapılmaz.
              </Notice>
            )}
          {task.status === "ASSIGNED" &&
            task.paymentStatus === "FIRST_HALF_RELEASED" && (
              <Notice title="Kanıt bekleniyor">
                Ödeme yapıldı; yarısı görev alana aktarıldı, kalan yarı onayınızı
                bekliyor. Gerçek para transferi yapılmaz.
              </Notice>
            )}
          {task.status === "EVIDENCE_SUBMITTED" && (
            <Button asChild>
              <Link to="/employer/tasks/$taskId/review" params={{ taskId }}>
                <Check /> Kanıtları incele
              </Link>
            </Button>
          )}
          {task.status === "REVISION_REQUESTED" && (
            <Notice tone="warning" title="Düzeltme istendi">
              Gerekçe: {task.lastReviewNote ?? "Gerekçe eklenmedi."}
            </Notice>
          )}
          {task.status === "COMPLETED" && (
            <Button asChild variant="outline">
              <Link to="/employer/tasks/$taskId/completed" params={{ taskId }}>
                Tamamlanan görevi gör
              </Link>
            </Button>
          )}
          {["OPEN", "ASSIGNED", "CANCELLED"].includes(task.status) && (
            <div>
              {cancelConfirm ? (
                <Notice
                  tone="warning"
                  title="Bu görev iptal edilsin mi?"
                  action={
                    <div className="flex flex-wrap gap-2">
                      <Button
                        variant="danger"
                        onClick={() => {
                          feedback.accept(
                            run((s) => api.cancelTask(s, actor.id, taskId)),
                            "Görev iptal edildi. Ödeme yapıldıysa kalan yarı size iade edildi.",
                          );
                          setCancelConfirm(false);
                        }}
                      >
                        <X /> İptali onayla
                      </Button>
                      <Button
                        variant="ghost"
                        onClick={() => setCancelConfirm(false)}
                      >
                        Vazgeç
                      </Button>
                    </div>
                  }
                >
                  Bu işlem görevi kapatır. Ödeme yapıldıysa görev alana ödenen
                  yarı onda kalır, kalan yarı size iade edilir.
                </Notice>
              ) : (
                <Button variant="danger" onClick={() => setCancelConfirm(true)}>
                  <X />{" "}
                  {task.status === "CANCELLED"
                    ? "Yeniden iptal et"
                    : "Görevi iptal et"}
                </Button>
              )}
            </div>
          )}
        </>
      )}
      {role === "TASK_TAKER" && (
        <>
          {task.status === "OPEN" && (
            <form
              className="space-y-3"
              onSubmit={(e) => {
                e.preventDefault();
                feedback.accept(
                  run((s) => api.applyForTask(s, actor.id, taskId, { note })),
                  "Başvuru gönderildi.",
                );
              }}
            >
              <h2 className="text-lg font-bold">
                {applied ? "Başvuru gönderildi" : "Bu göreve başvur"}
              </h2>
              {!actor.operatingCity && (
                <Notice
                  tone="warning"
                  title="Çalışma şehrinizi belirtin"
                  action={
                    <Button asChild variant="outline">
                      <Link to="/taker/profile">Profili düzenle</Link>
                    </Button>
                  }
                >
                  Başvuru yapmadan önce profilinizde çalışma şehrinizi belirtin.
                </Notice>
              )}
              <Field id="application-note" label="Başvuru notu" optional>
                <textarea
                  id="application-note"
                  rows={3}
                  maxLength={500}
                  className={inputClass}
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                />
              </Field>
              <Button type="submit">
                <Send />
                {applied ? "Yeniden başvur" : "Göreve başvur"}
              </Button>
            </form>
          )}
          {!assigned && task.status !== "OPEN" && (
            <Notice
              title={
                applied &&
                task.assignedTaskTakerId &&
                task.status !== "CANCELLED"
                  ? "Görev başka bir kişiye atandı"
                  : "Bu görev başvuruya kapalı"
              }
              action={
                <Button asChild variant="outline">
                  <Link to="/taker/find">Açık görevleri gör</Link>
                </Button>
              }
            />
          )}
          {assigned &&
            task.status === "ASSIGNED" &&
            task.paymentStatus === "NOT_FUNDED" && (
              <Notice tone="warning" title="İşverenin ödemesi bekleniyor">
                İşveren ödemeyi yaptığında tutarın yarısı size aktarılır ve
                kanıt gönderebilirsiniz. Gerçek para transferi yapılmaz.
              </Notice>
            )}
          {assigned &&
            ["ASSIGNED", "REVISION_REQUESTED"].includes(task.status) && (
              <>
                {task.status === "REVISION_REQUESTED" && (
                  <Notice tone="warning" title="Düzeltme istendi">
                    Gerekçe: {task.lastReviewNote ?? "Gerekçe eklenmedi."}
                  </Notice>
                )}
                <Button
                  asChild
                  variant={
                    task.paymentStatus === "NOT_FUNDED"
                      ? "outline"
                      : "primary"
                  }
                >
                  <Link to="/taker/tasks/$taskId/evidence" params={{ taskId }}>
                    {task.status === "REVISION_REQUESTED"
                      ? "Kanıtı düzelt"
                      : "Kanıt gönder"}
                  </Link>
                </Button>
              </>
            )}
          {assigned && task.status === "EVIDENCE_SUBMITTED" && (
            <Notice title="Kanıt gönderildi">
              İşverenin incelemesi bekleniyor.
            </Notice>
          )}
          {assigned && task.status === "COMPLETED" && (
            <Notice tone="success" title="Görev tamamlandı">
              Kalan yarı da size ödendi. Gerçek para transferi yapılmaz.
              {task.lastReviewNote && (
                <span className="mt-1 block">
                  İnceleme notu: {task.lastReviewNote}
                </span>
              )}
            </Notice>
          )}
        </>
      )}
      {evidence.ok ? (
        evidence.data[0] && <EvidenceBlock evidence={evidence.data[0]} />
      ) : (
        <UnavailablePrivate />
      )}
      {history.ok && <HistoryList events={history.data} state={state} />}
    </div>
  );
}
