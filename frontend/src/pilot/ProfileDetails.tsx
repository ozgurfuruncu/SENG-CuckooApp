import { useRef, useState } from "react";
import { Plus, UserRound, X } from "lucide-react";
import { api, occupations, roleLabels, skills, useSession, type Profile, type Role } from "./client";
import { categories } from "./domain";
import "./profile.css";

const normalizedSkill = (value: string) => value.trim().normalize("NFC").replace(/\s+/gu, " ");
const skillKey = (value: string) => normalizedSkill(value).toLocaleLowerCase("tr-TR");

function Skills({ initial, onChange }: { initial: string[]; onChange?: () => void }) {
  const [items, setItems] = useState(initial);
  const [editing, setEditing] = useState(false);
  const [query, setQuery] = useState("");
  const suggestions = skills.filter(skill =>
    skillKey(skill).includes(skillKey(query)) && !items.some(item => skillKey(item) === skillKey(skill))
  );
  const [error, setError] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  function close() {
    setQuery("");
    setError("");
    setEditing(false);
    requestAnimationFrame(() => trigger.current?.focus());
  }
  function add(selection = query) {
    const field = input.current!;
    const value = normalizedSkill(selection);
    const message =
      !value || /\p{C}/u.test(value)
        ? "Geçerli bir beceri yaz."
        : items.some((item) => skillKey(item) === skillKey(value))
          ? "Bu beceriyi zaten ekledin."
          : "";
    field.setCustomValidity(message);
    setError(message);
    if (message) {
      field.focus();
      return;
    }
    setQuery("");
    setItems([...items, value]);
    onChange?.();
    if (items.length + 1 === 10) close();
    else field.focus();
  }
  return (
    <fieldset className="field">
      <legend>Becerilerim</legend>
      <div className="skill-editor">
        {items.map((item, index) => (
          <span className="skill-chip" key={index + item}>
            <input type="hidden" name="skills" value={item} />
            {item}
            <button
              type="button"
              aria-label={item + " becerisini kaldır"}
              onClick={() => {
                setItems(items.filter((_, i) => i !== index));
                setError("");
                input.current?.setCustomValidity(
                  input.current.value.trim() ? "Beceriyi ekle veya vazgeç." : "",
                );
                onChange?.();
                requestAnimationFrame(() => (input.current || trigger.current)?.focus());
              }}
            >
              <X aria-hidden="true" />
            </button>
          </span>
        ))}
        {!editing && items.length < 10 && (
          <button type="button" ref={trigger} className="link row" onClick={() => setEditing(true)}>
            <Plus aria-hidden="true" /> Beceri ekle
          </button>
        )}
      </div>
      {editing && (
        <div className="row">
          <input
            ref={input}
            autoFocus
            autoComplete="off"
            value={query}
            aria-label="Yeni beceri"
            maxLength={40}
            placeholder="Ör. Gece çekimi"
            data-own-error
            aria-invalid={!!error}
            aria-describedby={error ? "skill-error" : "skill-tip"}
            onChange={(e) => {
              setQuery(e.currentTarget.value);
              setError("");
              e.currentTarget.setCustomValidity(
                e.currentTarget.value.trim() ? "Beceriyi ekle veya vazgeç." : "",
              );
            }}
            onInvalid={(e) => setError(e.currentTarget.validationMessage)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.nativeEvent.isComposing) {
                e.preventDefault();
                add();
              } else if (e.key === "Escape") close();
            }}
          />
          <button type="button" className="btn small" onClick={() => add()}>
            Ekle
          </button>
          <button type="button" className="btn ghost small" onClick={close}>
            Vazgeç
          </button>
        </div>
      )}
      {editing && suggestions.length > 0 && (
        <div className="skill-suggestions" role="group" aria-label="Önerilen beceriler">
          {suggestions.map(skill => (
            <button key={skill} type="button" onClick={() => add(skill)}>
              <Plus size={16} aria-hidden="true" />{skill}
            </button>
          ))}
        </div>
      )}
      {error && (
        <small id="skill-error" className="field-error" role="alert">
          {error}
        </small>
      )}
      <small id="skill-tip">Önerilerden seç veya kendin yaz. En fazla 10 beceri ekleyebilirsin.</small>
    </fieldset>
  );
}

