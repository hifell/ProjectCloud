# Audit Pra-Freeze Gold — D1 s.d. D4 (2026-11-18)

Dokumen **audit**, bukan keputusan. Semua status keputusan **tidak berubah**: D1, D2, D3, D4 tetap
**PROPOSED**; SUP-002/SUP-003 tetap **OPEN**.

**Batasan yang dipatuhi saat audit ini:** tidak ada tabel Gold yang dibuat; `data/raw` dan
`data/silver` tidak diubah (checksum raw 33/33, regression backlog 17/17 PASS); tidak ada nilai
sumber yang diubah untuk menyesuaikan angka; tidak ada status PROPOSED yang dinaikkan menjadi
APPROVED.

**Status verdict:**

| Keputusan | Verdict keputusan | Verdict angka tertulis di dokumen | Temuan utama |
|---|---|---|---|
| **D1** geography successor | **WARNING** | **WARNING** | 3 mapping belum punya bukti cakupan kode; ditemukan 26 entri Papua yang kodenya berubah antar-vintage |
| **D2** backlog contract | **PASS** | **PASS** | 21 / 36 / 72 terbukti lewat rekalkulasi independen; "36 × 2" terbukti, bukan asumsi |
| **D3** supply contract | **WARNING** | **WARNING** | "33.870 proyek distinct" = jumlah *nama* proyek, bukan grain baris; `metric_basis`/`state_year` tidak ada di Silver tabel proyek; `event_id` tidak unik |
| **D4** anomali BI | **ERROR (cakupan sel)** | **ERROR** | anomali = **16 baris** (qoq 2022Q3 + yoy 2023Q2), bukan 8; 8 baris akan lolos ke fitur forecasting |

**Bukti hasil audit (mesin):** `data/audit/gold_pre_freeze_audit/audit_evidence.json`,
`data/audit/gold_pre_freeze_audit/bi_growth_recomputed.csv`.
**Skrip audit (read-only):** `scripts/gold_pre_freeze_audit.py`.

---

## 0. Metode dan sumber bukti

| Yang diaudit | Sumber primer | Sumber sekunder |
|---|---|---|
| D1 | `data/raw/bps/statistics_tables/*.json` (10 payload BPS; `vervar` + `datacontent`) | `data/silver/dimensions/dim_regency.csv`, Silver `bps/fact_housing_backlog`, `bps/fact_housing_condition`, `bps/fact_socioeconomic` |
| B (21/36/72) | `data/processed/sp2026_backlog_kabkota.csv`, `sp2026_backlog_provinsi.csv` | Delta Silver `bps/fact_housing_backlog`, `data/audit/backlog_reconciliation.csv` |
| D2 | Silver `bps/fact_housing_backlog` (2.212 baris) | `docs/gold_data_contracts.md` §C, `docs/gold_implementation_plan.md` §3.3 |
| D3 | Silver `bp_tapera/fact_supply_project_latest` (34.470), `fact_supply_event` (274.825) | `data/audit/gold_design/silver_schema_freeze.json` |
| D4 | Silver `bank_indonesia/fact_price_growth` (4.864), `fact_price_index` (2.680) | `data/raw/bank_indonesia/bi_shpr_metadata_2022.pdf` §5.4 |

Semua angka di dokumen ini dihitung ulang dari sumber di atas pada 2026-11-18, bukan diambil dari
dokumen yang sudah ada.

---

## 1. Audit D1 — Geography Successor

### 1.1 Metode

Label wilayah dibandingkan antar-vintage BPS: payload **2026-04-30** (dasar master v1, 514 entri)
vs payload **2026-11-05** (`pengeluaran_per_kapita_disesuaikan_metode_baru.json`, 540 entri
kab/kota + 553 baris data). Lalu dicek: (a) apakah kode masih sama, (b) apakah BPS memberi kode
terpisah untuk nama baru, (c) apakah nama itu muncul di sumber yang jadi nilai Silver.

### 1.2 Bukti per mapping

