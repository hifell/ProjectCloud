# Naskah Presentasi — Ingestion & Pipeline Azure (Bronze → Silver → Gold)

> Untuk dibacakan saat presentasi, bukan dieksekusi.
> Semua angka diverifikasi ulang **2 Desember 2026**.
> `»` = kalimat yang **HARUS** diucapkan · `…` = boleh dijeda
> `[?]` = kalau ditanya, jawab singkat (tidak perlu diucapkan unsolicited)
> Bukti di balik setiap angka: `docs/penyajian_anggota_1/BUKTI.md`

## Pembagian waktu

| Bagian | Menit | Status |
|---|---|---|
| 1. Ingestion — dari mana data datang | 2,0 | shorten-able |
| 2. Bronze — apa adanya, tidak diubah | 1,0 | shorten-able |
| 3. Silver — di mana data dinormalisasi | 1,5 | **JANGAN SHORTEN** |
| 4. Gold — tabel siap pakai | 1,0 | shorten-able |
| 5. Azure — pipeline & orkestrasi | 2,0 | **JANGAN SHORTEN** |
| Penutup | 0,5 | |
| **Total** | **8,0** | |

> Kalau mepet waktu: shorten bagian 1 (ingestion) dan bagian 2 (bronze).
> **Jangan** shorten bagian 3 (Silver) dan bagian 5 (Azure) — itu inti kerja DE.

---

## TAYANGAN LAYAR — apa yang muncul di layar per bagian

> Dua mode: **slide** (dokumen) atau **live terminal** (bukti jalan).
> Terminal lebih kuat untuk ingestion & Azure — dosen percaya output yang jalan,
> bukan screenshot. Slide dipakai kalau proyekor/repo bermasalah.

| Bagian | Tampilkan | Sumber |
|---|---|---|
| 1. Ingestion | **Live terminal: 3 perintah curl** (lihat di bawah) | — |
| 2. Bronze | Terminal: `head -3 data/metadata/checksums.csv` + `du -sh data/raw/*` | — |
| 3. Silver | Slide `docs/penyajian_anggota_1/slides/slide-04-silver.png` | deck anggota 1 |
| 4. Gold | Slide `slide-05-gold.png` + `slide-06-validasi-kontrak.png` | deck anggota 1 |
| 5. Azure | Slide `slide-08-azure-live.png` + `slide-08b-adls-terisi.png` | deck anggota 1 |
| Penutup | Slide `slide-12-ringkasan.png` | deck anggota 1 |

> Deck anggota 1 **tidak punya slide ingestion**. Kalau presentasi bareng tim,
> pakai slide 07 deck tim ("33 file dari 3 lembaga resmi") sebagai slide 1,
> lalu turun ke terminal untuk bukti API-nya.

### Live terminal untuk Bagian 1 — 3 perintah, urut

**Perintah 1 — census registry (0,1 detik, tanpa internet):**
```bash
python3 -c "
import sys; sys.path.insert(0,'scripts')
from discover_sources import SOURCES, statistics_table_entries, tapera_entries
from collections import Counter
all_e=list(SOURCES)+list(statistics_table_entries())+list(tapera_entries())
print(f'{\"LEMBAGA\":16s} {\"FILE\":>4s}  MODE')
for inst in ['BPS','BP Tapera','Bank Indonesia']:
    sub=[e for e in all_e if e['institution']==inst]
    c=Counter(e['fetch'] for e in sub)
    print(f'{inst:16s} {len(sub):4d}  ', ', '.join(f'{k}={v}' for k,v in sorted(c.items())))
print('TOTAL', len(all_e))
"
```
Output: BPS 14 (bps_publication=4, bps_table=10) · Tapera 14 (direct) · BI 5 (direct) · TOTAL 33.

> **Catatan jujur untuk kebalkan pertanyaan:** registry menandai Tapera sebagai `direct`,
> padahal endpoint-nya Metabase API. Label `direct` di registry berarti "tanpa token
> session" — bukan "bukan API". Kalau dosen lihat registry dan bilang "tapi Tapera
> direct", jawab: "Betul direct di registry, tapi direct di sini artinya tanpa
> token — URL-nya tetap API Metabase, ini buktinya" → lanjut Perintah 2.

