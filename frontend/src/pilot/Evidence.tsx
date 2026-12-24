import { useRef, useState } from "react";
import { type Task, date } from "./domain";
import { Confirm, post, useAction, useResource } from "./shared";
import { api } from "./client";
import { ValidatedForm } from "./validation";
import "./evidence.css";

interface Submission {
  id: string;
  taskId: string;
  submissionId: string;
  version: number;
  submittedAt: string;
  notes: string;
  revisionReason: string | null;
  photos: { id: string }[];
}

function PrivatePhoto({ src, index }: { src: string; index: number }) {
  const [attempt, setAttempt] = useState(0);
  const [failed, setFailed] = useState(false);
  if (failed) return (
    <button type="button" className="btn secondary" onClick={() => {
      setAttempt(a => a + 1);
      setFailed(false);
    }}>
      Fotoğrafı yeniden yükle
    </button>
  );
  return (
    <a href={src} target="_blank" rel="noreferrer">
      <img src={src + "?v=" + attempt} alt={"Teslim fotoğrafı " + (index + 1)} loading="lazy" onError={() => setFailed(true)} />
    </a>
  );
}

function Photos({ entry, editing = false }: { entry: Submission; editing?: boolean }) {
  const path = "/api/v1/tasks/" + entry.taskId + "/evidence/" + entry.id + "/photos/";
  return (
    <div className="photo-grid">
      {entry.photos.map((photo, index) => (
        <div key={photo.id} className="delivery-photo">
          <PrivatePhoto src={path + photo.id} index={index} />
          {editing && (
            <label className="check">
              <input type="checkbox" name="retainedPhotoIds" value={photo.id} defaultChecked />
              {index + 1}. fotoğrafı koru
            </label>
          )}
        </div>
      ))}
    </div>
  );
}

function Version({ entry }: { entry: Submission }) {
  return (
    <article className="stack applicant">
      <small>Sürüm {entry.version} · {date(entry.submittedAt)}</small>
      <p className="pre">{entry.notes}</p>
      <Photos entry={entry} />
      {entry.revisionReason && <p className="notice warning">Düzeltme isteği · {entry.revisionReason}</p>}
    </article>
  );
}

interface Props {
  task: Task;
  owner: boolean;
  refresh: () => void;
}

