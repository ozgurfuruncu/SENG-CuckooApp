import { Link, useNavigate } from "@tanstack/react-router";
import { Check, RotateCcw, Send } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import type { ClientFailure, ClientResult } from "@/api/client";
import { toUiError } from "@/api/errors";
import { workflow, type EvidenceSubmission, type TaskSummary } from "@/api/workflow";
import { formatDateTime, formatMoney } from "@/mock/format";
import {
  ALLOWED_PHOTO_TYPES,
  MAX_PHOTO_BYTES,
  MAX_SUBMISSION_BYTES,
  formatMiB,
} from "@/mock/photo-fixtures";
import { useDemo } from "@/mock/store";
import type { Role } from "@/mock/types";
import { Feedback, useFeedback } from "./form-feedback";
import { EvidencePolicy, UnavailablePrivate } from "./task-bits";
import { Button, Field, Notice, PaymentBadge, StatusBadge, inputClass } from "./ui";
import { useWorkflowQuery, WorkflowResult } from "./workflow-ui";

function useEvidenceContext(taskId: string, actorId: string | undefined, role: Role) {
  type EvidenceContext = { task: TaskSummary; evidence: EvidenceSubmission[] | null };
  const load = useCallback(async (): Promise<ClientResult<EvidenceContext>> => {
    const task = await workflow.getTask(taskId);
    if (!task.ok) return task;
    const participantId = role === "EMPLOYER" ? task.data.employerId : task.data.assignedWorkerId;
    if (!actorId || participantId !== actorId) {
      return { ok: true, data: { task: task.data, evidence: null } };
    }
    const evidence = await workflow.listEvidence(taskId);
    if (!evidence.ok) return evidence;
    return { ok: true, data: { task: task.data, evidence: evidence.data } };
  }, [taskId, actorId, role]);
  return useWorkflowQuery(load);
}

function needsRecheck(failure: ClientFailure) {
  return failure.kind !== "http" || failure.status >= 500 || failure.status === 409;
}

function useEvidenceMutation(refresh: () => void) {
  const feedback = useFeedback();
  const [pending, setPending] = useState(false);
  const busy = useRef(false);
  const active = useRef(true);

  useEffect(() => {
    active.current = true;
    return () => {
      active.current = false;
    };
  }, []);

  async function run<T>(
    send: () => Promise<ClientResult<T>>,
    onSaved: () => void,
    message?: string,
  ) {
    if (busy.current) return;
    busy.current = true;
    feedback.clear();
    setPending(true);
    const result = await send();
    if (!active.current) return;
    busy.current = false;
    setPending(false);

    if (result.ok) {
      feedback.accept(result, message);
      onSaved();
      return;
    }

    const error = toUiError(result.failure);
    if (needsRecheck(result.failure)) {
      refresh();
      if (result.failure.kind !== "http" || result.failure.status >= 500) {
        error.message = "İşlemin kaydedilip kaydedilmediği doğrulanamadı. Görevin güncel durumunu kontrol edin.";
      }
    }
    feedback.accept({ ok: false, error });
  }

  return { feedback, pending, run };
}

function EvidencePhoto({
  taskId,
  evidenceId,
  photoId,
  label,
}: {
  taskId: string;
  evidenceId: string;
  photoId: string;
  label: string;
}) {
  const [attempt, setAttempt] = useState(0);
  const [photo, setPhoto] = useState<ClientResult<string> | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    let url: string | undefined;
    void workflow.getEvidencePhoto(taskId, evidenceId, photoId, controller.signal)
      .then((result) => {
        if (controller.signal.aborted) return;
        if (result.ok) {
          url = URL.createObjectURL(result.data);
          setPhoto({ ok: true, data: url });
        } else {
          setPhoto(result);
        }
      });
    return () => {
      controller.abort();
      if (url) URL.revokeObjectURL(url);
    };
  }, [taskId, evidenceId, photoId, attempt]);

  if (!photo) return <p role="status" className="p-3 text-sm">Fotoğraf yükleniyor…</p>;
  if (!photo.ok) {
    return (
      <Notice
        tone="error"
        title={toUiError(photo.failure).message}
        action={
          <Button variant="outline" size="sm" onClick={() => {
            setPhoto(null);
            setAttempt((value) => value + 1);
          }}>
            Tekrar dene
          </Button>
        }
      />
    );
  }
  return (
    <img
      src={photo.data}
      alt={label}
      className="max-h-[32rem] w-full rounded-xl border bg-muted object-contain"
    />
  );
}