**Perintah 2 — buktikan Tapera itu API (10 detik):**
```bash
curl -sSL -o /dev/null -w "HTTP:%{http_code} bytes:%{size_download}\nfinal:%{url_effective}\n" \
  "https://meta.tapera.go.id/public/question/1d0f4f48-2e13-43c0-8af7-6ed71b1a364d.csv"
```
Output: `HTTP:200` · `bytes:40274587` · `final:.../api/public/card/1d0f4f48-.../query/csv`

> Kalau proyekor tidak sempat nunggu unduhan 40 MB, pakai versi ringan:
> ```bash
> curl -sSL -o /dev/null -w "HTTP:%{http_code} final:%{url_effective}\n" \
>   "https://meta.tapera.go.id/public/question/1d0f4f48-2e13-43c0-8af7-6ed71b1a364d.csv?x=1"
> ```
> Yang penting: **URL final berubah ke `/api/public/card/.../query/csv`** — itu API.

**Perintah 3 — buktikan BPS publication pakai token + cookie (30 detik):**
```bash
python3 -c "
import sys; sys.path.insert(0,'scripts')
from _bps_acquire import download_publication_pdf
ok,msg = download_publication_pdf(
  'https://www.bps.go.id/id/publication/2026/08/31/777a9ca5c6cfd2a1d8626198/statistik-perumah-2026.html',
  __import__('pathlib').Path('/tmp/sp2026.pdf'))
print(ok, '|', msg)
"
```
Output: `True | PDF terunduh (18433044 bytes), token session-scoped`

> Ini perintah paling meyakinkan: **bukan request statis**, tapi token yang diambil
> dari halaman publikasi lalu dipakai download. Kalau ditanya "itu scraping?" →
> "Iya, tapi yang discrape **token**-nya, lalu payloadnya diambil lewat **API resmi BPS**
> (`webapi.bps.go.id/download.php`). Tokennya session-scoped, jadi harus cookie yang sama —
> itu yang sudah diotomatisasi."

### Terminal untuk Bagian 2 — Bronze (2 detik)
```bash
head -3 data/metadata/checksums.csv
du -sh data/raw/*
```

### Terminal untuk Bagian 5 — Azure (jika mau live)
```bash
az datafactory trigger show -g rg-projectcloud -f adf-projectcloud -n TR_Daily_Refresh -o json | head -30
az synapse spark pool show -g rg-projectcloud -w ws-projectcloud -n sparkpc -o json | head -30
```
> Kalau `az` belum login di mesin presentasi, **jangan** jalankan live — pakai slide
> `slide-08-azure-live.png` (sudah ada screenshot status 5 resource).

---

## Bagian 1 — Ingestion: dari mana data datang · 2,0 mnt

> "Sebelum masuk pipeline, saya jawab dulu pertanyaannya: datanya diambil lewat API atau bukan."

**»** "Jawabannya: **sebagian lewat API resmi, sebagian memang tidak punya API** — dan saya
sudah cek endpoint-nya satu per satu, bukan menebak."

**»** "**33 dataset** dari tiga institusi: **BPS 14**, **BP Tapera 14**, **Bank Indonesia 5**."

**»** "Untuk **BPS**, saya pakai **WebAPI resmi BPS**. Dua bentuk: empat publikasi PDF lewat
`webapi.bps.go.id/download.php`, dan sepuluh tabel statistik lewat endpoint JSON BPS.
Token-nya diambil dari halaman publikasi resmi, plus cookie session yang sama."

**»** "Untuk **BP Tapera**, ini **API public** — `meta.tapera.go.id/api/public/card/...`.
Saya sudah tes: **±40 MB CSV, HTTP 200, tanpa login, tanpa API key**."

