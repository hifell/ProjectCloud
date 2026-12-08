# Naskah Pembicara — Presentasi Tim 15 Menit

> Deck: `docs/penyajian_tim/deck.html` · 16 slide · 15 menit · 3 anggota.
> Huruf **[A1]/[A2]/[A3]** = pembicara. `»` = jeda, **`…`** = kalimat kunci yang HARUS diucapkan.
> Angka dalam deck sudah diverifikasi ulang 2 Desember 2026 (pytest 45 passed, validator 124/4/0),
> lalu disesuaikan dengan kondisi 7 Desember 2026 (validator 132 aturan, **132 PASS / 0 WARNING / 0 FAIL**,
> 4 keputusan governance sudah ditandatangani, bug `province_code` Kepulauan Riau sudah ditutup,
> pipeline harian di Azure sudah berjalan otomatis).

## Sebelum presentasi (10 menit)

1. **Buka dashboard sekali** di https://func-ihmi.azurewebsites.net/ .
   Function App punya mode cold start; tanpa pemanasan ini, klik pertama
   saat demo bisa lambat dan badge sempat tampil "Mode Snapshot".
2. Jalankan `python3 scripts/demo_rehearsal.py` di laptop. Target 28/28 PASS.
   Kalau ada FAIL, perbaiki dulu sebelum tampil.
3. Buka satu tab browser ke dashboard, dan satu tab ke
   `https://func-ihmi.azurewebsites.net/api-predict/forecast/model-info`
   (dipakai kalau dosen minta angka model).
4. Pastikan Wi-Fi campus siap; satu-satunya layanan yang dipakai saat demo
   adalah Function App `func-ihmi`, jadi tidak ada biaya runtime Spark yang
   berjalan selama presentasi.


## Pembagian waktu

| Bagian | Slide | Pembicara | Menit |
|---|---|---|---|
| Pembuka + masalah + pembagian tugas | 1–3 | A1 buka, A2RQ | 2,5 |
| Pipeline & data (RQ1) | 4–11 | **Anggota 1** | 6,5 |
| Analisis & dashboard (RQ2) | 12–13 | **Anggota 2** | 3 |
| Prediksi (RQ3) | 14–15 | **Anggota 3** | 2,5 |
| Penutup | 16 | A1 | 0,75 |
| **Total** | | | **15,25** |

> Kalau mepet waktu: shorten slide 6 (sumber data) dan slide 11 (handoff) — keduanya backup, bukan inti.
> **Jangan** shorten slide 9 (validasi) dan slide 16 (penutup) — itu yang paling ditanyakan dosen.

---

## Slide 1 — Judul · [A1] · 30 detik

> "Selamat pagi. Kami tim tiga orang, dan hari ini kami mempresentasikan **Indonesia Housing Market
> Intelligence & Decision Support System** — platform intelijen pasar perumahan Indonesia."

**»** "Dari 33 file mentah, jadi 10 tabel Gold yang governed. 49.394 baris, 124 uji kontrak, nol kegagalan."
**»** "Tiga fokus: market intelligence, housing policy intelligence, dan prediktif."

*Catatan: jangan sebut "kelas", sebut "tiga fokus bisnis dan sosial".*

---

## Slide 2 — Masalah + 3 RQ · [A2] · 1 menit

> "Pertanyaan pembuka: kenapa data perumahan Indonesia tidak bisa langsung dipakai?"

**»** "Karena tiga lembaga berbeda punya karakter berbeda. Bank Indonesia memberi **indeks** harga — bukan rupiah.
BPS memberi **satuan** backlog dalam juta rumah tangga. BP Tapera memberi **status proyek** — bukan stok rumah.
Nama wilayah mereka juga tidak sama."

**»** "Dari situ lahir tiga pertanyaan penelitian. **RQ1** — bagaimana mengelola data multi-sumber jadi konsisten
dan bisa ditelusuri. **RQ2** — apa yang bisa dibaca dari data itu. **RQ3** — bagaimana menyajikan hasilnya
ke pengguna."

*Catatan: sebut nomor RQ dengan jelas. Dosen sering menanyakan "RQ-nya dijawab di slide mana".*

---

## Slide 3 — Pembagian tugas · [A1] · 45 detik

> "Sebelum masuk substansi, satu hal penting soal bagaimana kami bekerja."

