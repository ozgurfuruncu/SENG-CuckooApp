import { useEffect, useState } from "react";
import {
  ArrowRight,
  Camera,
  CarFront,
  CheckCheck,
  ChevronDown,
  ClipboardCheck,
  FilePenLine,
  MapPin,
  MessagesSquare,
  Package,
  Plus,
  Search,
  Store,
  UsersRound,
} from "lucide-react";
import mascot from "@/assets/mascot.png";
import { cities, useSession } from "./client";
import { Logo } from "./Shell";

const creator = [
  [
    FilePenLine,
    "Görevini tanımla",
    "Şehri, istediğin sonucu ve görev bütçeni belirt. Adres gibi özel bilgileri yalnızca seçtiğin kişiyle paylaş.",
  ],
  [
    UsersRound,
    "Başvuruları değerlendir",
    "Başvuranları ve notlarını incele. Uygun kişiyi seçip görev sohbetinde ayrıntıları netleştir.",
  ],
  [
    CheckCheck,
    "Sonucu incele",
    "Gönderilen fotoğrafları ve notları kontrol et. Gerekirse düzeltme iste veya görevi onaylayıp tamamla.",
  ],
] as const;
const participant = [
  [
    Search,
    "Sana uygun bir görev bul",
    "Şehre, görev türüne ve bütçeye göre açık görevleri keşfet. Beklentileri ve son tarihi incele.",
  ],
  [
    MessagesSquare,
    "Başvurunu gönder",
    "Kısa bir not ekleyebilir, başvurunu Başvurularım’dan takip edebilirsin. Seçildiğinde görev sahibiyle yazış.",
  ],
  [
    ClipboardCheck,
    "Çalışmanı paylaş",
    "İzinleri kontrol et. Fotoğraflarını ve gözlem notlarını gönder, düzeltme istenirse güncelleyip yeniden paylaş.",
  ],
] as const;
const scenarios = [
  [Store, "Mağaza vitrini", "Yeni bir vitrin düzenini farklı açılardan görüntüle."],
  [Package, "Ürün fotoğrafı", "Bir ürünün ambalajını ve görünür ayrıntılarını fotoğrafla."],
  [
    CarFront,
    "Araç dış görünümü",
    "Aracın yalnızca dışını fotoğrafla. Teknik inceleme ve araç teslimi kapsam dışıdır.",
  ],
] as const;
const help = [
  [
    "Cuckoo’ya nasıl katılırım?",
    "İlk kayıt için davet gerekir. Davet bağlantını aç veya kayıt olurken tek kullanımlık kodunu gir. Görev veren ya da Görev alan rolünü seçerek ilk profilini oluştur. Hesap desteği için pilot ekibine sana ulaştıkları kanaldan yaz.",
  ],
  [
    "Görev oluşturmak ve görev almak için iki hesap mı gerekiyor?",
    "Hayır. İkinci profilini Profilim sayfasından davetsiz ekleyebilirsin. Görev veren olarak başladıysan önce kısa bir tanıtım yaz. Adın, soyadın, şehrin ve fotoğrafın iki profilde de aynıdır. Hesabım menüsünden profil değiştirebilirsin. Kendi görevine başvuramazsın.",
  ],
  [
    "Bütçeyi kim belirler?",
    "Görev sahibi bütçeyi Türk lirası olarak belirler. Cuckoo ödeme almaz, para tutmaz veya aktarmaz. Başlamadan önce koşulları görev sahibiyle netleştir.",
  ],
  [
    "Hangi bilgileri paylaşmalıyım?",
    "İlanda adres, telefon numarası veya başka kişisel bilgiler paylaşma. Uygulama kimlik ya da meslek doğrulaması yapmaz. Şehir, meslek ve beceriler kişilerin kendi beyanıdır.",
  ],
  [
    "Fotoğrafları ve mesajları kimler görebilir?",
    "Özel talimatlar, mesajlar ve teslim edilen fotoğraflar görev sahibi ile seçilen kişi arasında kalır. Uygunsuz bir mesajı bildirirsen pilot sorumlusu o mesajı ve gerekçeni inceleyebilir. İzin almadan çekim yapma. Yüzleri, plakaları ve özel bilgileri kadraja alma.",
  ],
  [
    "Görev kapandığında ne olur?",
    "Görev kapandıktan 30 gün sonra özel içerikler silinir. Yedeklerin yenilenmesi 30 gün daha sürebilir. 90 gün boyunca işlem yapılmayan görevler otomatik olarak kapanır.",
  ],
] as const;