| Mapping usulan | Label BPS 2026-04-30 (kode) | Label BPS 2026-11-05 (kode) | Kode terpisah untuk nama baru? | Kemunculan di sumber nilai | Keyakinan | Risiko join | Rekomendasi |
|---|---|---|---|---|---|---|---|
| `Pasangkayu` ← `Mamuju Utara` (7605) | 7605 = `Mamuju Utara` | 7605 = **`Mamuju Utara / Pasangkayu`** | **Tidak** — blok 76 hanya 7600–7606; tidak ada 7607 | PDF StatPer 2026 memuat `Kab. Pasangkayu` → Silver `unmatched` (4 baris) | Nama/sambungan: **TINGGI**; cakupan kode: **TIDAK TERBUKTI** | **Tinggi** — 7605 pada BPS 2026-11-05 mencakup entitas gabungan; memetakan PDF Pasangkayu ke 7605 berarti menganggap kode itu = Pasangkayu, padahal BPS sendiri belum memisahkannya | Kandidat saja. `join_eligible=false`, `is_official_code=false`, `geography_status='unmapped_vintage_2026_renamed'`. **Jangan** dipetakan ke 7605 |
| `Kepulauan Tanimbar` ← `Maluku Tenggara Barat` (8101) | 8101 = `Maluku Tenggara Barat` | 8101 = **`Maluku Tenggara Barat / Kepulauan Tanimbar`** | **Tidak** — 8102 = `Maluku Tenggara` entitas terpisah (ada di master v1 dan payload baru) | PDF StatPer 2026 memuat `Kab. Kepulauan Tanimbar` → Silver `unmatched` (4 baris) | Nama/sambungan: **TINGGI**; cakupan kode: **TIDAK TERBUKTI** | **Tinggi** — sama seperti Pasangkayu | Kandidat saja, `join_eligible=false`. **Jangan** dipetakan ke 8101 |
| `Toba` ← `Toba Samosir` (1206) | 1206 = `Toba Samosir`; 1217 = `Samosir` | 1206 = **`Toba Samosir / Toba`** | Tidak ada kode terpisah untuk `Toba` | **Tidak muncul** di PDF StatPer 2026 maupun Tapera. PDF memakai `Kab. Toba Samosir` (→1206, `matched`) dan `Kab. Samosir` (→1217, `matched`) | Nama/sambungan: **TINGGI**; relevansi data: **NOL** | **Tidak ada** untuk join — `Toba` tidak pernah muncul sebagai label sumber | Baris metadata saja (mendokumentasikan nama depan BPS). Tidak ada join yang bergantung padanya; tidak perlu `join_eligible` |

Bukti pendukung bahwa blok 76 = Sulawesi Barat (bukan Kalimantan Tengah): payload BPS
`pengeluaran_per_kapita_disesuaikan_metode_baru.json` memuat blok 76 berisi 7600–7606 dengan
`Mamuju`, `Mamuju Utara / Pasangkayu`, `Mamuju Tengah` — blok 62 (Kalimantan Tengah) tidak memuat
Pasangkayu. Klaim lama "Pasangkayu = Kalimantan Tengah" tetap **dibatalkan**.

### 1.3 Temuan baru yang TIDAK ada di usulan D1 (26 entri Papua — kode berubah)

Payload BPS 2026-11-05 memakai **kode baru** untuk 26 entri Papua yang di master v1 memakai kode
lama. Nama identik, kode berbeda:

| Nama | Kode payload 2026-11-05 (baru) | Kode master v1 (lama) |
|---|---|---|
| Sorong Selatan | 9106 | 9203 |
| Kota Sorong | 9171 | 9271 |
| Raja Ampat | 9108 | 9201 |
| Tambrauw | 9109 | 9205 |
| Maybrat | 9110 | 9204 |
| Merauke | 9401 | 9501 |
| Jayawijaya | 9402 | 9702 |
| Nabire | 9404 | 9604 |
| Paniai | 9410 | 9605 |
| Puncak Jaya | 9411 | 9608 |
| Mimika | 9412 | 9601 |
| Boven Digoel | 9413 | 9502 |
| Mappi | 9414 | 9503 |
| Asmat | 9415 | 9504 |
| Yahukimo | 9416 | 9707 |
| Pegunungan Bintang | 9417 | 9708 |
| Tolikara | 9418 | 9704 |
| Nduga | 9429 | 9701 |
| Lanny Jaya | 9430 | 9703 |
| Mamberamo Tengah | 9431 | 9705 |
| Yalimo | 9432 | 9706 |
| Puncak | 9433 | 9607 |
| Dogiyai | 9434 | 9602 |
| Intan Jaya | 9435 | 9606 |
| Deiyai | 9436 | 9603 |

Plus `Sorong` (9107 vs 9202).

Dampak aktual **saat ini = nol**, dan sudah diverifikasi:

- Semua tabel Silver memakai kode master v1 secara konsisten (contoh: Merauke 9501, Paniai 9605,
  Tolikara 9704, Nduga 9701 di `fact_housing_condition`, `fact_socioeconomic`, dan
  `fact_housing_backlog`). Master v1 dan Silver se-vintage → tidak ada mismatch internal.
- Kode baru di payload 2026-11-05 **tidak punya baris data** (26 label tanpa data), jadi tidak
  pernah muncul sebagai kunci yang bentrok.

