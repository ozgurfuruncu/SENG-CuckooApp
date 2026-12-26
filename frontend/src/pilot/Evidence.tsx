import { Plus, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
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

function Preview({ file }: { file: File }) {
  const [src, setSrc] = useState<string>();
  useEffect(() => {
    const url = URL.createObjectURL(file);
    setSrc(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  return <img src={src} alt={file.name} />;
}

function Photos({ entry, editing = false, full, removed, onKeep }: {
  entry: Submission;
  editing?: boolean;
  full?: boolean;
  removed?: string[];
  onKeep?: (id: string, keep: boolean) => void;
}) {
  const path = "/api/v1/tasks/" + entry.taskId + "/evidence/" + entry.id + "/photos/";
  return (
    <div className="photo-grid">
      {entry.photos.map((photo, index) => (
        <div key={photo.id} className="delivery-photo">
          <PrivatePhoto src={path + photo.id} index={index} />
          {editing && (
            <label className="check">
              <input type="checkbox" name="retainedPhotoIds" value={photo.id} checked={!removed?.includes(photo.id)}
                onChange={e => onKeep?.(photo.id, e.target.checked)}
                disabled={full && removed?.includes(photo.id)} />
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
  const [files, setFiles] = useState<File[]>([]);
  const [removed, setRemoved] = useState<string[]>([]);
  const [photoError, setPhotoError] = useState("");
  const current = data?.[0];
  const correcting = !owner && task.status === "REVISION_REQUESTED" && current?.revisionReason;
  const upload = !owner && (task.status === "ASSIGNED" || correcting);

  const total = files.length + (correcting ? current.photos.length - removed.length : 0);

  function addPhotos(input: HTMLInputElement) {
    const batch = Array.from(input.files ?? []);
    input.value = "";
    if (!batch.length) return;
    if (batch.length + total > 5) {
      setPhotoError("Seçim eklenmedi. En fazla " + (5 - total) + " fotoğraf daha seçebilirsin.");
      return;
    }
    if (batch.some(p => !["image/jpeg", "image/png"].includes(p.type) || !p.size || p.size > 10 * 1024 * 1024)) {
      setPhotoError("Seçim eklenmedi. Her fotoğraf JPEG veya PNG biçiminde ve en fazla 10 MB olmalı.");
      return;
    }
    setPhotoError("");
    setFiles([...files, ...batch]);
  }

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
              body.delete("photos");
              files.forEach(file => body.append("photos", file));
              if (!total || total > 5) throw new Error("Teslim için 1–5 fotoğraf seç.");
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
                <Photos entry={current} editing full={total >= 5} removed={removed} onKeep={(id, keep) => {
                  setPhotoError("");
                  setRemoved(keep ? removed.filter(item => item !== id) : [...removed, id]);
                }} />
              </>
            )}
            <div className="field">
              <span aria-live="polite">Fotoğraflar · {total}/5</span>
              <div className="photo-tiles">
                {files.map((file, i) => (
                  <div className="photo-tile" key={i}>
                    <Preview file={file} />
                    <button type="button" aria-label={i + 1 + ". yeni fotoğrafı kaldır"}
                      onClick={() => {
                        setFiles(files.filter((_, index) => index !== i));
                        setPhotoError("");
                      }}>
                      <X size={18} aria-hidden />
                    </button>
                  </div>
                ))}
                {total < 5 && (
                  <label className="photo-tile photo-add">
                    <Plus size={30} aria-hidden />
                    Fotoğraf ekle
                    <input name="photos" type="file" multiple required={!total}
                      accept="image/png,image/jpeg" onChange={e => addPhotos(e.currentTarget)} />
                  </label>
                )}
              </div>
              {photoError && <small className="field-error" role="alert">{photoError}</small>}
              <small>{total === 5 ? "Yeni fotoğraf eklemek için birini kaldır." : "Tek tek veya birden fazla fotoğraf seçebilirsin."} JPEG veya PNG · En fazla 10 MB/adet. Kişisel bilgiler görünmemeli.</small>
            </div>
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