**»** "Tiga anggota, tiga pemilik file, **batas yang ditegakkan lewat dua dokumen handoff**.
Anggota 1 membangun pipeline dan tidak membangun frontend. Anggota 2 dan 3 tidak menyentuh Silver dan Gold."

**»** "Saya mau tekankan: **tidak ada pekerjaan yang dikerjakan dua kali**. Karena itu 12 tahap bisa jalan paralel
tanpa konflik merge — dan itu yang bikin_presentasi ini bisa 15 menit, bukan 45."

---

## Slide 4 — Arsitektur · [A1] · 1 menit 15 detik

> "Ini arsitektur intinya. Prinsip tunggal: **data mengalir satu arah, tidak pernah ditulis ulang di hulu**."

**»** "Tiga lapis Medallion. **Bronze** 33 file mentah, 167 MB, dengan checksum sha256 — tidak pernah diubah.
**Silver** 18 tabel Delta, 348.117 baris, hasil 8 langkah transformasi. **Gold** 10 tabel Parquet, 49.394 baris."

**»** "Di sisi kanan ada **runtime Azure**: jalur batch lewat ADF dan Synapse Spark, jalur
streaming lewat Event Hubs dan Stream Analytics, plus model dan kendali. Yang penting,
cloud bukan tulis ulang — script Python yang sama, folder data yang berubah."

**»** "Empat sifat yang bikin ini bisa diaudit: **immutable** di lapis data, **read-only** Silver bagi Gold,
**port** — cloud bukan tulis ulang — dan ada **audit** di setiap proses."

*Catatan: kalau ditanya "mengapa Delta untuk Silver tapi Parquet untuk Gold" — Delta untuk Silver karena butuh
ACID & time-travel saat transformasi; Parquet untuk Gold karena consumer-nya dashboard dan API yang cuma baca,
dan ukurannya jadi 4,9 MB.*

*Catatan: kalau ditanya "bagaimana streaming masuk ke Silver" — Event Hubs menerima event, Stream Analytics
mengagregasi dengan tumbling window 1 menit berbasis event-time, hasilnya di-upsert ke tabel Delta
`fact_price_index_delta` dengan `DeltaTable.merge`, checkpoint disimpan di ADLS supaya bisa di-resume.
Trigger-nya `TR_Silver_5Min` tiap 5 menit (dibuktikan 23× Sukses, sekarang berhenti karena jendelanya habis).
Catatan: `TR_Blob_Arrival` tidak dipakai — storage HNS tidak mendukung Event Grid, jadi trigger itu tidak bisa jalan.*

---

## Slide 5 — Alur 12 tahap · [A1] · 1 menit

> "Ini alur kerjanya dalam 12 tahap."

**»** "Tiga tahap yang paling menentukan. **Tahap 04** — Silver punya versi remediasi sendiri: Silver v1 dibangun
15 November, ditemukan 7 bug transformasi termasuk tanggal korup dan label pecahan, lalu dibangun ulang
17 November dengan registry CACM tertanam."

**»** "**Tahap 05** — kontrak ditulis **sebelum** tabel dibangun. Empat dokumen: kontrak data, join matrix,
quality rules, decision freeze. Semuanya dirujuk validator otomatis."

**»** "**Tahap 12** — gerbang di CI. Push ke main tidak bisa lolos kalau pytest atau validator pecah."

*Catatan: kalau waktu mepet, slide ini bisa dilewati — detail ada di Laporan Akhir BAB III.*

---

## Slide 6 — Sumber data · [A1] · 45 detik

> "Dari mana datanya. Tiga lembaga resmi, 33 file, semua terdaftar di Source_Registry."

**»** "Yang penting bukan cuma dari mana, tapi **bagaimana erhaltennya**: URL, format, periode, cakupan,
lisensi, dan checksum sha256 tiap file."

**»** "Dan satu peringatan semantik yang berlaku di seluruh proyek: **angka Tapera itu status terakhir
tercatat per proyek, bukan stok rumah tersedia**."

*Catatan: kalimat "lisensi" — ada entri yang eksplisit butuh catatan, dan ada bulk ZIP lama BI yang
dilarang dipakai. Ini yang bikin registry bukan formalitas.*

---

## Slide 7 — Silver · [A1] · 1 menit

> "Silver: 18 tabel Delta, 348.117 baris, dibaca ulang di Spark session baru pada 30 November —
> bukan cuma output pipeline di hari yang sama."