Risiko **ke depan**: `dim_wilayah_successor` yang usulan D1 isi hanya 3 baris *ganti nama* tidak
menutup 26 kasus *ganti kode*. Jika Silver v4 dibangun dari payload BPS terbaru tanpa penyelarasan
master, seluruh entri Papua itu akan bentrok kode. Selain itu ada 3 perubahan label yang hanya
pemendekan (`3101` Kepulauan Seribu → `Kep. Seribu`, `6302` Kota Baru → `Kotabaru`, `7371` Kota
Makassar → `Kota Makasar`) — tidak menimbulkan celah data, dan pada 2 kasus terakhir nama pendek
even lebih dekat ke nama BPS.

Rekomendasi: tambah kolom `jenis_perubahan` (`ganti_nama` | `ganti_kode` | `label_pemendekan`) pada
tabel suksesor, lalu pilih salah satu: (a) isi 26 baris `ganti_kode` sebagai metadata tanpa
mengubah master, atau (b) secara eksplisit batasi D1 ke ganti-nama dan buka item terpisah untuk
rekodifikasi Papua. **Master tidak boleh diubah tanpa persetujuan manusia.**

### 1.4 Verdict D1 — **WARNING**

Substansi usulan benar (master v1 dipakai, tidak ada kode baru, wilayah unresolved tetap
unresolved). Yang belum terpenuhi: **bukti cakupan kode** untuk Pasangkayu dan Kepulauan Tanimbar
tidak ada, dan cakupan tabel suksesor (3 baris) lebih sempit daripada bukti yang tersedia
(29 baris: 3 ganti-nama + 26 ganti-kode).

---

## 2. Audit B — Rekonsiliasi 21, 36, 72 (rekalkulasi independen)

### 2.1 Hasil rekalkulasi

| Sumber | Baris | Temuan |
|---|---|---|
| `data/processed/sp2026_backlog_{kabkota,provinsi}.csv` | 1.106 baris sumber (553 kab/kota × 2 tipe + 39 provinsi × 2 tipe = 1.106) → 4.424 sel | **21** baris dengan ≥1 sel kosong: 15 tanpa nilai (4 sel) + 6 parsial (2 sel) = **72** sel kosong. Semua `backlog_1`, semua level kab/kota. `backlog_2` = 0, provinsi = 0 |
| Delta Silver `bps/fact_housing_backlog` | 2.212 baris | **36** baris dengan nilai NULL: 18 (2025) + 18 (2026), semua `backlog_1`, semua level `regency`, `qc_flag='source_value_missing'`, 21 wilayah distinct |
| `data/audit/backlog_reconciliation.csv` | 2.224 baris (union before/after) | `TIDAK_BERUBAH` 2.170, **`TIDAK_BERUBAH_MISSING` 36**, `HILANG` 12 (sisi before), `BARIS_BARU` 6 (sisi after) |

### 2.2 Distribusi aktual

**Per `backlog_type`:** baris sumber dengan celah nilai 21/21 = `backlog_1` (0 di `backlog_2`);
baris fact NULL 36/36 = `backlog_1`.

**Per tahun:** 2025 → 18 baris NULL; 2026 → 18 baris NULL. Per tahun hanya 15 wilayah yang
"tanpa nilai" (2 kolom NULL) + 3 wilayah parsial yang kosong di tahun itu.

**Per kolom (`value_pct` dan `households_thousand`)** — ini pemeriksaan yang diminta secara
eksplisit, dan **bukan** perkalian 36 × 2:

| Uji | Hasil |
|---|---|
| Baris fact dengan **kedua** kolom NULL | **36** |
| Baris fact dengan **tepat satu** kolom NULL | **0** |
| Total sel NULL | 72 = 36 + 36 (dihitung dari `isna()` per kolom, bukan dari 36 × 2) |
| Sel NULL pada baris terdampak | `value_pct` 0 non-NULL, `households_thousand` 0 non-NULL |
| Status per kolom | `missing_source_na` 27 + `missing_source_dash` 9 (identik untuk kedua kolom) |

**Per wilayah (21):** tanpa nilai (4 sel kosong) — Deiyai, Dogiyai, Gianyar, Intan Jaya, Kolaka
Timur, Konawe Utara, Lanny Jaya, Maybrat, Nduga, Paniai, Puncak, Puncak Jaya, Tolikara, Yalimo,
Mamberamo Tengah. Parsial (2 sel kosong) — Bojonegoro, Kapuas Hulu, Konawe Kepulauan, Malaka,
Pegunungan Arfak, Pegunungan Bintang.

**Per sumber notasi (level sel):** `missing_source_na` 54, `missing_source_dash` 18,
`missing_source_ellipsis` 0, `missing_source_empty` 0, `approx_zero_source` 0.

