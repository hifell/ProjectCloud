# Naskah Pembicara — Presentasi Anggota 1 (Data Engineer & Cloud Engineer)

> Deck: `docs/penyajian_anggota_1/deck.html` — 13 slide, kanvas 1280×720.
> Durasi target: **11 menit** (bisa dipotong 8 menit dengan ditandai `[⏱ Shorten]`).
> Semua angka diverifikasi ulang **2 Desember 2026**.
> `»` = kalimat yang **HARUS** diucapkan · `…` = elipsis yang boleh dijeda
> `[?]` = kalau ditanya, jawab singkat (tidak perlu diucapkan unsolicited)

---

## Pembagian waktu

| Slide | Judul | Menit | Status |
|---|---|---:|---|
| 01 | Dari 33 file mentah ke 10 tabel Gold | 0,5 | wajib |
| 02 | Tiga anggota, tiga pemilik file | 0,75 | wajib |
| 03 | 12 tahap, dari pemetaan sumber sampai CI | 1,0 | wajib |
| 04 | 18 tabel Delta, 348.117 baris | 1,25 | wajib |
| 05 | 10 tabel, 49.394 baris | 1,0 | wajib |
| 06 | 132 uji: 132 PASS / 0 WARNING / 0 FAIL | 1,0 | **jangan shorten** |
| 07 | Idempotensi | 1,0 | **jangan shorten** |
| 08 | 5 resource live, ADF proven jalan | 0,75 | wajib |
| 09 | Container bronze kosong | 0,75 | **jangan shorten** |
| 10 | Delapan jebakan teknis | 1,0 | shorten-able |
| 11 | Bukti tanpa menyalakan Spark | 0,5 | shorten-able |
| 12 | Dua handoff, dua kontrak | 0,75 | wajib |
| 13 | Terbukti vs yang masih terbuka | 0,75 | **jangan shorten** |
| | **Total** | **11,0** | |

> Kalau mepet waktu: shorten slide 10 dan 11. **Jangan** shorten 6, 7, 9, 13 —
> itu yang paling ditanyakan.

---

## Slide 01 — Dari 33 file mentah ke 10 tabel Gold · 0,5 mnt

> "Selamat pagi. Saya menangani bagian Data Engineering dan Cloud Engineering."

**»** "Dari **33 file mentah** dari tiga lembaga resmi, menjadi **10 tabel Gold** yang governed."

**»** "Empat angka yang akan saya pegang sepanjang presentasi: **348.117** baris Silver,
**49.394** baris Gold, **132 uji kontrak** dengan **nol kegagalan**, dan **69 pytest** yang
menjadi gerbang otomatis di CI."

**»** "Peran saya: akuisisi, cleansing, dan pipeline. Presenter berikutnya akan mengambil
analisis dan prediksi — saya handing over tabel Gold yang tervalidasi ke mereka."

*Catatan: sebut peranmu dulu. Dosen dan penghakimi butuh tahu kamu siapa sebelum
kamu bicara tentang data.*

---

## Slide 02 — Tiga anggota, tiga pemilik file · 0,75 mnt

> "Sebelum masuk substansi, satu hal penting: bagaimana kami membagi kerja."

**»** "Tiga anggota, tiga pemilik file, **batas ditegakkan lewat dua dokumen handoff**."

**»** "Saya membangun pipeline dan tidak membangun frontend. Anggota 2 dan 3 tidak
menyentuh Silver dan Gold — mereka cuma membaca lewat kontrak tertulis."

**»** "Yang saya tekankan: **tidak ada pekerjaan yang dikerjakan dua kali**. Karena itu
12 tahap bisa jalan paralel tanpa konflik merge."

*Catatan: slide ini untuk menunjukkan pembagian kerja yang bebas konflik. Kalau ditanya
"kenapa dibagi tiga?" → karena handoff tertulis, bukan karena asal bagi.*

---

## Slide 03 — 12 tahap · 1,0 mnt

> "Ini peta kerja saya, 12 tahap."

**»** "Tiga tahap yang paling menentukan."

**»** "**Tahap 04** — Silver punya versi remediasi sendiri. Silver v1 dibangun 15 November,
ditemukan **7 bug transformasi** termasuk tanggal korup dan label pecahan, lalu dibangun
ulang 17 November dengan registry CACM tertanam."

**»** "**Tahap 05** — kontrak ditulis **sebelum** tabel dibangun. Empat dokumen: kontrak data,
join matrix, quality rules, decision freeze. Semuanya dirujuk validator otomatis."

**»** "**Tahap 12** — gerbang di CI. Push ke `main` tidak bisa lolos kalau pytest atau
validator pecah."

*Catatan: kalau waktu mepet, slide ini boleh dilewati — detail ada di Laporan Akhir BAB III.*

---