function EvidenceGallery({ taskId, submission }: { taskId: string; submission: EvidenceSubmission }) {
  return (
    <div className="space-y-3">
      <p className="text-sm text-muted-foreground">
        {formatDateTime(submission.submittedAt)} · {submission.photoCount} fotoğraf
      </p>
      <div className="grid gap-3 sm:grid-cols-2">
        {submission.photos.map((photo, index) => (
          <EvidencePhoto
            key={`${taskId}/${submission.id}/${photo.id}`}
            taskId={taskId}
            evidenceId={submission.id}
            photoId={photo.id}
            label={`Kanıt fotoğrafı ${index + 1}`}
          />
        ))}
      </div>
      <h3 className="font-semibold">Gözlem notu</h3>
      <p className="whitespace-pre-wrap break-words text-sm">{submission.notes}</p>
      {submission.revisionReason && (
        <Notice tone="warning" title="Düzeltme gerekçesi">
          <p className="whitespace-pre-wrap break-words">{submission.revisionReason}</p>
        </Notice>
      )}
    </div>
  );
}

function EvidenceList({ taskId, evidence }: { taskId: string; evidence: EvidenceSubmission[] }) {
  const [historyOpen, setHistoryOpen] = useState(false);
  const [latest, ...previous] = evidence;
  if (!latest) return <Notice title="Görüntülenebilen kanıt yok" />;

  return (
    <section className="min-w-0 space-y-4" aria-label="Gönderilen kanıtlar">
      <h2 className="font-bold">Son kanıt gönderimi</h2>
      <EvidenceGallery taskId={taskId} submission={latest} />
      {previous.length > 0 && (
        <details className="border-t pt-4" onToggle={(event) => setHistoryOpen(event.currentTarget.open)}>
          <summary className="cursor-pointer text-sm font-semibold">Önceki gönderimler ({previous.length})</summary>
          {historyOpen && previous.map((entry) => (
            <div key={entry.id} className="mt-4 border-b pb-4">
              <EvidenceGallery taskId={taskId} submission={entry} />
            </div>
          ))}
        </details>
      )}
      <EvidencePolicy />
    </section>
  );
}

export function LiveEvidenceViewer({ taskId }: { taskId: string }) {
  const load = useCallback(() => workflow.listEvidence(taskId), [taskId]);
  const query = useWorkflowQuery(load);
  return (
    <WorkflowResult {...query}>
      {(evidence) => <EvidenceList key={taskId} taskId={taskId} evidence={evidence} />}
    </WorkflowResult>
  );
}

function photoError(photos: File[]) {
  if (photos.length < 1 || photos.length > 5) return "1–5 fotoğraf seçin.";
  if (photos.some((photo) => photo.type && !ALLOWED_PHOTO_TYPES.some((type) => type === photo.type))) {
    return "JPEG veya PNG fotoğraf seçin.";
  }
  if (photos.some((photo) => photo.size < 1 || photo.size > MAX_PHOTO_BYTES)) {
    return "Her fotoğraf 10 MiB veya daha küçük ve boş olmayan bir dosya olmalı.";
  }
  if (photos.reduce((total, photo) => total + photo.size, 0) > MAX_SUBMISSION_BYTES) {
    return "Fotoğrafların toplam boyutu en fazla 50 MiB olabilir.";
  }
}