### 2.3 Bukti identitas 21 → 36

Ekspansi dihitung ulang dari status per sel sumber (bukan diasumsikan):

```
21 baris wilayah sumber × 2 tahun = 42 baris fact kandidat
  15 baris tanpa nilai  → 2 tahun kosong  → 30 baris fact NULL
   6 baris parsial      → 1 tahun kosong  →  6 baris fact NULL
 Total 30 + 6 = 36 baris fact NULL   (cocok dengan hitungan Silver: 36)
```

Pemeriksaan tambahan: **tidak ada** baris fact dengan tepat satu kolom NULL (`baris_dengan_1_kolom_null_per_tahun` = 0), sehingga "72 = 36 × 2" memang benar, **terbukti** dari data, bukan asumsi.

### 2.4 Sumber ketidaksesuaian angka 21 vs 36 (dan 48 vs 36)

Angka-angka ini tidak bertentangan — berbeda level dan berbeda satuan:

| Angka | Level | Arti |
|---|---|---|
| 21 | baris **sumber** (tabel ekstraksi PDF; 1 baris = 1 wilayah × 1 tipe, 4 sel) | wilayah sumber yang punya celah nilai |
| 72 | **sel** sumber | sel kosong (15×4 + 6×2) |
| 36 | baris **fact Silver** (wilayah × tahun × tipe) | baris yang terekspansi dari 21 baris sumber |
| 48 | baris **file rekonsiliasi** | 36 `TIDAK_BERUBAH_MISSING` + 12 `HILANG` (baris sisi *before* yang dihapus, tidak ada di Silver v3) |
| 2.224 | baris **file rekonsiliasi** | union before ∪ after (2.212 Silver + 12 before-only) |

### 2.5 Verdict B — **PASS**

Angka 21 / 36 / 72 konsisten, terhitung independen dari tiga sumber, dan levelnya sekarang
tereksplisit di dokumen. Tidak ada data yang diubah. Satu catatan tambahan: file rekonsiliasi
memiliki level sendiri (union before/after = 2.224 baris) sehingga angka "48 baris missing" yang
muncul dari file itu bukan angka Silver — perlu disebut eksplisit bila dikutip.

---

## 3. Audit D3 — Kontrak Supply

### 3.1 Verifikasi angka

| Klaim | Hasil audit | Sumber |
|---|---|---|
| `fact_supply_project_latest` 34.470 baris | **BENAR** | Silver `bp_tapera/fact_supply_project_latest` |
| 33.870 "proyek distinct" | **PERLU KOREKSI** — 33.870 adalah jumlah **nama** `peranium` distinct (`perumahan`, nunique = 33.870), bukan jumlah proyek pada grain baris. Grain baris Silver = kunci `(perumahan, developers, tipe_rumah)` yang **unik 34.470 dari 34.470** | Silver, kolom `perumahan` |
| 436 "grup proyek dobel" | **BENAR** — 436 nama `perumahan` punya >1 baris (distribusi: 1 baris 33.434 nama, 2 baris 334, 3 baris 66, 4 baris 19, 5 baris 10, 6 baris 5, 7 baris 2) | Silver |
| `duplicate_grain_flag` Silver | `True` pada **4 baris** di tabel latest, **79 baris** di tabel event → 435 grup dobel lain **tidak** ditandai Silver | Silver |

### 3.2 Grain dan "satu proyek punya lebih dari satu catatan"

- **Tabel latest** (`fact_supply_project_latest`): 1 baris per kombinasi
  `(perumahan, pengembang, tipe_rumah)` — 34.470 baris, kunci unik 100%, tanpa duplikat baris.
- **Tabel event** (`fact_supply_event`): 274.825 baris; per kombinasi proyek **1–62** catatan
  bulanan (median 6). Jadi satu proyek memang punya banyak catatan; tabel latest menyimpan
  **satu** (yang terakhir) per kombinasi.
- Konsekuensi: hitungan "jumlah proyek" hanya boleh menyebut **33.870 nama** atau
  **34.470 kombinasi**, tidak "33.870 proyek" tanpa keterangan.

### 3.3 Semantik latest state dan `updatedAt`