## Slide 04 — 18 tabel Delta, 348.117 baris · 1,25 mnt

> "Silver: **18 tabel Delta**, **348.117 baris**, dibaca ulang di Spark session baru pada
> 30 November — bukan cuma output pipeline di hari yang sama."

**»** "Bagian tersulit Silver sebenarnya bukan transformasi, tapi **rekonsiliasi geografi**.
Nama wilayah di BI, BPS, dan Tapera tidak sama, dan kode BPS tidak dipakai semua lembaga."

**»** "Solusinya registry master: kode hanya diambil dari satu sumber, pencocokan dicoba
ketat → longgar → prefiks, dan status `matched` hanya diberikan bila confidence 1,0."

**»** "Dan **kegagalan tidak dibuang**. **13 baris** dikarantina ke
`gold_geography_exceptions` dengan **833 baris** terdampak — bukan dipaksa terpetakan."

**»** "Kotlin karantina lebih jujur daripada tebakan yang salah."

*Catatan: kalimat "kegagalan tidak dibuang" adalah inti slide ini. Kalau ditanya
"kenapa tidak pakai cleaning saja" → cleaning yang memaksa menghasilkan angka yang salah.*

---

## Slide 05 — 10 tabel, 49.394 baris · 1,0 mnt

> "Gold: **10 tabel**, **49.394 baris**, **4,9 MB** Parquet. Bisa dibaca tanpa Spark sama sekali."

**»** "Struktur saya: **3 dimensi + 6 fact + 1 tabel karantina**."
- dimensi: `dim_geo` 3.235 · `dim_wilayah_successor` 32 · `dim_period` 117
- fact: `gold_price_index` 2.680 · `gold_price_growth` 4.864 · `gold_housing_backlog` 2.212 ·
  `gold_housing_condition` 1.148 · `gold_socioeconomic` 623 · `gold_supply_project_latest` 34.470
- karantina: `gold_geography_exceptions` 13

**»** "Yang saya mau tunjukkan di kolom terakhir: **status keputusan tiap tabel**. Tabel yang
dependensinya belum ditutup tetap dikirim — dengan penanda eksplisit di kolom
`decision_status`. Jadi kalau ada yang bertanya 'apakah data ini final?', jawabannya
**terbaca langsung dari tabelnya**, tidak perlu tanya ke kami."

*Catatan: sebut angkanya hanya yang penting — 34.470 dan 13. Sisanya ada di slide, tidak
 perlu dibaca keras-keras.*

---

## Slide 06 — 132 uji kontrak · 1,0 mnt — **JANGAN SHORTEN**

> "Bukti kualitasnya: **132 uji kontrak, 132 PASS, 0 WARNING, 0 FAIL**. Plus **69 pytest passed**."

**»** "Empat keputusan tata kelola — D1-f primary key `dim_geo`, D2 kontrak backlog,
D3/D3-g tabel proyek supply, D4 aturan anomali rebase 2002–2018 yang mengecualikan
16 baris Samarinda — **sudah ditandatangani manusia pada 7 Desember 2026**. Tabel Gold
dibangun ulang setelah itu, dan validator kini nol warning."

**»** "Perjalanan menuju angka nol itu yang kami soroti: **warning tidak pernah dipaksa
hijau**. Selama keputusan masih terbuka, tiap tabel membawa status eksplisit di kolom
`decision_status`, jadi yang belum diputuskan terlihat jelas, bukan tersembunyi di balik
angka hijau."

**»** "Tiga dari empat keputusan itu **tidak mengubah data** sama sekali — cuma kolom status
dan flag kelayakan. Yang satu, D4, affect 16 baris Samarinda."

*Slide paling sering ditanya. Siapkan:*
- *"Kenapa dulu ada 4 warning?"* → karena keputusan **domain** memang butuh tanda tangan manusia,
  bukan bug. Bug kami perbaiki duluan; begitu keputusan ditutup (7 Desember 2026), perbaikannya
  mekanis: ubah `scripts/_gold_build.py` → `run_gold_pipeline.py --force`. **Silver tidak perlu
  dibangun ulang.**
- *"132 uji itu apa?"* → validator kontrak: setiap tabel Gold diuji terhadap kontrak yang
  ditulis di tahap 05. Bukan test unit biasa — ini uji **kontrak data antar anggota**.

---

## Slide 07 — Idempotensi · 1,0 mnt — **JANGAN SHORTEN**

> "Idempotensi: **3 run berurutan menghasilkan konten identik**."

**»** "Run pertama build ulang Gold, run kedua build ulang lagi — keduanya identik.
Run ketiga tanpa `--force` → **SKIP**, pipeline tidak pernah menimpa hasil yang sudah benar."

**»** "Yang dibandingkan **sha256 per tabel**, bukan per file. Karena ada kolom waktu build
yang memang berubah tiap run, jadi yang dibandingkan adalah **isi**."

