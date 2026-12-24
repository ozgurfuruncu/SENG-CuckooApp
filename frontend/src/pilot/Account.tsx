import { useEffect, useRef, useState, type FormEvent } from "react";
import { ArrowRight, Camera, Eye, EyeOff, FilePenLine, Search, UserRound } from "lucide-react";
import mascot from "@/assets/mascot.png";
import { ValidatedForm } from "./validation";
import { ChooseIdentity, RoleDetails, roleFields } from "./ProfileDetails";
import {
  api,
  ApiError,
  cities,
  landing,
  requiredRole,
  roleLabels,
  useSession,
  type Profile,
  type Role,
} from "./client";

const roles = [
  ["CREATE", "Görev yayınla ve başvuruları yönet.", FilePenLine],
  ["TAKE", "Görev bul, başvur ve teslim et.", Search],
] as const;

function RoleChoice({ suggested, signup }: { suggested: Role | null; signup: boolean }) {
  return (
    <fieldset className="role-choice">
      <legend>{signup ? "İlk profilini seç" : "Hangi profille giriş yapmak istiyorsun?"}</legend>
      <div>
        {roles.map(([value, hint, Icon]) => (
          <label key={value} className="group has-checked:inset-ring-1 has-checked:inset-ring-current">
            <span className="grid size-10 place-items-center rounded-xl bg-[var(--soft)] group-has-checked:bg-[var(--surface)]">
              <Icon aria-hidden="true" />
            </span>
            <input
              type="radio"
              name="activeRole"
              value={value}
              required
              defaultChecked={suggested === value}
              aria-labelledby={"role-" + value}
              aria-describedby={"role-hint-" + value}
            />
            <strong id={"role-" + value}>{roleLabels[value]}</strong>
            <small id={"role-hint-" + value}>{hint}</small>
          </label>
        ))}
      </div>
      <small>
        {signup
          ? "İkinci profilini daha sonra Profilim sayfasından davetsiz ekleyebilirsin."
          : "Kayıtlı profilini seç. İstersen giriş yaptıktan sonra Profilim sayfasından diğer profili ekleyebilirsin."}
      </small>
    </fieldset>
  );
}

function Password({ existing }: { existing: boolean }) {
  const [visible, setVisible] = useState(false);
  const label = visible ? "Parolayı gizle" : "Parolayı göster";
  return (
    <div className="field">
      <label htmlFor="password">Parola</label>
      <div className="secret">
        <input
          id="password"
          name="password"
          type={visible ? "text" : "password"}
          required
          autoComplete={existing ? "current-password" : "new-password"}
          minLength={existing ? undefined : 8}
          aria-describedby={existing ? undefined : "password-help"}
        />
        <button type="button" onClick={() => setVisible((value) => !value)} aria-label={label} title={label}>
          {visible ? <EyeOff /> : <Eye />}
        </button>
      </div>
      {!existing && <small id="password-help">En az 8 karakter kullan.</small>}
    </div>
  );
}

function Basics({ profile }: { profile?: Profile }) {
  return (
    <>
      <div className="grid-2">
        <label className="field">
          Ad
          <input
            name="firstName"
            id="firstName"
            defaultValue={profile?.firstName ?? ""}
            maxLength={80}
            required
            autoComplete="given-name"
            pattern=".*\S.*"
            title="Adını gir."
          />
        </label>
        <label className="field">
          Soyad
          <input
            name="lastName"
            id="lastName"
            defaultValue={profile?.lastName ?? ""}
            maxLength={80}
            required
            autoComplete="family-name"
            pattern=".*\S.*"
            title="Soyadını gir."
          />
        </label>
      </div>
      <div className="field">
        <label htmlFor="operatingCity">Şehir</label>
        <select
          id="operatingCity"
          required
          name="operatingCity"
          defaultValue={profile?.operatingCity ?? ""}
          aria-describedby="city-tip"
        >
          <option value="" disabled>
            Şehrini seç
          </option>
          {cities.map((city) => (
            <option key={city}>{city}</option>
          ))}
        </select>
        <small id="city-tip">
          {profile
            ? "Çalışma şehrini kendin beyan edersin. İki profilinde de bu şehir görünür."
            : "Görevler için kullanacağın şehri seç. Bu bilgiyi kendin beyan edersin ve profilinden değiştirebilirsin."}
        </small>
      </div>
    </>
  );
}

