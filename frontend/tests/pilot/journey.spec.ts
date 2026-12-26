import { execFileSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { expect, test, type Page } from "@playwright/test";

const password = "OnlyForIsolatedPilotTests!";
// A synthetic single pixel, with no people, locations or EXIF data.
const photo = {
  name: "synthetic.png",
  mimeType: "image/png",
  buffer: Buffer.from(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNQMnYBAAEUAJrDMPi0AAAAAElFTkSuQmCC",
    "base64",
  ),
};

async function togglePassword(page: Page) {
  const field = page.locator("#password");
  await field.fill(password);
  await page.getByRole("button", { name: "Parolayı göster" }).click();
  await expect(field).toHaveAttribute("type", "text");
  await page.getByRole("button", { name: "Parolayı gizle" }).click();
  await expect(field).toHaveAttribute("type", "password");
  await expect(field).toHaveValue(password);
}

function operatorLink(kind: "invite" | "recover", email: string) {
  const project = process.env.PILOT_PROJECT;
  if (!project) throw new Error("Set PILOT_PROJECT to the isolated Compose test project.");
  const link = execFileSync(
    "docker",
    ["compose", "-p", project, "exec", "-T", "backend", "python", "-m", "app.identity.cli", kind, email, "--link"],
    { encoding: "utf8" },
  ).trim();
  if (new URL(link).origin !== new URL(process.env.CUCKOO_WEB_URL!).origin)
    throw new Error("The test stack's CUCKOO_ORIGIN must match CUCKOO_WEB_URL.");
  return link;
}

async function signup(page: Page, name: string, role: "CREATE" | "TAKE" = "TAKE") {
  const email = randomUUID() + "@example.com";
  await page.goto(operatorLink("invite", email));
  await expect(page.locator("h1")).toHaveText("Hesap oluştur");
  await expect(page).toHaveURL(/\/signup$/);
  await expect(page.getByText("Davet kodun eklendi.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Kodu değiştir" })).toBeVisible();
  await expect(page.locator("#invitationToken")).not.toBeVisible();
  await expect(page.getByRole("radio")).toHaveCount(2);
  await expect(page.locator("[name=activeRole]:checked")).toHaveCount(0);
  const submit = page.locator("button[type=submit]");
  await submit.click();
  await expect(page.getByText("Devam etmek için bir profil seç.")).toBeVisible();
  await page.getByRole("radio", { name: role === "CREATE" ? "Görev veren" : "Görev alan" }).check();
  await page.locator("#firstName").fill(name);
  await page.locator("#lastName").fill("Güneş");
  await page.locator("#email").fill(email);
  await togglePassword(page);
  await submit.click();
  await expect(page.locator("#operatingCity:invalid")).toBeVisible();
  await expect(page.getByText("Şehrini seç.", { exact: true })).toBeVisible();
  await expect(page.locator("#operatingCity")).toBeFocused();
  await expect(page.locator("#email")).toHaveValue(email);
  await expect(page.locator("#operatingCity option")).toHaveCount(6);
  await page.locator("#operatingCity").selectOption("İzmir");
  await submit.click();
  await expect(page).toHaveURL(role === "CREATE" ? /\/mine$/ : /\/tasks$/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(role === "CREATE" ? "Görevlerim" : "Görevleri keşfet");
  await expect(page.locator("header .create-link")).toHaveCount(role === "CREATE" ? 1 : 0);
  return email;
}

async function addProfile(page: Page, email: string, role: "CREATE" | "TAKE") {
  await expect(page.locator("#email")).toHaveValue(email);
  await expect(page.locator("#email")).toHaveJSProperty("readOnly", true);
  await expect(page.locator("#password, #invitationToken")).toHaveCount(0);
  await expect(page.locator("#firstName, #lastName, #operatingCity")).toHaveCount(0);
  await expect(page.getByText(role === "CREATE" ? "Aslı Güneş" : "Ada Güneş", { exact: true })).toBeVisible();
  if (role === "TAKE") {
    await page.locator("#description").fill("Katalog fotoğrafçılığında deneyimliyim.");
    await page.locator("#occupation").selectOption("Fotoğrafçı");
    await page.getByRole("button", { name: "Beceri ekle" }).click();
    await page.getByLabel("Yeni beceri", { exact: true }).fill("Ürün stilistliği");
    await page.getByRole("button", { name: "Ekle", exact: true }).click();
    await page.getByLabel("Ürün fotoğrafı", { exact: true }).check();
  }
  await page.getByRole("button", { name: "Profili oluştur" }).click();
}

async function fits(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
}

const scenarios = {
  PRODUCT_PHOTO: {
    title: "Ürün çekimi",
    description: "Kutudaki ürünlerin fotoğraflarını çek.",
    evidence: "Kutunun üstten ve yandan görünümü.",
    first: "Kutu üstten görüntülendi.",
    revision: "Lütfen kutunun yanını da göster.",
    second: "Kutunun yan yüzü de görüntülendi.",
  },
  VEHICLE_PHOTO_CHECK: {
    title: "Araç dış görünüm fotoğrafları",
    description: "İzinli aracın dışını plakayı göstermeden fotoğrafla.",
    evidence: "Aracın önden ve yandan görünümü.",
    first: "Araç önden görüntülendi.",
    revision: "Lütfen sağ yan görünümü de ekle.",
    second: "Sağ yan görünüm de eklendi.",
  },
  STOREFRONT_PHOTO: {
    title: "Vitrin çekimi",
    description: "İzinli mağaza vitrinini kimse kadraja girmeden fotoğrafla.",
    evidence: "Vitrinin genel görünümü ve giriş tabelası.",
  },
};

async function publish(page: Page, title: string, category: keyof typeof scenarios = "PRODUCT_PHOTO") {
  await page.goto("/create");
  await page.locator("#category").selectOption(category);
  await expect(page.locator("select[name=city]")).toHaveValue("İzmir");
  await page.locator("[name=title]").fill(title);
  await page.locator("textarea[name=description]").fill(scenarios[category].description);
  await page.locator("[name=requiredEvidence]").fill(scenarios[category].evidence);
  await page.locator("[name=privateInstructions]").fill("Arka kapıdan gir.");
  await page.locator("[name=permission]").check();
  const budget = page.locator("#budget");
  const submit = page.getByRole("button", { name: "Görevi yayınla" });
  if (category === "VEHICLE_PHOTO_CHECK") {
    const prevented = await budget.evaluate((field) => {
      const transfer = new DataTransfer();
      transfer.setData("text/plain", "-1.250,50");
      return !field.dispatchEvent(new ClipboardEvent("paste", { clipboardData: transfer, cancelable: true, bubbles: true }));
    });
    expect(prevented).toBe(true);
    await expect(budget).toHaveValue("");
    await budget.evaluate((field) => {
      const transfer = new DataTransfer();
      transfer.setData("text/plain", "1.250,50");
      field.dispatchEvent(new DragEvent("drop", { dataTransfer: transfer, cancelable: true, bubbles: true }));
    });
    await expect(budget).toHaveValue("1250,50");
    await budget.clear();
  }
  await budget.pressSequentially("7x5₺0,5a");
  await expect(budget).toHaveValue("750,5");
  await budget.selectText();
  await budget.press("Backspace");
  await expect(budget).toHaveValue("");
  for (const value of ["-1", "0", "12,345", "100000,01", "1e2"]) {
    await budget.fill(value);
    await expect(budget).not.toHaveValue(/[-e]|12,345|100000,01/);
    await submit.click();
    await expect(budget).toHaveAttribute("aria-invalid", "true");
  }
  const grouped = category === "STOREFRONT_PHOTO";
  await budget.fill(grouped ? "1.250,50" : "750.5");
  await budget.blur();
  const amount = grouped ? "1.250,50" : "750,50";
  await expect(budget).toHaveValue(amount);
  if (category === "VEHICLE_PHOTO_CHECK") {
    const deadline = page.locator("[name=requestedBy]");
    await deadline.fill("2020-01-01T10:00");
    await submit.click();
    await expect(page.getByText("Teslim için gelecekte bir tarih seç.")).toBeVisible();
    await expect(deadline).toBeFocused();
    await deadline.clear();
  }
  const posted = page.waitForRequest(req => req.method() === "POST" && req.url().endsWith("/api/v1/tasks"));
  await submit.click();
  expect((await posted).postDataJSON()).toMatchObject({ category, budgetKurus: grouped ? 125050 : 75050 });
  await expect(page.getByRole("heading", { name: title, exact: true })).toBeVisible();
  await expect(page.locator(".price")).toContainText(amount);
  await expect(page.getByRole("button", { name: "Görevi iptal et" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Başvur", exact: true })).toHaveCount(0);
  await fits(page);
  return new URL(page.url()).pathname;
}

test("theme, one account across tabs, revocation and profile persistence", async ({
  page,
  context,
  browser,
  baseURL,
}) => {
  await page.goto("/");
  await expect(page.locator("h1")).toContainText("İhtiyacını paylaş.");
  await expect(page.getByText("Canlı API")).toHaveCount(0);
  await expect(page.locator(".hero-bird")).toBeVisible();
  await expect(page.locator('.route-art [fill="var(--spark)"]')).toHaveCount(0);
  const icons = page.locator(".steps li > span");
  await expect(icons.locator("svg")).toHaveCount(3);
  await expect(icons.locator("b")).toHaveText(["1", "2", "3"]);
  await expect(page.locator("link[rel=icon]")).toHaveAttribute("href", /mascot/);
  await fits(page);
  await page.emulateMedia({ colorScheme: "dark" });
  await expect(page.getByRole("button", { name: "Açık temaya geç" })).toBeVisible();
  await page.emulateMedia({ colorScheme: "light" });
  await page.getByRole("button", { name: "Koyu temaya geç" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("button", { name: "Görev almak" }).click();
  await expect(page.getByText("Başvurunu gönder")).toBeVisible();
  await expect(icons.locator("svg")).toHaveCount(3);
  await expect(icons.locator("b")).toHaveText(["1", "2", "3"]);
  await fits(page);
  const email = await signup(page, "Aslı");
  const tab = await context.newPage();
  await tab.goto("/profile");
  await expect(tab.locator("#firstName")).toHaveValue("Aslı");
  await expect(tab.locator("html")).toHaveAttribute("data-theme", "dark");
  await tab.getByRole("button", { name: "Açık temaya geç" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(tab.locator("h1")).toHaveText("Görev alan profilim");
  await tab.locator("#operatingCity").selectOption("Bursa");
  await tab.locator("#occupation").selectOption("Öğrenci");
  await tab.locator("#description").fill("Fotoğrafçılık öğrencisiyim.");
  await tab.getByRole("button", { name: "Beceri ekle" }).click();
  const skill = tab.getByLabel("Yeni beceri", { exact: true });
  const suggestions = tab.getByRole("group", { name: "Önerilen beceriler" });
  await skill.fill("kad");
  await expect(suggestions.getByRole("button")).toHaveCount(1);
  await suggestions.getByRole("button", { name: "Kadraj" }).click();
  await expect(skill).toHaveValue("");
  await expect(suggestions.getByRole("button", { name: "Kadraj" })).toHaveCount(0);
  await tab.getByRole("button", { name: "Kadraj becerisini kaldır" }).click();
  await expect(suggestions.getByRole("button", { name: "Kadraj" })).toBeVisible();
  await skill.fill("İç çekim");
  await skill.press("Enter");
  await skill.fill(" iç çekim ");
  await skill.press("Enter");
  await expect(tab.getByText("Bu beceriyi zaten ekledin.")).toBeVisible();
  await skill.fill("Kadraj");
  await skill.press("Enter");
  await tab.getByRole("button", { name: "İç çekim becerisini kaldır" }).click();
  await tab.getByLabel("Mağaza ve vitrin", { exact: true }).check();
  await tab.getByRole("button", { name: "Profili kaydet" }).click();
  await expect(tab.getByText("Profil kaydedildi.")).toBeVisible();
  await tab.locator("input[type=file]").setInputFiles(photo);
  await expect(tab.getByText("Fotoğrafın kaydedildi.")).toBeVisible();
  await tab.reload();
  await expect(tab.locator("#operatingCity")).toHaveValue("Bursa");
  await expect(tab.getByRole("button", {name:"Kadraj becerisini kaldır"})).toBeVisible();
  await expect(tab.getByRole("button", {name:"İç çekim becerisini kaldır"})).toHaveCount(0);
  await expect(tab.getByAltText("Profil fotoğrafım")).toHaveJSProperty("naturalWidth", 384);
  await fits(tab);

  const isolated = await browser.newContext({ baseURL });
  try {
    expect((await isolated.request.get("/api/v1/auth/session")).status()).toBe(401);
  } finally {
    await isolated.close();
  }
  await page.getByLabel("Hesabım").click();
  await expect(page.getByRole("link", { name: "Görev veren profili oluştur" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Görev veren olarak devam et" })).toHaveCount(0);
  await page.getByRole("button", { name: "Çıkış yap" }).click();
  await expect(tab.locator("#email")).toBeVisible();
  expect((await tab.request.get("/api/v1/auth/session")).status()).toBe(401);
  await tab.getByRole("radio", { name: "Görev veren" }).check();
  await tab.locator("#email").fill(email.toUpperCase());
  await togglePassword(tab);
  await tab.locator("button[type=submit]").click();
  await expect(tab.getByRole("alert")).toContainText("Profilim sayfasından");
  expect((await tab.request.get("/api/v1/auth/session")).status()).toBe(401);
  await tab.getByRole("radio", { name: "Görev alan" }).check();
  await tab.locator("button[type=submit]").click();
  await expect(tab.locator("#firstName")).toHaveValue("Aslı");
  await tab.getByRole("link", { name: "Görev veren profili oluştur" }).click();
  await addProfile(tab, email, "CREATE");
  await expect(tab).toHaveURL(/\/mine$/);
  await tab.goto("/profile");
  await expect(tab.locator("#firstName")).toHaveValue("Aslı");
  await expect(tab.locator("#operatingCity")).toHaveValue("Bursa");
  await expect(tab.getByAltText("Profil fotoğrafım")).toHaveJSProperty("naturalWidth", 384);
  await expect(tab.locator("h1")).toHaveText("Görev veren profilim");
  await expect(tab.locator("#occupation")).toHaveCount(0);
  await expect(tab.locator("#description")).toHaveValue("");
  await page.goto("/profile");
  await expect(page.locator("#firstName")).toHaveValue("Aslı");
  await tab.locator("#description").fill("Küçük bir işletme sahibiyim.");
  await tab.locator("#firstName").fill("Asu");
  await tab.locator("#operatingCity").selectOption("Antalya");
  await tab.getByRole("button", {name: "Profili kaydet"}).click();
  await expect(tab.getByText("Profil kaydedildi.")).toBeVisible();
  await expect(page.locator("#firstName")).toHaveValue("Asu");
  await expect(page.locator("h1")).toHaveText("Görev veren profilim");
  await tab.getByLabel("Hesabım").click();
  await tab.getByRole("button", { name: "Görev alan olarak devam et" }).click();
  await expect(tab).toHaveURL(/\/tasks$/);
  await expect(page.locator("h1")).toHaveText("Görev alan profilim");
  await expect(page.locator("#occupation")).toHaveValue("Öğrenci");
  await expect(page.getByRole("button", {name:"Kadraj becerisini kaldır"})).toBeVisible();
  await expect(page.locator("#description")).toHaveValue("Fotoğrafçılık öğrencisiyim.");
  await expect(page.getByLabel("Mağaza ve vitrin", { exact: true })).toBeChecked();
  await expect(page.locator("#operatingCity")).toHaveValue("Antalya");
  await expect(page.locator("#firstName")).toHaveValue("Asu");
  await expect(page.getByAltText("Profil fotoğrafım")).toHaveJSProperty("naturalWidth", 384);
  await page.getByLabel("Hesabım").click();
  await page.getByRole("button", { name: "Çıkış yap" }).click();
  await expect(page).toHaveURL(/\/$/);
  await page.goto("/signin");
  await page.getByRole("radio", {name: "Görev veren"}).check();
  await page.locator("#email").fill(email);
  await togglePassword(page);
  await page.locator("button[type=submit]").click();
  await expect(page).toHaveURL(/\/mine$/);
  await page.goto("/profile");
  await expect(page.locator("#operatingCity")).toHaveValue("Antalya");
  await expect(page.locator("#firstName")).toHaveValue("Asu");
});

for (const category of ["PRODUCT_PHOTO", "VEHICLE_PHOTO_CHECK"] as const) {
  test(category + " · publication, private messages, revision and completion", async ({
    page,
    browser,
    baseURL,
    viewport,
  }) => {
    // Use distinct cookie jars for different people, even on the same machine.
    const workerContext = await browser.newContext({ baseURL, viewport });
    const worker = await workerContext.newPage();
    try {
      const key = randomUUID().slice(0, 8);
      const scenario = scenarios[category];
      if (category === "PRODUCT_PHOTO") {
        // A creator can delete an unclaimed task, then enrol as a participant under the same identity.
        const email = await signup(worker, "Ada", "CREATE");
        const draft = await publish(worker, "Kutu " + key);
        await worker.getByRole("link", { name: "Düzenle" }).click();
        await expect(worker.locator("#budget")).toHaveValue("750,50");
        await worker.locator("[name=title]").fill("Yeni ad " + key);
        await worker.locator("[name=permission]").check();
        await worker.getByRole("button", { name: "Değişiklikleri kaydet" }).click();
        await expect(worker.locator("h1")).toHaveText("Yeni ad " + key);
        await worker.getByRole("button", { name: "Görevi sil" }).click();
        await worker.getByRole("dialog").getByRole("button", { name: "Onayla" }).click();
        await expect(worker).toHaveURL(/\/mine$/);
        expect((await worker.request.get("/api/v1" + draft)).status()).toBe(404);
        await worker.goto("/tasks?city=Ankara");
        await worker.getByRole("link", { name: "Görev alan profili oluştur" }).click();
        await expect(worker.getByRole("button", {name:"Profili oluştur"})).toHaveCount(0);
        await worker.getByRole("link", {name:"Profilimi tamamla"}).click();
        await worker.locator("#description").fill("Ürün kataloğu için fotoğraflar arıyorum.");
        await worker.getByRole("button", {name:"Profili kaydet"}).click();
        await worker.getByRole("link", {name:"Görev alan profili oluştur"}).click();
        await addProfile(worker, email, "TAKE");
        await expect(worker).toHaveURL(/\/tasks\?city=Ankara$/);
      } else {
        await signup(worker, "Ada");
      }

      await signup(page, "Deniz", "CREATE");
      const title = scenario.title + " " + key;
      const path = await publish(page, title, category);
      const apiPath = "/api/v1" + path;
      await worker.goto("/tasks");
      const toggle = worker.getByRole("button",{name:"Filtrele ve sırala"});
      if (viewport && viewport.width <= 720) await toggle.click();
      await worker.locator("select[name=city]").selectOption("İzmir");
      await worker.locator("select[name=category]").selectOption(category);
      await worker.locator("[name=minBudgetKurus]").fill("750");
      if (category === "VEHICLE_PHOTO_CHECK") {
        await worker.locator("[name=maxBudgetKurus]").fill("700");
        await worker.getByRole("button", { name: "Filtrele", exact: true }).click();
        await expect(worker.getByRole("alert")).toContainText("En yüksek tutar");
        await expect(worker.locator("[name=maxBudgetKurus]")).toBeFocused();
      }
      await worker.locator("[name=maxBudgetKurus]").fill("751");
      await expect(worker.getByRole("alert")).toHaveCount(0);
      await worker.getByRole("button", { name: "Filtrele", exact: true }).click();
      await expect(worker).toHaveURL(/minBudgetKurus=75000/);
      await worker.getByRole("link", { name: title }).click();
      await expect(worker.locator("h1")).toHaveText(title);
      await expect(worker.getByText("Arka kapıdan gir.")).toHaveCount(0);
      expect((await worker.request.get(apiPath + "/messages")).status()).toBe(403);
      await worker.getByLabel(/Başvuru notu/).fill("Yarın gelebilirim.");
      await worker.getByRole("button", { name: "Başvur", exact: true }).click();
      await expect(worker.getByRole("heading", { name: "Bekliyor" })).toBeVisible();
      await worker.reload();
      await expect(worker.getByRole("heading", { name: "Bekliyor" })).toBeVisible();
      await worker.goto("/applications");
      await expect(worker.getByText(/Başvuru · Bekliyor/)).toBeVisible();
      await page.bringToFront();
      await expect(page.getByText("Yarın gelebilirim.")).toBeVisible({ timeout: 15000 });
      await page.getByRole("button", {name:"Profili görüntüle"}).click();
      const applicant = page.getByRole("dialog", {name:"Ada Güneş"});
      await expect(applicant).toBeVisible();
      if (category === "PRODUCT_PHOTO") {
        await expect(applicant).toContainText("Katalog fotoğrafçılığında deneyimliyim.");
        await expect(applicant).toContainText("Ürün stilistliği");
        await expect(applicant).toContainText("Ürün fotoğrafı");
        await expect(applicant).not.toContainText("fotoğraflar arıyorum");
      }
      await applicant.getByRole("button", {name:"Kapat"}).click();
      await expect(page.getByRole("button", { name: "Görevi sil" })).toHaveCount(0);
      await expect(page.getByRole("link", { name: "Düzenle" })).toHaveCount(0);
      await expect(page.getByRole("button", { name: "Görevi iptal et" })).toBeVisible();
      await page.getByRole("button", { name: "Görevli olarak seç" }).click();
      await page.getByRole("dialog").getByRole("button", { name: "Onayla" }).click();
      await page.getByRole("link", { name: "Mesajları aç" }).click();
      const message = "Yarın saat 10 uygun mu?";
      await page.getByRole("textbox", { name: "Mesaj" }).fill(message);
      await page.getByRole("button", { name: "Gönder", exact: true }).click();
      await expect(page.getByRole("log")).toContainText(message);
      await expect(page.getByRole("button", { name: "Bildir", exact: true })).toHaveCount(0);
      await worker.bringToFront();
      await worker.goto("/messages");
      await expect(worker.getByText("1 yeni")).toBeVisible();
      await expect(worker.getByRole("link", { name: "Görev ayrıntıları" })).toHaveAttribute("href", path);
      await worker.getByRole("link", { name: new RegExp(title) }).click();
      await expect(worker.getByRole("log")).toContainText(message);
      await expect(worker.locator(".conversation-peer .portrait")).toBeVisible();
      await expect(worker.locator(".conversation-task")).toContainText("İzmir");
      await expect(worker.locator(".conversation-task")).toContainText("750,50");
      await expect(worker.getByRole("link", { name: new RegExp(title) })).toHaveAttribute("href", path);
      await fits(worker);
      if (category === "VEHICLE_PHOTO_CHECK") {
        const report = worker.getByRole("button", { name: "Bildir", exact: true });
        await expect(report).toHaveCSS("text-decoration-line", "underline");
        await report.click();
        const dialog = worker.getByRole("dialog", { name: "Mesajı bildir" });
        const confirm = dialog.getByRole("button", { name: "Onayla" });
        await expect(confirm).toBeDisabled();
        await dialog.getByLabel("Gerekçe").fill("Pilot denemesi için inceleme talebi.");
        await confirm.click();
        await expect(worker.getByText("Bildirim alındı.")).toBeVisible();
      }
      await worker.goto("/applications");
      await expect(worker.getByText(/Başvuru · Kabul edildi/)).toBeVisible();
      await worker.getByRole("link", { name: "Göreve git" }).click();
      await expect(worker.getByText("Arka kapıdan gir.")).toBeVisible();

      async function submit(notes: string) {
        const revision = notes === scenario.second;
        if (revision) {
          await expect(worker.locator("textarea[name=notes]")).toHaveValue(scenario.first);
          await expect(worker.locator("[name=retainedPhotoIds]")).toBeChecked();
        }
        if (!revision || category === "VEHICLE_PHOTO_CHECK") {
          const picker = worker.locator("input[name=photos]");
          const previews = worker.locator(".photo-tile img");
          const chooser = worker.waitForEvent("filechooser");
          await worker.getByText("Fotoğraf ekle", { exact: true }).click();
          await (await chooser).setFiles(photo);
          await expect(previews).toHaveCount(1);
          await expect(previews.first()).toHaveJSProperty("naturalWidth", 1);
          const second = { ...photo, name: "second.png" };
          await picker.setInputFiles(second);
          await expect(previews).toHaveCount(2);
          await picker.setInputFiles([photo, second, photo, second]);
          await expect(worker.getByText(/Seçim eklenmedi/)).toBeVisible();
          await expect(previews).toHaveCount(2);
          await picker.setInputFiles(revision ? [photo, second] : [photo, second, photo]);
          await expect(picker).toHaveCount(0);
          const remove = worker.getByRole("button", { name: /yeni fotoğrafı kaldır/ });
          for (let i = revision ? 3 : 4; i > 0; i--) await remove.last().click();
          await expect(picker).toBeVisible();
          await expect(previews).toHaveCount(1);
        }
        await worker.locator("textarea[name=notes]").fill(notes);
        await worker.locator("input[name=permissionConfirmed]").check();
        await worker.getByRole("button", { name: revision ? "Düzeltmeleri gönder" : "Teslim et" }).click();
        await expect(worker.getByText("Teslimin görev sahibi tarafından inceleniyor.")).toBeVisible();
        await page.bringToFront();
        await page.goto(path);
        await expect(page.getByText(notes, { exact: true })).toBeVisible();
        const image = page.getByAltText("Teslim fotoğrafı 1").first();
        await image.scrollIntoViewIfNeeded();
        await expect(image).toHaveJSProperty("naturalWidth", 1);
      }
      await submit(scenario.first);
      await expect(page.getByRole("button", { name: "Görevi iptal et" })).toHaveCount(0);
      const reason = scenario.revision;
      await page.getByLabel("İnceleme notu").fill(reason);
      await page.getByRole("button", { name: "Düzeltme iste", exact: true }).click();
      await expect(page.getByText("Düzeltme istendi", { exact: true }).first()).toBeVisible();
      await worker.bringToFront();
      await expect(worker.getByText("Düzeltme isteği · " + reason)).toBeVisible({ timeout: 18000 });
      await expect(page.getByRole("button", { name: "Görevi iptal et" })).toHaveCount(0);
      await submit(scenario.second);
      await page.getByText("Teslim geçmişi", { exact: true }).click();
      await expect(page.locator(".delivery-history")).toContainText(scenario.first);
      await expect(page.locator(".delivery-history")).toContainText(reason);
      await expect(page.getByAltText("Teslim fotoğrafı 1")).toHaveCount(2);
      await page.getByRole("button", { name: "Teslimi onayla" }).click();
      const approval = page.getByRole("dialog", { name: "Teslimi onayla" });
      await approval.getByRole("button", { name: "Vazgeç" }).click();
      await page.getByRole("button", { name: "Teslimi onayla" }).click();
      await approval.getByRole("button", { name: "Onayla ve tamamla" }).click();
      const success = page.getByRole("dialog", { name: "Görev başarıyla tamamlandı" });
      await expect(success).toBeVisible();
      await success.getByRole("button", { name: "Tamam", exact: true }).click();
      await expect(page.getByRole("heading", { name: "Görev tamamlandı" })).toBeVisible();
      await page.reload();
      await expect(page.getByRole("heading", { name: "Görev tamamlandı" })).toBeVisible();
      await page.getByRole("link", { name: "Mesajları aç" }).click();
      await expect(page.getByText("Görev tamamlandığı için konuşma kapandı.")).toBeVisible();
      await expect(page.getByRole("textbox", { name: "Mesaj" })).toHaveCount(0);
    } finally {
      await workerContext.close();
    }
  });
}

test("storefront activity resurfaces an older listing and assigned cancellation closes its thread", async ({
  page, browser, baseURL, viewport,
}) => {
  const key = randomUUID().slice(0, 8);
  const title = scenarios.STOREFRONT_PHOTO.title + " " + key;
  const newer = "Yeni ürün " + key;
  await signup(page, "İpek", "CREATE");
  const path = await publish(page, title, "STOREFRONT_PHOTO");
  await publish(page, newer);
  await page.goto("/mine");
  const titles = page.getByRole("article").getByRole("heading");
  await expect(titles).toHaveText([newer, title]);
  const filters = page.getByRole("button", { name: "Filtrele ve sırala" });
  await expect(filters).toHaveAttribute("aria-expanded", "false");
  await filters.click();
  await expect(page.locator("select[name=sort]")).toHaveValue("activity");
  await fits(page);

  const separate = await browser.newContext({ baseURL, viewport });
  try {
    const applicant = await separate.newPage();
    await signup(applicant, "Esra");
    if (viewport && viewport.width <= 720)
      await applicant.getByRole("button", { name: "Filtrele ve sırala" }).click();
    await applicant.getByRole("button", { name: "Şehrim · İzmir" }).click();
    await expect.poll(() => new URL(applicant.url()).searchParams.get("city")).toBe("İzmir");
    await applicant.getByRole("link", { name: title }).click();
    await applicant.getByRole("button", { name: "Başvur", exact: true }).click();
    await expect(applicant.getByRole("heading", { name: "Bekliyor" })).toBeVisible();

    await page.bringToFront();
    await page.reload();
    await expect(titles).toHaveText([title, newer]);
    await page.getByRole("link", { name: title }).click();
    await page.getByRole("button", { name: "Görevli olarak seç" }).click();
    await page.getByRole("dialog").getByRole("button", { name: "Onayla" }).click();
    await expect(page.getByRole("link", { name: "Mesajları aç" })).toBeVisible();
    const conversation = "/api/v1" + path + "/messages";
    expect((await applicant.request.get(conversation)).status()).toBe(200);
    await page.getByRole("button", { name: "Görevi iptal et" }).click();
    const reason = "Vitrin bugün değişti.";
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByRole("button", { name: "Onayla" })).toBeDisabled();
    await dialog.getByLabel("Gerekçe").fill(reason);
    await dialog.getByRole("button", { name: "Onayla" }).click();
    await expect(page.getByText("İptal nedeni · " + reason)).toBeVisible();
    await expect(page.getByRole("link", { name: "Mesajları aç" })).toHaveCount(0);
    await applicant.goto("/applications");
    await expect(applicant.getByText("İptal nedeni · " + reason)).toBeVisible();
    await expect(applicant.getByText(/Başvuru · İptal edildi/)).toBeVisible();
    expect((await applicant.request.get(conversation)).status()).toBe(404);
  } finally {
    await separate.close();
  }
});

test("stale edits cannot overwrite terms, withdrawal and cancellation keep history", async ({
  page,
  context,
  browser,
  baseURL,
  viewport,
}) => {
  const key = randomUUID().slice(0, 8);
  await signup(page, "Can", "CREATE");
  const path = await publish(page, "Deneme " + key);
  const stale = await context.newPage();
  await stale.goto(path + "/edit");
  await stale.locator("[name=title]").fill("Eski " + key);
  await page.goto(path + "/edit");
  await page.locator("[name=title]").fill("Yeni " + key);
  await page.locator("[name=permission]").check();
  await page.getByRole("button", { name: "Değişiklikleri kaydet" }).click();
  await expect(page.locator("h1")).toHaveText("Yeni " + key);
  await stale.bringToFront();
  await expect(stale.getByText(/başka bir yerde değiştirildi/)).toBeVisible({ timeout: 15000 });
  await expect(stale.getByRole("button", { name: "Değişiklikleri kaydet" })).toBeDisabled();
  await stale.close();
  const separate = await browser.newContext({ baseURL, viewport });
  try {
    const applicant = await separate.newPage();
    await signup(applicant, "Ece");
    await applicant.goto(path);
    await applicant.getByRole("button", { name: "Başvur", exact: true }).click();
    await expect(applicant.getByRole("heading", { name: "Bekliyor" })).toBeVisible();
    await applicant.goto("/applications");
    await applicant.getByRole("button", { name: "Başvuruyu geri çek" }).click();
    await applicant.getByRole("dialog").getByText("Onayla").click();
    await expect(applicant.getByText(/Başvuru · Geri çekildi/)).toBeVisible();
    await page.bringToFront();
    await expect(page.getByText("Geri çekildi", { exact: true })).toBeVisible({ timeout: 16000 });
    await expect(page.getByText("Görevi sil")).toHaveCount(0);
    await page.getByRole("button", { name: "Görevi iptal et" }).click();
    const modal = page.getByRole("dialog");
    await modal.getByLabel("Gerekçe").fill("Çekime gerek kalmadı.");
    await modal.getByText("Onayla").click();
    await expect(page.getByText("İptal edildi", { exact: true })).toBeVisible();
    await page.reload();
    await expect(page.getByText(/Çekime gerek kalmadı/)).toBeVisible();
  } finally {
    await separate.close();
  }
});


test("a failed session read offers retry, while recovery revokes the existing browser", async ({
  page, browser, baseURL,
}) => {
  const email = await signup(page, "Selin");
  await page.route("**/api/v1/auth/session", route => route.abort("failed"), { times: 1 });
  await page.goto("/profile");
  await expect(page.getByRole("alert")).toContainText("Oturuma ulaşılamadı");
  await page.getByRole("button", { name: "Tekrar dene" }).click();
  await expect(page.locator("#firstName")).toHaveValue("Selin");
  const fresh = await browser.newContext({ baseURL });
  try {
    const recover = await fresh.newPage();
    await recover.goto(operatorLink("recover", email));
    await expect(recover.getByText("Kurtarma kodun eklendi.")).toBeVisible();
    await expect(recover).toHaveURL(/\/recover$/);
    await recover.locator("#password").fill("short");
    await recover.getByRole("button", { name: "Parolayı göster" }).click();
    await recover.locator("button[type=submit]").click();
    await expect(recover.getByText("En az 8 karakterlik bir parola gir.")).toBeVisible();
    await recover.getByRole("button", { name: "Parolayı gizle" }).click();
    await togglePassword(recover);
    await recover.locator("#password").fill(password + "-new");
    await recover.locator("button[type=submit]").click();
    await expect(recover.getByRole("heading",{name:"Parolan yenilendi"})).toBeVisible();
    expect((await page.request.get("/api/v1/auth/session")).status()).toBe(401);
    await page.bringToFront();
    await page.evaluate(() => window.dispatchEvent(new Event("focus")));
    await expect(page.locator("#email")).toBeVisible();
    await expect(page.getByRole("alert")).toContainText("Oturumun sona erdi");
    await page.getByRole("radio", { name: "Görev alan" }).check();
    await page.locator("#email").fill(email);
    await page.locator("#password").fill(password+"-new");
    await page.locator("button[type=submit]").click();
    await expect(page.locator("#firstName")).toHaveValue("Selin");
  } finally {
    await fresh.close();
  }
});