export function LiveSubmitEvidence({ taskId }: { taskId: string }) {
  const { actor } = useDemo();
  const navigate = useNavigate();
  const query = useEvidenceContext(taskId, actor?.id, "TASK_TAKER");
  const { feedback, pending, run } = useEvidenceMutation(query.refresh);
  const [photos, setPhotos] = useState<File[]>([]);
  const [notes, setNotes] = useState("");
  const [permissionConfirmed, setPermissionConfirmed] = useState(false);
  const [fields, setFields] = useState<{ photos?: string; notes?: string; permission?: string }>({});
  const noteLength = [...notes.trim()].length;

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <Feedback {...feedback} />
      <WorkflowResult {...query}>{({ task, evidence }) => {
        if (!evidence || task.assignedWorkerId !== actor?.id) return <UnavailablePrivate />;
        const revision = task.status === "REVISION_REQUESTED";
        const canSubmit = (task.status === "ASSIGNED" || revision) && task.paymentSimulationStatus === "HELD_SIMULATED";
        const hasDraft = photos.length > 0 || notes.length > 0 || permissionConfirmed;
        return (
          <form noValidate className="space-y-4" aria-busy={pending || query.pending} onSubmit={(event) => {
            event.preventDefault();
            if (!canSubmit || pending || query.pending) return;
            const errors = {
              photos: photoError(photos),
              notes: noteLength < 10 || noteLength > 2000 ? "10–2.000 karakterlik bir gözlem notu girin." : undefined,
              permission: permissionConfirmed ? undefined : "Gerekli izinleri aldığınızı doğrulayın.",
            };
            setFields(errors);
            if (errors.photos || errors.notes || errors.permission) return;
            void run(
              () => workflow.submitEvidence(taskId, { photos, notes: notes.trim(), permissionConfirmed }),
              () => { void navigate({ to: "/taker/tasks/$taskId", params: { taskId } }); },
            );
          }}>
            <h2 className="text-lg font-bold">{task.title}</h2>
            {revision && (
              <Notice tone="warning" title="Düzeltme istendi">
                <p className="whitespace-pre-wrap break-words">{evidence[0]?.revisionReason ?? "Gerekçe görüntülenemedi."}</p>
              </Notice>
            )}
            {!canSubmit && (
              <Notice tone="warning" title="Bu aşamada kanıt gönderilemez">
                <Link to="/taker/tasks/$taskId" params={{ taskId }} className="font-semibold underline">Görev ayrıntılarına dön</Link>
              </Notice>
            )}
            {(canSubmit || hasDraft) && (
              <fieldset disabled={!canSubmit || pending || query.pending} className="space-y-4">
                <Field
                  id="evidence-photos"
                  label="Kanıt fotoğrafları"
                  error={fields.photos}
                  hint="JPEG veya PNG · 1–5 fotoğraf · Fotoğraf başına en fazla 10 MiB · Toplam 50 MiB."
                >
                  <input
                    id="evidence-photos"
                    type="file"
                    multiple
                    accept="image/jpeg,image/png,.jpg,.jpeg,.png"
                    className={inputClass}
                    aria-invalid={!!fields.photos}
                    aria-describedby={fields.photos ? "evidence-photos-error" : "evidence-photos-hint"}
                    onChange={(event) => {
                      setPhotos(Array.from(event.target.files ?? []));
                      setFields((current) => ({ ...current, photos: undefined }));
                    }}
                  />
                </Field>
                <p role="status" className="text-sm text-muted-foreground">
                  {photos.length}/5 fotoğraf seçildi · {formatMiB(photos.reduce((total, photo) => total + photo.size, 0))}
                </p>
                {photos.length > 0 && (
                  <ul className="list-disc break-words pl-5 text-sm">
                    {photos.map((photo, index) => <li key={`${index}/${photo.name}`}>{photo.name}</li>)}
                  </ul>
                )}
                <Field
                  id="evidence-notes"
                  label="Gözle görülen ayrıntılar"
                  hint={`${noteLength}/2.000 karakter · En az 10 karakter`}
                  error={fields.notes}
                >
                  <textarea
                    id="evidence-notes"
                    rows={5}
                    className={inputClass}
                    value={notes}
                    aria-invalid={!!fields.notes}
                    aria-describedby={fields.notes ? "evidence-notes-error" : "evidence-notes-hint"}
                    onChange={(event) => {
                      setNotes(event.target.value);
                      setFields((current) => ({ ...current, notes: undefined }));
                    }}
                  />
                </Field>
                <div>
                  <label className="flex items-start gap-2 text-sm font-medium">
                    <input
                      type="checkbox"
                      className="mt-0.5 size-4 shrink-0 accent-primary"
                      checked={permissionConfirmed}
                      aria-invalid={!!fields.permission}
                      aria-describedby={fields.permission ? "permission-error" : "permission-hint"}
                      onChange={(event) => {
                        setPermissionConfirmed(event.target.checked);
                        setFields((current) => ({ ...current, permission: undefined }));
                      }}
                    />
                    Fotoğraf çekme ve paylaşma iznini doğruluyorum
                  </label>
                  <p id="permission-hint" className="mt-1 text-xs text-muted-foreground">Araç sahibinin ve konumun gerektirdiği izinleri alın.</p>
                  {fields.permission && <p id="permission-error" className="mt-1 text-sm text-destructive">{fields.permission}</p>}
                </div>
                <Button type="submit" className="w-full">
                  <Send aria-hidden />
                  {pending ? "Gönderiliyor…" : revision ? "Kanıtı yeniden gönder" : "Kanıt gönder"}
                </Button>
              </fieldset>
            )}
          </form>
        );
      }}</WorkflowResult>
    </div>
  );
}