function basics(data: FormData) {
  return {
    firstName: String(data.get("firstName")).trim(),
    lastName: String(data.get("lastName")).trim(),
    operatingCity: String(data.get("operatingCity")),
  };
}

export function returnPath() {
  const next = new URLSearchParams(location.search).get("next");
  return next && /^\/(?:tasks|create|mine|applications|profile|messages)(?:[/?#]|$)/.test(next) ? next : "";
}

function Auth({ page }: { page: string }) {
  const { login, register } = useSession();
  const signup = page === "signup";
  const recovery = page === "recover";
  const next = returnPath();
  const suggested = next ? requiredRole(next) : null;
  const [expired] = useState(() => {
    try {
      return sessionStorage.getItem("cuckoo.expired") === "1";
    } catch {
      return false;
    }
  });
  const suffix = next ? "?next=" + encodeURIComponent(next) : "";
  const [token] = useState(() => new URLSearchParams(location.hash.slice(1)).get("token") ?? "");
  const [useToken, setUseToken] = useState(!!token);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const [recovered, setRecovered] = useState(false);
  useEffect(() => {
    if (token) history.replaceState(null, "", location.pathname + location.search);
  }, [token]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const data = new FormData(event.currentTarget);
    const password = String(data.get("password"));
    const email = String(data.get("email")).trim();
    const code = String(data.get("invitationToken")).trim();
    setPending(true);
    setError("");
    try {
      if (recovery) {
        await api("/auth/recover", { method: "POST", body: JSON.stringify({ token: code, password }) });
        setRecovered(true);
        setPending(false);
        return;
      }
      const activeRole = data.get("activeRole");
      if (activeRole !== "CREATE" && activeRole !== "TAKE") throw new Error("Devam etmek için bir profil seç.");
      if (signup) {
        await register({ ...basics(data), email, password, invitationToken: code, activeRole });
      } else {
        await login({ email, password, activeRole });
      }
      location.replace(next && (!suggested || suggested === activeRole) ? next : landing(activeRole));
    } catch (e) {
      if (recovery && e instanceof ApiError && e.code === "INVALID_TOKEN") {
        setError("Kurtarma kodu geçersiz veya süresi dolmuş. Yeni kod almak için pilot ekibine yaz.");
      } else if (
        page === "signin" &&
        e instanceof ApiError &&
        e.status === 403 &&
        e.code === "ROLE_NOT_REGISTERED"
      ) {
        const other = data.get("activeRole") === "CREATE" ? "TAKE" : "CREATE";
        setError(
          "Bu rol için kayıtlı profilin yok. “" +
            roleLabels[other] +
            "” profilinle giriş yapıp Profilim sayfasından ikinci profilini ekleyebilirsin. Yeni davet gerekmez.",
        );
      } else {
        setError((e as Error).message);
      }
      setPending(false);
    }
  }

  if (recovered)
    return (
      <section className="page narrow stack">
        <h1>Parolan yenilendi</h1>
        <p>Tüm cihazlarda oturumun kapatıldı. Yeni parolanla giriş yapabilirsin.</p>
        <a className="btn" href={"/signin" + suffix}>
          Giriş yap
        </a>
      </section>
    );

  return (
    <section className="auth">
      <div className="panel stack">
        {expired && !recovery && !signup && (
          <p role="alert" className="notice warning">
            Oturumun sona erdi. Devam etmek için yeniden giriş yap.
          </p>
        )}
        <div className="auth-heading">
          <img src={mascot} width={76} height={76} alt="" />
          <div>
            <h1>{signup ? "Hesap oluştur" : recovery ? "Parolanı yenile" : "Tekrar hoş geldin"}</h1>
            <p className="muted">
              {signup
                ? "Davetini aldığın e-posta adresiyle kayıt ol."
                : recovery
                  ? useToken
                    ? "Yeni parolanı gir."
                    : "Kurtarma kodunu ve yeni parolanı gir."
                  : "Devam etmek için Cuckoo’ya giriş yap."}
            </p>
          </div>
        </div>
        <ValidatedForm onSubmit={submit} className="stack" aria-busy={pending}>
          {!recovery && <RoleChoice suggested={suggested} signup={signup} />}
          {signup && <Basics />}
          {!recovery && (
            <label className="field">
              E-posta adresi
              <input
                type="email"
                required
                autoComplete={signup ? "email" : "username"}
                id="email"
                name="email"
              />
            </label>
          )}
          {(signup || recovery) && (
            <div className="field">
              {useToken ? (
                <>
                  <input id="invitationToken" name="invitationToken" type="hidden" value={token} />
                  <div className="notice">
                    <div className="between">
                      <span>{signup ? "Davet kodun eklendi." : "Kurtarma kodun eklendi."}</span>
                      <button type="button" className="link" onClick={() => setUseToken(false)}>
                        Kodu değiştir
                      </button>
                    </div>
                  </div>
                </>
              ) : (
                <>
                  <label htmlFor="invitationToken">{signup ? "Davet kodu" : "Kurtarma kodu"}</label>
                  <input
                    id="invitationToken"
                    autoFocus={!!token}
                    autoComplete="one-time-code"
                    spellCheck={false}
                    name="invitationToken"
                    required
                    aria-describedby="code-help"
                  />
                  <small id="code-help">Kodun yoksa pilot ekibine sana ulaştıkları kanaldan yaz.</small>
                </>
              )}
            </div>
          )}
          <Password existing={!signup && !recovery} />
          {signup && (
            <small>
              Kayıt olmadan önce{" "}
              <a className="link" href="/#yardim" target="_blank" rel="noreferrer">
                katılım ve gizlilik bilgilerini
              </a>{" "}
              incele.
            </small>
          )}
          {!signup && !recovery && (
            <a className="link" href={"/recover" + suffix}>
              Parolamı unuttum
            </a>
          )}
          {error && (
            <p role="alert" className="notice error">
              {error}
            </p>
          )}
          <button type="submit" className="btn" disabled={pending}>
            {pending ? "Gönderiliyor…" : signup ? "Kayıt ol" : recovery ? "Parolayı yenile" : "Giriş yap"}
            <ArrowRight />
          </button>
        </ValidatedForm>
        <p className="auth-bottom">
          {signup ? "Hesabın var mı? " : !recovery && "Cuckoo’ya yeni misin? "}
          <a className="link" href={(signup || recovery ? "/signin" : "/signup") + suffix}>
            {signup || recovery ? "Giriş yap" : "Kayıt ol"}
          </a>
        </p>
      </div>
    </section>
  );
}

function prerequisite(profile: Profile, target: Role) {
  if (!profile.firstName || !profile.lastName || !profile.operatingCity)
    return "Önce adını, soyadını ve şehrini kaydet.";
  if (target === "TAKE" && !profile.description.trim())
    return "Görev alan profilini eklemek için önce görev veren profilinde kısa bir tanıtım yazıp kaydet.";
  return "";
}

export function RegisterProfile({ role }: { role: Role }) {
  const { profile, registerProfile, avatarRevision } = useSession();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  if (!profile) return null;
  const missing = prerequisite(profile, role);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending || missing) return;
    const data = new FormData(event.currentTarget);
    setPending(true);
    setError("");
    try {
      // The router returns to the requested task or opens the new workspace.
      await registerProfile({ activeRole: role, ...roleFields(data, role) });
    } catch (e) {
      setError((e as Error).message);
      setPending(false);
    }
  }

  return (
    <section className="auth">
      <div className="panel stack">
        <div className="auth-heading">
          <img src={mascot} width={76} height={76} alt="" />
          <div>
            <p className="eyebrow">İkinci profil</p>
            <h1>{roleLabels[role]} profili oluştur</h1>
          </div>
        </div>
        {missing ? (
          <>
            <p className="notice warning">{missing}</p>
            <a
              className="btn"
              href={"/profile" + location.search + (profile.operatingCity ? "#description" : "")}
            >
              Profilimi tamamla
            </a>
          </>
        ) : (
          <ValidatedForm className="stack" onSubmit={submit} aria-busy={pending}>
            <div className="row">
              <div className="profile-picture">
                {profile.hasAvatar ? (
                  <img alt="" src={"/api/v1/me/avatar?v=" + avatarRevision} />
                ) : (
                  <UserRound />
                )}
              </div>
              <div>
                <strong>
                  {profile.firstName} {profile.lastName}
                </strong>
                <p className="muted">{profile.operatingCity}</p>
              </div>
            </div>
            <label className="field">
              E-posta adresi
              <input id="email" type="email" readOnly value={profile.email} />
            </label>
            <p className="muted">
              Bu bilgiler iki profilinde de aynı kalır. Yeni davet gerekmez. Kaydettiğinde yeni profiline
              geçeceksin.
            </p>
            <hr />
            <p>
              {role === "TAKE"
                ? "Aşağıdaki bilgiler isteğe bağlıdır. Başvurduğun görevlerin sahipleri bu bilgileri görebilir."
                : "Dilersen görev veren profiline bir tanıtım ekleyebilirsin."}
            </p>
            <RoleDetails role={role} />
            {error && (
              <p role="alert" className="notice error">
                {error}
              </p>
            )}
            <button className="btn" type="submit" disabled={pending}>
              {pending ? "Oluşturuluyor…" : "Profili oluştur"} <ArrowRight aria-hidden="true" />
            </button>
            <a className="link auth-bottom" href="/profile">
              Profilime dön
            </a>
          </ValidatedForm>
        )}
      </div>
    </section>
  );
}