**»** "Bagian tersulit Silver sebenarnya bukan transformasi, tapi **rekonsiliasi geografi**. Nama wilayah
di BI, BPS, dan Tapera tidak sama, dan kode BPS tidak dipakai semua lembaga."

**»** "Solusinya registry master: kode hanya diambil dari satu sumber, pencocokan dicoba ketat → longgar →
prefiks, dan status `matched` hanya diberikan bila confidence 1,0."

**»** "Dan **kegagalan tidak dibuang**. 13 baris dikarantina ke `gold_geography_exceptions` dengan 833 baris
terdampak — bukan dipaksa terpetakan."

*Catatan: pertanyaan klasik "kenapa tidak pakai data cleaning saja" — jawaban: cleaning yang memaksa
menghasilkan angka yang salah. Karantina lebih jujur daripada tebakan.*

---

## Slide 8 — Gold · [A1] · 1 menit

> "Gold: 10 tabel, 49.394 baris, 4,9 MB Parquet. Bisa dibaca tanpa Spark sama sekali."

**»** "Yang saya mau tunjukkan di kolom terakhir: **status keputusan tiap tabel**. Tabel yang dependensinya
belum ditutup tetap dikirim — dengan penanda eksplisit di kolom `decision_status`."

**»** "Jadi kalau ada yang bertanya "apakah data ini final?", jawabannya **terbaca langsung dari tabelnya**,
tidak perlu tanya ke kami."

---

## Slide 9 — Validasi & idempotensi · [A1] · 1 menit

> "Bukti kualitasnya: **132 uji kontrak, 132 PASS, 0 WARNING, 0 FAIL**. Plus 69 pytest passed."

**»** "Empat keputusan governance yang sebelumnya menghambat sudah **ditandatangani manusia** tanggal
7 Desember 2026 — primary key `dim_geo`, kontrak backlog, tabel proyek supply, dan aturan anomali rebase.
 sekarang **nol warning**: validator hijau penuh, dan tiap tabel Gold mencantumkan status keputusannya
sendiri di kolom `decision_status`."

**»** "Idempotensi: **3 run berurutan menghasilkan konten identik**. Yang dibandingkan sha256 per tabel,
bukan file — kolom waktu build dikecualikan."

*Slide ini paling sering ditanya. Siapkan diri:*

- *"Tadi ada warning, kenapa sekarang hilang?"* → Warning itu memang keputusan domain, bukan bug —
  misalnya primary key final `dim_geo`. Bug kami perbaiki duluan; keputusan domain menunggu tanda tangan
  manusia. Setelah ditandatangani, perbaikannya mekanis: ubah `scripts/_gold_build.py` →
  `run_gold_pipeline.py --force`. Warning itu hilang karena manusia sudah memutuskan, bukan karena
  validator kami longgar.
- *"Apa itu idempotensi?"* → Running pipeline berkali-kali dengan input sama menghasilkan output sama.
  Dipakai supaya hasil bisa dibandingkan antar run dan artefak bisa di-backup dengan aman.

---

## Slide 10 — Azure · [A1] · 1 menit

> "Status cloud. **5 resource live**: ADLS Gen2, Synapse workspace + Spark pool, Key Vault, ADF factory.
> 89 pipeline run, 8 sesi Spark."

**»** "Dan ini yang **kami buktikan jalan sungguhan, bukan cuma ter-deploy**: pada 5 Desember 2026
pipeline `PL_EndToEnd` di Azure menjalankan Bronze, gate checksum, dan Silver sampai `Succeeded`.
Tahap Gold juga `Succeeded`. Container ADLS sekarang berisi: bronze 38 blob, silver 160, gold 11."

**»** "Buktinya bukan klaim — ada run id dan snapshot: run `7cf2ff46-f07f-11f1-a1b7-105107154b0e` dan
`9e62b730-f083-11f1-9c7c-105107154b0e`, lengkap dengan isi tiap container di
`data/audit/cloud/azure_evidence_20261205.json`."

**»** "Delapan jebakan cloud ditemukan lewat eksekusi nyata — Activity SynapseNotebook butuh nama pendek,
referenceName harus dibungkus Expression, firewall Synapse harus terbuka untuk ADF. Semuanya diperbaiki di
`adf/` dan `synapse/notebooks/`, **bukan di notebook ad-hoc** — supaya ADF tetap sinkron dengan pipeline lokal."