| Aspek | Bukti Silver | Konsekuensi |
|---|---|---|
| `data_nature` | `latest_recorded_state` (1 nilai, semua baris) | tabel = status terakhir per proyek, bukan inventaris |
| `metric_class` | `administrative_status_record` | status administratif, bukan unit fisik terukur |
| `note` | "Status terakhir yang tercatat per proyek; bukan stok historis dan bukan snapshot resmi." | |
| `metric_class_note` | "Status terakhir yang tercatat per proyek (state recorded), bukan stok aktual; nilai berubah mengikuti pembaruan sumber." | nilai berubah saat sumber diperbarui |
| `state_as_of` | = `bulan` pada **100%** baris; 78 nilai bulanan 2020-06 … 2026-11 | **kohort pembaruan terakhir**, bukan sumbu waktu |
| `is_stock_snapshot` | `False` pada 34.470 baris | tegas bukan snapshot stok |
| `bulan_source_date` | ada (78 nilai) | sumber mentah tanggal parsing |

**Mengapa latest state tidak boleh disebut "stok tersedia":**

1. Isinya adalah penghitung administratif kumulatif per proyek (subsidi kavling/pembangunan/
   dibooking/ready/terjual, dan turunan Komersil), bukan unit yang masih berdiri pada satu tanggal.
2. Setiap proyek punya `state_as_of` berbeda (2020-06 … 2026-11) → baris-baris ini **tidak sepadan
   waktu**; menggabungkannya sebagai "stok per periode" menggabungkan kohort berbeda.
3. Menjumlahkan event = menjumlahkan rekaman administratif berulang: `Σ event_*` = 3.390.013 adalah
   jumlah rekaman, bukan unit. Satu proyek bisa tercatat 62 kali.
4. Sumbernya adalah "status administrative record" per APP (BP Tapera SUP-001), tanpa snapshot waktu
   inventaris → tidak ada basis untuk menyatakan "sisa unit".

### 3.4 Temuan tambahan (perbaikan faktual yang perlu masuk)

1. **`metric_basis` dan `state_year` tidak ada di Silver tabel proyek.** Silver punya `metric_basis`
   hanya di 5 tabel **agregat** (`fact_supply_province_latest_state`, `..._regency_latest_state`,
   `..._developer_latest_state`, `..._province_monthly_events`, `..._type_monthly_events`).
   `fact_supply_project_latest` dan `fact_supply_event` **tidak** punya keduanya. Maka untuk
   `gold_supply_project_latest` keduanya harus **diturunkan di Gold**:
   `metric_basis` = konstanta, `state_year` = `year(state_as_of)`.
2. **Kosakata `metric_basis` berbeda.** Silver memakai `'latest_recorded_state'` (dan
   `'event_sum_not_stock'`); usulan Gold memakai `'latest_recorded_state_not_stock'`. Dua
   kosakata untuk satu konsep → harus diputuskan manusia: samakan ke nilai Silver, atau deliberate
   distinction dan dicatat di kamus data.
3. **`event_id` tidak unik di tabel event.** 274.825 baris → **274.822** `event_id` distinct.
   Tiga `event_id` dobel (6 baris):
   `HERLITA RESIDENCE|PT MEGA JAYA CONSTRUKSI|tapak|2024-05` (2 baris, identik),
   `Perumahan Griya Nagita|PT JOYO MULYO PROPERTI|tapak|2025-09` (2 baris, `regency_code` 3325 vs
   3326), `VILLA TAMARA|PT BATISTUTA JAYA PROPERTY|tapak|2022-02` (2 baris).
   Klaim lama "event_id cocok 274.825/274.825" (D-1, `gold_data_contracts.md` §F, `gold_layer_design.md`
   §3.6) **harus dikoreksi**: yang cocok 274.825/274.825 adalah **baris**, bukan `event_id` unik.
   Dampak: `event_id` tidak boleh dipakai sebagai PK tabel event tanpa suffix tambahan.

### 3.5 Verdict D3 — **WARNING**

Arah keputusan benar (grain proyek, latest ≠ stok, event ≠ stok, SUP-002/003 terpisah). Yang perlu
direksi: (a) definisi "jumlah proyek" yang presisi, (b) `metric_basis`/`state_year` sebagai kolom
turunan Gold — bukan kolom Silver, (c) kosakata `metric_basis`, (d) `event_id` tidak unik.
SUP-002/SUP-003 tetap **OPEN** (tidak ada di Silver, snapshot tanpa tanggal).

---

## 4. Audit D4 — Anomali BI Samarinda

### 4.1 Metode

Pertumbuhan dipublikasikan BI dibandingkan dengan pertumbuhan yang dihitung ulang dari
`fact_price_index` (indeks 2018=100, dicocokkan per `vintage` + `area` + `building_type`):

- `qoq`: basis = triwulan sebelumnya (Q1 → Q4 tahun sebelumnya).
- `yoy`: basis = triwulan sama tahun sebelumnya.

Dari 4.864 baris pertumbuhan, **4.104** punya pasangan indeks yang bisa dibandingkan (760 baris
tidak punya basis, terutama 2021–2022Q1). Ambang anomali: `|publikasi − rekomputasi| > 0,05 pp`.