**»** "Dan di hulu: **33 file raw** dicek sha256 terhadap `checksums.csv` tiap run.
Silver 18/18 identik baseline."

**»** "Kenapa ini penting: tanpa itu, 'pipeline berhasil' tidak berarti apa-apa — hasil antar run
tidak bisa dibandingkan, artefak tidak bisa di-backup dengan aman."

*Slide ini yang membedakan "data engineer" dari "orang yang bisa bikin script jalan".*

---

## Slide 08 — 5 resource live, ADF proven jalan · 0,75 mnt

> "Status cloud. **5 resource**, semuanya `Succeeded`: ADLS Gen2, Synapse workspace + Spark pool,
Key Vault, ADF factory."

**»** "Dan ini yang **terbukti secara eksekusi**: ADF pipeline `PL_PROBE` **Succeeded 4×
berturut-turut**, dengan 8 sesi Spark terbentuk."

**»** "Jadi mekanismenya benar: ADF bisa memanggil notebook di Synapse. Yang belum adalah
menyambungkannya ke pipeline data proyek — dan itu slide berikutnya."

*Jangan sebut jumlah pipeline run total di sini (angka itu berubah). Fokuskan ke
"4× berturut-turut" yang stabil dan tak terbantah.*

---

## Slide 09 — Container ADLS sudah terisi · 0,75 mnt — **JANGAN SHORTEN**

> "Dan ini yang kami nyatakan terbuka."

**»** "Container ADLS **sudah terisi** sekarang: bronze 38 blob, processed 33, metadata 13,
silver 160, gold 11, dan audit 23."

**»** "Pipeline Bronze→Silver→Gold **sudah jalan end-to-end di Azure**. Bronze, gate checksum,
dan Silver `Succeeded` pada run `7cf2ff46`; Gold `Succeeded` pada run `9e62b730`."

**»** "Yang saya stop hanya **trigger harian** — menyalakan 3 node Small selama 30–60 menit
itu credit berbayar, dan saya tidak ingin membakar credit tanpa hasil yang terjadwal —
jadwalnya tetap disimpan supaya bisa di-start ulang kapan saja.
Jadwal 02:00 WIB tetap tersimpan di ARM, bisa di-start ulang dengan satu perintah."

*Slide wajib jujur. Kalau ditanya "kenapa tidak dijalankan saja?" → sudah dijawab.
Kalau ditanya "kapan dijalankan?" → "Setelah `data/processed/` punya container sendiri,
dan dua skrip parsing itu masuk sebagai langkah Silver. Itu keputusan yang masih terbuka."*

---

## Slide 10 — Delapan jebakan teknis · 1,0 mnt — shorten-able

> "Delapan jebakan cloud ditemukan lewat eksekusi nyata — bukan dari dokumentasi."

**»** "Contoh tiga yang paling illustratif:"
- Tipe activity Synapse Notebook harus **nama pendek** (`"SynapseNotebook"`), bukan path ARM
  → `Activity 'Run_Smoke' has unrecognized activity type`
- `referenceName` harus dibungkus Expression → `invalid reference '<nama>' saat publish ARM`
- **Firewall Synapse harus terbuka untuk ADF** — ADF memanggil Synapse dari IP Azure,
  bukan dari IP user → `Operation on target Run_Probe failed`

**»** "Yang penting: semuanya diperbaiki di `adf/` dan `synapse/notebooks/`, **bukan di
notebook ad-hoc** — supaya ADF tetap sinkron dengan pipeline lokal, dan masalahnya tidak
muncul lagi di run berikutnya."

*Kalau mepet: sebut 3 jebakan saja, sisanya ada di slide.*

---

## Slide 11 — Bukti tanpa menyalakan Spark · 0,5 mnt — shorten-able

