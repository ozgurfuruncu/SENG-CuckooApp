import { useId, useRef, useState } from "react";
import { LockKeyhole, MapPin, MessageCircle, UserRound } from "lucide-react";
import { api, landing, useSession } from "./client";
import { SwitchWorkspace } from "./Shell";
import { categories, date, money, results, statuses, type Application, type Task } from "./domain";
import { Badge } from "./Lists";
import { Confirm, post, useAction, useResource } from "./shared";
import { TaskForm } from "./TaskForm";
import { Evidence } from "./Evidence";

function ApplicantProfile({ applicant: a }: { applicant: Application }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const title = useId();
  const p = a.workerProfile;
  if (!p) return null;
  return (
    <>
      <button type="button" className="link py-2" onClick={() => dialog.current?.showModal()}>
        Profili görüntüle
      </button>
      <dialog ref={dialog} aria-labelledby={title}>
        <div className="stack">
          <div className="row">
            <div className="profile-picture">
              {a.hasAvatar ? <img alt="" src={"/api/v1/profiles/" + a.workerId + "/avatar"} /> : <UserRound />}
            </div>
            <div>
              <h2 id={title}>{a.workerName || "Katılımcı"}</h2>
              <p className="muted">{[p.occupation, p.operatingCity].filter(Boolean).join(" · ")}</p>
            </div>
          </div>
          {p.description && <p className="pre">{p.description}</p>}
          {!!p.skills.length && (
            <div className="field">
              <h3>Beceriler</h3>
              <ul className="skill-list">
                {p.skills.map((value) => (
                  <li className="profile-tag" key={value}>
                    {value}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {!!p.preferredTaskTypes.length && (
            <div className="field">
              <h3>İlgilendiği görevler</h3>
              <ul className="skill-list">
                {p.preferredTaskTypes.map((value) => (
                  <li className="profile-tag" key={value}>
                    {categories[value]}
                  </li>
                ))}
              </ul>
            </div>
          )}
          <small>Bu bilgiler başvuran kişinin kendi beyanıdır.</small>
          <button type="button" className="btn secondary" onClick={() => dialog.current?.close()}>
            Kapat
          </button>
        </div>
      </dialog>
    </>
  );
}

function Applicants({ task: t, reload }: { task: Task; reload: () => void }) {
  const path = "/tasks/" + t.id;
  const { data, state, retry } = useResource<Application[]>(path + "/applications", 10000);
  const { busy, run, feedback } = useAction(() => {
    reload();
    retry();
  });
  return (
    <section className="panel stack">
      <h2>Başvurular {data ? "(" + data.length + ")" : ""}</h2>
      {state}
      {feedback}
      {data?.length === 0 && <p className="muted">İlk başvuru geldiğinde burada göreceksin.</p>}
      {data?.map((a) => (
        <div key={a.id} className="stack applicant">
          <div className="row">
            {a.hasAvatar && (
              <img
                width={42}
                height={42}
                className="portrait"
                src={"/api/v1/profiles/" + a.workerId + "/avatar"}
                alt=""
              />
            )}
            <strong>{a.workerName || "Katılımcı"}</strong>
            <span className="pill">{results[a.status]}</span>
            <ApplicantProfile applicant={a} />
          </div>
          {a.note && <p className="pre">{a.note}</p>}
          {a.status === "PENDING" && t.status === "OPEN" && (
            <Confirm
              label="Görevli olarak seç"
              title="Bu başvuruyu kabul etmek istiyor musun?"
              disabled={busy}
              description="Diğer başvurular kapanacak. Seçtiğin kişi özel talimatları görebilecek ve seninle mesajlaşabilecek."
              confirm={() =>
                run(async () => {
                  await post(path + "/assignment", { applicationId: a.id });
                }, "Görevli seçildi.")
              }
            />
          )}
        </div>
      ))}
    </section>
  );
}

function Management({ task: t, reload }: { task: Task; reload: () => void }) {
  const path = "/tasks/" + t.id;
  const { busy, run, feedback } = useAction(reload);
  const canEdit = t.status === "OPEN" && t.applicationCount === 0;
  return (
    <div className="stack">
      {feedback}
      <div className="row">
        {canEdit && (
          <>
            <a className="btn secondary small" href={path + "/edit"}>
              Düzenle
            </a>
            <Confirm
              label="Görevi sil"
              danger
              disabled={busy}
              title="Görevi kalıcı olarak sil?"
              description="Görev, yayınlananlar arasından ve görev geçmişinden kaldırılır. Bu işlem geri alınamaz."
              confirm={() =>
                run(async () => {
                  await api(path + "?version=" + t.version, { method: "DELETE" });
                  location.replace("/mine");
                })
              }
            />
          </>
        )}
        {!canEdit && ["OPEN", "ASSIGNED"].includes(t.status) && (
          <Confirm
            label="Görevi iptal et"
            title="Görevi iptal etmek istiyor musun?"
            danger
            reason
            disabled={busy}
            description="Başvurular kapanır ve mesajlaşma sona erer. Gerekçe ilgili katılımcılara gösterilir. Kişisel bilgi yazma."
            confirm={(reason) =>
              run(async () => {
                await post(path + "/cancel", { reason });
              }, "Görev iptal edildi.")
            }
          />
        )}
      </div>
    </div>
  );
}

function Apply({ task: t, reload }: { task: Task; reload: () => void }) {
  const { profile } = useSession();
  const { busy, run, feedback } = useAction(reload);
  const [note, setNote] = useState("");
  if (t.applicationStatus)
    return (
      <section className="panel stack">
        <h2>{results[t.applicationStatus]}</h2>
        <a className="link" href="/applications">
          Başvurularım →
        </a>
      </section>
    );
  if (!profile?.operatingCity || !profile.firstName || !profile.lastName)
    return (
      <a className="btn" href="/profile">
        Başvurmak için profilini tamamla
      </a>
    );
  return (
    <form
      className="panel stack"
      onSubmit={(e) => {
        e.preventDefault();
        void run(async () => {
          await post("/tasks/" + t.id + "/applications", { note, version: t.version });
        });
      }}
    >
      <h2>Göreve başvur</h2>
      <label className="field">
        Başvuru notu (isteğe bağlı)
        <textarea
          maxLength={500}
          rows={4}
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Uygunluğunu ve deneyimini paylaş."
        />
      </label>
      <small>
        Görev sahibi, görev alan profilindeki bilgileri ve varsa fotoğrafını görebilir. İlk teslimden önce görev
        iptal edilebilir.
      </small>
      {feedback}
      <button className="btn" disabled={busy}>
        {busy ? "Gönderiliyor…" : "Başvur"}
      </button>
    </form>
  );
}
function History({ path }: { path: string }) {
  const { data, state } = useResource<{ id: string; action: string; occurredAt: string }[]>(path + "/history");
  const actions: Record<string, string> = {
    ...statuses,
    CREATED: "Yayınlandı",
    UPDATED: "Düzenlendi",
    APPLIED: "Başvuru alındı",
    WITHDRAWN: "Başvuru geri çekildi",
  };
  return (
    <details className="panel">
      <summary>Görev geçmişi</summary>
      {state}
      {data?.map((e) => (
        <p className="between history" key={e.id}>
          {actions[e.action] || "Görev güncellendi"} <small>{date(e.occurredAt)}</small>
        </p>
      ))}
    </details>
  );
}
export function TaskView({ id, edit }: { id: string; edit: boolean }) {
  const { profile, activeRole } = useSession();
  const path = "/tasks/" + id;
  const { data: t, state, retry } = useResource<Task>(path, 10000);
  if (!t)
    return (
      <div className="page stack">
        <a className="link" href={activeRole ? landing(activeRole) : "/"}>
          ← Görevler
        </a>
        {state}
      </div>
    );
  const owner = t.employerId === profile?.id,
    worker = t.assignedWorkerId === profile?.id;
  const required = owner ? "CREATE" : "TAKE";
  if (required !== activeRole) return <SwitchWorkspace role={required} />;
  if (edit)
    return owner && t.status === "OPEN" && t.applicationCount === 0 ? (
      <TaskForm key={t.id} task={t} />
    ) : (
      <p className="page notice error">
        Bu görev artık düzenlenemez.{" "}
        <a className="link" href={path}>
          Göreve dön
        </a>
      </p>
    );
  const active = t.canViewThread;
  return (
    <div className="page stack">
      <a className="link" href={owner ? "/mine" : worker ? "/applications" : "/tasks"}>
        ← {owner ? "Görevlerim" : worker ? "Başvurularım" : "Görevleri keşfet"}
      </a>
      {state}
      <div className="detail-grid">
        <div className="stack">
          <section className="panel stack">
            <div className="between">
              <p className="eyebrow">{categories[t.category]}</p>
              <Badge task={t} />
            </div>
            <h1>{t.title}</h1>
            <div className="row meta">
              <span>
                <MapPin size={16} />
                {t.city}
              </span>
              <span>Yayın · {date(t.createdAt)}</span>
            </div>
            <p className="pre">{t.description}</p>
            <h2>İstenen fotoğraflar ve notlar</h2>
            <p className="pre">{t.requiredEvidence}</p>
            {t.privateInstructions && (
              <div className="notice">
                <strong>
                  <LockKeyhole size={16} /> Özel talimatlar
                </strong>
                <p className="pre">{t.privateInstructions}</p>
              </div>
            )}
            {t.cancellationReason && <p className="notice">İptal nedeni · {t.cancellationReason}</p>}
            {t.inactivityWarning && <p className="notice warning">90 gün işlem yapılmazsa görev kapanır.</p>}
            {owner && <Management key={t.version + "-" + t.status} task={t} reload={retry} />}
          </section>
          {active && (owner || worker) && <Evidence key={t.id} task={t} owner={owner} refresh={retry} />}
          {!active && t.status === "COMPLETED" && (
            <p className="notice">Saklama süresi dolduğu için özel içerikler kaldırıldı.</p>
          )}
          {(owner || worker) && <History path={path} key={"history-" + t.status} />}
        </div>
        <aside className="stack">
          <div className="panel stack">
            <p className="eyebrow">Görev bütçesi</p>
            <strong className="price">{money(t.budgetKurus)}</strong>
            <small>Cuckoo ödeme almaz, para aktarmaz veya ödeme garantisi vermez.</small>
            {t.requestedBy && <p>Son teslim · {date(t.requestedBy)} (TSİ)</p>}
            {active && (
              <a href={"/messages/" + id} className="btn secondary">
                <MessageCircle size={18} />
                Mesajları aç
              </a>
            )}
          </div>
          {owner ? (
            <Applicants task={t} reload={retry} />
          ) : (
            t.status === "OPEN" && <Apply key={t.version} task={t} reload={retry} />
          )}
        </aside>
      </div>
    </div>
  );
}