*Slide wajib jujur. Kalau ditanya "jadi sudah jalan di cloud?" → ya, dan sekarang **rutin tiap hari**.
Jadwal harian `TR_Daily_Refresh` (02:00 WIB) sudah dinyalakan (`runtimeState: Started`) dan **sudah
terbukti jalan otomatis**: pada 7 Desember 2026 trigger jadwal menjalankan `PL_EndToEnd` penuh sampai
`Succeeded` — Bronze, gate checksum, Silver, dan Gold, dengan `invokedBy` = `ScheduleTrigger`.
Kami juga menemukan cara mengaktifkan trigger ADF: `PUT` dengan `isEnabled` ditolak, yang berhasil
adalah `POST .../triggers/{nama}/stop` lalu `start`.*

---

## Slide 11 — Handoff + API · [A1] · 30 detik

> "Bagaimana ketiga anggota ini bertukar data. Lewat **kontrak tertulis**, bukan lewat file yang di-share
> diam-diam."

**»** "Dua handoff: ke Anggota 2 berisi kontrak akses 10 tabel Gold dan aturan join anti-fanout.
Ke Anggota 3 berisi kontrak fitur, target, dan 6 jebakan filter wajib."

**»** "Bridge-nya dua API read-only — Gold API 13 rute, IHPR Prediction API 5 endpoint — dan keduanya
sudah lolos selftest."

---

## Slide 12 — Dashboard live · [A2] · 1 menit 30 detik

> "Sekarang bagian saya. Ini dashboard-nya, **sedang live**."

*LAKUKAN DEMO: di https://func-ihmi.azurewebsites.net/ , klik tab "Harga & Perkiraan", lalu "Kondisi Daerah". Jangan pakai slide sebagai pengganti demo.*

**»** "Perhatikan badge di pojok kanan atas: **Data & AI Live** selama Gold API dan Prediction API
keduanya hidup. Kalau salah satu mati, badge jadi **Mode Snapshot** dan halaman jatuh ke snapshot lokal —
jadi **tidak pernah menampilkan angka basi seolah-olah live**."

**»** "Empat tab: Ringkasan, Harga & Perkiraan, Kondisi Daerah, Cari Perumahan. **25 KPI** terhitung,
6 dari 6 uji anti-fanout PASS, dan 28 pemeriksaan endpoint live: ALL PASS."

*Kalau demo gagal (API mati): soal fallback, tunjukkan badge berubah ke "Mode Snapshot" dan jelaskan
desainnya. Jangan panik, jangan diam. Kalau Function App baru start, tunggu 5-10 detik lalu klik lagi.*

---

## Slide 13 — Insight kuadran · [A2] · 1 menit 30 detik

> "Apa yang bisa dibaca dari data ini."

**»** "**38 provinsi dipetakan ke 4 kuadran kebijakan.** Sumbu X backlog kepemilikan, sumbu Y backlog
kelayakan — median pembagi 10,88% dan 24,80%, dihitung dari 38 provinsi, jadi kuadran ikut bergerak kalau
basis data berubah."

**»** "Q1 Tekanan Ganda 10 provinsi — termasuk DKI Jakarta, Jawa Barat, dan 8 lainnya. Q2 Tekanan Kepemilikan
Urban 9. Q3 Tekanan Kualitas Hunian 9. Q4 Relatif Terkendali 10."

**»** "Yang penting: **backlog 1 dan backlog 2 tidak pernah dijumlahkan** — makanya median pembaginya
dipisah. Dan **NULL itu disengaja, bukan nol** — 9 wilayah tidak punya backlog 1 tahun 2026."

**»** "Di sisi harga: 17 kota BI. 13 stabil, 3 menguat, 1 terkontraksi. Tertinggi — Pontianak, 12,40%
kumulatif 2022Q2→2026Q3. Satu kota, Yogyakarta, terkontraksi."

*Catatan: jangan sebut "harga naik" — itu indeks, basis 2018=100.*

---

## Slide 14 — Model ML · [A3] · 1 menit 30 detik

> "Bagian saya: prediksi."

**»** "Model champion: **Ridge**, untuk horizon 1, 2, dan 4 triwulan. Protokol Importance-nya:"

**»** "**Anti-leakage**: semua konfigurasi — feature set, formulasi target, algoritma, hyperparameter —
dipilih sepenuhnya lewat expanding-window CV pada data training (target ≤ 2025Q4, 4 fold), lalu
di-fit ulang dan dievaluasi **sekali saja** di test set 2026Q1–Q3. Test set tidak pernah menyentuh
proses pemilihan."

