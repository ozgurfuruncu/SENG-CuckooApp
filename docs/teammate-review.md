# Cuckoo · Teammate walkthrough

**Team 5 · API 0.6.0 · Sprint 4 · updated pilot**

Allow about 20 minutes after the first build. Run a private copy on your computer, register two people, complete a task and check how one person can use two roles. Prepare invented names, sample email addresses and three small JPEG or PNG pictures of a model car you own. Keep faces, plates and personal details out of frame. The exercise needs no email delivery or payment service.

## 1. Open the right copy

1. Use [`a50b519`](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/a50b5191334b61895b37d4c0c908503edb1d4e64) or the review branch containing these changes. The [published snapshot](https://github.com/ozgurfuruncu/SENG-CuckooApp/tree/sprint-4) predates the skill suggestions, photo tiles and credential transition. Use a fresh folder.
2. Open the project folder in VS Code and open a terminal. You should see `docker-compose.yml`, `backend/migrations/versions/0012_revisions.py` and `frontend/src/pilot/ProfileDetails.tsx`. An archive has no Git history. Make eventual commits from a real branch.
3. Start Docker Desktop with **Linux containers** or use Docker Engine and the Compose plugin. Verify `docker version` shows a server and `docker compose version` works. You need internet access for the first build. No host installation of Node, Python or PostgreSQL is needed.
4. Use a fresh terminal with no old Cuckoo environment overrides. Keep the same terminal and folder for the commands below. Use a fresh Compose project name if you have previously used `cuckoo-course-review` for data you need. Replace that name in every command. Startup applies database migrations automatically. Before reusing an older database, back it up and follow the [credential transition guide](local-database.md).

## 2. Start the app

Use separate browser profiles for the two accounts. Local projects on different ports of the same hostname can share cookies.

From the project root run this single command.

```sh
docker compose -f docker-compose.yml -p cuckoo-course-review up --build -d --wait --wait-timeout 240
```

Open [Cuckoo](http://127.0.0.1:5173) and [health](http://127.0.0.1:5173/api/v1/health). Expect the blue bird and a health response of `{"status":"ok","database":"up"}`. The browser uses the web port. Port 8000 serves the API. Stay on the same hostname throughout.

```sh
docker compose -f docker-compose.yml -p cuckoo-course-review ps -a
```

Expect `db`, `backend` and `frontend` to be healthy. The one-time `credentials` and `migrate` containers should show **Exited (0)**. The separate `docker-compose.production.yml` needs HTTPS, certificates and secrets. Leave it out of this review.

**If 5173 or 8000 is busy**, set these in PowerShell before running the same startup command.

```powershell
$env:BOOTSTRAP_WEB_PORT="15178"
$env:BOOTSTRAP_API_PORT="18098"
$env:CUCKOO_ORIGIN="http://127.0.0.1:15178"
```

In Bash or zsh use `export BOOTSTRAP_WEB_PORT=15178 BOOTSTRAP_API_PORT=18098 CUCKOO_ORIGIN=http://127.0.0.1:15178`. Open [the alternate web address](http://127.0.0.1:15178) and append `/api/v1/health` for the health check. The URLs below use paths relative to your web address.

## 3. Invite and register two people

On a fresh database there is no default password or public signup. You act as the local invitation operator. Run each command once and open the private links in separate browser profiles. Local links work only on the machine running the app.

```sh
docker compose -f docker-compose.yml -p cuckoo-course-review exec -T backend python -m app.identity.cli invite creator@example.com --link
docker compose -f docker-compose.yml -p cuckoo-course-review exec -T backend python -m app.identity.cli invite taker@example.com --link
```

Each command prints a **single-use link**. Nothing is emailed. An invitation is bound to one address, expires after 72 hours and is replaced if reissued. Registration automatically creates the account ID and first profile when the form succeeds. Keep links, codes, passwords and session details out of screenshots, recordings and tickets.

| Browser | Email | Select | First page |
| --- | --- | --- | --- |
| A · normal window | `creator@example.com` | **Görev veren** · creator | **Görevlerim** at `/mine` |
| B · separate browser or private window | `taker@example.com` | **Görev alan** · taker | **Görevleri keşfet** at `/tasks` |

1. Check that the creator link opens **Hesap oluştur** at `/signup`. The code disappears from the address bar and the form shows **Davet kodun eklendi.** If you refresh before registration, reopen the original link. Alternatively omit `--link` to generate a code for manual entry under **Davet kodu**.
2. Select the creator card in A. Fill **Ad**, **Soyad** and **Şehir**. Select Ankara for this exercise. İstanbul, İzmir, Bursa and Antalya are the other pilot cities.
3. Enter the matching email and a unique test **Parola** of at least eight characters. Check the eye control shows and hides it. Submit **Kayıt ol**. You should be signed in automatically.
4. Repeat in B with the second address, role and invitation. A second ordinary tab shares A's session and cannot represent B. Two private windows in the same browser may also share a session.

## 4. Review login and role registration

- Open another ordinary tab in A and refresh. Both tabs should still show A's profile. On a fresh browser profile the theme follows the operating system. Use the sun or moon icon once. Both ordinary tabs should update and retain the theme after refresh. From **Hesabım → Çıkış yap**, sign out. Both ordinary tabs lose access. B should stay signed in.
- On **Giriş yap** at `/signin`, choose **Görev alan** for A with A's correct credentials before adding that profile. Expect a message that this profile has not been registered. Choose **Görev veren** and use the same credentials to sign in successfully. A protected link can return you to the requested page if the selected role can use it.
- In A, open `/tasks` and follow **Görev alan profili oluştur**. With no introduction saved, A must first use **Profilimi tamamla**. Write “İlanlarım için düzenli olarak ürün fotoğrafları arıyorum.” under **Kısa tanıtım** and click **Profili kaydet**. Now follow **Görev alan profili oluştur** on the profile page. Verify the existing name, city and email appear without asking for them again. There is no new password or invitation. Leave the optional taker details blank and choose **Profili oluştur**.
- Under **Hesabım → Profilim**, check that A's taker **Hakkımda** starts blank. Change A's first name or add a harmless sample photo, then save. Switch back with **Hesabım → Görev veren olarak devam et**. Confirm the updated name and picture, the original creator introduction and Ankara as the shared city. The other tabs should follow the active role.
- In B, verify direct taker signup works without a creator profile. Open **Hesabım → Profilim**. Fill **Hakkımda** with “Doğal ışıkta araç çekimleri yapıyorum.”, select **Meslek** and choose **Beceri ekle**. Enter “İç çekim” and press **Ekle**. Try “iç çekim” to check duplicate rejection. Replace the draft with `kad` and choose **Kadraj** from the filtered suggestions. Check that it disappears from the list. Remove its chip, check that the suggestion returns and select it again. Remove the “İç çekim” chip. Choose **Araç dış görünümü** under **İlgilendiğim görevler** and save. Reopen the page and check the selections persisted.
- Each browser session uses a server-managed cookie. Active use renews the 30-minute idle window up to an eight-hour lifetime. Signing out ends the current session. Resetting the password ends all sessions for that email.

If you are testing a restored database with different personal details on the two roles, use **Ortak bilgilerini seç** in **Profilim**. Preview both options before choosing **İki profilde de kullan**. The chosen details replace the old personal values across the account. Confirm existing assignments, role-specific details and task history remain available. New registrations skip this step.

## 5. Complete the vehicle photography demo

| Step | Action | Check |
| --- | --- | --- |
| A publishes | Choose **Görev oluştur**, **Araç dış görünümü**. Verify Ankara is preselected. Enter “Araç dış görünüm fotoğrafları”, description “İzinli aracın dışını plakayı göstermeden fotoğrafla.”, requested evidence “Önden ve yandan iki fotoğraf.” and private instructions “Mavi kapıyı arka plana al.” Leave the deadline blank. Paste `-1`, try a letter, then enter `750` and leave the field. Confirm permission for your model and choose **Görevi yayınla**. | Invalid pastes and characters stay out of the field. The input displays `750,00` beside a separate ₺ indicator. The range is 1–100.000 ₺ with at most two decimals. There is no funding step or professional inspection. |
| B applies | Filter by Ankara, vehicle category and a budget range of 700–800 ₺. Open the listing, enter a brief note, choose **Başvur** and open **Başvurularım**. | **Bekliyor**. Private instructions and messages are unavailable. A can no longer edit or delete. |
| A selects | Open **Görevlerim**. The default order is **Son hareketlere göre**. Open the listing and click **Profili görüntüle** for B. Verify the introduction, profession, “Kadraj” and task preference. Click **Kapat**, choose **Görevli olarak seç**, then confirm. Send a short message from **Mesajları aç**. | The profile omits B's email. B sees **Kabul edildi** and can open the task, see the private instruction and reply. Allow a few seconds for updates. |
| B coordinates | Open **Mesajlar**. Check the participant photo or placeholder, task category, city, amount and status. **Görev ayrıntıları** opens the listing. Return to the inbox and select the title to enter the thread. Reply. On an incoming message open **Bildir** and cancel the dialog. | The title inside the thread links back to the task. Only received messages offer reporting. No report should be filed by cancelling. |
| B delivers | In **Başvurularım**, choose **Göreve git**, use **Fotoğraf ekle** to select two small JPEG or PNG photos together. Check both previews, remove one and add it back separately. Confirm the counter reads **2/5**. Then enter “Ön ve yan açıdan çekildi.”, confirm permission and choose **Teslim et**. | A can inspect the evidence. After first submission A cannot cancel. |
| A requests a correction | Try **Düzeltme iste** without feedback. Enter “Sağ yan görünümü de ekler misin?” in **İnceleme notu** and try again. | The first attempt requires feedback. B sees the request with the previous notes and both photos selected. |
| B edits the delivery | Uncheck and reselect a retained photo. Check the counter returns to **2/5**. Use **Fotoğraf ekle** to add the third picture. Update **Teslim notu**, confirm permission and choose **Düzeltmeleri gönder**. | Both participants see **Sürüm 2** with three photos. **Teslim geçmişi** shows the original two photos, note and correction request. For a notes-only change, keep all checks and add no files. |
| A approves | Select **Teslimi onayla** and cancel once. Reopen the dialog and choose **Onayla ve tamamla**. Wait for **Görev başarıyla tamamlandı** and click **Tamam**. | Cancelling leaves the task in review. After approval both see completion and the conversation becomes read-only. No payment is collected or released. |

Each photo must be a nonempty JPEG or PNG up to 10 MB. Retained photos count toward the five-photo limit. A batch that exceeds the remaining slots should leave earlier previews intact.

**Check ordering and management on separate listings.** Have A publish a product and then a storefront photo task with permission. Before any application, A can edit or permanently delete a task with confirmation. Let B apply to the older product task. Reopen **Görevlerim** and check it now appears first. B can withdraw from **Başvurularım**. Editing and deletion must stay locked after withdrawal. A can cancel with a visible reason until the first submission, including after selection. Switching A to the taker profile must never allow A to apply to A's own listing.

## 6. Recover access and check persistence

For a registered local address only, issue a recovery link in private.

```sh
docker compose -f docker-compose.yml -p cuckoo-course-review exec -T backend python -m app.identity.cli recover creator@example.com --link
```

Open the link in A and enter a new test password. For manual recovery omit `--link` and enter the code through **Parolamı unuttum** at `/recover`. The code expires in 30 minutes and can be used once. Check the old password fails and the new one works with each registered role. For real users only the designated operator should issue codes after checking ownership through the team's trusted channel.

Stop the exercise with the following command.

```sh
docker compose -f docker-compose.yml -p cuckoo-course-review down
```

Keep all three project volumes together (`bootstrap_pgdata`, `local_owner` and `local_runtime`). Restart with step 2 using the same project name. Sign in with the credentials you already created and verify the completed task remains. To repeat with an empty database, pick a new project name. Never add `--volumes` to a project containing data you need.

## Troubleshooting and feedback

- **Account already registered** means sign in or use recovery. Add a missing role through **Hesabım → Profilim**. Request a fresh invite only for an unregistered email.
- **Invalid code** means check the email, most recent code, expiry, and Compose project. A recovery code cannot register a person.
- **Both windows show one person** means they share a cookie store. Use separate browser profiles or one normal and one private session.
- **Startup or request failure** means check health and `ps -a`. Verify the exact origin including scheme, host and port. Inspect logs locally with `docker compose -f docker-compose.yml -p cuckoo-course-review logs --tail 80 migrate backend frontend`. Remove personal data and secrets before sharing excerpts.
- **Old payment screens or no role cards** means check the source revision, web port and Compose project, then rebuild from this candidate.

For each finding record the candidate or ZIP digest, browser and screen size, role, numbered step, expected result, actual result, reproducibility and severity. Add a redacted screenshot if helpful. Distinguish a blocker from a suggestion. Link existing issues where applicable. A walkthrough is feedback. The candidate still needs a real teammate review on the proposed changes and passing CI before integration.

See the [course readiness assessment](course-readiness.md) for the release checklist and the [operations guide](pilot-operations.md) for HTTPS deployment.