function Avatar({ profile }: { profile: Profile }) {
  const { updateProfile, avatarRevision } = useSession();
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [pending, setPending] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const confirmation = useRef<HTMLDialogElement>(null);
  async function change(file?: File) {
    if (pending) return;
    setMessage("");
    setError("");
    const body = new FormData();
    if (file) {
      if (!["image/jpeg", "image/png"].includes(file.type) || !file.size || file.size > 2 * 1024 * 1024) {
        setError("En fazla 2 MiB boyutunda bir JPEG veya PNG seç.");
        return;
      }
      body.set("photo", file);
    }
    setPending(true);
    try {
      const saved = await api<Profile>("/me/avatar", file ? { method: "PUT", body } : { method: "DELETE" });
      updateProfile(saved);
      setMessage(file ? "Fotoğrafın kaydedildi." : "Fotoğrafın kaldırıldı.");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(false);
    }
  }
  return (
    <section className="panel stack">
      <div className="row">
        <div className="profile-picture">
          {profile.hasAvatar ? (
            <img
              alt="Profil fotoğrafım"
              src={"/api/v1/me/avatar?v=" + avatarRevision}
              onError={() => setError("Fotoğraf yüklenemedi.")}
            />
          ) : (
            <UserRound />
          )}
        </div>
        <div className="stack avatar-options">
          <h2>Profil fotoğrafı</h2>
          <div className="row">
            <input
              hidden
              ref={fileInput}
              type="file"
              accept="image/jpeg,image/png"
              aria-label="Fotoğraf seç"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) void change(file);
                e.target.value = "";
              }}
            />
            <button
              className="btn secondary small"
              disabled={pending}
              onClick={() => fileInput.current?.click()}
            >
              <Camera />
              {profile.hasAvatar ? "Değiştir" : "Fotoğraf ekle"}
            </button>
            {profile.hasAvatar && (
              <button
                className="btn ghost small"
                disabled={pending}
                onClick={() => confirmation.current?.showModal()}
              >
                Kaldır
              </button>
            )}
          </div>
        </div>
      </div>
      <small>
        İsteğe bağlı, en fazla 2 MiB ve 16 megapiksel (JPEG veya PNG). Başvurduğun görevlerin sahipleri ve kendi
        görevlerin için seçtiğin kişiler bu fotoğrafı görebilir.
      </small>
      {error && (
        <p role="alert" className="notice error">
          {error}
        </p>
      )}
      {(message || pending) && <p role="status">{pending ? "Kaydediliyor…" : message}</p>}
      <dialog ref={confirmation} aria-labelledby="remove-title">
        <form method="dialog" className="stack">
          <h2 id="remove-title">Profil fotoğrafın kaldırılsın mı?</h2>
          <div className="row">
            <button className="btn secondary">Vazgeç</button>
            <button className="btn danger" onClick={() => void change()}>
              Fotoğrafı kaldır
            </button>
          </div>
        </form>
      </dialog>
    </section>
  );
}