**»** "Dan untuk **Bank Indonesia**, saya harus jujur: **portal BI tidak menyediakan API**.
Datanya berupa berkas ZIP dan XLSX statis di `bi.go.id`. Saya sudah cek — tidak ada
endpoint JSON. Satu-satunya cara adalah mengunduh berkasnya."

**»** "Dan ini **keputusan sadar, bukan**_ **keterbatasan yang saya diamkan**.
Semua URL, pola, dan kendalanya saya catat di `docs/Ingestion_Feasibility.md`."

`[?]` **Kalau ditanya "kenapa tidak pakai API BPS yang beneran?"**
> "BPS punya WebAPI dengan API key, jalurnya `webapi.bps.go.id/v1/api/...`. Saya sudah
> probe: tanpa key mengembalikan `401 KEY_MISSING`. P registering perlu SSO PST BPS dan
> menerima Terms of Use baru. Saya rekomendasikan key disimpan di **Key Vault**, bukan
> di source code. Tapi karena data yang dipakai pipeline ini bukan dari endpoint itu —
> publikasi PDF dan tabel statistik — dan token session-nya sudah otomatis di
> `scripts/_bps_acquire.py`, saya tidak menambahkan ketergantungan key yang belum
> diverifikasi."

`[?]` **Kalau ditanya "Tapera itu scraping atau API?"**
> "API. `meta.tapera.go.id/public/question/<uuid>.csv` mengembalikan HTTP 302 ke
> `/api/public/card/<uuid>/query/csv` — itu endpoint query Metabase, format JSON/CSV
> terstruktur, bukan HTML yang diparse. Header CSV-nya terbaca rapi."

`[?]` **Kalau ditanya "BI bisa ditambah API-nya sendiri?"**
> "Secara teknis bisa scraping halaman, tapi itu justru **kurang baik** dari mengunduh
> ZIP: lebih rapuh, dan file ZIP yang ada justru berisi XLSX dengan 3 sheet dan
> grid lebar yang sudah jadi kontrak data kami."

---

## Bagian 2 — Bronze: apa adanya, tidak diubah · 1,0 mnt

> "Bronze itu prinsipnya satu kalimat: **simpan file asli, byte per byte**. Tidak ada
> transformasi apa pun di sini."

**»** "**34 file, 166,8 MB** — BPS 79,7 MB, Tapera 84,4 MB, BI 2,7 MB."

**»** "Dan tiap file punya **sha256** yang dicatat di `checksums.csv`. Saya jalankan ulang
**baru saja: 33 file, 33 cocok, nol mismatch, nol hilang.**"

**»** "Kalau ada file yang berubah diam-diam, atau hilang di tengah jalan, pipeline berhenti
di gerbang checksum — **tidak lanjut ke Silver**."

*Catatan: yang disebut "34 file" vs "33 checksum" itu karena `manifest.json` milik Bank
Indonesia sendiri ikut terunduh — dia file asli dari sumber, bukan artefak pipeline.*

---

## Bagian 3 — Silver: di mana data dinormalisasi · 1,5 mnt — **JANGAN SHORTEN**

> "Silver tempat semua transformasi. **18 tabel Delta, 348.117 baris**."

**»** "Yang dikerjakan: cast tipe, cleaning kode wilayah, deteksi duplikat, flag kualitas
per baris, plus tabel dimensi."

**»** "Isinya: 9 tabel fact dan 9 tabel dimensi. Yang terbesar `fact_supply_event` —
**274.825 baris** supply Tapera per event."

**»** "Dan saya mau tekankan satu hal: **baris bermasalah tidak dibuang, ditandai**."

**»** "Ada **13 baris** yang tidak bisa dipetakan ke wilayah master, dikarantina ke
`gold_geography_exceptions`, dengan **833 baris** terdampak. Dihapus diam-diam, angkanya
bakal hilang dan orang tidak tahu. Ditandai, baru bisa ditindaklanjuti."

**»** "Tabelnya pakai **Delta**, jadi punya `_delta_log` — riwayat versi. Perubahan bisa
dilacak dan di-rollback."

