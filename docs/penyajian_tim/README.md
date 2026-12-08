# Penyajian Presentasi Tim — 15 Menit, 3 Anggota

Deck + naskah pembicara + simulasi Tanya Jawab untuk presentasi **Indonesia Housing Market
Intelligence & Decision Support System**. Semua angka diverifikasi ulang **2 Desember 2026**.

## Isi folder

| Berkas | Isi | Untuk apa |
|---|---|---|
| **`NARASI.md`** | Naskah pembicara per slide + pembagian waktu + cadangan kalau ditanya "apa yang belum selesai" | Dibaca saat presentasi |
| **`TANYA_JAWAB.md`** | 30 pertanyaan dosen yang paling mungkin + jawaban siap pakai | Disiapkan sebelum presentasi |
| **`deck.html`** | Deck 16 slide, kanvas tetap 1280×720, Chart.js | Sumber render PNG; dibuka di browser |
| **`slides/slide-*.png`** | 16 screenshot 2560×1440 (2× dari 1280×720) | Ditempel ke Word / PowerPoint |
| **`slides/manifest.json`** | Daftar file screenshot + ukuran | Inventaris |
| **`shots/dashboard-*.png`** | Screenshot 5 tab dashboard **live** (badge Gold API: Live, ML API: Live) | Bukti visual untuk slide 12 & 15 |
| **`BUKTI.md`** | Dokumen bukti lengkap — angka + file sumber + perintah verifikasi | Dokumen utama, ditempel ke laporan |

## Prinsip isi deck

Deck ditulis untuk **dibaca dari jauh**, bukan untuk dibaca. Aturan yang dipakai:

- **Satu slide = satu pesan.** Judul slide adalah jawabannya, bukan topiknya.
- **Maksimal 4 poin** per slide. Kalau butuh 5, itu 2 slide.
- **Angka lengkap, kalimat pendek.** Angka tidak dibulatkan; kalimatnya yang diringkas.
- **Font besar**: judul 35px, body 14–15px, tabel 14px — terbaca dari barisan belakang.
- **Tiga hal yang jujur ditampilkan terbuka** (slide 10, 14, 16) — lebih baik disebut sendiri
  daripada ketahuan pas ditanya.

Slide 4 (arsitektur) memakai diagram box-and-arrow HTML/CSS — kolom kiri aliran data
Medallion (sumber → Bronze → Silver → Gold → konsumen), kolom kanan runtime Azure
(batch ADF+Synapse, streaming Event Hubs+ASA, model & kendali). Diagram dikode sebagai
HTML/CSS di `deck.html`, bukan gambar eksternal, supaya warnanya konsisten dengan slide
lain dan bisa diregenerasi.


| # | Slide | Pembicara | Menit |
|---|---|---|---|
## Deck 16 slide

| # | Slide | Pembicara | Menit |
|---|---|---|---|
| 01 | Judul — 5 angka utama | A1 | 0,5 |
| 02 | Masalah + 3 RQ | A2 | 1,0 |
| 03 | Pembagian tugas 3 anggota | A1 | 0,75 |
| 04 | Arsitektur end-to-end | A1 | 1,25 |
| 05 | Alur 12 tahap | A1 | 1,0 |
| 06 | Sumber data 3 lembaga | A1 | 0,75 |
| 07 | Silver — 18 tabel + CACM | A1 | 1,0 |
| 08 | Gold — 10 tabel + status keputusan | A1 | 1,0 |
| 09 | Validasi 132 uji + idempotensi | A1 | 1,0 |
| 10 | Azure — yang terbukti & yang belum | A1 | 1,0 |
| 11 | Handoff + 2 API | A1 | 0,5 |
| 12 | Dashboard live (4 tab) | A2 | 1,5 |
| 13 | Insight — 4 kuadran 38 provinsi + momentum | A2 | 1,5 |
| 14 | Model ML Ridge h=1/2/4 | A3 | 1,5 |
| 15 | Demo prediksi live | A3 | 1,0 |
| 16 | Penutup — terbukti vs menunggu tanda tangan | A1 | 0,75 |

## Regenerasi