### 4.2 Hasil

**Hanya 16 sel dari 4.104 yang melewati ambang — semuanya Samarinda, tidak ada area lain:**

| vintage | growth_type | periode | building_type | publikasi | rekomputasi | selisih (pp) |
|---|---|---|---|---|---|---|
| 2025Q3 | qoq | **2022Q3** | BESAR | −0,478519 | −0,705996 | +0,227477 |
| 2025Q3 | qoq | 2022Q3 | KECIL | 1,168534 | 1,085495 | +0,083039 |
| 2025Q3 | qoq | 2022Q3 | MENENGAH | 0,672003 | 0,332136 | +0,339867 |
| 2025Q3 | qoq | 2022Q3 | TOTAL | 0,273399 | 0,029073 | +0,244325 |
| 2026Q3 | qoq | 2022Q3 | BESAR | −0,480000 | −0,699301 | +0,219301 |
| 2026Q3 | qoq | 2022Q3 | KECIL | 1,170000 | 1,087695 | +0,082305 |
| 2026Q3 | qoq | 2022Q3 | MENENGAH | 0,670000 | 0,334021 | +0,335979 |
| 2026Q3 | qoq | 2022Q3 | TOTAL | 0,270000 | 0,028506 | +0,241494 |
| 2025Q3 | yoy | **2023Q2** | BESAR | −0,478519 | −0,705996 | +0,227477 |
| 2025Q3 | yoy | 2023Q2 | KECIL | 3,362773 | 3,277933 | +0,084840 |
| 2025Q3 | yoy | 2023Q2 | MENENGAH | 1,915337 | 1,571273 | +0,344064 |
| 2025Q3 | yoy | 2023Q2 | TOTAL | 1,183162 | 0,936620 | +0,246542 |
| 2026Q3 | yoy | 2023Q2 | BESAR | −0,480000 | −0,699301 | +0,219301 |
| 2026Q3 | yoy | 2023Q2 | KECIL | 3,360000 | 3,272798 | +0,087202 |
| 2026Q3 | yoy | 2023Q2 | MENENGAH | 1,920000 | 1,571864 | +0,348136 |
| 2026Q3 | yoy | 2023Q2 | TOTAL | 1,180000 | 0,931205 | +0,248795 |

Rentang selisih: **0,0823 – 0,3481 pp**.

**Kendal (area lain):** untuk `qoq 2022Q3` — 8 dari 152 sel melewati ambang, semuanya Samarinda;
median `|diff|` seluruh area = 0,0000. Untuk `yoy 2023Q2` — 8 dari 152, semuanya Samarinda; median
0,0003. Tidak ada area selain Samarinda yang memiliki sel anomali.

### 4.3 Akar masalah (terverifikasi dari sumber)

`data/raw/bank_indonesia/bi_shpr_metadata_2022.pdf` §5.4 (Konsistensi):

> "Mulai triwulan III-2022, IHPR Primer diolah menggunakan tahun dasar 2018=100, sedangkan IHPR
> Primer periode sebelumnya tahun dasarnya adalah 2002=100 dengan perbedaan metode penghitungan
> bobot kota untuk perhitungan indeks komposit nasional."

Fakta pendukung:

- Silver `fact_price_index` menyimpan `base_year = 2018` untuk **seluruh** 2.680 baris → triwulan
  pra-2022Q3 (yang aslinya 2002=100) diskalakan ulang saatSilver dibangun; penjadwalan ulang ini
  tidak konsisten untuk Samarinda (kelasdasar 2022Q2 pada tabel indeks).
- Setiap jendela pertumbuhan yang menyentuh triwulan pra-rebase **2022Q2** untuk Samarinda tidak
  cocok: `qoq 2022Q3` (2022Q3 vs 2022Q2) dan `yoy 2023Q2` (2023Q2 vs 2022Q2).
- Nilai `yoy 2023Q2` yang dipublikasikan **bernilai identik** dengan `qoq 2022Q3`
  (mis. BESAR −0,478519 pada kedua seri) → seri `yoy` BI untuk baris-baris ini tampaknya memakai
  basis 2022Q2 (yaitu perhitungan 2022Q3 atas 2022Q2), bukan basis 2022Q2 → 2023Q2. Ini
 **.

### 4.4 Verifikasi penanganan D4 terhadap data