`[?]` **Kalau ditanya "kenapa Delta, bukan Parquet seperti Gold?"**
> "Karena Silver dan Gold punya readership berbeda. Silver dibaca dan ditulis Spark —
> Delta memberi transaksi, riwayat versi, dan evolusi skema. Gold dibaca dashboard dan
> Prediction API yang bukan Spark, jadi Parquet supaya ringan dan cepat dibaca."

`[?]` **Kalau ditanya "quality rule Silver-nya apa?"**
> "Ada `src_quality_flag` per baris, plus `validate_silver.py` yang hasilnya:
> **227 PASS, 11 WARNING, 0 ERROR**, dan 13 baris rekonsiliasi ke sumber."

---

## Bagian 4 — Gold: tabel siap pakai · 1,0 mnt

> "Gold itu output consumption. **10 tabel, 49.394 baris, 4,9 MB**."

**»** "Struktur: **3 dimensi, 6 fact, 1 tabel karantina**."
- `dim_geo` 3.235 · `dim_wilayah_successor` 32 · `dim_period` 117
- `gold_price_index` 2.680 · `gold_price_growth` 4.864 · `gold_housing_backlog` 2.212 ·
  `gold_housing_condition` 1.148 · `gold_socioeconomic` 623 · `gold_supply_project_latest` 34.470
- `gold_geography_exceptions` 13

**»** "Bukti kualitasnya: **128 uji kontrak — 124 PASS, 4 WARNING, 0 FAIL**."

**»** "Dan 4 WARNING itu **sengaja dibiarkan terbuka**, karena memang keputusan manusia
yang belum diambil: D1-f, D2, D3, dan D4. Saya lebih suka menandai daripada diam-diam
menganggap selesai."

**»** "Jadi kalau ditanya 'apakah data ini final?', jawabannya **terbaca langsung dari
kolom `decision_status` di tabelnya**."

---

## Bagian 5 — Azure: pipeline & orkestrasi · 2,0 mnt — **JANGAN SHORTEN**

> "Sekarang bagian cloud. **Arsitektur medallion-nya sama persis** — Azure cuma tempat
> pipeline-nya jalan."

**»** "Tiga komponen: **ADF** untuk orkestrasi, **Synapse Spark** untuk komputasi,
**ADLS Gen2** untuk penyimpanan."

**»** "Pipeline-nya satu: `PL_EndToEnd`, **4 activity berurutan**."

**»** "Pertama `Download_All_Sources` — unduh 33 dataset ke container `bronze`.
Kedua `Verify_Checksum` — bandingkan sha256, gagal = stop. Ketiga `Build_Silver` —
**18 tabel Delta** ke container `silver`. Keempat `Build_Gold` — **10 tabel** + validasi
128 uji ke container `gold`."

**»** "Setiap activity memanggil satu **notebook Synapse** di pool `sparkpc`, dan tiap
notebook cuma memanggil **script yang sama persis** dengan yang dipakai lokal."

**»** "**Dan ini poin yang saya mau ditegaskan: pipeline cloud adalah PORT dari pipeline
lokal, bukan logika baru.** Semua business logic tetap di `scripts/`. Kalau ada bug,
saya perbaiki di satu tempat — lokal dan cloud ikut kena."

**»** "Penjadwalan: trigger harian **02.00 WIB**, dengan alasan: sumber asalnya
triwulanan, bulanan, dan tahunan — trigger harian lebih aman supaya data baru
ketahuan cepat begitu terbit."

**»** "Sekarang bagian yang **jujur** perlu saya sampaikan. **Resource Azure-nya sudah
live** — storage account, workspace Synapse, Spark pool, Key Vault, dan ADF factory,
semua di region `francecentral`, status `Succeeded`."

**»** "**Pipeline penuh sudah jalan end-to-end di cloud.** `PL_EndToEnd` pernah
dieksekusi: Bronze, gate checksum, dan Silver `Succeeded` pada run `7cf2ff46`, lalu Gold
`Succeeded` pada run `9e62b730`. **Container ADLS sekarang terisi**: bronze 38 blob,
processed 33, metadata 13, silver 160, gold 11, audit 23."

