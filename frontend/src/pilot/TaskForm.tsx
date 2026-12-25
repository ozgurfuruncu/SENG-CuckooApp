import { useState } from "react";
import { LockKeyhole } from "lucide-react";
import { api, cities, useSession } from "./client";
import { amount, categories, type Task } from "./domain";
import { MoneyInput } from "./MoneyInput";
import { ValidatedForm } from "./validation";
import { useAction } from "./shared";

const hints = {
  VEHICLE_PHOTO_CHECK: "Ön, arka ve iki yan görünüm. Plakaları ve kişileri kadraja alma.",
  STOREFRONT_PHOTO: "Vitrinin genel görünümü ve giriş tabelası. Yoldan geçen kişileri çekme.",
  PRODUCT_PHOTO: "Ürünün ön, arka ve yan yüzlerini doğal ışıkta göster.",
};
const examples = {
  VEHICLE_PHOTO_CHECK: "İlan için aracın dış görünüm fotoğrafları",
  STOREFRONT_PHOTO: "Yeni vitrinin ve mağaza tabelasının çekimi",
  PRODUCT_PHOTO: "Satış ilanı için seramik kupanın fotoğrafları",
};
export function TaskForm({ task: latest }: { task?: Task }) {
  const [task] = useState(latest);
  const stale = latest?.version !== task?.version;
  const { profile } = useSession();
  const [category, setCategory] = useState<keyof typeof categories>(task?.category || "PRODUCT_PHOTO");
  const { busy, run, feedback } = useAction();
  if (!profile?.firstName || !profile.lastName || !profile.operatingCity)
    return (
      <div className="page notice">
        Görev oluşturmadan önce{" "}
        <a className="link" href="/profile">
          profilini tamamla.
        </a>
      </div>
    );
  const deadline = task?.requestedBy
    ? new Date(Date.parse(task.requestedBy) + 10800000).toISOString().slice(0, 16)
    : "";
  return (
    <div className="page narrow stack">
      <a className="link" href={task ? "/tasks/" + task.id : "/mine"}>
        ← {task ? "Göreve dön" : "Görevlerim"}
      </a>
      <h1>{task ? "Görevi düzenle" : "Görev oluştur"}</h1>
      <p className="lead">
        Ne istediğini açıkça anlat. İlk başvurudan sonra görev koşullarını değiştiremezsin.
      </p>
      {stale && (
        <div className="notice warning" role="alert">
          Bu görev başka bir yerde değiştirildi.{" "}
          <a className="link" href={location.href}>
            Güncel sürümü aç
          </a>
        </div>
      )}
      <ValidatedForm
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          if (stale) return;
          const fields = new FormData(e.currentTarget);
          void run(async () => {
            const raw = Object.fromEntries(fields);
            const budgetKurus = amount(String(raw.budget));
            const requestedBy = raw.requestedBy ? raw.requestedBy + ":00+03:00" : null;
            if (requestedBy && Date.parse(requestedBy) <= Date.now())
              throw new Error("Teslim için gelecekte bir tarih seç.");
            const result = await api<Task>(task ? "/tasks/" + task.id : "/tasks", {
              method: task ? "PATCH" : "POST",
              body: JSON.stringify({
                title: raw.title,
                city: raw.city,
                description: raw.description,
                category,
                budgetKurus,
                requiredEvidence: raw.requiredEvidence,
                privateInstructions: raw.privateInstructions || null,
                requestedBy,
                permissionConfirmed: fields.has("permission"),
                version: task?.version,
              }),
            });
            location.assign("/tasks/" + result.id);
          });
        }}
      >
        <section className="panel stack">
          <h2>Görev bilgileri</h2>
          <div className="grid-2">
            <label className="field">
              Görev türü
              <select
                id="category"
                value={category}
                onChange={(e) => setCategory(e.target.value as typeof category)}
              >
                {Object.entries(categories).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              Şehir
              <select
                name="city"
                required
                defaultValue={task ? (cities.includes(task.city) ? task.city : "") : profile.operatingCity}
              >
                <option value="">Şehir seç</option>
                {cities.map((c) => (
                  <option key={c}>{c}</option>
                ))}
              </select>
            </label>
          </div>
          <label className="field">
            Görev başlığı
            <input
              name="title"
              required
              minLength={5}
              maxLength={150}
              defaultValue={task?.title}
              placeholder={"Ör. " + examples[category]}
            />
          </label>
          <label className="field">
            Açıklama
            <textarea
              rows={4}
              name="description"
              required
              minLength={20}
              maxLength={2000}
              defaultValue={task?.description}
              placeholder="Görevin kapsamını ve yaklaşık konumu belirt."
            />
            <small>En az 20 karakter. Açık adres veya iletişim bilgisi paylaşma.</small>
          </label>
          <label className="field">
            İstenen fotoğraflar ve notlar
            <textarea
              name="requiredEvidence"
              rows={3}
              maxLength={1000}
              required
              defaultValue={task?.requiredEvidence}
              placeholder={hints[category]}
            />
            <small>Tek teslimde 1–5 fotoğraf ve açıklama istenebilir.</small>
          </label>
        </section>
        <section className="panel stack">
          <h2>Bütçe ve zaman</h2>
          <div className="grid-2">
            <MoneyInput name="budget" label="Görev bütçesi" initialKurus={task?.budgetKurus} />
            <label className="field">
              Teslim zamanı (isteğe bağlı)
              <input type="datetime-local" name="requestedBy" defaultValue={deadline} />
              <small>Türkiye saati</small>
            </label>
          </div>
          <p className="muted">
            Bütçeyi sen belirlersin. Cuckoo ödeme almaz, para aktarmaz veya ödeme garantisi vermez.
          </p>
        </section>
        <section className="panel stack">
          <h2>
            <LockKeyhole size={19} /> Özel talimatlar
          </h2>
          <label className="field">
            Buluşma yeri ve erişim bilgileri
            <textarea
              name="privateInstructions"
              maxLength={1000}
              rows={3}
              defaultValue={task?.privateInstructions || ""}
              placeholder="Gerekli ayrıntıları seçtiğin kişiyle paylaş."
            />
            <small>Yalnızca sen ve seçtiğin görevli görebilir.</small>
          </label>
          <label className="check">
            <input type="checkbox" name="permission" required />
            Görev için gerekli çekim ve konum izinlerine sahip olduğumu onaylıyorum.
          </label>
        </section>
        {feedback}
        <button className="btn" disabled={busy || stale}>
          {busy ? "Kaydediliyor…" : task ? "Değişiklikleri kaydet" : "Görevi yayınla"}
        </button>
      </ValidatedForm>
    </div>
  );
}