> "Semua bukti cloud diambil **read-only** — `az resource list`, `az datafactory pipeline-run
query-by-factory`, `az storage blob list`, `az synapse spark session list`."

**»** "**Nol credit Azure terpakai** untuk pengumpulan bukti. Pipeline data sudah terverifikasi
penuh di lokal, dan query cloud tidak menyalakan Spark."

*Slide ini penting untuk ethos — tunjukkan kamu sadar biaya dan sejak awal pakai read-only,
bukan memakai cloud untuk mencari-cari alasan.*

---

## Slide 12 — Dua handoff, dua kontrak · 0,75 mnt

> "Bagaimana ketiga anggota bertukar data. Lewat **kontrak tertulis**, bukan lewat file
yang di-share diam-diam."

**»** "Ke Anggota 2: kontrak akses 10 tabel Gold lengkap dengan kolom dan grain, aturan
**join anti-fanout** — kunci join dan arah relasi satu-satu, karena join many-to-many itu
memperbanyak baris diam-diam — plus batas agregasi: data tidak boleh dijumlahkan lintas
dimensi tanpa dasar."

**»** "Ke Anggota 3: kontrak fitur dan target untuk model prediksi IHPR, plus **6 jebakan
filter wajib** yang harus dihormati saat training."

**»** "Termasuk aturan pemilihan **vintage** — seri 2026Q3 dan 2025Q3 tidak boleh digabung,
dan indeks bersifat non-additive."

---

## Slide 13 — Terbukti vs yang masih terbuka · 0,75 mnt — **JANGAN SHORTEN**

> "Penutup."

**»** "**Terbukti:** 348.117 baris Silver → 49.394 baris Gold. 132 uji kontrak, nol kegagalan.
Idempotensi terproof 3 run identik. 69 pytest dengan gerbang CI otomatis. 5 resource Azure
live dengan ADF proven jalan. Setiap angka punya provenance — bisa ditelusuri ke file sumber."

**»** "**Yang masih terbuka** — dan saya sebut sendiri: D-14 cakupan tabel event proyek,
evaluasi SUP-002/SUP-003, penjadwalan retraining otomatis, dan trigger harian ADF yang
masih `Stopped` demi menekan biaya."

**»** "Empat keputusan tata kelola utama sudah ditutup 7 Desember 2026, jadi kontrak Gold
sudah beku. Sisanya bukan keputusan data, tapi operasional dan biaya."

**»** "Terima kasih. Saya siap untuk pertanyaan."

---

## Cadangan kalau ditanya "apa saja yang belum selesai?"

Jawab jujur, daftar ini aman:

1. Pipeline data di Azure ADLS sudah dieksekusi end-to-end sekali (5 Desember 2026), tapi **belum
   dijadwalkan rutin**: trigger harian masih `Stopped` demi menekan biaya credit subscription.
2. Baseline regresi backlog belum diperbarui pasca-CACM (1 dari 17 uji masih FAIL, karena
   baseline dibuat sebelum remediasi CACM — **bukan data yang salah**).
3. Empat keputusan governance utama sudah ditutup (7 Desember 2026); yang tersisa D-14 dan
   SUP-002/SUP-003.
4. ~~Bug `province_code` Kepulauan Riau~~ — **sudah diperbaiki (6 Desember 2026)**: 461 proyek
   Kepulauan Riau kini punya `province_code='21'`, diambil dari `dim_geo` (BPS), dan ada dua
   validator baru (`T-SPL-19`, `T-SPL-20`) yang menjaganya. Boleh diklaim sudah beres.
5. **Belum ada deteksi "vintage terbaru"** — URL sumber di-hardcode per vintage, jadi trigger
   hanya mem-poll sumber yang sama.

> Poin 4: kalau ditanya soal bug Kepulauan Riau, jawab sudah diperbaiki dan menyebut dua
> validator penjaganya. Jangan sebut sebagai temuan terbuka.
> Poin 5: sebut sendiri kalau Trigger ditanya, jangan tunggu ditanya.

> Yang sudah beres dan boleh diklaim: dashboard, Gold API, dan Prediction API sudah live di Azure
> Functions (https://func-ihmi.azurewebsites.net/), dan pipeline Bronze–Silver–Gold sudah terbukti
> jalan di Azure.

---

## Ringkasan angka (untuk hafalan, tidak diucapkan)

| Angka | Nilai | Sumber |
|---|---:|---|
| File raw | 33 | `data/metadata/checksums.csv` |
| Ukuran raw | 167 MB | `du -sm data/raw` |
| Baris Silver / tabel | 348.117 / 18 | `data/silver/validation/silver_validation_summary.md` |
| Baris Gold / tabel | 49.394 / 10 | `data/audit/gold/gold_build_audit.json` |
| Ukuran Gold | 4,9 MB | idem |
| Build Gold | 51,85 detik | idem → `duration_seconds` |
| Uji kontrak | 132 PASS / 0 WARNING / 0 FAIL | `data/audit/gold/gold_validation.json` |
| pytest | 69 passed | `PYTHONPATH=. pytest tests/ -q` |
| Gold API | 14 rute, health ok | `scripts/gold_api.py` |
| Resource Azure | 5 | `az resource list` |
| Sesi Spark | 8 | `az synapse spark session list` |
| Karantina geografi | 13 baris / 833 terdampak | `data/audit/silver_bps_validation.json` |
| Provinsi / kab/kota terpetakan | 38 / 514 | idem |
| Dim Geo / successor / period | 3.235 / 32 / 117 | `gold_build_audit.json` |

---

## Verifikasi ulang

```bash
PYTHONPATH=. python3 -m pytest tests/ -q     # 69 passed
python3 scripts/validate_gold.py            # 132 PASS / 0 WARNING / 0 FAIL
python3 scripts/gold_api.py --selftest      # 14/14 OK
```