**»** "Hasil: h=2 dan h=4 menang telak gegen baseline Naive Persistence. h=1 — dan ini kami sampaikan apa adanya —
**MAE model 0,4966 sedikit lebih buruk** dari naive 0,4652, **tapi menang di RMSE**."

**»** "Kenapa? h=1 memang horizon tersulit, dan Naive Persistence untuk data yang trennya stabil
adalah baseline yang kuat. Kami tidak memilih metrik yang membuat model terlihat bagus."

**»** "Monitoring jalan: `feature_drift = drift_detected`, rekomendasi `keep_champion_no_new_vintage` —
**jangan retrain tanpa vintage baru**."

*Slide wajib jujur soal h=1. Dosen menghargai kejujuran, dan tried it sendiri.*

---

## Slide 15 — Demo prediksi · [A3] · 1 menit

> "Mari lihat hasilnya."

*LAKUKAN DEMO: pilih kota Bandung, horizon s.d. h=4.*

**»** "**Prediksi h=4 Bandung: 112,15** untuk 2027Q3. Samarinda h=4: 110,98. Palembang h=1: 108,97."

**»** "Semua response API membawa **provenance**: `forecast_period`, `source_period`, dan flag staleness.
Kalau observasi asalnya sudah tidak terkini, UI menandainya — jadi pengguna tahu prediksi ini bukan
berbasis data terbaru."

**»** "Dan satu hal: semua angka ini **indeks 2018=100, bukan Rupiah**. Unit-nya ditulis eksplisit di
setiap response supaya tidak disalahartikan sebagai harga rumah."

---

## Slide 16 — Penutup · [A1] · 45 detik

> "Penutup."

**»** "**Terbukti:** 348.117 baris Silver (18 tabel Delta) → 49.394 baris Gold. 132 uji kontrak, nol kegagalan,
nol warning. Idempotensi terbukti 3 run identik. 69 pytest, CI gate otomatis. Dashboard live dengan 2 API.
Model champion dipilih tanpa leakage. 5 resource Azure live. Pipeline harian berjalan otomatis."

**»** "**Empat keputusan governance sudah ditandatangani manusia** — D1-f primary key `dim_geo`, D2 kontrak
backlog, D3/D3-g tabel proyek supply, D4 aturan anomali rebase 2002–2018 yang mengecualikan 16 baris
Samarinda dari eligibility. Semuanya sudah masuk kode danrebuild Gold, validator 132/0/0."

**»** "Yang tersisa cuma baseline regresi backlog yang masih usang, dan optimasi biaya runtime Spark —
bukan keputusan kontrak."

**»** "Terima kasih. Kami siap untuk pertanyaan."

---

## Cadangan kalau ditanya "apa saja yang belum selesai?"

Jawab jujur, daftar ini aman:

1. Pipeline data di Azure ADLS **sudah dieksekusi end-to-end dan sudah dijadwalkan rutin** —
   trigger harian `TR_Daily_Refresh` (02:00 WIB) aktif dan terbukti menjalankan `PL_EndToEnd`
   sampai `Succeeded` pada 7 Desember 2026. Yang tersisa hanya menjaga pemakaian credit tetap wajar.
2. Baseline regresi backlog belum diperbarui pasca-CACM (1 dari 17 uji masih FAIL karena baseline usang).
3. ~~4 keputusan governance belum ditandatangani~~ — **sudah ditutup 7 Desember 2026**, validator
   132 PASS / 0 WARNING / 0 FAIL.
4. ~~Bug `province_code` Kepulauan Riau~~ — **sudah diperbaiki (6 Desember 2026)**: 461 proyek
   Kepulauan Riau kini `province_code='21'`, diambil dari `dim_geo` (BPS), dijaga validator
   `T-SPL-19` dan `T-SPL-20`.

> Poin 4: kalau ditanya soal Kepulauan Riau, jawab sudah diperbaiki. Jangan sebut sebagai temuan
> terbuka.

> Yang sudah beres dan boleh diklaim: dashboard, Gold API, dan Prediction API sudah live di Azure
> Functions (https://func-ihmi.azurewebsites.net/), dan pipeline Bronze–Silver–Gold sudah terbukti
> jalan di Azure.