function formKey(profile: Profile) {
  const { firstName, lastName, operatingCity, description, occupation, skills, preferredTaskTypes } = profile;
  return JSON.stringify([
    firstName,
    lastName,
    operatingCity,
    description,
    occupation,
    skills,
    preferredTaskTypes,
  ]);
}

function ProfileForm({ profile, role }: { profile: Profile; role: Role }) {
  const { updateProfile, registeredRoles } = useSession();
  const taking = role === "TAKE";
  const otherRole = taking ? "CREATE" : "TAKE";
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const [editing, setEditing] = useState<Profile | null>(null);
  const draft = editing ?? profile;
  const stale = formKey(profile) !== formKey(draft);
  const missing = prerequisite(profile, otherRole);
  const next = returnPath();
  function changed() {
    setSaved(false);
    setEditing(draft);
  }
  useEffect(() => {
    if (!editing) return;
    const warn = (event: BeforeUnloadEvent) => {
      event.preventDefault();
      event.returnValue = true;
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [editing]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending || stale) return;
    const data = new FormData(event.currentTarget);
    const body = { ...basics(data), ...roleFields(data, role, profile) };
    setPending(true);
    setError("");
    try {
      const result = await api<Profile>("/me", { method: "PATCH", body: JSON.stringify(body) });
      updateProfile(result);
      setSaved(true);
      setEditing(null);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="page narrow stack">
      <header className="profile-heading">
        <h1>{roleLabels[role]} profilim</h1>
        <p className="muted">{profile.email}</p>
        <p>
          Adın, soyadın, şehrin ve fotoğrafın iki profilinde de aynıdır. Diğer bilgiler yalnızca bu profil için
          geçerlidir.
        </p>
        <nav aria-label="Profil kısayolları" className="row">
          <a className="btn secondary small" href={taking ? "/applications" : "/mine"}>
            {taking ? "Başvurularım" : "Görevlerim"} <ArrowRight aria-hidden="true" />
          </a>
          <a className="btn secondary small" href={taking ? "/tasks" : "/create"}>
            {taking ? "Görev bul" : "Görev oluştur"} <ArrowRight aria-hidden="true" />
          </a>
        </nav>
      </header>
      {profile.identityChoices.length > 0 ? (
        <ChooseIdentity profile={profile} />
      ) : (
        <>
          <Avatar profile={profile} />
          <ValidatedForm
            key={formKey(draft)}
            className="panel stack"
            onSubmit={submit}
            onChange={changed}
            aria-busy={pending}
          >
            <fieldset className="stack" disabled={pending}>
              <h2>Ortak bilgilerim</h2>
              <Basics profile={draft} />
              <hr />
              <h2>{roleLabels[role]} bilgileri</h2>
              {taking && (
                <small>
                  Bu bilgiler isteğe bağlıdır ve kendi beyanına dayanır. Başvurduğun görevlerin sahipleri bu
                  bilgileri görebilir.
                </small>
              )}
              <RoleDetails profile={draft} role={role} onChange={changed} />
            </fieldset>
            {stale && (
              <div className="notice warning" role="alert">
                Profilin başka bir yerde değiştirildi.{" "}
                <button type="button" className="link" onClick={() => setEditing(null)}>
                  Taslağı bırak ve güncel bilgileri göster
                </button>
              </div>
            )}
            {error && (
              <p className="notice error" role="alert">
                {error}
              </p>
            )}
            {saved && (
              <p className="notice success" role="status">
                Profil kaydedildi.
              </p>
            )}
            <button type="submit" className="btn" disabled={pending || stale}>
              {pending ? "Kaydediliyor…" : "Profili kaydet"}
            </button>
          </ValidatedForm>
          {!registeredRoles.includes(otherRole) && (
            <section className="panel">
              <h2>{taking ? "Görev yayınlamak ister misin?" : "Görev almak ister misin?"}</h2>
              {missing ? (
                <p className="muted my-2">{missing}</p>
              ) : (
                <>
                  <p className="muted my-2">İkinci profilini eklemek için yeni bir davet gerekmez.</p>
                  <a
                    className="link inline-flex items-center gap-2 py-2"
                    href={"/profile/new" + (next ? "?next=" + encodeURIComponent(next) : "")}
                  >
                    {roleLabels[otherRole]} profili oluştur <ArrowRight aria-hidden="true" />
                  </a>
                </>
              )}
            </section>
          )}
        </>
      )}
    </div>
  );
}

export function Account({ page }: { page: string }) {
  const { profile, activeRole } = useSession();
  return page === "profile" && profile && activeRole ? (
    <ProfileForm key={profile.id + activeRole} profile={profile} role={activeRole} />
  ) : (
    <Auth page={page} />
  );
}