| Aspek | Hasil | Bukti |
|---|---|---|
| Nilai asli tetap tersimpan | **PASS** — 16 baris masih menyimpan nilai publikasi BI apa adanya; tidak ada rescale/imputasi/hapus | Silver `fact_price_growth` `growth_value_pct` |
| Anomaly flag konsisten | **PASS dengan catatan** — Silver **tidak** punya kolom `anomaly_flag`/`is_forecasting_eligible` (kolom ituGold-level, konsisten dengan Silver read-only). `qc_flag` Silver pada 16 baris masih `'ok'` → flag harus dipasang saat Gold dibangun | Silver `fact_price_growth` (kolom: tidak ada `anomaly*`/`forecast*`) |
| Forecasting eligibility false | **WARNING** — usulan D4 hanya menflag 8 sel; berdasarkan hitungan independen, **16 baris** yang anomal (8 `qoq 2022Q3` + 8 `yoy 2023Q2`). Jika disetujui apa adanya, 8 baris anomali (`yoy 2023Q2`) tetap masuk fitur forecasting | Tabel §4.2 |
| Tidak ada penghapusan/ubah nilai sumber | **PASS** — tidak ada baris hilang di tabel pertumbuhan; jumlah baris tetap 4.864 | Silver |

### 4.5 Verdict D4 — **ERROR (cakupan sel)**

Substansi usulan (pertahankan nilai asli, flag, exclude dari forecasting) benar dan
terbukti. Yang salah adalah **cakupan selnya**: 8 baris seharusnya **16 baris**, dan 8 di antaranya
berada pada periode berbeda (`yoy 2023Q2`), bukan semuanya `2022Q3`. selain itu rentang selisih
dalam dokumen (0,082–0,340) berasal dari subset `qoq 2022Q3` saja; rentang sebenarnya untuk
16 baris adalah **0,0823–0,3481 pp**.

---

## 5. Dampak bila keputusan disetujui apa adanya

| Keputusan | Dampak |
|---|---|
| **D1** disetujui apa adanya | `dim_wilayah_successor` berisi 3 baris; 26 perubahan kode Papua tidak terlacak. Tidak merusak data (Silver se-vintage master), tetapi tabel suksesor memberi kesan tuntas padahal tidak → keputusan lanjutan (rebuild Silver dari BPS terbaru) bisa memecah kode Papua tanpa peringatan |
| **D2** disetujui apa adanya | Tidak ada dampak data. Risiko hanya interpretasi: bila `coverage_note` menyebut "21 baris" tanpa menyebut 36 baris fact NULL, dashboard bisa menampilkan 514/514 seolah penuh. Butuh 1 kalimat tambahan pada `coverage_note` |
| **D3** disetujui apa adanya | Tabel Gold akan membawa "33.870 proyek" yang sebenarnya = jumlah nama, dan `event_id` akan dipakai sebagai PK event padahal tidak unik → risk join duplikat (6 baris) dan angka proyek yang salah tafsir. Butuh 2 definisi eksplisit sebelum tabel dibuat |
| **D4** disetujui apa adanya | 8 baris anomali `yoy 2023Q2` Samarinda tidak ber-flag dan tidak dikecualikan → model/deret waktu akan mengolah pertumbuhan yang berbeda basis tanpa penanda. Nilai sumber tetap utuh, jadi dampak terbatas pada kualitas fitur, bukan pada kebenaran data sumber |

---

## 6. Rekomendasi final

| ID | Rekomendasi | Status keputusan setelah revisi |
|---|---|---|
| **D1** | Setujui dengan revisi: (1) tetapkan 2 mapping Pasangkayu/Tanimbar sebagai **kandidat** dengan `join_eligible=false` — jangan pertahankan sebagai mapping; (2) `Toba` = baris metadata (tanpa join); (3) tambahkan kolom `jenis_perubahan` dan **pilihkan**: 26 baris `ganti_kode` atau batasan eksplisit D1 ke ganti-nama + item terbuka baru | tetap **PROPOSED** |
| **D2** | Setujui apa adanya + 1 penyempurnaan: `coverage_note` wajib menyebut **21 baris wilayah sumber → 36 baris fact NULL (72 sel kosong)**, dan tambahkan aturan agregasi eksplisit "NULL tidak dihitung sebagai 0; cakupan dihitung dari jumlah baris, bukan dari jumlah nilai" | tetap **PROPOSED** |
| **D3** | Setujui dengan revisi: (1) definisi jumlah proyek eksplisit (33.870 nama / 34.470 kombinasi / 436 nama multi-baris); (2) `metric_basis` + `state_year` dinyatakan **kolom turunan Gold** untuk tabel proyek; (3) putuskan kosakata `metric_basis` (Silver `'latest_recorded_state'` vs usulan `'latest_recorded_state_not_stock'`); (4) `event_id` **tidak boleh** jadi PK event (274.822 distinct / 274.825 baris) — tambahkan kunci surrogate di Gold | tetap **PROPOSED** |
| **D4** | Setujui setelah koreksi cakupan: **16 baris** = Samarinda ∧ (`qoq` ∧ `2022Q3`) ∨ (`yoy` ∧ `2023Q2`) ∧ 4 `building_type` × 2 `vintage`; flag `anomaly_flag='anomaly_rebase_2002_2018'`, `qc_flag` sama, `is_forecasting_eligible=false`; **nilai asli tetap**; tambahkan aturan "flag ditentukan oleh aturan rekomputasi (|publikasi − indeks| > 0,05 pp), bukan daftar sel manual" | tetap **PROPOSED** |
| **SUP-002 / SUP-003** | Tetap **OPEN** — belum masuk Silver, snapshot tanpa tanggal, tidak ada basis untuk Putusan | **OPEN** |