function CityScene() {
  return (
    <div className="scene" aria-hidden="true">
      <svg className="skyline" viewBox="0 0 820 350" fill="currentColor">
        <path
          opacity=".52"
          d="M0 350v-28h32v-23h36v-53h32v-18h18v46h35v-77h9v-11h30v11h9v42h19v-24h31v42h47v-82h60v-16h28v95h38v-65h50v-35h32v59h39v-46h30v-48h39v77h16v-53h9v-16h26v16h9v20h25v-60h39v74h16v-31h23v-41h57v245Z"
        />
        <g fill="none" stroke="currentColor">
          <path
            strokeWidth="7"
            d="M422 326V122m25 204V122m-25 32h25m-25 44h25m223 128V52m27 274V52m-27 45h27m-27 54h27M0 291l820-102"
          />
          <path strokeWidth="3" d="M150 272Q378 239 422 130m25 0Q588 306 670 60m27 0q46 92 123 90" />
          <path
            strokeWidth="2"
            d="M480 167v65m28-42v38m28-25v22m28-18v15m28-23v19m28-42v39m28-99v94m76-107v98m30-77v73m30-56v54"
          />
        </g>
        <path d="M0 350q100-9 152-42t133-23q127 21 221-15t137-13q69 16 177-29v122Z" />
      </svg>
      <svg className="route-art" viewBox="0 0 560 450" fill="none">
        <path
          stroke="currentColor"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeDasharray="6 9"
          d="M30 314C-21 218 132 115 202 224s-164 2-89-103C191 12 448-28 513 109c45 96-68 199-166 197"
        />
        <path
          fill="var(--cloud)"
          d="M391 53c0-12 12-22 23-19 10-37 64-40 76 0q25-6 30 19ZM10 165q1-16 21-17c4-29 48-30 52 0q17-1 21 17Z"
        />
      </svg>
      <img className="hero-bird" src={mascot} alt="" width={1024} height={1024} />
      <span className="photo-pin">
        <Camera />
      </span>
      <span className="location-pin">
        <MapPin />
      </span>
    </div>
  );
}

export function Home() {
  const { profile } = useSession();
  const [creating, setCreating] = useState(true);
  useEffect(() => {
    // The session check finishes after the browser first resolves deep links.
    if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
  }, []);
  return (
    <div className="landing">
      <section className="hero">
        <div className="wrap">
          <div className="hero-copy">
            <div className="pilot">
              <MapPin /> {cities.length} şehirde davetle katılım
            </div>
            <h1>
              İhtiyacını paylaş.
              <br />
              <span>Fırsatları keşfet.</span>
            </h1>
            <p>
              Cuckoo, görev paylaşmak isteyenlerle bu görevleri üstlenebilecek kişileri bir araya getirir.
            </p>
            <div className="row">
              <a className="btn" href="/tasks">
                Görevleri keşfet <ArrowRight />
              </a>
              <a className="btn secondary" href="/create">
                <Plus />
                Görev oluştur
              </a>
            </div>
          </div>
          <CityScene />
        </div>
      </section>
      <section id="nasil" className="wrap intro">
        <div className="between">
          <h2>Cuckoo nasıl çalışır?</h2>
          <div role="group" aria-label="Kullanım adımları" className="switch">
            <button aria-pressed={creating} onClick={() => setCreating(true)}>
              Görev oluşturmak
            </button>
            <button aria-pressed={!creating} onClick={() => setCreating(false)}>
              Görev almak
            </button>
          </div>
        </div>
        <ol className="grid-3 steps">
          {(creating ? creator : participant).map(([Icon, title, text], i) => (
            <li key={title}>
              <span aria-hidden="true">
                <Icon />
                <b>{i + 1}</b>
              </span>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </section>
      <section id="gorevler" className="examples">
        <div className="wrap">
          <div>
            <p className="eyebrow">Pilot program</p>
            <h2>Hangi görevler var?</h2>
            <p>
              Şimdilik izinli fotoğraf çekimleriyle başlıyoruz. Görev oluştururken ilgili kişi ve mekânlardan
              izin alındığından emin ol.
            </p>
            <p className="places">
              <MapPin />
              {cities.join(" · ")}
            </p>
          </div>
          <ul>
            {scenarios.map(([Icon, title, text]) => (
              <li key={title}>
                <Icon />
                <div>
                  <h3>{title}</h3>
                  <p>{text}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </section>
      <section id="yardim" className="wrap faq">
        <h2>Sıkça sorulanlar</h2>
        {help.map(([question, answer]) => (
          <details key={question}>
            <summary>
              {question}
              <ChevronDown />
            </summary>
            <p>{answer}</p>
          </details>
        ))}
      </section>
      <div className="join">
        <div className="wrap between">
          <h2>Tek hesapla hem görev ver hem görev al.</h2>
          <a className="btn" href={profile ? "/tasks" : "/signup"}>
            {profile ? "Görevleri keşfet" : "Davetle kayıt ol"}
            <ArrowRight />
          </a>
        </div>
      </div>
      <footer className="wrap between">
        <Logo />
        <a href="/#yardim">Katılım ve gizlilik</a>
      </footer>
    </div>
  );
}