function Delivery({ task, owner, refresh, approved }: Props & { approved: () => void }) {
  const base = "/tasks/" + task.id;
  const { data, state, retry } = useResource<Submission[]>(base + "/evidence", 10000);
  const { run, busy, feedback } = useAction(() => {
    retry();
    refresh();
  });
  const [note, setNote] = useState("");
  const current = data?.[0];
  const correcting = !owner && task.status === "REVISION_REQUESTED" && current?.revisionReason;
  const upload = !owner && (task.status === "ASSIGNED" || correcting);

  function review(entry: Submission, decision: "REQUEST_REVISION" | "APPROVE") {
    void run(async () => {
      if (decision === "REQUEST_REVISION" && !note.trim()) throw new Error("Düzeltme nedenini yaz.");
      await post(base + "/review", { evidenceId: entry.id, decision, note });
      setNote("");
      if (decision === "APPROVE") approved();
    });
  }

  return (
    <>
      {state}
      {owner && task.status === "ASSIGNED" && (
        <p>Görevli fotoğrafları teslim ettiğinde burada inceleyebilirsin.</p>
      )}
      {!owner && task.status === "EVIDENCE_SUBMITTED" && (
        <p className="notice">Teslimin görev sahibi tarafından inceleniyor.</p>
      )}
      {upload && (
        <ValidatedForm
          className="stack"
          key={current?.id ?? "initial"}
          onSubmit={(e) => {
            e.preventDefault();
            const body = new FormData(e.currentTarget);
            void run(async () => {
              const input = body.get("photos");
              if (input instanceof File && !input.name && !input.size) body.delete("photos");
              const files = body.getAll("photos") as File[];
              const count = files.length + body.getAll("retainedPhotoIds").length;
              if (
                count < 1 || count > 5 ||
                files.some(p => !["image/jpeg", "image/png"].includes(p.type) || p.size > 10 * 1024 * 1024 || !p.size)
              ) throw new Error("1–5 adet JPEG veya PNG seç. Her dosya en fazla 10 MB olmalı.");
              await api(base + "/evidence", { method: "POST", body });
            }, correcting ? "Düzeltmelerin gönderildi." : "Teslimin alındı.");
          }}
        >
          <fieldset disabled={busy} className="stack">
            {correcting && current && (
              <>
                <input type="hidden" name="baseEvidenceId" value={current.id} />
                <p className="notice warning">Düzeltme isteği · {current.revisionReason}</p>
                <h3>Teslimini düzenle</h3>
                <small>İşaretli fotoğraflar korunur. Değiştirmek istediğin fotoğrafın işaretini kaldırıp yenisini ekle.</small>
                <Photos entry={current} editing />
              </>
            )}
            <label className="field">
              {correcting ? "Yeni fotoğraf ekle (isteğe bağlı)" : "Fotoğraflar"}
              <input name="photos" type="file" multiple required={!correcting} accept="image/png,image/jpeg" />
              <small>Toplam 1–5 JPEG veya PNG · Dosya başına en fazla 10 MB. Kişisel bilgiler görünmemeli.</small>
            </label>
            <label className="field">
              Teslim notu
              <textarea
                name="notes"
                required
                minLength={10}
                maxLength={2000}
                defaultValue={correcting ? current?.notes : ""}
                placeholder="Neler çektiğini en az 10 karakterle açıkla."
              />
            </label>
            <label className="check">
              <input required name="permissionConfirmed" type="checkbox" value="true" />
              Çekim ve paylaşım için gerekli izinleri aldım.
            </label>
          </fieldset>
          <button className="btn" disabled={busy}>
            {busy ? "Gönderiliyor…" : correcting ? "Düzeltmeleri gönder" : "Teslim et"}
          </button>
        </ValidatedForm>
      )}
      {current && !correcting && <Version entry={current} />}
      {owner && current && task.status === "EVIDENCE_SUBMITTED" && !current.revisionReason && (
        <>
          <label className="field">
            İnceleme notu
            <textarea
              maxLength={500}
              value={note}
              disabled={busy}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Düzeltme için gerekli değişiklikleri belirt."
            />
          </label>
          <div className="row">
            <button className="btn secondary" disabled={busy} onClick={() => review(current, "REQUEST_REVISION")}>
              Düzeltme iste
            </button>
            <Confirm
              disabled={busy}
              label="Teslimi onayla"
              title="Teslimi onayla"
              description="Teslimi onayladığında görev tamamlanacak. Bu işlem geri alınamaz."
              confirmLabel="Onayla ve tamamla"
              confirm={() => review(current, "APPROVE")}
            />
          </div>
        </>
      )}
      {feedback}
      {data && data.length > 1 && (
        <details className="delivery-history">
          <summary>Teslim geçmişi</summary>
          {data.slice(1).map(entry => <Version key={entry.id} entry={entry} />)}
        </details>
      )}
    </>
  );
}

export function Evidence(props: Props) {
  const success = useRef<HTMLDialogElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  return (
    <section className="panel stack">
      <h2 tabIndex={-1} ref={heading}>{props.task.status === "COMPLETED" ? "Görev tamamlandı" : "Teslimler"}</h2>
      <Delivery key={props.task.status} {...props} approved={() => success.current?.showModal()} />
      <dialog ref={success} aria-labelledby="delivery-success" onClose={() => heading.current?.focus()}>
        <form method="dialog" className="stack">
          <h2 id="delivery-success">Görev başarıyla tamamlandı</h2>
          <p>Teslimi onayladın. Görev geçmişinden ayrıntıları inceleyebilirsin.</p>
          <button className="btn">Tamam</button>
        </form>
      </dialog>
      <small>
        Fotoğraflar ve notlar yalnızca görev sahibi ile seçilen kişi tarafından görülebilir. Görev kapandıktan
        30 gün sonra silinir.
      </small>
    </section>
  );
}