---

## 7. Keputusan yang benar-benar siap disetujui manusia

**Siap disetujui sekarang (bukti cukup, dampak terukur):**

1. **D2** — bentuk kontrak backlog (`backlog_type`, `coverage_denominator`, `coverage_note`,
   NULL + status, tanpa ever-0), dengan penyempurnatan kalimat `coverage_note` (§6).
2. **D1** — *prinsip*-nya: master v1 tetap dipakai, tidak ada kode wilayah baru, wilayah unresolved
   tetap unresolved (`join_eligible=false`). Yang belum siap adalah isi tabel suksesor (butuh
   keputusan `jenis_perubahan` untuk 26 kasus ganti-kode Papua).

**Siap setelah revisi di atas (revisi kecil, sudah dihitung):**

3. **D3** — setelah 4 koreksi definisi (§6).
4. **D4** — setelah koreksi cakupan 8 → 16 baris (§6).

**Belum siap:**

5. **SUP-002 / SUP-003** — **OPEN**, bukti belum memadai.
6. **Item terbuka lain** yang tetap terbuka: D-3 (kode kecamatan, `district_code` NULL 100%),
   D-6/D-7 (bentuk backlog & 28 kab/kota tanpa backlog), D-11 (`carried_forward` BI), D-12
   (definisi "kabupaten/kota"), D-13 (garis waktu dashboard), D-14 (cakupan tabel event),
   upgrade `dim_regency` in-place vs `dim_regency_v2`, nama `is_source_value_missing` vs
   `value_is_missing`, ambang `is_stale`.

---

## 8. Koreksi faktual yang diterapkan ke dokumen desain

Semua koreksi **faktual** (angka/kolom/semantik), **tanpa** mengubah status keputusan. Detail dan
lokasi file ada di §9 laporan ini; ringkas:

| Dokumen | Koreksi |
|---|---|
| `docs/gold_decision_freeze.md` | D4: 8 sel → 16 baris + periode `yoy 2023Q2`; D3: definisi jumlah proyek + `metric_basis`/`state_year` turunan; D1: catatan cakupan kode |
| `docs/gold_open_decisions.md` | §4 (D4) dan §0.1/§9: 16 baris, rentang 0,0823–0,3481 pp; D3 & D1 disesuaikan |
| `docs/gold_layer_design.md` | §0b, §3.x, §5, §10: angka anomali, definisi proyek, `metric_basis` |
| `docs/gold_data_contracts.md` | §F (anomali + supply): tabel anomali 16 baris, `event_id` non-unik, `metric_basis`/`state_year` |
| `docs/gold_join_matrix.md` | J-17 + daftar larangan: cakupan anomali 16 baris |
| `docs/gold_quality_rules.md` | V-09/V-67 + aturan event_id unik |
| `docs/gold_implementation_plan.md` | T-PG-05/T-PG-06, R-30, T-SPL-*, T-SE-* (event_id), kolom Gold baru |
| `docs/gold_dashboard_mapping.md` | catatan anomali 16 baris |

---

## 9. Lampiran — berkas bukti

| Berkas | Isi |
|---|---|
| `scripts/gold_pre_freeze_audit.py` | Skrip audit read-only (replikasi B1–B4, D3, D4) |
| `data/audit/gold_pre_freeze_audit/audit_evidence.json` | Angka hasil rekalkulasi (per bagian) |
| `data/audit/gold_pre_freeze_audit/bi_growth_recomputed.csv` | 4.104 baris: nilai publikasi vs rekomputasi indeks (dasar anomali D4) |
| `data/audit/gold_design/silver_schema_freeze.json` | Inventaris skema Silver v3 (pemeriksaan nama kolom) |
| `data/raw/bank_indonesia/bi_shpr_metadata_2022.pdf` §5.4 | Sumber resmi akar masalah basis 2002=100 → 2018=100 |