```bash
# 1. Screenshot dashboard live (butuh 3 layanan hidup)
python3 scripts/shoot_dashboard.py

# 2. Render deck -> PNG 2560x1440
python3 scripts/render_deck_tim_png.py

# 3. Verifikasi ulang semua angka
PYTHONPATH=. python3 -m pytest tests/ -q     # 45 passed
python3 scripts/validate_gold.py            # 132 PASS / 0 WARNING / 0 FAIL
```

> `scripts/render_deck_tim_png.py` mencetak `[WARN]` kalau konten suatu slide menabrak footer.
> Deck sekarang bersih dari warning.

## Demo live — dua cara

**Cara produksi (dipakai saat presentasi, tanpa biaya tambahan):** dashboard, Gold API, dan Prediction
API sudah satu origin di Azure Functions — https://func-ihmi.azurewebsites.net/ . Buka URL itu,
lalu pastikan dua badge di pojok kanan atas hijau: **`Gold API: Live`** dan **`ML API: Live`**.

**Cara lokal (kalau jaringan ke Azure sedang bermasalah):**

1. Terminal 1 — `python3 scripts/gold_api.py --serve --port 8090`
2. Terminal 2 — `python3 -m prediction_api.app --host 127.0.0.1 --port 8081`
3. Terminal 3 — `cd frontend && npx vite --config vite.deck.config.ts --port 5173`

Buka `http://127.0.0.1:5173/`.

> `frontend/vite.deck.config.ts` = salinan `vite.config.ts` dengan proxy `/api-gold` diarahkan ke 8090
> (port 8080 dipakai proses lain di mesin lokal ini). Tanpa file ini, badge dashboard jatuh ke
> "Gold Snapshot" karena fetch cross-origin — Gold API memang belum punya CORS.

## Ringkasan bukti

- **348.117 baris** Silver di 18 tabel Delta · **49.394 baris** Gold di 10 tabel Parquet (4,9 MB)
- **132 uji kontrak: 132 PASS / 0 WARNING / 0 FAIL** — 4 keputusan manusia (D1-f, D2, D3/D3-g, D4)
  sudah ditandatangani 7 Desember 2026, validator hijau penuh
- **69 pytest passed** (131,6 detik), CI gate otomatis di setiap push/PR ke `main`
- **Azure live**: 5 resource Succeeded, 89 pipeline run, 8 sesi Spark, `PL_PROBE` Succeeded 4× berturut
- **Pipeline harian otomatis aktif** — `TR_Daily_Refresh` (02:00 WIB) `runtimeState: Started`;
  run `01ce9e44-bd84-45cf-86db-82a20dce6ac2` `PL_EndToEnd` **Succeeded** via `ScheduleTrigger` (7 Des 2026)
- **Pipeline Azure sudah jalan (5 Desember 2026)** — Bronze, gate checksum, dan Silver `Succeeded` pada run
  `7cf2ff46-f07f-11f1-a1b7-105107154b0e`; Gold `Succeeded` pada run `9e62b730-f083-11f1-9c7c-105107154b0e`
- **Isi ADLS sekarang**: bronze 38 blob, processed 33, metadata 13, silver 160, gold 11, audit 23
- **Dashboard + Gold API + Prediction API live** di satu Azure Functions (https://func-ihmi.azurewebsites.net/) — sudah diverifikasi 5 Desember 2026

## Hal yang perlu jujur disebut

Tiga hal ini **sengaja ditampilkan terbuka** di deck (slide 10, 14, 16) — lebih baik kami
sebut sendiri soal kekurangan daripada ketahuan saat ditanya:

1. Pipeline data di Azure sudah dieksekusi end-to-end **dan dijadwalkan rutin** — trigger harian
   `TR_Daily_Refresh` aktif dan terbukti menjalankan `PL_EndToEnd` sampai `Succeeded` (7 Desember 2026).
   Yang tersisa hanya menjaga pemakaian credit tetap wajar.
2. h=1 model **kalah MAE** dari baseline naive — menang di RMSE.
3. ~~4 keputusan governance belum ditandatangani~~ — **sudah ditutup 7 Desember 2026**,
   validator 132 PASS / 0 WARNING / 0 FAIL.
