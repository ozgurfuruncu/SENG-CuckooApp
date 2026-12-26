import { useState } from "react";
import { ArrowUpRight, Camera, CalendarClock, CarFront, MapPin, Package, Store, SlidersHorizontal } from "lucide-react";
import { cities, useSession } from "./client";
import { type Task, type Application, categories, statuses, results, money, date, filters, listingSort, budgetFilter } from "./domain";
import { MoneyInput } from "./MoneyInput";
import { ValidatedForm } from "./validation";
import { Confirm, Empty, useResource, useAction, post } from "./shared";

export function Badge({ task: t }: { task: Task }) {
  return (
    <span
      className={
        "pill " +
        (["COMPLETED", "OPEN"].includes(t.status)
          ? "success"
          : t.status === "REVISION_REQUESTED"
            ? "warning"
            : "")
      }
    >
      {statuses[t.status]}
    </span>
  );
}
export function Card({
  task: t,
  application: a,
  refresh,
}: {
  task: Task;
  application?: Application;
  refresh?: () => void;
}) {
  const Icon =
    { VEHICLE_PHOTO_CHECK: CarFront, PRODUCT_PHOTO: Package, STOREFRONT_PHOTO: Store }[t.category] || Camera;
  const { run, busy, feedback } = useAction(refresh);
  const linkable = !a || t.status === "OPEN" || a.status === "ACCEPTED";
  return (
    <article className="panel task-card stack">
      <div className="between">
        <span className="category">
          <Icon size={20} />
          {categories[t.category]}
        </span>
        <Badge task={t} />
      </div>
      <h2>
        {linkable ? (
          <a href={"/tasks/" + t.id}>
            {t.title} <ArrowUpRight size={18} />
          </a>
        ) : (
          t.title
        )}
      </h2>
      <p className="excerpt muted">{t.description}</p>
      <div className="row meta">
        <span>
          <MapPin size={16} />
          {t.city}
        </span>
        {t.requestedBy && (
          <span>
            <CalendarClock size={16} />
            {date(t.requestedBy)}
          </span>
        )}
      </div>
      {t.inactivityWarning && <p className="notice warning">90 gün işlem yapılmazsa görev kapanır.</p>}
      {a && (
        <p>
          Başvuru · <strong>{results[a.status]}</strong>
        </p>
      )}
      {!a && t.applicationStatus && <p>Başvurun · {results[t.applicationStatus]}</p>}
      {typeof t.applicationCount === "number" && <p>{t.applicationCount} başvuru</p>}
      {t.cancellationReason && <p>İptal nedeni · {t.cancellationReason}</p>}
      {feedback}
      <div className="between card-bottom">
        <strong className="price">{money(t.budgetKurus)}</strong>
        {a?.status === "PENDING" ? (
          <Confirm
            disabled={busy}
            label="Başvuruyu geri çek"
            title="Başvuruyu geri çekmek istiyor musun?"
            description="Bu göreve yeniden başvuramazsın."
            danger
            confirm={() =>
              run(async () => {
                await post("/tasks/" + t.id + "/applications/" + a.id + "/withdraw");
              })
            }
          />
        ) : linkable ? (
          <a className="link" href={"/tasks/" + t.id}>
            {a?.status === "ACCEPTED" ? "Göreve git" : "Ayrıntılar"} →
          </a>
        ) : (
          <details>
            <summary>Görev özeti</summary>
            <p>{t.description}</p>
            <p>{t.requiredEvidence}</p>
          </details>
        )}
      </div>
    </article>
  );
}
const query = new URLSearchParams(location.search);
function filterLabel(field: string, options: Record<string, string>) {
  const key = query.get(field);
  return key && Object.hasOwn(options, key) ? options[key] : null;
}
function options(items: Record<string, string>) {
  return Object.entries(items).map(([value, label]) => (
    <option key={value} value={value}>
      {label}
    </option>
  ));
}
export function Listings({ mine = false }: { mine?: boolean }) {
  const scope = mine ? (query.get("scope") === "assigned" ? "assigned" : "created") : "discover";
  const creator = scope === "created";
  const sort = listingSort(scope, query.get("sort"));
  const city = useSession().profile?.operatingCity;
  const [showFilters, setShowFilters] = useState(false);
  const lower = budgetFilter(query.get("minBudgetKurus"));
  const upper = budgetFilter(query.get("maxBudgetKurus"));
  const applied = [
    query.get("city"),
    filterLabel("category", categories),
    filterLabel("status", statuses),
    lower && "En az " + money(lower),
    upper && "En çok " + money(upper),
    sort === "deadline" && "En yakın tarih",
    creator && sort === "newest" && "En yeni",
  ].filter(Boolean);
  const params = new URLSearchParams(query);
  const offset = Math.max(0, Number(params.get("offset")) || 0);
  params.set("scope", scope);
  params.set("sort", sort);
  params.set("limit", "13");
  params.set("offset", String(offset));
  const { data, state } = useResource<Task[]>("/tasks?" + params);
  const [error, setError] = useState("");
  function page(next: number) {
    params.set("offset", String(next));
    return location.pathname + "?" + params;
  }
  const reset = location.pathname + (mine ? "?scope=" + scope : "");
  return (
    <div className={"page stack listing" + (creator ? " creator" : "")}>
      <div className="page-head">
        <div>
          <p className="eyebrow">{scope === "created" ? "Görev veren" : "Görev alan"}</p>
          <h1>{scope === "assigned" ? "Üstlendiklerim" : mine ? "Görevlerim" : "Görevleri keşfet"}</h1>
        </div>
      </div>
      <div className={creator ? "between" : "mobile-filters stack"}>
        {sort === "activity" && <p className="muted">Son hareketlere göre</p>}
        <button className="btn secondary" aria-expanded={showFilters} aria-controls="filters" onClick={()=>setShowFilters(v=>!v)}>
          <SlidersHorizontal size={17}/> Filtrele ve sırala {applied.length ? "("+applied.length+")" : ""}
        </button>
        {!showFilters && applied.length > 0 && <div className="row">
          {applied.map(label=><span key={String(label)} className="pill">{label}</span>)}
          <a className="link" href={reset}>Temizle</a>
        </div>}
      </div>
      <ValidatedForm
        id="filters"
        className={"panel stack "+(showFilters ? "expanded" : "")}
        onChange={() => setError("")}
        onSubmit={(e) => {
          e.preventDefault();
          try {
            location.search = filters(new FormData(e.currentTarget)).toString();
          } catch (err) {
            setError((err as Error).message);
            e.currentTarget.querySelector<HTMLInputElement>("[name=maxBudgetKurus]")?.focus();
          }
        }}
      >
        <input type="hidden" name="scope" value={scope} />
        <div className="filters">
          <label className="field">
            Şehir
            <select name="city" defaultValue={query.get("city") || ""}>
              <option value="">Tüm şehirler</option>
              {cities.map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <label className="field">
            Görev türü
            <select name="category" defaultValue={query.get("category") || ""}>
              <option value="">Tüm türler</option>
              {options(categories)}
            </select>
          </label>
          {mine && (
            <label className="field">
              Durum
              <select name="status" defaultValue={query.get("status") || ""}>
                <option value="">Tüm durumlar</option>
                {options(statuses)}
              </select>
            </label>
          )}
          {(["minBudgetKurus", "maxBudgetKurus"] as const).map((key, i) => (
            <MoneyInput
              key={key}
              name={key}
              label={i ? "En çok" : "En az"}
              initialKurus={i ? upper : lower}
            />
          ))}
          <label className="field">
            Sıralama
            <select name="sort" defaultValue={sort}>
              {creator && <option value="activity">Son hareketler</option>}
              <option value="newest">En yeni</option>
              <option value="deadline">En yakın tarih</option>
            </select>
          </label>
        </div>
        <div className="row">
          <button className="btn small">Filtrele</button>
          {!mine && city && cities.includes(city) && (
            <button
              className="btn secondary small"
              type="button"
              onClick={({ currentTarget }) => {
                const form = currentTarget.form!;
                form.querySelector<HTMLSelectElement>("[name=city]")!.value = city;
                form.requestSubmit();
              }}
            >
              <MapPin size={16} /> Şehrim · {city}
            </button>
          )}
          <a className="link" href={reset}>
            Filtreleri temizle
          </a>
        </div>
        {error && (
          <div role="alert" className="notice error">
            {error}
          </div>
        )}
      </ValidatedForm>
      {state}
      {data?.length === 0 && (
        <Empty title={mine && !applied.length ? "Bu listede henüz görev yok" : "Uygun görev bulunamadı"}>
          {applied.length ? (
            <a className="link" href={reset}>Filtreleri temizle</a>
          ) : creator ? (
            <a className="link" href="/create">Yeni görev oluştur →</a>
          ) : mine ? (
            <a className="link" href="/tasks">Tüm açık görevleri gör →</a>
          ) : (
            <p>Yeni görevler yayınlandığında burada göreceksin.</p>
          )}
        </Empty>
      )}
      <div className="task-grid">
        {data?.slice(0, 12).map((t) => (
          <Card key={t.id} task={t} />
        ))}
      </div>
      <div className="row">
        {offset > 0 && (
          <a className="btn secondary" href={page(Math.max(0, offset - 12))}>
            Önceki sayfa
          </a>
        )}
        {data && data.length > 12 && (
          <a className="btn secondary" href={page(offset + 12)}>
            Sonraki sayfa
          </a>
        )}
      </div>
    </div>
  );
}
export function Applications() {
  const { data, state, retry } = useResource<Application[]>("/me/applications");
  const [filter, setFilter] = useState("");
  const items = data?.filter((a) => !filter || a.status === filter);
  return (
    <div className="page stack">
      <div className="page-head">
        <h1>Başvurularım</h1>
        <label className="field">
          Başvuru durumu
          <select value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="">Tümü</option>
            {options(results)}
          </select>
        </label>
      </div>
      {state}
      {items?.length === 0 && (
        <Empty title="Gösterilecek başvuru yok">
          <a className="link" href="/tasks">
            Açık görevleri keşfet →
          </a>
        </Empty>
      )}
      <div className="task-grid">
        {items?.map((a) => a.task ? (
          <Card key={a.id} task={a.task} application={a} refresh={retry} />
        ) : (
          <article key={a.id} className="panel stack">
            <h2>Görev ayrıntıları kullanılamıyor</h2>
            <p>Başvuru · <strong>{results[a.status]}</strong></p>
            <small>{date(a.submittedAt)}</small>
          </article>
        ))}
      </div>
    </div>
  );
}