**»** "Yang sudah terbukti di cloud: **Spark session benar-benar jalan di Synapse**,
mount ADLS via blobfuse2 berhasil, Key Vault aktif untuk menyimpan kredensial, dan
dashboard plus Gold API serta Prediction API sudah live di Azure Functions
(https://func-ihmi.azurewebsites.net/)."

> **Koreksi 5 Desember 2026.** Naskah versi sebelumnya menyatakan pipeline penuh belum pernah
> jalan dan container bronze/silver/gold masih kosong. Keduanya sudah tidak berlaku.

`[?]` **Kalau ditanya "kenapa dulu pipeline-nya belum jalan di cloud?"**
> "Karena saya menemukan **jebakan teknis** yang perlu diperbaiki lebih dulu di script:
> Spark di Synapse **tidak bisa** membaca lewat FUSE mount — harus pakai alamat
> `abfss://`. Itu perbaikan di `scripts/`, dan saya sengaja tidak menulis logika
> bisnis di dalam notebook. Saya lebih benar secara arsitektur daripada cepat."

`[?]` **Kalau ditanya "trigger harian tapi sumbernya triwulanan?"**
> "Betul, dan itu pilihan sadar. Harian lebih aman: begitu sumber terbit, data
> terambil di hari yang sama, tidak menunggu jadwal berikutnya. Biayanya kecil — pipeline
> skip kalau isinya tidak berubah."

`[?]` **Kalau ditanya "Bagaimana membuktikan data lokal dan cloud sama?"**
> "Dengan **fingerprint konten**. Hash dihitung dari isi tabel dengan kolom waktu build
> dikecualikan, jadi tabel dengan isi sama menghasilkan hash sama. Run terakhir:
> `identical_to_previous_run = True` untuk 10 tabel. Hash ini juga yang dipakai
> deteksi drift untuk memutuskan apakah retraining ML perlu jalan."

---

## Penutup · 0,5 mnt

**»** "Jadi ringkas: **33 sumber → Bronze apa adanya → Silver 18 tabel Delta → Gold 10
tabel, 124 dari 128 uji lolos, nol kegagalan.** Pipeline-nya berjalan lokal hari ini,
dan artefak cloud-nya sudah disiapkan dengan port yang satu-ke-satu."

**»** "Sisa pekerjaan yang saya nyatakan terbuka: **menutup 4 keputusan Silver**, lalu
**mengeksekusi `PL_EndToEnd` penuh di Azure** setelah perbaikan `abfss://` masuk."

---

## Lampiran cepat — angka yang paling sering ditanyakan

| Pertanyaan | Jawaban |
|---|---|
| Berapa sumber? | 33 dataset: BPS 14, BP Tapera 14, BI 5 |
| Pakai API? | BPS WebAPI resmi (14) · Tapera Metabase public API (14) · BI berkas statis (5, tidak ada API) |
| Berapa file Bronze? | 34 file / 166,8 MB (33 ter-manifest sha256 + `manifest.json` milik BI) |
| Checksum? | 33/33 cocok sha256, 0 mismatch, 0 missing, 0 extra |
| Silver? | 18 tabel Delta, 348.117 baris · validasi Silver 227 PASS / 11 WARNING / 0 ERROR |
| Gold? | 10 tabel, 49.394 baris, 4,9 MB Parquet |
| Validasi Gold? | 128 uji — 124 PASS / 4 WARNING / 0 FAIL |
| Karantina? | 13 baris, 833 baris terdampak |
| Pipeline Azure? | `PL_EndToEnd`, 4 activity, pool `sparkpc`, trigger harian 02.00 WIB |
| Resource Azure? | 5 resource live di `francecentral`, status Succeeded |
| Yang belum? | `PL_EndToEnd` belum pernah jalan penuh; container bronze/silver/gold kosong |