export function RoleDetails({
  role,
  profile,
  onChange,
}: {
  role: Role;
  profile?: Profile;
  onChange?: () => void;
}) {
  return (
    <>
      <label className="field">
        {role === "TAKE" ? "Hakkımda" : "Kısa tanıtım"}
        <textarea
          name="description"
          id="description"
          maxLength={1000}
          rows={4}
          defaultValue={profile?.description ?? ""}
          placeholder={
            role === "TAKE"
              ? "Deneyiminden ve çekim yaparken nelere dikkat ettiğinden bahset."
              : "Kendini ve ne tür görevler yayınladığını kısaca anlat."
          }
        />
        <small>İletişim bilgilerini paylaşma. En fazla 1.000 karakter.</small>
      </label>
      {role === "TAKE" && (
        <>
          <label className="field">
            Meslek
            <select id="occupation" name="occupation" defaultValue={profile?.occupation ?? ""}>
              <option value="">Belirtmek istemiyorum</option>
              {profile?.occupation && !occupations.includes(profile.occupation) && (
                <option>{profile.occupation}</option>
              )}
              {occupations.map((value) => (
                <option key={value}>{value}</option>
              ))}
            </select>
          </label>
          <Skills initial={profile?.skills ?? []} onChange={onChange} />
          <fieldset className="field">
            <legend>İlgilendiğim görevler</legend>
            <div className="skill-list">
              {Object.entries(categories).map(([value, label]) => (
                <label key={value}>
                  <input
                    type="checkbox"
                    name="preferredTaskTypes"
                    value={value}
                    defaultChecked={profile?.preferredTaskTypes.includes(value)}
                  />
                  {label}
                </label>
              ))}
            </div>
            <small>
              İstediğin kadar seçim yapabilirsin. Bu tercihler diğer görevlere başvurmanı engellemez.
            </small>
          </fieldset>
        </>
      )}
    </>
  );
}

export function roleFields(data: FormData, role: Role, profile?: Profile) {
  const description = String(data.get("description")).trim();
  if (role === "CREATE") return { description };
  const occupation = data.get("occupation") || null;
  const selected = data.getAll("skills");
  return {
    description,
    ...(occupation !== profile?.occupation && { occupation }),
    ...(JSON.stringify(selected) !== JSON.stringify(profile?.skills) && { skills: selected }),
    preferredTaskTypes: data.getAll("preferredTaskTypes"),
  };
}

export function ChooseIdentity({ profile }: { profile: Profile }) {
  const { updateProfile } = useSession();
  const [choice, setChoice] = useState<Role>();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  async function save() {
    if (!choice || pending) return;
    setPending(true);
    setError("");
    try {
      updateProfile(
        await api<Profile>("/me", {
          method: "PATCH",
          body: JSON.stringify({ identitySource: choice }),
        }),
      );
    } catch (err) {
      setError((err as Error).message);
      setPending(false);
    }
  }
  return (
    <section className="panel stack">
      <h2>Ortak bilgilerini seç</h2>
      <p>
        Adın, soyadın, şehrin ve fotoğrafın artık iki profilinde de aynı olacak. Seçmediğin profilin eski
        kişisel bilgileri kaldırılacak. Başvuruların ve görevlerin korunacak.
      </p>
      <fieldset className="shared-choices" disabled={pending}>
        <legend>Hangi profilin bilgilerini kullanmak istiyorsun?</legend>
        {profile.identityChoices.map((item) => (
          <label className="row" key={item.activeRole}>
            <input
              type="radio"
              name="identitySource"
              value={item.activeRole}
              checked={choice === item.activeRole}
              onChange={() => setChoice(item.activeRole)}
            />
            {item.hasAvatar ? (
              <img
                className="portrait"
                src={"/api/v1/me/avatar?identitySource=" + item.activeRole}
                alt="Profil fotoğrafı"
              />
            ) : (
              <UserRound aria-label="Fotoğraf yok" />
            )}
            <span>
              <strong>{roleLabels[item.activeRole]}</strong>
              <small className="block">
                {item.firstName} {item.lastName} · {item.operatingCity || "Şehir belirtilmedi"}
              </small>
            </span>
          </label>
        ))}
      </fieldset>
      {error && (
        <p className="notice error" role="alert">
          {error}
        </p>
      )}
      <button type="button" className="btn" disabled={pending || !choice} onClick={save}>
        {pending ? "Kaydediliyor…" : "İki profilde de kullan"}
      </button>
    </section>
  );
}