export function LiveEvidenceReview({ taskId }: { taskId: string }) {
  const { actor } = useDemo();
  const navigate = useNavigate();
  const query = useEvidenceContext(taskId, actor?.id, "EMPLOYER");
  const { feedback, pending, run } = useEvidenceMutation(query.refresh);
  const [note, setNote] = useState("");
  const [noteError, setNoteError] = useState("");
  const noteLength = [...note.trim()].length;

  return (
    <div className="space-y-5">
      <Feedback {...feedback} />
      <WorkflowResult {...query}>{({ task, evidence }) => {
        if (!evidence || task.employerId !== actor?.id) return <UnavailablePrivate />;
        const latest = evidence[0];
        const canReview = !!latest && task.status === "EVIDENCE_SUBMITTED" && task.paymentSimulationStatus === "HELD_SIMULATED";
        function review(decision: "APPROVE" | "REQUEST_REVISION") {
          if (!latest || !canReview || pending || query.pending) return;
          const trimmed = note.trim();
          const error = noteLength > 500 ? "Not en fazla 500 karakter olabilir." :
            decision === "REQUEST_REVISION" && !trimmed ? "Düzeltme gerekçesi girin." : "";
          setNoteError(error);
          if (error) return;

          void run(
            () => workflow.reviewEvidence(taskId, { decision, evidenceId: latest.id, ...(trimmed ? { note: trimmed } : {}) }),
            () => {
              setNote("");
              if (decision === "APPROVE") {
                void navigate({ to: "/employer/tasks/$taskId/completed", params: { taskId } });
              } else {
                query.refresh();
              }
            },
            decision === "REQUEST_REVISION" ? "Düzeltme istendi." : undefined,
          );
        }

        return (
          <>
            <div className="flex flex-wrap items-center justify-between gap-3 border-b pb-4">
              <h2 className="text-lg font-bold">{task.title}</h2>
              <StatusBadge status={task.status} />
            </div>
            <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_280px]">
              <EvidenceList taskId={taskId} evidence={evidence} />
              <section className="space-y-4 border-y py-5 lg:sticky lg:top-6">
                <h2 className="font-bold">İnceleme kararı</h2>
                <p className="text-lg font-bold">{formatMoney(task.proposedCompensation)} <span className="text-xs font-normal">örnek tutar</span></p>
                <PaymentBadge status={task.paymentSimulationStatus} />
                <p className="text-xs text-muted-foreground">Gerçek para transferi yapılmaz.</p>
                {task.status === "REVISION_REQUESTED" && <Notice tone="warning" title="Düzeltilmiş kanıt bekleniyor" />}
                {task.status === "COMPLETED" && <Notice tone="success" title="İnceleme tamamlandı" />}
                {task.status === "EVIDENCE_SUBMITTED" && !canReview && <Notice title="Bu aşamada inceleme kararı verilemez" />}
                {(canReview || note.length > 0) && (
                  <fieldset className="space-y-3" disabled={!canReview || pending || query.pending} aria-busy={pending || query.pending}>
                    <Field id="review-note" label="İnceleme notu" error={noteError} hint={`${noteLength}/500 karakter · Düzeltme için gerekçe zorunludur.`}>
                      <textarea id="review-note" rows={4} className={inputClass} value={note}
                        aria-invalid={!!noteError} aria-describedby={noteError ? "review-note-error" : "review-note-hint"}
                        onChange={(event) => { setNote(event.target.value); setNoteError(""); }} />
                    </Field>
                    <Button className="w-full" onClick={() => review("APPROVE")}><Check aria-hidden /> Onayla ve tamamla</Button>
                    <Button variant="outline" className="w-full" onClick={() => review("REQUEST_REVISION")}><RotateCcw aria-hidden /> Düzeltme iste</Button>
                  </fieldset>
                )}
              </section>
            </div>
          </>
        );
      }}</WorkflowResult>
    </div>
  );
}

export function LiveTaskCompleted({ taskId }: { taskId: string }) {
  const { actor } = useDemo();
  const load = useCallback(() => workflow.getTask(taskId), [taskId]);
  const query = useWorkflowQuery(load);
  return (
    <WorkflowResult {...query}>{(task) => {
      if (task.employerId !== actor?.id) return <UnavailablePrivate />;
      if (task.status !== "COMPLETED") return <Notice title="Bu görev henüz tamamlanmadı" />;
      return (
        <div className="space-y-6">
          <div className="mx-auto flex max-w-lg flex-col items-center gap-5 py-8 text-center">
            <span className="grid size-24 place-items-center rounded-full bg-success-soft text-success"><Check className="size-14" aria-hidden /></span>
            <p className="text-xl font-bold">{task.title}</p>
            <PaymentBadge status={task.paymentSimulationStatus} />
            <p className="text-sm text-muted-foreground">Kanıt onaylandı ve simüle ödeme serbest bırakıldı. Gerçek para transferi yapılmaz.</p>
            <div className="flex flex-wrap justify-center gap-2">
              <Button asChild><Link to="/employer">Görevlerimi gör</Link></Button>
              <Button asChild variant="outline"><Link to="/employer/tasks/$taskId/review" params={{ taskId }}>Kanıt incelemesini gör</Link></Button>
            </div>
          </div>
          <LiveEvidenceViewer taskId={taskId} />
        </div>
      );
    }}</WorkflowResult>
  );
}
