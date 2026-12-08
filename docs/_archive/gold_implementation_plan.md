# Rencana Implementasi Gold Layer — Indonesia Housing Market Intelligence Platform

Tanggal: **2026-11-18**
Tahap: *Gold Decision Freeze Preparation* → **Gold Implementation Planning**

Status dokumen: **DESIGN ONLY.** **Belum ada satu pun tabel Gold yang dibuat.**
Dokumen ini adalah rencana eksekusi yang dapat dijalankan setelah manusia menyetujui D1–D4.

---

## 1. Status & cara pakai

### 1.1 Legenda status

| Status | Arti |
|---|---|
| **APPROVED** | Bukti memadai **dan** sudah disetujui manusia. |
| **PROPOSED** | Rekomendasi berbasis bukti, diajukan sebagai usulan; **belum** disetujui manusia. |
| **OPEN** | Bukti belum cukup untuk memutuskan. |

### 1.2 Status keputusan saat dokumen ini ditulis

| ID | Keputusan | Status | Sumber |
|---|---|---|---|
| D1 | Master wilayah (Pasangkayu, Kepulauan Tanimbar) | **APPROVED** (2026-12-07) | `docs/gold_open_decisions.md` §1; `docs/gold_open_decisions.md` §2 |
| D2 | Bentuk tabel backlog | **APPROVED** (2026-12-07) | `docs/gold_open_decisions.md` §2; `docs/gold_open_decisions.md` §3 |
| D3 | Grain `gold_supply_*_latest` (SUP-001) | **APPROVED** (2026-12-07) | `docs/gold_open_decisions.md` §3; `docs/gold_open_decisions.md` §4 |
| D3b | Integrasi SUP-002 / SUP-003 | **OPEN** | `docs/gold_open_decisions.md` §3.5, §5 BARU-4 |
| D4 | Anomali Samarinda 2022Q3 (16 baris: 8 `qoq` 2022Q3 + 8 `yoy` 2023Q2) | **APPROVED** (2026-12-07) | `docs/gold_open_decisions.md` §4; `docs/gold_open_decisions.md` §5 |
| D1-e | 26 entri Papua ganti kode antar-vintage → metadata `ganti_kode`, `join_eligible=false` | **APPROVED** (2026-12-07) | `docs/gold_human_decision_review.md` §1.3 |
| D3-f | Ordinal baris sumber untuk surrogate key event (boleh/tidak Gold baca-ulang raw saat build) | **APPROVED** (2026-12-07) — **tidak** baca ulang raw | `docs/gold_human_decision_review.md` §3.3 |
| D3-g | Kosakata `metric_basis` final (normalisasi Gold vs literal Silver) | **APPROVED** (2026-12-07) — normalisasi Gold | `docs/gold_human_decision_review.md` §3.5 |
| D4b | Ambang validator BI per-vintage (0,02 → 0,05 pp untuk vintage 2026Q3) | **APPROVED** (2026-12-07) | `docs/gold_open_decisions.md` §4.5 |
| D-1 | Kolom `bulan`/`state_as_of` korup → Silver v2 sudah menyimpan teks `YYYY-MM` | **APPROVED** | `docs/gold_open_decisions.md` §6 |
| D-2 | 3 label pecahan BI digabung jadi 1 seri `GABUNGAN 18 KOTA` | **APPROVED** | `docs/gold_open_decisions.md` §6 |
| D-3 | Kode kecamatan | **OPEN** | `docs/gold_open_decisions.md` §6 |
| D-4 | `GABUNGAN 18 KOTA` → `geography_code=NULL`, `aggregate_group=true` | **APPROVED** | `docs/gold_open_decisions.md` §6 |
| D-5 | `NASIONAL` → `geography_code='99'` | **APPROVED** | `docs/gold_open_decisions.md` §6 |
| D-6 | Cakupan backlog (satu tabel + `backlog_type` + kolom cakupan) | **APPROVED** (2026-12-07) | `docs/gold_open_decisions.md` §6 |
| D-7 | 28 kab/kota tanpa backlog (label terpotong) tetap karantina; publikasikan 514/514 | **APPROVED** (2026-12-07) | `docs/gold_open_decisions.md` §6 |
| D-8 | Label `Kab. X NA NA` sudah diperbaiki di Silver v3 | **APPROVED** | `docs/gold_open_decisions.md` §6 |
| D-9 | Normalisasi nama Silver | **APPROVED** untuk tabel BPS | `docs/gold_open_decisions.md` §6 |
| D-10 | BPS IHPP tidak masuk Silver/Gold v1 | **APPROVED** (2026-11-17) | `docs/gold_open_decisions.md` §6 |
| D-11 | `carried_forward` BI: pertahankan nilai + `qc_flag` | **APPROVED** (2026-12-07) | `docs/gold_open_decisions.md` §6 |
| D-12 | Definisi "kabupaten/kota" memakai `dim_regency` | **APPROVED** (2026-12-07) | `docs/gold_open_decisions.md` §6 |
| D-13 | Garis waktu dashboard memakai `vintage` sebagai filter eksplisit | **APPROVED** (2026-12-07) | `docs/gold_open_decisions.md` §6 |
| D-14 | Cakupan `gold_supply_project_event`: tabel event penuh + tabel bulanan | **PROPOSED** (tetap) | `docs/gold_open_decisions.md` §6 |
| — | `dim_wilayah_successor` sebagai tabel metadata baru | **APPROVED** (2026-12-07) | `docs/gold_open_decisions.md` §6 |

### 1.3 Aturan mulai

> **Gate implementasi bersifat per fase.**
>
> - **Fase 1 — dimensi** (`dim_geo`, `dim_wilayah_successor`, `dim_period`): boleh dimulai
>   setelah **manusia menyetujui D1 (butir P1–P4)**, blocker readiness Phase 0 yang relevan
>   untuk Fase 1 selesai, dan kontrak dimensi sudah cukup jelas untuk diimplementasikan tanpa
>   menebak aturan.
> - **Fase 2 — harga** (`gold_price_index`, `gold_price_growth`): boleh dimulai setelah
>   **D1** disetujui (dimensi) dan **D4** disetujui (flag anomali pertumbuhan).
> - **Fase 3 — backlog & kondisi** (`gold_housing_backlog`, `gold_housing_condition`,
>   `gold_socioeconomic`): boleh dimulai setelah **D1** disetujui (dimensi) dan **D2**
>   disetujui (bentuk tabel backlog).
> - **Fase 4 — supply Tapera** (tabel `gold_supply_*`): boleh dimulai setelah **D1** disetujui
>   (dimensi) dan **D3** disetujui (grain & kunci supply, termasuk D3-f/D3-g untuk tabel event).
>
> **D2, D3, dan D4 bukan syarat Phase 1** — keputusan tersebut baru dipakai pada fase
> masing-masing. **Status 2026-12-07:** D1–D4 (beserta D1-e, D1-f, D3-f, D3-g, D4b) sudah
> **APPROVED** oleh manusia, sehingga seluruh fase boleh dijalankan. Gold dibangun 10 tabel
> Parquet (49.394 baris); validator 132 PASS / 0 WARNING / 0 FAIL.

### 1.4 Keputusan yang memblokir implementasi

| Blokir | Keputusan | Fase yang tertahan | Yang tertahan |
|---|---|---|---|
| YA | **D1** master wilayah + `dim_wilayah_successor` | **Fase 1** (dan lanjutan semua fase, karena dipakai dimensi) | Kontrak `dim_geo`, `dim_wilayah_successor`, `gold_housing_backlog`, `gold_geography_exceptions`. 8 baris backlog tanpa kode untuk 2 wilayah (Pasangkayu, Kepulauan Tanimbar). |
| YA | **D2** bentuk tabel backlog | **Fase 3** | Kontrak `gold_housing_backlog` (`backlog_type`, `coverage_denominator`, `coverage_note`, perlakuan 21 baris wilayah tanpa nilai sumber). |
| YA | **D3** grain `gold_supply_*_latest` | **Fase 4** | Kontrak `gold_supply_project_latest` dan seluruh tabel supply turunan. |
| YA | **D4** anomali Samarinda 2022Q3 | **Fase 2** | Kontrak `gold_price_growth` (4 kolom QC/anomali) dan aturan kualitas forecasting. |
| TIDAK (opsional) | D3b SUP-002/SUP-003, D4b ambang validator, D-3 kode kecamatan, D-6/D-7/D-11/D-12/D-13/D-14 | tidak memblokir fase mana pun | tidak memengaruhi build inti; hanya memengaruhi pelaporan dan derivasi turunan. |

> Catatan: D-6, D-7, D-11–D-13 sudah **APPROVED** (2026-12-07). **D-14 tetap PROPOSED** —
tabel event penuh di luar target Gold v1; yang dipakai `gold_supply_project_latest` (34.470 baris).

---

## 2. Daftar tabel Gold

Status tabel di bawah: **APPROVED (2026-12-07)** untuk 10 tabel yang sudah dibangun; **PROPOSED**
untuk 5 tabel supply turunan di luar target Gold v1 (`gold_supply_project_event`,
`gold_supply_province_monthly`, `gold_supply_province_latest`, `gold_supply_regency_latest`,
`gold_supply_developer_latest`).

| Nama tabel Gold | Tujuan (1 kalimat) | Status | Sumber Silver |
|---|---|---|---|
| `gold_price_index` | Indeks harga properti primer BI (IHPR Primer) per seri area, tipe bangunan, triwulan, dan vintage. | **APPROVED** (2026-12-07) | `bank_indonesia/fact_price_index` (2.680) |
| `gold_price_growth` | Pertumbuhan indeks SHPR (qoq/yoy) per area, tipe bangunan, triwulan, vintage, dengan 16 baris anomali Samarinda ber-flag. | **APPROVED** (2026-12-07) | `bank_indonesia/fact_price_growth` (4.864) |
| `gold_housing_backlog` | Backlog perumahan (Backlog 1 & 2) per wilayah, tipe backlog, dan tahun observasi, dengan status nilai sumber dan cakupan eksplisit. | **APPROVED** (2026-12-07) | `bps/fact_housing_backlog` (2.212) |
| `gold_housing_condition` | Indikator kondisi perumahan (hunian layak, luas lantai, kepemilikan, sanitasi, air minum) per wilayah, indikator, dan tahun. | **APPROVED** (2026-12-07) | `bps/fact_housing_condition` (1.148) |
| `gold_socioeconomic` | Konteks daya beli dan status kepemilikan per wilayah, indikator, subkategori, dan tahun observasi. | **APPROVED** (2026-12-07) | `bps/fact_socioeconomic` (623) |
| `gold_supply_project_event` | Catatan status administratif Tapera per proyek per bulan (event), tanpainterpretasi sebagai stok. | PROPOSED | `bp_tapera/fact_supply_event` (274.825) |
| `gold_supply_project_latest` | Status **terakhir yang tercatat** per proyek Tapera, dengan penanda kedalaman data (age/staleness). | **APPROVED** (2026-12-07) | `bp_tapera/fact_supply_project_latest` (34.470) |
| `gold_supply_province_monthly` | Rekap **jumlah rekaman** event Tapera per provinsi × bulan × tipe rumah. | PROPOSED | `bp_tapera/fact_supply_province_monthly_events` (3.238) |
| `gold_supply_province_latest` | Status terakhir yang tercatat per provinsi × tipe rumah × tahun pembaruan. | PROPOSED | `bp_tapera/fact_supply_province_latest_state` (287) |
| `gold_supply_regency_latest` | Status terakhir yang tercatat per kabupaten × tipe rumah × tahun pembaruan. | PROPOSED | `bp_tapera/fact_supply_regency_latest_state` (2.014) |
| `gold_supply_developer_latest` | Status terakhir yang tercatat per pengembang × provinsi × tipe rumah. | PROPOSED | `bp_tapera/fact_supply_developer_latest_state` (15.096) |
| `gold_geography_exceptions` | Karantina seluruh baris Silver yang gagal dipetakan atau punya karakter khusus, agar tidak ada data hilang diam-diam. | **APPROVED** (2026-12-07) | Semua fact Silver (8 tabel fact) |
| `dim_geo` | Dimensi geografi konform: level, kode, nama, status validasi, kelayakan join. | **APPROVED** (2026-12-07) | `dimensions/dim_geography` (3.235) + `dim_province` (38) + `dim_regency` (514) + `dim_district` (2.682) |
| `dim_wilayah_successor` | Metadata (bukan fact) relasi perubahan nama wilayah berbasis nama, tanpa kode wilayah baru. | **APPROVED** (2026-12-07) | **Tidak ada tabel Silver** — diturunkan dari bukti D1 (`docs/gold_open_decisions.md` §1.4). Audit 2026-11-18: cakupan 3 baris **hanya ganti-nama**; 26 entri Papua dengan kode berubah antar-vintage masuk sebagai `ganti_kode` → item **D1-e** (disetujui 2026-12-07) (`docs/gold_pre_freeze_audit.md` §1.3) |
| `dim_period` | Dimensi periode terunified: triwulan (BI), bulan (Tapera), tahunan (BPS). | **APPROVED** (2026-12-07) | `dimensions/dim_period` (35) + turunan `bulan` (Tapera) + `observation_year` (BPS) |

> Angka pada kolom "Sumber Silver" adalah jumlah baris Silver v3 dari `data/audit/gold_design/silver_schema_freeze.md` (2026-11-18).

---

## 3. Per tabel

### 3.1 `gold_price_index`

**Tujuan.** Indeks harga properti primer (IHPR Primer) Bank Indonesia sebagai seri triwulanan per wilayah, per tipe bangunan, per vintage publikasi.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `bank_indonesia/fact_price_index` — **2.680 baris** |
| Grain | `(area, building_type, period, vintage)` |
| Primary key | `price_index_key` (surrogate deterministik atas grain) + business key `(area, building_type, period, vintage)` |
| Foreign key | `dim_geo` via `geography_code` (hanya bila `is_official_code=true`); `dim_period` via `period`; `dim_property_type` via `building_type` |
| Status | APPROVED (2026-12-07) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `price_index_key` | Surrogate key deterministik atas grain | turunan | string |
| `source_row_key` | Kunci baris sumber untuk jejak audit | turunan (`area\|building_type\|period\|vintage`) | string |
| `area` | Label area sesuai sumber (bukan kode) | `area` | string |
| `area_label_variant` | Label baris sumber (varian parsing) | `area_label_variant` | string |
| `area_label_source` | Label area pada sumber | `area_label_source` | string |
| `series_type` | `national` \| `city` \| `multi_city_aggregate` | turunan dari `level` + `geography_match_status` | string |
| `geography_level` | Level wilayah Silver | `geography_level` | string |
| `geography_code` | Kode wilayah resmi; NULL = tidak ada kode resmi | `geography_code` | string |
| `geography_name` | Nama kanonik dari master | `matched_official_name` | string |
| `geography_match_status` | Status pencocokan Silver | `geography_match_status` | string |
| `is_official_code` | true bila kode ada di `dim_geography` berstatus verified | turunan | boolean |
| `join_eligible` | true hanya bila `is_official_code` | turunan | boolean |
| `building_type` | TOTAL / KECIL / MENENGAH / BESAR | `building_type` | string |
| `building_type_label` | Label tipe bangunan | `dimensions/dim_property_type.building_type_label` | string |
| `period` | Kunci triwulan `YYYYQn` | `period` | string |
| `year` | Tahun periode | `dimensions/dim_period.year` | bigint |
| `quarter` | Kuartal periode | `dimensions/dim_period.quarter` | bigint |
| `vintage` | `2025Q3` \| `2026Q3` — revisi publikasi, wajib dipertahankan | `vintage` | string |
| `index_value` | Nilai indeks (bukan rupiah, bukan harga) | `index_value` | double |
| `base_year` | Tahun dasar indeks (2018) | `base_year` | bigint |
| `index_type` | `IHPR_Primer` | `index_type` | string |
| `market_segment` | Segmen pasar | `market_segment` | string |
| `index_constructor` | Konstanta `Bank Indonesia` | turunan | string |
| `qc_flag` | Flag kualitas Silver apa adanya | `qc_flag` | string |
| `qc_note` | Catatan kualitas Silver | `qc_note` | string |
| `source_table` | Nama tabel Silver asal | turunan | string |
| `source_file` | Berkas sumber | `source_file` | string |
| `source_institution` | Institution | `source_institution` | string |
| `source_dataset` | Dataset | `source_dataset` | string |
| `retrieved_at_utc` | Waktu pengambilan | `retrieved_at_utc` | string |

**Aturan agregasi.** Tidak boleh diagregasi lintas area (indeks tidak additive). Yang boleh: `min`, `max`, `count`, `stddev`. `sum`/`avg` antar-kota **dilarang**.

**Aturan kualitas.** V-01 … V-06 (`docs/gold_quality_rules.md`); G-02, G-03, G-04, G-08, G-12, G-13; M-01, M-02, M-03, M-04.

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-PI-01 | Jumlah baris Gold = jumlah baris Silver | 2.680 = 2.680 |
| T-PI-02 | Duplikat pada business key | 0 grup |
| T-PI-03 | `index_value` NULL | 0 |
| T-PI-04 | `index_value` ≤ 0 | 0 |
| T-PI-05 | `base_year` NULL / ≠ 2018 | 0 |
| T-PI-06 | `vintage` NULL; jumlah nilai distinct | 0 NULL; 2 nilai (`2025Q3`, `2026Q3`) |
| T-PI-07 | `index_type` distinct | 1 (`IHPR_Primer`) |
| T-PI-08 | `qc_flag='carried_forward'` (laporan, tidak boleh dihapus) | 417 total (164 / 253) |
| T-PI-09 | `GABUNGAN 18 KOTA` dengan `is_official_code=false` | 128 baris |
| T-PI-10 | `geography_code` non-NULL harus ada di `dim_geo` | 0 kode asing |
| T-PI-11 | `geography_code` NULL (Silver) | 256 baris |
| T-PI-12 | Fan-out join `dim_geo` (kiri → kanan → sesudah) | 2.680 → 553 → 2.680 (selisih 0) |

---

### 3.2 `gold_price_growth`

**Tujuan.** Pertumbuhan indeks SHPR (qoq & yoy) per wilayah/tipe, dengan 16 baris anomali Samarinda (8 `qoq` 2022Q3 + 8 `yoy` 2023Q2) ditandai eksplisit dan tanpa mengubah nilai sumber.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `bank_indonesia/fact_price_growth` — **4.864 baris** |
| Grain | `(area, building_type, period, vintage, growth_type)` |
| Primary key | `price_growth_key` + business key `(area, building_type, period, vintage, growth_type)` |
| Foreign key | `dim_geo` via `geography_code` (hanya `is_official_code=true`); `dim_period` via `period`; `dim_property_type` via `building_type` |
| Status | APPROVED (2026-12-07) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `price_growth_key` | Surrogate key atas grain | turunan | string |
| `source_row_key` | Kunci baris sumber | turunan (`area\|building_type\|period\|vintage\|growth_type`) | string |
| `area` | Label area sumber | `area` | string |
| `area_label_variant` | Varian label baris sumber | `area_label_variant` | string |
| `area_label_source` | Label area sumber | `area_label_source` | string |
| `series_type` | `city` \| `multi_city_aggregate` | turunan dari `geography_level` + `geography_match_status` | string |
| `geography_level` | Level wilayah Silver | `geography_level` | string |
| `geography_code` | Kode wilayah resmi | `geography_code` | string |
| `geography_name` | Nama kanonik | `matched_official_name` | string |
| `geography_match_status` | Status pencocokan | `geography_match_status` | string |
| `is_official_code` | Kode terverifikasi | turunan | boolean |
| `join_eligible` | Layak join standar | turunan | boolean |
| `building_type` | Tipe bangunan | `building_type` | string |
| `building_type_label` | Label tipe | `dimensions/dim_property_type.building_type_label` | string |
| `period` | Triwulan | `period` | string |
| `year` / `quarter` | Tahun / kuartal | `dimensions/dim_period.year` / `.quarter` | bigint |
| `vintage` | Revisi publikasi | `vintage` | string |
| `growth_type` | `qoq` \| `yoy` | `growth_type` | string |
| `growth_value_pct` | Nilai pertumbuhan **persen** BI, apa adanya | `growth_value_pct` | double |
| `base_year` | Tahun dasar indeks | `base_year` | bigint |
| `index_constructor` | Konstanta `Bank Indonesia` | turunan | string |
| `anomaly_flag` | `none` \| `anomaly_rebase_2002_2018` (D4, nama final **APPROVED 2026-12-07**) | turunan dari (area, period, vintage, building_type) | string |
| `anomaly_detail` | Kutipan ringkas + selisih pp terhadap rekomputasi indeks | turunan dari `data/audit/silver_bi_validation.json` | string |
| `is_forecasting_eligible` | false untuk 16 baris anomali | turunan | boolean |
| `qc_flag` | Flag Silver; pada 16 baris anomali diganti `anomaly_rebase_2002_2018` | `qc_flag` | string |
| `qc_note` | Catatan Silver | `qc_note` | string |
| `source_table` | Tabel Silver asal | turunan | string |
| `source_file` | Berkas sumber | `source_file` | string |
| `source_institution` | Institution | `source_institution` | string |
| `source_dataset` | Dataset | `source_dataset` | string |
| `retrieved_at_utc` | Waktu pengambilan — **tidak ada di Silver `fact_price_growth`** | OPEN — perlu verifikasi (jangan karang) | string |

> Catatan: Silver v3 sudah menggabungkan 3 label pecahan BI menjadi 1 seri kanonik `GABUNGAN 18 KOTA` (D-2 **APPROVED**), sehingga kolom `is_excluded_aggregate_fragment` **tidak** diperlukan lagi. Kolom yang sama berlaku untuk `gold_price_index`.

**Aturan agregasi.** `sum`/`avg` lintas wilayah **dilarang**. `avg` hanya boleh antar `building_type` dalam satu area dan satu triwulan.

**Aturan kualitas.** V-07 … V-12; G-02, G-03, G-04, G-08, G-12, G-13; M-01 … M-04; M-13 (baris anomali tidak boleh dihapus).

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-PG-01 | Jumlah baris Gold = Silver | 4.864 = 4.864 |
| T-PG-02 | Duplikat pada business key | 0 grup |
| T-PG-03 | `growth_value_pct` NULL | 0 |
| T-PG-04 | `growth_type` distinct | 2 (`qoq`, `yoy`), masing-masing 2.432 baris |
| T-PG-05 | Baris dengan `anomaly_flag='anomaly_rebase_2002_2018'` | **16 baris** = `area='SAMARINDA'` ∧ (`growth_type='qoq'` ∧ `period='2022Q3'` ∨ `growth_type='yoy'` ∧ `period='2023Q2'`) ∧ 4 `building_type` × 2 `vintage` — **dihitung algoritma, bukan hardcode** (lihat T-PG-12 … T-PG-14) |
| T-PG-06 | Baris anomali SAMARINDA (`qoq` 2022Q3 + `yoy` 2023Q2) dengan `anomaly_flag='none'` | 0 |
| T-PG-07 | `is_forecasting_eligible=false` tepat pada 16 baris itu | 16 baris |
| T-PG-08 | Nilai `growth_value_pct` pada 16 baris anomali tetap sama dengan Silver (tanpa rescale/imputasi) | 0 perbedaan |
| T-PG-09 | `qc_flag='carried_forward'` dilaporkan, tidak dihapus | 184 baris |
| T-PG-10 | `geography_code` NULL (Silver) | 512 baris |
| T-PG-11 | Fan-out join `dim_geo` | 4.864 → 553 → 4.864 (selisih 0) |
| T-PG-12 | **Algoritma deteksi anomali**: rekomputasi pertumbuhan dari `fact_price_index` (`base_year=2018`) — `qoq` → basis triwulan sebelumnya (Q1 → Q4 tahun sebelumnya), `yoy` → basis triwulan sama tahun sebelumnya | 4.104 baris rekomputasi (`data/audit/gold_pre_freeze_audit/bi_growth_recomputed.csv`) |
| T-PG-13 | Ambang flag: `|published_growth_pct − recomputed_growth_pct| ≥ 0,05` poin persen | **16 baris terflag**; 0 baris lain di seluruh tabel |
| T-PG-14 | **Validator mencakup `qoq` DAN `yoy`** (Silver 2026-11-17 hanya `qoq`) | 2.432 pasangan `qoq` + 2.432 pasangan `yoy` diperiksa |
| T-PG-15 | Nilai asli dipertahankan; indeks asli dan seluruh baris SAMARINDA tidak dihapus | 0 baris hilang, 0 nilai berubah |

---

### 3.3 `gold_housing_backlog`

**Tujuan.** Backlog perumahan Indonesia (Backlog 1 dan Backlog 2) per wilayah dan tahun observasi sebagai konteks kebutuhan perumahan, dengan status nilai sumber dan cakupan yang jujur.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `bps/fact_housing_backlog` — **2.212 baris** |
| Grain | `(geography_level, geography_name, geography_name_occurrence, backlog_type, observation_year)` |
| Primary key | `backlog_key` + business key tersebut |
| Foreign key | `dim_geo` via `geography_code` (hanya `is_official_code=true`); `dim_period` **tidak** (fact annual) |
| Status | APPROVED (2026-12-07) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `backlog_key` | Surrogate key atas grain | turunan | string |
| `source_row_key` | Kunci baris sumber | turunan (`geography_name\|occurrence\|backlog_type\|observation_year`) | string |
| `geography_level` | `regency` \| `province` \| `national` | `geography_level` | string |
| `geography_code` | Kode wilayah; NULL = tanpa kode resmi | `geography_code` | string |
| `geography_name` | Nama wilayah pada sumber | `geography_name` | string |
| `geography_name_source` | Teks nama mentah dari PDF | `geography_name_source` | string |
| `geography_name_canonical` | Nama kanonik master | `matched_official_name` | string |
| `geography_match_status` | Status pencocokan Silver | `geography_match_status` | string |
| `geography_status` | `mapped_official_code` \| `unmapped_vintage_2026_renamed` \| `unmapped_truncated_source_label` (nama **APPROVED 2026-12-07**, D1) | turunan | string |
| `candidate_codes` | Kandidat kode untuk label terpotong | `candidate_codes` | string |
| `name_match_method` | `official_code` \| `unmatched` | turunan | string |
| `backlog_type` | `backlog_1` \| `backlog_2` | `backlog_type` | string |
| `backlog_type_label` | Label panjang per tipe | turunan (konstanta per `backlog_type`) | string |
| `observation_year` | Tahun observasi | `observation_year` | bigint |
| `observation_period_type` | Konstanta `annual` | turunan | string |
| `frequency` | `tahunan` | `frequency` | string |
| `backlog_pct` | Persentase backlog | `value_pct` | double |
| `backlog_households_thousand` | Ribu rumah tangga | `households_thousand` | double |
| `value_pct_status` | Status sel sumber (`value`, `missing_source_na`, `missing_source_dash`, `missing_source_ellipsis`, `missing_source_empty`, `approx_zero_source`) | `value_pct_status` | string |
| `households_thousand_status` | Status sel sumber | `households_thousand_status` | string |
| `is_source_value_missing` | true bila salah satu sel sumber berstatus missing (**nama APPROVED 2026-12-07**, D2) | turunan | boolean |
| `unit_pct` | `persen` | `unit_pct` | string |
| `unit_households` | `ribu rumah tangga` | `unit_households` | string |
| `indicator_definition` | Definisi backlog, dipecah per tipe | `indicator_definition` | string |
| `coverage_denominator` | Penyebut cakupan: 514 (kab/kota) atau 39 (baris provinsi per tipe) | turunan | bigint |
| `coverage_note` | Teks cakupan aktual; **wajib memuat kalimat persis**: "21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua kolom NULL, atau 72 sel kosong." | turunan | string |
| `is_national_aggregate` | true bila `geography_level='national'` | turunan | boolean |
| `qc_flag` | Flag Silver apa adanya | `qc_flag` | string |
| `extraction_status` | Status ekstraksi | `extraction_status` | string |
| `source_page` | Halaman PDF | `source_page` | bigint |
| `source_line` | Baris PDF | `source_line` | bigint |
| `source_text` | Teks baris PDF mentah | `source_text` | string |
| `source_table` | Tabel PDF asal | `source_table` | string |
| `source_file` | Berkas sumber | `source_file` | string |
| `source_institution` | `BPS` | `source_institution` | string |
| `source_publication` | Publikasi sumber | `source_publication` | string |
| `retrieved_at_utc` | Waktu pengambilan | `retrieved_at_utc` | string |

**Aturan agregasi.** Hanya agregasi ke atas (regency → province → national) dan **hanya dalam `backlog_type` yang sama**. `backlog_1` dan `backlog_2` **dilarang** dijumlahkan (G-15, M-10). `sum` `backlog_households_thousand` di atas level regency **dilarang** (jumlah RT ≠ jumlah backlog; bobot populasi tidak tersedia).

**Aturan kualitas.** V-13 … V-19; G-01, G-03, G-04, G-08 (berlaku pada kolom non-NULL), G-16; M-08, M-09, M-10, M-11.

**Catatan level angka (D2, revisi 2026-11-18).** Isi tabel Silver = **2.212 baris**
= (514 + 39) × 2 tipe × 2 tahun. Ledger rekonsiliasi `data/audit/backlog_reconciliation.csv` =
**2.224 baris** union before/after (2.170 `TIDAK_BERUBAH` + 36 `TIDAK_BERUBAH_MISSING` +
12 `HILANG` + 6 `BARIS_BARU`) — angka berbeda level, tidak boleh dipakai sebagai jumlah baris tabel.

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-HB-01 | Jumlah baris Gold = Silver | 2.212 = 2.212 = (514 + 39) × 2 tipe × 2 tahun |
| T-HB-02 | Duplikat pada business key | 0 grup |
| T-HB-03 | Baris `backlog_type='backlog_1'` / `'backlog_2'` | 1.106 / 1.106 |
| T-HB-04 | Cakupan wilayah kab/kota per tipe | 514 / 514 (himpunan wilayah kedua tipe identik) |
| T-HB-05 | Baris `value_pct` NULL | 36 (18 per tahun, **semua** `backlog_1`) |
| T-HB-06 | Baris `households_thousand` NULL | 36 |
| T-HB-07 | Baris dengan `qc_flag='source_value_missing'` | 36 |
| T-HB-08 | Baris dengan nilai sumber missing yang bernilai 0 | **0** (missing tidak boleh jadi 0) |
| T-HB-09 | Baris tanpa `geography_code` | 36 = 8 struktural (2 wilayah × 2 tipe × 2 tahun) + 28 terpotong |
| T-HB-10 | `geography_status='unmapped_truncated_source_label'` | 28 baris (2 label PDF: Bolaang Mongondow ×4 wilayah, Ogan Komering Ulu ×3) |
| T-HB-11 | `qc_flag='ambiguous_truncated_source_name'` | 28 baris |
| T-HB-12 | `qc_flag='ok'` | 2.148 |
| T-HB-13 | `observation_year` distinct | 2 (2025, 2026); `frequency='tahunan'` 100% |
| T-HB-14 | Baris dengan `unit_pct`/`unit_households` kosong | 0 |
| T-HB-15 | Sel kosong di sumber yang direpresentasikan | 72 sel = 36 baris × 2 kolom |
| T-HB-16 | Baris `geography_level='national'` (`Indonesia`) | 4 (2 tipe × 2 tahun) |
| T-HB-17 | Fan-out join `dim_geo` | 2.212 → 553 → 2.212 (selisih 0) |

---

### 3.4 `gold_housing_condition`

**Tujuan.** Indikator kondisi perumahan sebagai konteks kualitaspermalinkousing.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `bps/fact_housing_condition` — **1.148 baris** |
| Grain | `(geography_level, geography_name, indicator_code, observation_year)` |
| Primary key | `condition_key` + business key tersebut |
| Foreign key | `dim_geo` via `geography_code` (hanya `is_official_code=true`); `dim_period` **tidak** (annual) |
| Status | APPROVED (2026-12-07) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `condition_key` | Surrogate key atas grain | turunan | string |
| `source_row_key` | Kunci baris sumber | turunan | string |
| `geography_level` | `regency` \| `province` \| `national` \| `settlement_type` | `geography_level` | string |
| `geography_code` | Kode wilayah; NULL untuk 3 baris non-geografis | `geography_code` | string |
| `geography_name` | Nama wilayah/entitas | `geography_name` | string |
| `geography_name_canonical` | Nama kanonik master | `matched_official_name` | string |
| `geography_match_status` | Status pencocokan | `geography_match_status` | string |
| `is_official_code` | Kode terverifikasi | turunan | boolean |
| `join_eligible` | Layak join standar | turunan | boolean |
| `name_match_method` | `official_code` \| `unmatched` | turunan | string |
| `indicator_code` | Kode indikator | `indicator_code` | string |
| `indicator_subcategory` | Subkategori indikator | `indicator_subcategory` | string |
| `indicator_definition` | Definisi indikator | `indicator_definition` | string |
| `settlement_type` | `Perkotaan` \| `Perdesaan` \| `Perkotaan + Perdesaan` \| NULL (3 baris non-wilayah) | `indicator_subcategory` (untuk baris `settlement_type`) | string |
| `observation_year` | Tahun observasi | `observation_year` | bigint |
| `observation_period_type` | Konstanta `annual` | turunan | string |
| `is_outlier_year` | true bila `observation_year=2019` (3 baris `air_minum_layak`) | turunan | boolean |
| `frequency` | `tahunan` | `frequency` | string |
| `value` | Nilai indikator (persen) | `value` | double |
| `unit` | `persen` | `unit` | string |
| `is_national_aggregate` | true untuk baris `national` | turunan | boolean |
| `source_table` | Tabel Silver asal | `source_table` | string |
| `source_publication` | Publikasi sumber | `source_publication` | string |
| `source_institution` | `BPS` | `source_institution` | string |
| `retrieved_at_utc` | Waktu pengambilan | `retrieved_at_utc` | string |

**Aturan agregasi.** `sum`/`avg` **dilarang** (persen tidak additive). Yang boleh: tampilkan apa adanya, `min`/`max` antarwilayah.

**Aturan kualitas.** V-20 … V-25; G-01, G-03, G-04, G-08; M-08, M-11.

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-HC-01 | Jumlah baris Gold = Silver | 1.148 = 1.148 |
| T-HC-02 | Duplikat pada business key | 0 grup |
| T-HC-03 | `value` NULL | 0 |
| T-HC-04 | `unit` distinct | 1 (`persen`) |
| T-HC-05 | `observation_year` distinct | 2 (2019, 2025) |
| T-HC-06 | Baris `observation_year=2019` | 3, semuanya `is_outlier_year=true` |
| T-HC-07 | Baris `geography_level='settlement_type'` | 3, `join_eligible=false`, `settlement_type` terisi |
| T-HC-08 | Baris `geography_code` NULL | 3 (seluruhnya baris settlement_type) |
| T-HC-09 | Distribusi `indicator_code` | `hunian_layak` 553 · `luas_lantai_ge7_2` 514 · `sanitasi_layak` 39 · `status_kepemilikan_milik_sendiri` 39 · `air_minum_layak` 3 |
| T-HC-10 | Distribusi `geography_level` | `regency` 1.028 · `province` 114 · `national` 3 · `settlement_type` 3 |
| T-HC-11 | `geography_match_status='not_geographic'` | 3 baris |
| T-HC-12 | Fan-out join `dim_geo` | 1.148 → 553 → 1.148 (selisih 0) |

---

### 3.5 `gold_socioeconomic`

**Tujuan.** Konteks daya beli (pengeluaran per kapita) dan status kepemilikan (milik sendiri vs sewa) per wilayah dan tahun observasi.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `bps/fact_socioeconomic` — **623 baris** |
| Grain | `(geography_level, geography_name, indicator_code, indicator_subcategory, observation_year)` |
| Primary key | `socioeconomic_key` + business key tersebut (wajib memuat `indicator_subcategory`) |
| Foreign key | `dim_geo` via `geography_code` (hanya `is_official_code=true`); `dim_period` **tidak** (annual) |
| Status | APPROVED (2026-12-07) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `socioeconomic_key` | Surrogate key atas grain | turunan | string |
| `source_row_key` | Kunci baris sumber | turunan | string |
| `geography_level` | `regency` \| `province` \| `national` | `geography_level` | string |
| `geography_code` | Kode wilayah | `geography_code` | string |
| `geography_name` | Nama wilayah/entitas | `geography_name` | string |
| `geography_name_canonical` | Nama kanonik master | `matched_official_name` | string |
| `geography_match_status` | Status pencocokan | `geography_match_status` | string |
| `is_official_code` | Kode terverifikasi | turunan | boolean |
| `join_eligible` | Layak join standar | turunan | boolean |
| `name_match_method` | `official_code` \| `unmatched` | turunan | string |
| `entity_type` | `regency` \| `province` \| `national` | `geography_level` (sudah benar di Silver v2/v3) | string |
| `indicator_code` | Kode indikator | `indicator_code` | string |
| `indicator_subcategory` | Subkategori indikator | `indicator_subcategory` | string |
| `subcategory_source` | Sumber subkategori | `subcategory_source` | string |
| `indicator_definition` | Definisi indikator | `indicator_definition` | string |
| `panel_id` | `per_capita_expenditure` \| `ownership_share` | turunan dari `indicator_code` (`pengeluaran_per_kapita`, `proporsi_milik_dan_sewa`) | string |
| `observation_year` | Tahun observasi | `observation_year` | bigint |
| `observation_period_type` | Konstanta `annual` | turunan | string |
| `frequency` | `tahunan` | `frequency` | string |
| `value` | Nilai indikator | `value` | double |
| `unit` | `ribu rupiah/orang/tahun` ATAU `persen` — ikut indikator | `unit` | string |
| `is_national_aggregate` | true untuk `national` | turunan | boolean |
| `source_geography_key` | Kunci payload geografi sumber (jejak) | `source_geography_key` | string |
| `source_table` | Tabel Silver asal | `source_table` | string |
| `source_publication` | Publikasi sumber | `source_publication` | string |
| `source_institution` | `BPS` | `source_institution` | string |
| `retrieved_at_utc` | Waktu pengambilan | `retrieved_at_utc` | string |

**Aturan agregasi.** `sum` **dilarang** (ribu rupiah dan persen tidak bisa dijumlahkan lintas indikator). Perbandingan antarindikator wajib lewat `unit`. Dua panel (tahun 2026 vs 2023) **dilarang** digabung.

**Aturan kualitas.** V-26 … V-31; G-01, G-03, G-04, G-08; M-08, M-11.

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-SO-01 | Jumlah baris Gold = Silver | 623 = 623 |
| T-SO-02 | Duplikat pada business key **dengan** `indicator_subcategory` | 0 grup |
| T-SO-03 | Duplikat bila `indicator_subcategory` dihapus (uji negatif) | 35 grup duplikat muncul |
| T-SO-04 | `value` NULL | 0 |
| T-SO-05 | Baris `indicator_code='pengeluaran_per_kapita'` | 553, `observation_year=2026`, `unit='ribu rupiah/orang/tahun'` |
| T-SO-06 | Baris `indicator_code='proporsi_milik_dan_sewa'` | 70 (35 `Milik Sendiri` + 35 `Sewa/Kontrak`), `observation_year=2023`, `unit='persen'` |
| T-SO-07 | Distribusi `geography_level` | `regency` 514 · `province` 106 · `national` 3 |
| T-SO-08 | `geography_code` NULL | 0 |
| T-SO-09 | `geography_match_status` distinct | 1 (`matched`), 623 baris |
| T-SO-10 | Fan-out join `dim_geo` | 623 → 553 → 623 (selisih 0) |

---

### 3.6 `gold_supply_project_event`

**Tujuan.** Catatan status administratif Tapera per proyek per bulan — jumlah rekaman, bukan stok.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `bp_tapera/fact_supply_event` — **274.825 baris** |
| Grain | `(perumahan, pengembang, tipe_rumah, bulan, kecamatan, event_id)` |
| Primary key | `supply_event_key` (surrogate, **wajib unik** — 274.825 distinct) + business key tersebut. `event_id` **tidak boleh** jadi PK (274.822 distinct / 274.825 baris → 3 grup dobel / 6 baris). Turunan: `record_fingerprint` = sha256 18 kolom sumber apa adanya; `duplicate_class` ∈ {`source_whitespace_normalization` (4 baris), `event_id_collision_distinct_location` (2 baris)}. **D3-f APPROVED (2026-12-07): tidak baca ulang raw** — pakai `record_fingerprint` + suffix `#2` pada kemunculan kedua 4 baris whitespace-kolisi. **Tidak ada baris yang dihapus/digabung tanpa bukti sumber.** |
| Foreign key | `dim_geo` via `regency_code` (level regency) dan `province_code` (level province); `dim_period` via `bulan_ym` (`period_type='month'`) |
| Status | PROPOSED (D-14 — di luar target Gold v1) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `supply_event_key` | Surrogate key atas grain | turunan | string |
| `source_row_key` | `event_id` Silver | `event_id` | string |
| `is_duplicate_event_id` | true bila `event_id` muncul >1 | turunan | boolean |
| `is_duplicate_grain` | Flag duplikat grain Silver | `duplicate_grain_flag` | boolean |
| `perumahan` | Nama perumahan/proyek | `perumahan` | string |
| `pengembang` | Nama pengembang | `pengembang` | string |
| `asosiasi` | Asosiasi pengembang (boleh NULL) | `asosiasi` | string |
| `provinsi` | Nama provinsi | `provinsi` | string |
| `province_code` | Kode provinsi | `province_code` | string |
| `kabupaten` | Nama kabupaten | `kabupaten` | string |
| `regency_code` | Kode kabupaten (NULL = tidak terpetakan) | `regency_code` | string |
| `kecamatan` | Nama kecamatan — **hanya label, tidak pernah kunci join** | `kecamatan` | string |
| `geography_mapping_status` | Status pemetaan Silver | `geography_mapping_status` | string |
| `is_official_code` | true bila `regency_code` ada di `dim_geo` | turunan | boolean |
| `join_eligible` | true bila kode wilayah terverifikasi | turunan | boolean |
| `tipe_rumah` | `tapak` \| `susun` | `tipe_rumah` | string |
| `bulan_ym` | `YYYY-MM` | `bulan` | string |
| `bulan_source_date` | Tanggal sumber mentah (jejak sebelum normalisasi) | `bulan_source_date` | string |
| `subsidi_kavling` … `komersil_terjual` (10 kolom status) | Nilai status per bucket | `Subsidi-Kavling`, `Subsidi-Pembangunan`, `Subsidi-Dibooking`, `Subsidi-Ready`, `Subsidi-Terjual`, `Komersil`, `Komersil-Pembangunan`, `Komersil-Dibooking`, `Komersil-Tersedia`, `Komersil-Terjual` | double |
| `total_units_recorded` | Jumlah unit **tercatat** pada rekaman ini | `total_units_recorded` | double |
| `data_nature` | `status_change_record` | `data_nature` | string |
| `metric_class` | `administrative_status_record` | `metric_class` | string |
| `metric_class_note` | Catatan semantik metrik | `metric_class_note` | string |
| `metric_basis` | Konstanta `event_sum_not_stock` | turunan | string |
| `is_stock_snapshot` | Selalu false | `is_stock_snapshot` | boolean |
| `source_table` | Tabel Silver asal | turunan | string |
| `source_file` | Berkas sumber | `source_file` | string |
| `source_dataset` | `BP Tapera SUP-001` | `source_dataset` | string |
| `retrieved_at_utc` | Waktu pengambilan | `retrieved_at_utc` | string |

**Aturan agregasi.** **Dilarang** menjumlahkan `total_units_recorded` lintas bulan (inflasi 1,735× terverifikasi di validasi Silver). Yang boleh: agregasi **dalam satu bulan**, `count` event, `countDistinct` proyek. `metric_basis='event_sum_not_stock'` wajib dipertahankan (G-09, G-10, M-05, M-07).

**Aturan kualitas.** V-32 … V-39; G-09, G-10; M-05, M-06, M-07, M-13.

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-SE-01 | Jumlah baris Gold = Silver | 274.825 = 274.825 |
| T-SE-02 | `bulan_ym` cocok pola `^\d{4}-\d{2}$` | 274.825 / 274.825 |
| T-SE-03 | `bulan_ym` = `YEAR`/`MONTH` dari `bulan_source_date` (koreksi 0-based +1) | 0 mismatch |
| T-SE-04 | Rentang `bulan_ym` | 2020-06 … 2026-11 (78 bulan) |
| T-SE-05 | `event_id` duplikat | 3 grup / 6 baris → `is_duplicate_event_id=true` |
| T-SE-06 | `is_duplicate_grain=true` | 79 baris |
| T-SE-07 | `Σ total_units_recorded` | **3.390.013** (atau 3.390.013 + 6 bila `event_id` duplikat tidak di-dedup) |
| T-SE-08 | `regency_code` NULL | 284 baris |
| T-SE-09 | `asosiasi` NULL | 2.108 baris |
| T-SE-10 | `is_stock_snapshot=true` | 0 baris (G-10) |
| T-SE-11 | `metric_class='administrative_status_record'` | 100% |
| T-SE-12 | `tipe_rumah` distinct | 2 (`tapak`, `susun`) |
| T-SE-13 | Fan-out join `dim_geo` via `regency_code` | 274.825 → 514 → 274.825 (selisih 0) |
| T-SE-14 | `supply_event_key` unik | **274.825 distinct dari 274.825 baris** |
| T-SE-15 | `record_fingerprint` (sha256 18 kolom sumber apa adanya) | 274.825 distinct di sumber; 0 duplikat byte |
| T-SE-16 | `is_duplicate_event_id=true` | 6 baris (3 grup) |
| T-SE-17 | `duplicate_class` terisi pada baris bertanda | 4 baris `source_whitespace_normalization` + 2 baris `event_id_collision_distinct_location` |
| T-SE-18 | Baris event yang dihapus/digabung | **0 baris** — penghapusan/penyatuan butuh bukti sumber + persetujuan manusia |

---

### 3.7 `gold_supply_project_latest`

**Tujuan.** Status **terakhir yang tercatat** per proyek Tapera, dengan penanda kedalaman data (`age_months`, `is_stale`) agar tidak salah dibaca sebagai stok.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `bp_tapera/fact_supply_project_latest` — **34.470 baris** (`project_combo_row_count` = 34.470 kombinasi unik `(perumahan, pengembang, tipe_rumah)`; `distinct_project_name_count` = 33.870 **nama** proyek distinct — **bukan** "jumlah proyek unik") |
| Grain | `(perumahan, pengembang, tipe_rumah, kecamatan)` |
| Primary key | `supply_project_latest_key` + business key tersebut |
| Foreign key | `dim_geo` via `regency_code` / `province_code`; `dim_period` via `state_as_of` (`period_type='month'`) |
| Status | APPROVED (2026-12-07) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `supply_project_latest_key` | Surrogate key atas grain | turunan | string |
| `source_row_key` | Kunci baris Silver | turunan (`event_id`) | string |
| `state_source_row_id` | Jejak ke baris `fact_supply_event` asal | `event_id` | string |
| `perumahan` | Nama perumahan/proyek | `perumahan` | string |
| `pengembang` | Nama pengembang | `pengembang` | string |
| `asosiasi` | Asosiasi (boleh NULL) | `asosiasi` | string |
| `provinsi` | Nama provinsi | `provinsi` | string |
| `province_code` | Kode provinsi | `province_code` | string |
| `kabupaten` | Nama kabupaten | `kabupaten` | string |
| `regency_code` | Kode kabupaten | `regency_code` | string |
| `kecamatan` | Nama kecamatan (label saja) | `kecamatan` | string |
| `geography_mapping_status` | Status pemetaan Silver | `geography_mapping_status` | string |
| `is_official_code` / `join_eligible` | Kode terverifikasi / layak join | turunan | boolean |
| `tipe_rumah` | `tapak` \| `susun` | `tipe_rumah` | string |
| `state_as_of` | `YYYY-MM` pembaruan terakhir yang tercatat | `state_as_of` | string |
| `state_year` | Tahun pembaruan terakhir (kohort, **bukan** waktu stok) | turunan dari `state_as_of` | int |
| `state_as_of_month` | `YYYY-MM` | `state_as_of` | string |
| `age_months` | Umur state terhadap acuan dataset 2026-11 | turunan | int |
| `is_stale` | true bila `age_months` melewati ambang | turunan (**ambang OPEN** — usul `> 12`) | boolean |
| `subsidi_kavling` … `komersil_terjual` (10 kolom status) | Status per bucket | `Subsidi-Kavling` … `Komersil-Terjual` | double |
| `total_units_recorded` | Unit tercatat pada state terakhir | `total_units_recorded` | double |
| `is_duplicate_grain` | Flag duplikat grain | `duplicate_grain_flag` | boolean |
| `data_nature` | `latest_recorded_state` | `data_nature` | string |
| `metric_class` | `administrative_status_record` | `metric_class` | string |
| `metric_class_note` | Catatan semantik | `metric_class_note` | string |
| `metric_basis` | Konstanta `latest_recorded_state_not_stock` | turunan | string |
| `is_stock_snapshot` | Selalu false | `is_stock_snapshot` | boolean |
| `note` | Catatan Silver | `note` | string |
| `source_table` | Tabel Silver asal | turunan | string |
| `source_file` | Berkas sumber | `source_file` | string |
| `source_dataset` | `BP Tapera SUP-001` | `source_dataset` | string |
| `retrieved_at_utc` | Waktu pengambilan | `retrieved_at_utc` | string |

> Silver `fact_supply_project_latest` **tidak** memiliki kolom `state_year` maupun `metric_basis`; keduanya harus dihitung/tetapkan di Gold (lihat D3).

**Aturan agregasi.** `total_units_recorded` **tidak boleh** dijumlahkan menjadi "stok tersedia" atau "portofolio belum terjual". JikaNeeded agregasi per wilayah, hasilnya **wajib** membawa `unit_coverage_ratio`, `state_as_of_min`, `state_as_of_max`, `projects_stale_share`, `metric_basis='sum_of_latest_per_project'`, `is_stock_snapshot=false` (D3 §3.4 butir 3).

**Aturan kualitas.** G-09, G-10; M-05, M-06, M-07, M-13; D3 (nama tabel & ambang `is_stale` = **OPEN**).

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-SPL-01 | Jumlah baris Gold = Silver | 34.470 = 34.470 |
| T-SPL-02 | `distinct_project_name_count` (nama `perumahan` distinct) | **33.870** (dari 34.470 kombinasi unik baris) — wajib disebut "nama proyek distinct", bukan "proyek unik" |
| T-SPL-03 | `state_as_of` pola `^\d{4}-\d{2}$` | 100% baris |
| T-SPL-04 | `state_year` NULL | 0 (turunan) |
| T-SPL-05 | `is_stock_snapshot=true` | 0 baris |
| T-SPL-06 | `metric_basis='latest_recorded_state_not_stock'` (kolom **turunan Gold**; Silver tabel proyek tidak punya `metric_basis` — Silver memakai `'latest_recorded_state'` pada tabel agregat → kosakata **OPEN**) | 100% baris |
| T-SPL-07 | `regency_code` NULL | 34 baris |
| T-SPL-08 | `asosiasi` NULL | 475 baris |
| T-SPL-09 | `duplicate_grain_flag=true` | 4 baris |
| T-SPL-10 | `data_nature` distinct | 1 (`latest_recorded_state`) |
| T-SPL-11 | Nama tabel/kolom memuat kata "stok" | 0 kemunculan (M-05) |
| T-SPL-12 | Fan-out join `dim_geo` via `regency_code` | 34.470 → 514 → 34.470 (selisih 0) |
| T-SPL-13 | `multi_row_project_name_count` | 436 nama (2–7 baris) |
| T-SPL-14 | `state_year` = `year(state_as_of)` | 100% baris; `state_as_of` = `bulan` pada 100% baris Silver |

---

### 3.8 `gold_supply_province_monthly`

**Tujuan.** Rekap **jumlah rekaman** event Tapera per provinsi × bulan × tipe rumah untuk dashboard; bukan stok.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `bp_tapera/fact_supply_province_monthly_events` — **3.238 baris** |
| Grain | `(province_code, bulan, tipe_rumah)` — Silver punya 78 grup dobel (1 kode dipakai 2 nama) |
| Primary key | `supply_province_monthly_key` + business key tersebut |
| Foreign key | `dim_geo` via `province_code` (level province); `dim_period` via `bulan_ym` (`period_type='month'`) |
| Status | PROPOSED (D-14 — di luar target Gold v1) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `supply_province_monthly_key` | Surrogate key atas grain | turunan | string |
| `source_row_key` | Kunci baris sumber | turunan | string |
| `province_code` | Kode provinsi | `province_code` | string |
| `provinsi` | Nama provinsi | `provinsi` | string |
| `geography_name_canonical` | Nama kanonik master | turunan dari `dim_geo` | string |
| `is_official_code` / `join_eligible` | Kode terverifikasi / layak join | turunan | boolean |
| `bulan_ym` | `YYYY-MM` | `bulan` | string |
| `bulan_source_date` | Tanggal sumber mentah | turunan (tidak ada di tabel ini) — **OPEN — perlu verifikasi** | string |
| `tipe_rumah` | `tapak` \| `susun` | `tipe_rumah` | string |
| `event_subsidi_kavling` … `event_komersil_terjual` (10 kolom) | Jumlah rekaman event per bucket | `event_Subsidi-Kavling` … `event_Komersil-Terjual` | double |
| `event_records` | Jumlah rekaman event | `event_records` | bigint |
| `projects` | Jumlah proyek | `projects` | bigint |
| `metric_basis` | `event_sum_not_stock` | `metric_basis` | string |
| `metric_class` | `administrative_status_record` | `metric_class` | string |
| `is_stock_snapshot` | Selalu false | `is_stock_snapshot` | boolean |
| `is_duplicate_grain` | Flag duplikat kunci dedup | turunan | boolean |
| `source_table` | Tabel Silver asal | turunan | string |
| `source_dataset` | Dataset | `source_dataset` | string |
| `retrieved_at_utc` | Waktu pengambilan | `retrieved_at_utc` | string |

**Aturan agregasi.** **Dilarang** menjumlahkan `event_*` lintas bulan (M-07). `projects` boleh `sum` per bulan. `event_records` boleh dijumlahkan hanya sebagai "jumlah rekaman status", bukan unit.

**Aturan kualitas.** V-40 … V-43; G-09, G-10; M-05, M-07.

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-SPM-01 | Baris Silver → baris Gold setelah dedup kunci | 3.238 → 3.160 (78 grup dobel dibuang) — **OPEN — perlu verifikasi**: jumlah pasti setelah dedup tidak terverifikasi di artefak canonical |
| T-SPM-02 | Duplikat pada business key setelah dedup | 0 grup |
| T-SPM-03 | `Σ event_*` | **3.386.479** (99,89% dari 3.390.013); selisih 3.534 dijelaskan sebagai baris tanpa `regency_code` |
| T-SPM-04 | `metric_basis='event_sum_not_stock'` | 100% |
| T-SPM-05 | `is_stock_snapshot=true` | 0 |
| T-SPM-06 | `province_code` NULL | 0 |
| T-SPM-07 | Kode provinsi distinct | 37 (untuk 38 nama provinsi) |
| T-SPM-08 | `tipe_rumah` distinct | 2 |
| T-SPM-09 | Fan-out join `dim_geo` | 3.238 → 553 → 3.238 (selisih 0) |

---

### 3.9 `gold_supply_province_latest`

**Tujuan.** Status terakhir yang tercatat per provinsi × tipe rumah × tahun pembaruan, dengan `metric_basis` yang menyatakan bahwa ini **bukan** stok.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `bp_tapera/fact_supply_province_latest_state` — **287 baris** |
| Grain | `(province_code, tipe_rumah, state_year)` |
| Primary key | `supply_province_latest_key` + business key tersebut |
| Foreign key | `dim_geo` via `province_code` (level province); `dim_period` via `state_as_of` |
| Status | PROPOSED (D-14 — di luar target Gold v1) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `supply_province_latest_key` | Surrogate key atas grain | turunan | string |
| `source_row_key` | Kunci baris sumber | turunan | string |
| `province_code` | Kode provinsi | `province_code` | string |
| `provinsi` | Nama provinsi | `provinsi` | string |
| `geography_name_canonical` | Nama kanonik master | turunan dari `dim_geo` | string |
| `is_official_code` / `join_eligible` | Kode terverifikasi / layak join | turunan | boolean |
| `tipe_rumah` | `tapak` \| `susun` | `tipe_rumah` | string |
| `state_year` | Tahun pembaruan terakhir (kohort pembaruan, **bukan** waktu kondisi) | `state_year` | int |
| `state_as_of` | `YYYY-MM` pembaruan terakhir | `state_as_of` | string |
| `subsidi_kavling` … `komersil_terjual` (10 kolom status) | Status per bucket | `Subsidi-Kavling` … `Komersil-Terjual` | double |
| `projects` | Jumlah proyek | `projects` | bigint |
| `metric_basis` | `latest_recorded_state_not_stock` | ditimpa dari `metric_basis` Silver (`latest_recorded_state`) | string |
| `metric_class` | `administrative_status_record` | `metric_class` | string |
| `is_stock_snapshot` | Selalu false | `is_stock_snapshot` | boolean |
| `source_table` | Tabel Silver asal | turunan | string |
| `source_dataset` | Dataset | `source_dataset` | string |
| `retrieved_at_utc` | Waktu pengambilan | `retrieved_at_utc` | string |

**Aturan agregasi.** Menjumlahkan antarprovinsi **tidak sama dengan stok** (setiap provinsi = state terakhir proyeknya pada tanggal berbeda). Jika tetap dijumlahkan, label wajib menyebut "jumlah rekaman status terakhir yang tercatat".

**Aturan kualitas.** G-09, G-10; M-05, M-06; V-44 … V-47 (nomor V-44..V-47 di design merujuk versi Silver sebelum remediasi — **OPEN — perlu verifikasi** terhadap Silver v3).

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-SPL2-01 | Jumlah baris Gold = Silver | 287 = 287 |
| T-SPL2-02 | Duplikat pada `(province_code, tipe_rumah, state_year)` | 0 grup |
| T-SPL2-03 | `state_year` NULL | 0 |
| T-SPL2-04 | `state_as_of` pola `^\d{4}-\d{2}$` | 100% baris |
| T-SPL2-05 | `is_stock_snapshot=true` | 0 |
| T-SPL2-06 | `metric_basis='latest_recorded_state_not_stock'` | 100% |
| T-SPL2-07 | Distribusi `tipe_rumah` | `tapak` 248 · `susun` 39 |
| T-SPL2-08 | Distinct `state_year` | 7 (2020…2026) |
| T-SPL2-09 | Fan-out join `dim_geo` | 287 → 553 → 287 (selisih 0) |

---

### 3.10 `gold_supply_regency_latest`

**Tujuan.** Status terakhir yang tercatat per kabupaten × tipe rumah × tahun pembaruan.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `bp_tapera/fact_supply_regency_latest_state` — **2.014 baris** |
| Grain | `(regency_code, tipe_rumah, state_year)` |
| Primary key | `supply_regency_latest_key` + business key tersebut |
| Foreign key | `dim_geo` via `regency_code` (level regency); `dim_period` via `state_as_of` |
| Status | PROPOSED (D-14 — di luar target Gold v1) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `supply_regency_latest_key` | Surrogate key atas grain | turunan | string |
| `source_row_key` | Kunci baris sumber | turunan | string |
| `regency_code` | Kode kabupaten | `regency_code` | string |
| `kabupaten` | Nama kabupaten | `kabupaten` | string |
| `province_code` | Kode provinsi induk | `province_code` | string |
| `geography_name_canonical` | Nama kanonik master | turunan dari `dim_geo` | string |
| `is_official_code` / `join_eligible` | Kode terverifikasi / layak join | turunan | boolean |
| `tipe_rumah` | `tapak` \| `susun` | `tipe_rumah` | string |
| `state_year` | Tahun pembaruan terakhir (kohort) | `state_year` | int |
| `state_as_of` | `YYYY-MM` pembaruan terakhir | `state_as_of` | string |
| `subsidi_kavling` … `komersil_terjual` (10 kolom status) | Status per bucket | `Subsidi-Kavling` … `Komersil-Terjual` | double |
| `projects` | Jumlah proyek | `projects` | bigint |
| `metric_basis` | `latest_recorded_state_not_stock` | ditimpa dari `metric_basis` Silver | string |
| `metric_class` | `administrative_status_record` | `metric_class` | string |
| `is_stock_snapshot` | Selalu false | `is_stock_snapshot` | boolean |
| `source_table` | Tabel Silver asal | turunan | string |
| `source_dataset` | Dataset | `source_dataset` | string |
| `retrieved_at_utc` | Waktu pengambilan | `retrieved_at_utc` | string |

**Aturan agregasi.** Sama seperti 3.9 — **bukan** stok; `state_as_of` berbeda antar kabupaten.

**Aturan kualitas.** G-09, G-10; M-05, M-06; V-48 … V-51 (penomoran V-48..V-51 berasal dari design versi Silver v2 — **OPEN — perlu verifikasi** terhadap Silver v3).

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-SRL-01 | Jumlah baris Gold = Silver | 2.014 = 2.014 |
| T-SRL-02 | Duplikat pada `(regency_code, tipe_rumah, state_year)` | 0 grup |
| T-SRL-03 | `state_year` NULL | 0 |
| T-SRL-04 | `state_as_of` pola `^\d{4}-\d{2}$` | 100% |
| T-SRL-05 | `regency_code` NULL | 0 |
| T-SRL-06 | `regency_code` ada di `dim_regency` | 0 kode asing |
| T-SRL-07 | Cakupan kabupaten | 453 dari 514 (**88%**) |
| T-SRL-08 | `is_stock_snapshot=true` | 0 |
| T-SRL-09 | Distribusi `tipe_rumah` | `tapak` 1.921 · `susun` 93 |
| T-SRL-10 | Fan-out join `dim_geo` | 2.014 → 514 → 2.014 (selisih 0) |

---

### 3.11 `gold_supply_developer_latest`

**Tujuan.** Status terakhir yang tercatat per pengembang × provinsi × tipe rumah.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `bp_tapera/fact_supply_developer_latest_state` — **15.096 baris** |
| Grain | `(pengembang, provinsi, tipe_rumah)` |
| Primary key | `supply_developer_latest_key` + business key tersebut |
| Foreign key | **Tidak ada** join wilayah berbasis kode (tabel tidak punya `province_code`); label saja dari `dim_geo` |
| Status | PROPOSED (D-14 — di luar target Gold v1) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `supply_developer_latest_key` | Surrogate key atas grain | turunan | string |
| `source_row_key` | Kunci baris sumber | turunan | string |
| `pengembang` | Nama pengembang | `pengembang` | string |
| `asosiasi` | Asosiasi (boleh NULL) | `asosiasi` | string |
| `provinsi` | Nama provinsi (tanpa kode) | `provinsi` | string |
| `geography_name_canonical` | Nama kanonik dari `dim_geo` bila label cocok | turunan | string |
| `province_label_match_status` | `matched` \| `unmatched` (3 nama tanpa padanan) | turunan | string |
| `is_official_code` | Selalu false (tidak ada kode wilayah) | turunan | boolean |
| `join_eligible` | Selalu false untuk wilayah | turunan | boolean |
| `tipe_rumah` | `tapak` \| `susun` | `tipe_rumah` | string |
| `state_as_of` | `YYYY-MM` pembaruan terakhir | `state_as_of` | string |
| `subsidi_kavling` … `komersil_terjual` (10 kolom status) | Status per bucket | `Subsidi-Kavling` … `Komersil-Terjual` | double |
| `projects` | Jumlah proyek | `projects` | bigint |
| `metric_basis` | `latest_recorded_state_not_stock` | ditimpa dari `metric_basis` Silver | string |
| `metric_class` | `administrative_status_record` | `metric_class` | string |
| `is_stock_snapshot` | Selalu false | `is_stock_snapshot` | boolean |
| `source_table` | Tabel Silver asal | turunan | string |
| `source_dataset` | Dataset | `source_dataset` | string |
| `retrieved_at_utc` | Waktu pengambilan | `retrieved_at_utc` | string |

**Aturan agregasi.** `projects` boleh dijumlahkan per pengembang (bukan stok). Status **dilarang** dijumlahkan menjadi "portofolio belum terjual" (M-05).

**Aturan kualitas.** G-09, G-10; M-05, M-06; V-52 … V-54 (penomoran dari design versi Silver v2 — **OPEN — perlu verifikasi** terhadap Silver v3).

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-SDL-01 | Jumlah baris Gold = Silver | 15.096 = 15.096 |
| T-SDL-02 | Duplikat pada business key | 6 grup dobel pada Silver (15.090 kombinasi) → dedup → 15.090 |
| T-SDL-03 | `asosiasi` NULL | 312 baris |
| T-SDL-04 | `is_stock_snapshot=true` | 0 |
| T-SDL-05 | Nama provinsi tanpa padanan di `dim_geo` | 3 (`DAERAH ISTIMEWA YOGYAKARTA`, `KEPULAUAN BANGKA BELITUNG`, `KEPULAUAN RIAU`) |
| T-SDL-06 | `province_code` ada di tabel | 0 (kolom memang tidak ada di Silver) |
| T-SDL-07 | Distribusi `tipe_rumah` | `tapak` 14.844 · `susun` 252 |
| T-SDL-08 | Pengembang distinct | 14.622 |

---

### 3.12 `gold_geography_exceptions`

**Tujuan.** Menyimpan seluruh baris Silver yang gagal dipetakan atau memiliki karakter khusus, sehingga tidak ada data hilang diam-diam dan setiap keputusan dapat diaudit.

| Aspek | Nilai |
|---|---|
| Sumber Silver | Semua fact Silver (8 tabel fact) + `data/audit/silver_bi_validation.json` |
| Grain | `(source_table, source_row_key, exception_category)` |
| Primary key | `exception_key` + business key tersebut |
| Foreign key | Tidak ada (tabel audit) |
| Status | APPROVED (2026-12-07) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `exception_key` | Surrogate key | turunan | string |
| `source_table` | Tabel Silver asal | turunan | string |
| `source_row_key` | Kunci baris sumber | turunan | string |
| `source_file` | Berkas sumber | `source_file` | string |
| `source_dataset` | Dataset | `source_dataset` | string |
| `exception_category` | Kategori pengecualian (lihat tabel di bawah) | turunan | string |
| `exception_reason` | Alasan tekstual | turunan | string |
| `raw_region_name` | Nama wilayah mentah | `geography_name` / `area` / `provinsi` / `kabupaten` (tergantung tabel) | string |
| `raw_geography_code` | Kode wilayah mentah | `geography_code` / `province_code` / `regency_code` | string |
| `candidate_codes` | Kandidat kode untuk label ambigu | `candidate_codes` | string |
| `qc_flag` | Flag Silver yang memicu pengecualian | `qc_flag` | string |
| `source_vintage` | Vintage publikasi (tabel BI) | `vintage` | string |
| `observation_year` | Tahun observasi (tabel BPS) | `observation_year` | bigint |
| `period` | Periode (tabel BI) | `period` | string |
| `affected_row_count` | Jumlah baris terdampak | turunan | bigint |
| `exception_detected_at_utc` | Waktu deteksi | turunan | string |

**Kategori `exception_category` yang harus tersedia**

| Kategori | Isi terverifikasi |
|---|---|
| `ambiguous_multi_region` | BI `JABODEBEK-BANTEN` — 128 baris index + 256 baris growth |
| `unmapped_vintage_2026_renamed` | 8 baris backlog untuk 2 wilayah yang berubah nama (D1) |
| `unmapped_truncated_source_label` | 28 baris backlog (2 label PDF terpotong) |
| `settlement_type_not_mappable` | 3 baris `air_minum_layak` 2019 (`settlement_type`) |
| `source_value_missing` | 36 baris backlog (21 wilayah sumber dengan celah nilai → 36 baris fact) |
| `duplicate_event_id` | 3 grup / 6 baris Tapera |
| `duplicate_grain_key` | 79 baris `duplicate_grain_flag=true`; 78 grup province_monthly; 6 grup developer_latest |
| `known_source_anomaly` | 16 baris anomali Samarinda (D4) |
| `aggregate_group_not_region` | `GABUNGAN 18 KOTA` (256 baris BI) |

**Aturan agregasi.** `count` per `exception_category` saja.

**Aturan kualitas.** V-55 … V-57; G-01, G-16; M-11, M-13.

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-GE-01 | Setiap baris punya `source_table` + `source_row_key` + `exception_reason` non-NULL | 100% |
| T-GE-02 | Baris yang tidak berasal dari Silver | 0 |
| T-GE-03 | `unmapped_truncated_source_label` | 28 baris |
| T-GE-04 | `unmapped_vintage_2026_renamed` | 8 baris |
| T-GE-05 | `source_value_missing` | 36 baris |
| T-GE-06 | `settlement_type_not_mappable` | 3 baris |
| T-GE-07 | `known_source_anomaly` | 8 baris |
| T-GE-08 | Total baris backlog tanpa `geography_code` = jumlah baris backlog di karantina | 36 = 8 + 28 |
| T-GE-09 | Baris Silver yang gagal lolos ke Gold tapi tidak tercatat | 0 |

---

### 3.13 `dim_geo`

**Tujuan.** Dimensi geografi konform yang dipakai seluruh fact Gold: level, kode, nama, status validasi, dan kelayakan join.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `dimensions/dim_geography` (3.235) + `dim_province` (38) + `dim_regency` (514) + `dim_district` (2.682) |
| Grain | satu baris per `(geography_level, geography_code)` bila kode ada; per `(geography_level, geography_name_key)` bila kode NULL |
| Primary key | **D1-f APPROVED (2026-12-07): `geo_key` surrogate deterministik, 3.235/3.235 unik, 0 NULL.** Grain: baris berkode → `(geography_level, geography_code)` (553 baris); baris tanpa kode → `(geography_level, parent_geography_code, geography_name` **mentah**`)` (2.678 baris), atau `(geography_level, parent_geography_name, geography_name` **mentah**`)` (4 baris tanpa kode induk). Kolom `key_basis` mencatat dasar key tiap baris. Alasan: `(geography_level, geography_name_key)` ternormalisasi menghasilkan **91 grup duplikat** pada 2.682 baris district ("Tanjung" ×3, "Tebing Tinggi" ×3, "Martapura" ×2), sedangkan kunci berbasis nama mentah terbukti **2.682 / 2.682 unik** (Silver `dimensions/dim_district` juga `(regency_code, district_name)` 2.682/2.682 unik). Pemilihan nama mentah berarti **grain kontrak berubah** — itulah isi persetujuan D1-f. |
| Foreign key | `parent_geography_code` → `dim_geo.geography_code` (self-referential) |
| Status | APPROVED (2026-12-07) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `geo_key` | Surrogate key | turunan | string |
| `geography_level` | `national` \| `province` \| `regency` \| `district` | `geography_level` | string |
| `geography_code` | Kode wilayah; NULL untuk district (wajib) | `geography_code` | string |
| `geography_name` | Nama wilayah | `geography_name` | string |
| `geography_name_key` | Kunci normalisasi deterministik | turunan (lihat §3.13 "Normalisasi") | string |
| `parent_geography_code` | Kode induk | `parent_code` | string |
| `parent_geography_name` | Nama induk | `parent_name` | string |
| `province_code` | Kode provinsi | `dimensions/dim_regency.province_code` | string |
| `province_name` | Nama provinsi | `dimensions/dim_province.province_name` | string |
| `valid_from` | Mulai berlaku | `valid_from` | string |
| `valid_to` | Akhir berlaku (NULL semua) | `valid_to` | string |
| `master_vintage` | Vintage master wilayah | turunan (`2026-04-30` untuk `dim_regency`) | string |
| `source` | Sumber master | `source` | string |
| `reference_year` | Tahun referensi | `reference_year` | bigint |
| `validation_status` | Status validasi Silver | `validation_status` | string |
| `is_official_code` | true hanya bila `validation_status='verified'` dan level punya kode resmi | turunan | boolean |
| `join_eligible` | true bila `is_official_code` ∧ level ∈ {national, province, regency} | turunan | boolean |
| `is_unmapped_renamed` | true untuk wilayah yang berubah nama (D1) | turunan | boolean |

**Normalisasi `geography_name_key`** (deterministik, dapat dihitung ulang — V-63):

```
lower(trim(nama))
  → buang prefiks "kab.", "kabupaten kota", "kota", "city", "kotamadya"
  → ganti non [a-z0-9] dengan spasi → trim → spasi ganda jadi satu
```

**Aturan agregasi.** Tidak ada (tabel dimensi).

**Aturan kualitas.** V-58 … V-63; G-04, G-05; M-11.

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-GEO-01 | Jumlah baris `dim_geo` | 3.235 (national 1 + province 38 + regency 514 + district 2.682) |
| T-GEO-02 | Duplikat `(geography_level, geography_code)` untuk kode non-NULL | 0 grup |
| T-GEO-03 | `validation_status='verified'` | 553 baris (1 national + 38 province + 514 regency) |
| T-GEO-04 | `geography_code` NULL | 2.682 (semua district) |
| T-GEO-05 | `join_eligible=true` pada `geography_level='district'` | 0 baris |
| T-GEO-06 | `district_code` non-NULL di Gold | 0 |
| T-GEO-07 | `valid_to` NULL | 3.235 baris |
| T-GEO-08 | `parent_code` NULL | 160 baris |
| T-GEO-09 | `reference_year` distinct | 2 (2025, 2026) |
| T-GEO-10 | Nama kab/kota ternormalisasi duplikat | 26 grup → wajib tercatat di karantina (V-62) |

---

### 3.14 `dim_wilayah_successor`

**Tujuan.** Metadata (bukan fact) relasi perubahan nama wilayah berbasis nama, untuk melacak perubahan nama tanpa membuat kode wilayah baru.

| Aspek | Nilai |
|---|---|
| Sumber Silver | **Tidak ada tabel Silver.** Diturunkan dari bukti D1 (`docs/gold_open_decisions.md` §1.4, B1–B13) |
| Grain | satu baris per `(nama_baru, nama_lama)` |
| Primary key | `successor_key` + `(nama_baru, nama_lama)` — **kunci bisnis sudah tegas**: 29 baris (3 kandidat/metadata + 26 `ganti_kode` D1-e) Unique pada `(nama_baru, nama_lama)` (T-WS-02 duplikat = 0; pada 26 baris D1-e `nama_baru` = `nama_lama`, nama tetap berbeda satu sama lain). Kolom surrogate `successor_key` **wajib deterministik atas grain** — pola `price_index_key` (§3.1); rumus penurunannya belum ditulis → item OPEN kecil. |
| Foreign key | `kode_lama` → `dim_geo.geography_code` (level regency) — **hanya sebagai rujukan**, tidak pernah dipakai untuk join fact |
| Status | APPROVED (2026-12-07) |

**Kolom**

| Kolom Gold | Definisi | Sumber | Tipe |
|---|---|---|---|
| `successor_key` | Surrogate key | turunan | string |
| `nama_baru` | Nama pada BPS 2026 / PDF StatPer 2026 | bukti D1 B3, B6 | string |
| `nama_lama` | Nama pada master v1 | `dimensions/dim_regency.regency_name` | string |
| `kode_lama` | Kode BPS pada master v1 | `dimensions/dim_regency.regency_code` | string |
| `nama_lama_canonical` | Nama kanonik master | `dimensions/dim_regency.regency_name` | string |
| `provinsi_kode_lama` | Kode provinsi blok BPS | `dimensions/dim_regency.province_code` | string |
| `bukti_sumber` | Rujukan bukti (mis. "BPS Statistics Table 2026-11-05 label" / "PDF StatPer 2026") | bukti D1 | string |
| `cakupan_tidak_terdefinisi` | true bila sumber tidak menyatakan apakah nilai pada kode mencakup entitas lama, baru, atau keduanya | bukti D1 B3 | boolean |
| `status_terpetakan` | `unmapped` — wilayah tetap unresolved di Gold | turunan | string |
| `master_vintage` | Vintage master yang dipakai | turunan | string |
| `jenis_perubahan` | `ganti_nama_gabungan_tanpa_kode_terpisah` \| `ganti_nama_metadata_saja` \| `ganti_kode` \| `label_pemendekan` | bukti D1 / D1-e | string |
| `confidence` | `rendah` (kandidat) \| `sedang` (`ganti_kode`) \| `tinggi` (Toba, metadata) | bukti D1 | string |
| `join_eligible` | false untuk 2 kandidat + 26 entri Papua; Toba = metadata (dampak join nol) | turunan | boolean |
| `dampak_join` | Ringkasan dampak join per baris | turunan | string |

**Isi (3 baris kandidat/metadata + 26 baris D1-e `ganti_kode`)**

| `nama_baru` | `nama_lama` | `kode_lama` | Catatan |
|---|---|---|---|
| `Pasangkayu` | `Mamuju Utara` | `7605` | BPS menaruh Pasangkayu di blok 76 (Sulawesi Barat); cakupan nilai 7605 tidak terdefinisi di sumber → wilayah tetap unmapped |
| `Kepulauan Tanimbar` | `Maluku Tenggara Barat` | `8101` | blok 81 = MALUKU pada kedua vintage; perubahan cakupan entitas |
| `Toba` | `Toba Samosir` | `1206` | PDF belum memisahkan "Toba"; metadata perubahan nama saja — tidak pernah muncul di sumber nilai, dampak join nol |

D1-e: 26 entri Papua `jenis_perubahan='ganti_kode'` (payload BPS 2026-11-05 vs master v1:
Sorong 9107/9202, Merauke 9401/9501, Tolikara 9418/9704, dst.), `confidence='sedang'`,
`join_eligible=false` — **perubahan kode tidak otomatis berarti pemetaan**. Tabel lengkap:
`docs/gold_human_decision_review.md` §1.3.

**Aturan agregasi.** Tidak ada.

**Aturan kualitas.** G-04 (tidak ada kode karangan); M-11; D1 — tabel ini **tidak boleh** menghasilkan `geography_code` baru.

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-WS-01 | Jumlah baris | **3 kandidat/metadata + 26 baris D1-e (`ganti_kode`)** |
| T-WS-02 | Duplikat `(nama_baru, nama_lama)` | 0 |
| T-WS-03 | `kode_lama` ada di `dim_geo` | 3 dari 3 |
| T-WS-04 | `join_eligible=true` pada baris tabel ini | **0 baris** (tabel ini metadata, bukan tabel join) |
| T-WS-05 | Baris `jenis_perubahan='ganti_kode'` | 26 (D1-e) |
| T-WS-06 | Baris dengan kode wilayah baru (kode yang tidak ada di `dim_geo`) | 0 |
| T-WS-07 | Tabel tidak boleh berisi kolom fact (tidak ada kolom nilai/measure) | 0 kolom measure |
| T-WS-08 | `kode_lama` NULL | 0 |
| T-WS-09 | `cakupan_tidak_terdefinisi` | true pada 3 baris |

---

### 3.15 `dim_period`

**Tujuan.** Dimensi periode terunified untuk triwulan (BI), bulan (Tapera), dan tahunan (BPS), tanpa memaksa konversi frekuensi.

| Aspek | Nilai |
|---|---|
| Sumber Silver | `dimensions/dim_period` (35) + turunan dari `bp_tapera.fact_supply_event.bulan` + `bps.*.observation_year` |
| Grain | satu baris per `(period_type, period_key)` |
| Primary key | `period_key_id` + `(period_type, period_key)` — **kunci bisnis sudah tegas**: `(period_type, period_key)` unik untuk **117** baris (35 triwulan + 78 bulan + 4 tahun; Silver `dimensions/dim_period` 35 `period` distinct, Tapera `bulan` 78 distinct, BPS `observation_year` 4 distinct; T-PER-02 duplikat = 0). Kolom surrogate `period_key_id` **wajib deterministik atas grain** agar stabil antar refresh — pola yang sama dipakai `price_index_key` (§3.1); **rumus penurunannya belum ditulis** → item OPEN kecil (tidak memengaruhi validitas data, hanya reproducibility). |
| Foreign key | — |
| Status | APPROVED (2026-12-07) |

**Kolom**

| Kolom Gold | Definisi | Sumber Silver (kolom) | Tipe |
|---|---|---|---|
| `period_key_id` | Surrogate key | turunan | string |
| `period_type` | `quarter` \| `month` \| `annual` | turunan | string |
| `period_key` | `2026Q3` \| `2026-10` \| `2026` | `dimensions/dim_period.period` | string |
| `year` | Tahun | `dimensions/dim_period.year` | bigint |
| `quarter` | Kuartal (hanya `quarter`) | `dimensions/dim_period.quarter` | bigint |
| `quarter_label` | Label kuartal | `dimensions/dim_period.quarter_label` | string |
| `month` | Bulan (hanya `month`) | turunan dari `bulan` | bigint |
| `period_label` | Label siap tampil | turunan | string |
| `period_index` | Indeks urut **dimulai dari 1 per `period_type`** | turunan (Silver `period_index` mulai 8073 — **tidak boleh dipakai apa adanya**) | bigint |
| `is_period_end` | true bila periode terakhir dalamFU half | `dimensions/dim_period.is_quarter_end` | boolean |
| `source_institution` | Institution | `dimensions/dim_period.source_institution` | string |

**Aturan agregasi.** Tidak ada.

**Aturan kualitas.** V-64 … V-66; M-08 (fact BPS annual **tidak boleh** punya `period_key` triwulan).

**Pengujian**

| ID | Assertion | Nilai diharapkan |
|---|---|---|
| T-PER-01 | Jumlah baris | 35 triwulan (`dim_period`) + 78 bulan (`bulan` Tapera 2020-06 … 2026-11) + 4 tahun (2019, 2023, 2025, 2026 — `observation_year` BPS) = **117** |
| T-PER-02 | Duplikat `(period_type, period_key)` | 0 |
| T-PER-03 | `period_index` minimum per `period_type` | 1 (Silver min 8073 → harus dihitung ulang) |
| T-PER-04 | `period_index` unik per `period_type` | 100% |
| T-PER-05 | Fact BPS punya kolom `period_key` triwulan | 0 (harus `observation_year` + `observation_period_type='annual'`) |
| T-PER-06 | `source_institution` distinct (baris quarter) | 1 (`Bank Indonesia`) |

---

## 4. Urutan pembuatan

Setiap langkah punya prasyarat dan **verifikasi yang harus lulus sebelum lanjut**. Langkah yang gagal = STOP (lihat §5).

| # | Langkah | Prasyarat | Verifikasi wajib sebelum lanjut |
|---|---|---|---|
| 0 | **Persetujuan manusia (per fase)** | Tidak ada | **TERPENUHI 2026-12-07.** Fase 1: D1 butir P1–P4 (bukan D1-f) ditandatangani manusia + blocker readiness Phase 0 selesai. Fase 2: D4 disetujui. Fase 3: D2 disetujui. Fase 4: D3 disetujui (termasuk D3-f & D3-g). Status keputusan **hanya** berubah oleh manusia (PROPOSED → APPROVED). |
| 1 | `dim_geo` | Langkah 0 (**D1 disetujui**) | T-GEO-01…T-GEO-10; G-05; V-58…V-63 |
| 2 | `dim_wilayah_successor` | Langkah 0 (**D1 disetujui**) + `dim_geo` | T-WS-01…T-WS-09 |
| 3 | `dim_period` | Langkah 0 (**D1 disetujui**) | T-PER-01…T-PER-06; V-64…V-66 |
| 4 | `gold_price_index` | `dim_geo`, `dim_period`, Langkah 0 (D1) | T-PI-01…T-PI-12; V-01…V-06 |
| 5 | `gold_price_growth` | `dim_geo`, `dim_period`, langkah 4, Langkah 0 (**D4 disetujui**) | T-PG-01…T-PG-11; V-07…V-12; D4 |
| 6 | `gold_housing_backlog` | `dim_geo`, `dim_wilayah_successor`, Langkah 0 (**D2 disetujui**) | T-HB-01…T-HB-17; V-13…V-19 |
| 7 | `gold_housing_condition` | `dim_geo`, Langkah 0 (D1) | T-HC-01…T-HC-12; V-20…V-25 |
| 8 | `gold_socioeconomic` | `dim_geo`, Langkah 0 (D1) | T-SO-01…T-SO-10; V-26…V-31 |
| 9 | `gold_supply_project_event` | `dim_geo`, `dim_period`, Langkah 0 (**D3 disetujui**, D3-f/D3-g) | T-SE-01…T-SE-13; V-32…V-39 |
| 10 | `gold_supply_project_latest` | Langkah 0 (**D3 disetujui**), `dim_geo`, `dim_period` | T-SPL-01…T-SPL-12 |
| 11 | `gold_supply_province_monthly` | Langkah 9 | T-SPM-01…T-SPM-09; V-40…V-43 |
| 12 | `gold_supply_province_latest` | `dim_geo`, `dim_period`, langkah 10 | T-SPL2-01…T-SPL2-09 |
| 13 | `gold_supply_regency_latest` | `dim_geo`, `dim_period`, langkah 10 | T-SRL-01…T-SRL-10 |
| 14 | `gold_supply_developer_latest` | `dim_geo`, langkah 10 | T-SDL-01…T-SDL-08 |
| 15 | `gold_geography_exceptions` | Langkah 1–14 | T-GE-01…T-GE-09; V-55…V-57; G-16 |
| 16 | Ringkasan validasi & artefak laporan | Langkah 15 | §5 gate; ringkasan `data/audit/gold_validation_summary.json` + `.md` tertulis |
| 17 | Gerbang "siap Gold" | Langkah 16 | 0 ERROR; seluruh selisih-rekonsiliasi §6 dijelaskan tertulis |

> Golden rule: **tabel fact tidak boleh dibangun sebelum `dim_geo` dan `dim_period` lulus** (mengikuti urutan pada `docs/gold_layer_design.md` §8).

---

## 5. Strategi pengujian

### 5.1 Keluarga pengujian per tabel

| Keluarga | Uji yang wajib ada untuk setiap tabel |
|---|---|
| **K1 — Kunci unik** | Business key unik (0 duplikat); surrogate key unik dan deterministik; PK tidak NULL. |
| **K2 — Kardinalitas** | Count baris Gold = jumlah baris Silver sumber (atau selisih yang telah diputuskan & didokumentasikan); join 3 angka (kiri → kanan → sesudah) dan selisih 0; tidak ada fan-out. |
| **K3 — Nilai vs Silver** | Perbandingan nilai kolomSilver→Gold per baris: 0 perbedaan untuk kolom mewarisi (tanpa transformasi); `sum`/`count`/`min`/`max` identik. |
| **K4 — Penanganan NULL** | NULL pada kolom nilai **tetap NULL**; tidak ada missing yang berubah jadi 0; kolom status (`*_status`, `qc_flag`) mengindeks baris NULL; tidak ada stringified-null (`'NA'`, `'null'`, `'None'`, `'<NA>'`). |
| **K5 — Jejak sumber** | 100% baris punya `source_table` + `source_row_key` non-NULL; `source_row_key` dapat dipakai untuk menemukan baris Silver yang tepat. |
| **K6 — Aturan join** | Hanya join yang tercantum di `docs/gold_join_matrix.md` §2; join geografi selalu LEFT JOIN dengan syarat `is_official_code=true`; tidak ada join ke `dim_district` pada kode; tidak ada join berbasis nama ke `dim_regency`. |
| **K7 — Aturan metodologi** | M-01…M-14 berlaku lintas tabel (indeks ≠ harga; Tapera ≠ stok; backlog tidak dijumlahkan antar tipe; data tahunan tidak jadi triwulanan; baris anomali tidak dihapus). |

### 5.2 severity

Severity mengikuti `docs/gold_quality_rules.md`: **ERROR** = build Gold gagal · **WARNING** = build lanjut, artefak dilaporkan · **PASS** = terpenuhi.

### 5.3 Pencatatan hasil

| Artefak | Isi |
|---|---|
| `data/audit/gold_validation_summary.json` | Ringkasan terstruktur: per tabel → jumlah test, PASS/WARNING/ERROR, daftar test ID yang gagal, nilai harapan vs nilai aktual. |
| `data/audit/gold_validation_summary.md` | Ringkasan yang bisa dibaca manusia: tabel, status gerbang, daftar ERROR, daftar WARNING dengan penjelasan, daftar selisih rekonsiliasi §6. |
| `data/audit/gold_validation_detail.json` | (opsional) detail per test: query/assertion, nilai aktual, nilai harapan. |

Tidak ada file lain yang boleh ditulis oleh proses build Gold di luar `data/audit/`.

### 5.4 Gate rule

> **Gold tidak boleh dinyatakan "siap" bila ada satu pun ERROR, atau ada selisih rekonsiliasi (§6) yang belum dijelaskan tertulis.**

Urutan gerbang (mengikuti `docs/gold_quality_rules.md` §17):

```
1. G-01..G-05  → FAIL = STOP
2. V-58..V-66  → FAIL = STOP
3. V-01..V-54  → FAIL = STOP
4. G-09..G-16  → FAIL = STOP
5. M-01..M-14  → FAIL = STOP
6. Pelaporan WARNING → lanjut + artefak
```

---

## 6. Angka rekonsiliasi yang harus cocok

| No | Angka Silver | Nilai Silver | Nilai Gold yang diharapkan | Sumber |
|---|---|---|---|---|
| R-01 | Baris `bank_indonesia/fact_price_index` | 2.680 | 2.680 | schema freeze |
| R-02 | Baris `bank_indonesia/fact_price_growth` | 4.864 | 4.864 | schema freeze |
| R-03 | Baris `bps/fact_housing_backlog` | 2.212 | 2.212 | schema freeze / T07 |
| R-04 | Baris `bps/fact_housing_condition` | 1.148 | 1.148 | schema freeze |
| R-05 | Baris `bps/fact_socioeconomic` | 623 | 623 | schema freeze |
| R-06 | Baris `bp_tapera/fact_supply_event` | 274.825 | 274.825 | schema freeze |
| R-07 | Baris `bp_tapera/fact_supply_project_latest` | 34.470 | 34.470 | schema freeze |
| R-08 | Baris `bp_tapera/fact_supply_province_monthly_events` | 3.238 | 3.238 sebelum dedup; jumlah setelah dedup 78 grup dobel = **OPEN — perlu verifikasi** | schema freeze / J-6 |
| R-09 | Baris `bp_tapera/fact_supply_province_latest_state` | 287 | 287 | schema freeze |
| R-10 | Baris `bp_tapera/fact_supply_regency_latest_state` | 2.014 | 2.014 | schema freeze |
| R-11 | Baris `bp_tapera/fact_supply_developer_latest_state` | 15.096 | 15.096 (atau 15.090 bila 6 grup dobel di-dedup) | schema freeze / V-52 |
| R-12 | Baris `dimensions/dim_geography` | 3.235 | 3.235 | schema freeze |
| R-13 | Baris `dimensions/dim_regency` | 514 | 514 | schema freeze |
| R-14 | Baris `dimensions/dim_period` | 35 | 35 baris `quarter` (+78 `month` +3 `annual` turunan) | schema freeze |
| R-15 | Baris `dimensions/dim_property_type` | 4 | 4 | schema freeze |
| R-16 | `Σ total_units_recorded` (Tapera event) | 3.390.013 | 3.390.013 (atau +6 bila `event_id` duplikat tidak di-dedup) | design §11 / V-36 |
| R-17 | `Σ event_*` `gold_supply_type_monthly` (referensi) | 3.390.013 | 3.390.013 | design §11 |
| R-18 | `Σ event_*` `gold_supply_province_monthly` | 3.386.479 | 3.386.479 (selisih 3.534 dijelaskan sebagai baris tanpa `regency_code`) | design §11 / V-42 |
| R-19 | Baris backlog NULL `value_pct` | 36 | 36 (18 per tahun, semua `backlog_1`) | schema freeze / T08 |
| R-20 | Baris backlog NULL `households_thousand` | 36 | 36 | schema freeze / T08 |
| R-21 | Baris backlog `qc_flag='source_value_missing'` | 36 | 36 | schema freeze |
| R-22 | Baris backlog tanpa `geography_code` | 36 | 36 = 8 struktural + 28 terpotong | schema freeze / T12 |
| R-23 | Baris backlog karantina label terpotong | 28 | 28 | schema freeze / T12 |
| R-24 | Baris wilayah sumber dengan celah nilai | 21 (15 tanpa nilai + 6 parsial) | 21 disebut di `coverage_note`; 36 baris fact NULL | decision freeze §1 |
| R-25 | Sel kosong di sumber | 72 | 72 = 36 baris × 2 kolom | decision freeze §1 |
| R-26 | Cakupan wilayah kab/kota per `backlog_type` | 514 / 514 | 514 / 514 (himpunan identik) | decision freeze §1 / T11 |
| R-27 | Baris `backlog_1` / `backlog_2` | 1.106 / 1.106 | 1.106 / 1.106 | schema freeze |
| R-28 | `qc_flag='ok'` (backlog) | 2.148 | 2.148 | schema freeze |
| R-29 | Distribusi `geography_match_status` backlog | matched 2.176 · ambiguous_truncated_name 28 · unmatched 8 | identik | schema freeze |
| R-30 | Baris anomali Samarinda (`qoq` 2022Q3 + `yoy` 2023Q2) | 16 baris | 16 baris ber-`anomaly_flag` | decision freeze §5 / V-09 / audit pra-freeze §4 |
| R-31 | Baris `qc_flag='carried_forward'` index | 417 (164 / 253) | 417 | schema freeze / V-05 |
| R-32 | Baris `qc_flag='carried_forward'` growth | 184 | 184 | schema freeze / V-12 |
| R-33 | Baris `fact_price_index` tanpa `geography_code` | 256 | 256 | schema freeze |
| R-34 | Baris `fact_price_growth` tanpa `geography_code` | 512 | 512 | schema freeze |
| R-35 | Baris `fact_housing_condition` tanpa `geography_code` | 3 | 3 | schema freeze |
| R-36 | Baris `fact_socioeconomic` tanpa `geography_code` | 0 | 0 | schema freeze |
| R-37 | Baris Tapera event tanpa `regency_code` | 284 | 284 | schema freeze |
| R-38 | Baris Tapera event `duplicate_grain_flag=true` | 79 | 79 | schema freeze |
| R-39 | Baris `dim_geography` `validation_status='verified'` | 553 | 553 | schema freeze |
| R-40 | Baris `dim_geography` tanpa `geography_code` | 2.682 | 2.682 | schema freeze |
| R-41 | Baris `dim_wilayah_successor` | — | **3** (hanya ganti-nama; 26 kasus ganti-kode Papua = item terbuka D1-e) | D1 §1.4 / audit pra-freeze §1.3 |
| R-42 | Checksum `data/raw` | 33/33 cocok | 33/33 (build Gold **tidak boleh** menyentuh `data/raw`) | T16 |
| R-43 | Tabel Silver non-backlog | 17 dari 18 identik (fingerprint baris + SHA-256 isi) | tetap identik setelah build Gold | T15 |

---

## 7. Bekal dan batasan

### 7.1 Yang tidak ada di Silver

| Batasan | Status | Konsekuensi |
|---|---|---|
| **BPS IHPP** tidak pernah dibangun ke Silver. Raw punya JSON IHPP (nasional, 2025, 3 jenis properti) dan PDF `bps_ihpp_2025.pdf` (58 kab/kota, 36 provinsi) yang **tidak diekstraksi**. | **APPROVED** (2026-11-17, D-10) | Tidak ada tabel `gold_price_index_bps_ihpp` di Gold v1. IHPP **dilarang** masuk sumbu yang sama dengan IHPR (M-02). Dinyatakan sebagai limitasi eksplisit. |
| **SUP-002** (38 provinsi) & **SUP-003** (457 kabupaten) — snapshot resmi Tapera **tanpa tanggal** (`as_of` tidak diketahui). Belum masuk Silver. | **OPEN** (D3b) | Tidak ada tabel `gold_supply_province_snapshot` / `gold_supply_regency_snapshot` di Gold v1. Perlu persetujuan manusia sebelum kerja Silver baru. |
| **SUP-005 / SUP-006 / SUP-007** juga belum masuk Silver (Silver hanya SUP-001). | **OPEN** | Tidak ada tabel turunan untuk SUP-005 (14.625 pengembang) / SUP-006 (273.679) / SUP-007 (147). |
| **Kode kecamatan**: `dimensions/dim_district.district_code` NULL 100% (2.682/2.682). | **OPEN** (D-3) | Kecamatan **tidak pernah** menjadi kunci join; hanya label. |
| **Harga absolut (Rp/m², Rp/unit)** tidak ada di sumber mana pun. | Limitasi permanen | Indeks ≠ harga; tidak boleh ada KPI harga. |
| **Snapshot stok historis Tapera** tidak dapat direkonstruksi (tidak ada `unit_id`). | Limitasi permanen | D3: `is_stock_snapshot=false` di semua tabel supply. |
| **`state_year` pada tabel latest-state** = tahun pembaruan terakhir (kohort), **bukan** waktu kondisi. | Terbatas | Tidak boleh dipakai sebagai sumbu waktu kondisi. |
| **Cakupan `dim_period` Silver** hanya triwulan BI 2018Q1–2026Q3 (35 baris), `period_index` mulai 8073. | Terbatas | `dim_period` Gold harus menyediakan `period_index` baru mulai 1 per `period_type`. |
| **`is_stale` / ambang `age_months`** untuk `gold_supply_project_latest`. | **OPEN** (D3) | Ambang usul `age_months > 12`; perlu persetujuan manusia. |
| **Nama file `bulan_source_date` pada tabel bulanan province** — tabel Silver `fact_supply_province_monthly_events` tidak punya kolom tanggal sumber. | **OPEN — perlu verifikasi** | Jangan karang kolom; isi NULL atau hapus dari kontrak Gold. |

### 7.2 Larangan keras

Tidak boleh, dalam keadaan apa pun:

1. Membuat tabel Gold **sebelum** D1–D4 disetujui manusia.
2. Mengubah `data/raw` atau `data/silver` (termasuk `dim_regency`).
3. Membuat kode wilayah baru; memetakan `Pasangkayu` → 7605 atau `Kepulauan Tanimbar` → 8101 pada fact. (`dim_wilayah_successor` menyimpan **kode lama** sebagai rujukan, bukan kode baru.)
4. Mengubah missing menjadi 0, menghapus nilai sumber, atau memaksa baris ke kode wilayah yang tidak pasti (2 label PDF terpotong tetap karantina).
5. Menyatakan "stok" dari Tapera, menjumlahkan event sebagai stok, atau memakai label "stok tersedia" / "belum terjual".
6. Menghapus 16 baris anomali Samarinda, atau membiarkannya menjadi input forecasting (`is_forecasting_eligible=false`).
7. Menjumlahkan `backlog_1` dengan `backlog_2`, atau menjumlahkan backlog (ribu RT) dengan unit Tapera.
8. Memaksa data tahunan BPS menjadi triwulanan.
9. Menampilkan baris dengan `geography_code` NULL di visualisasi geografis.
10. Menghapus atau menggabungkan 6 baris `event_id` dobel tanpa bukti sumber.
11. Memetakan `Pasangkayu`→7605 atau `Kepulauan Tanimbar`→8101 sebagai kunci join
    (`join_eligible=false`), atau memetakan 26 entri Papua `ganti_kode` secara otomatis.
12. Membaca ulang `data/raw` saat build Gold tanpa keputusan manusia atas D3-f.

---

## 8. Keputusan yang masih membutuhkan persetujuan manusia

| ID | Keputusan / butir | Yang diblokir | Rekomendasi |
|---|---|---|---|
| **D1** | Master wilayah: master v1 (514 kode) + tabel suksesor berbasis nama, tanpa kode baru; 2 wilayah tetap `unmapped_vintage_2026_renamed` | `dim_geo`, `dim_wilayah_successor`, `gold_housing_backlog`, `gold_geography_exceptions` | Opsi A (`docs/gold_open_decisions.md` §1.4) |
| **D1-b** | Apakah `dim_wilayah_successor` masuk Gold sebagai tabel metadata baru? | Daftar tabel Gold | Ya (3 baris, tanpa kode baru) |
| **D1-c** | Nama status: `unmapped_vintage_2026_renamed` vs `unmapped_post_2026_split` | Nama kolom `geography_status` / `exception_category` | `unmapped_vintage_2026_renamed` (bukti menunjukkan penggantian nama, bukan pemisahan) |
| **D1-d** | Bila master resmi BPS diperoleh: `dim_regency` di-upgrade in-place atau diganti `dim_regency_v2`? | Versi `dim_geo` | `dim_regency_v2` (tidak mengganggu join lama) |
| **D2** | Bentuk tabel backlog: satu tabel + `backlog_type` | Kontrak `gold_housing_backlog` | Opsi A |
| **D2-a** | Apakah 21 baris wilayah dengan celah nilai ikut dibawa sebagai baris NULL, atau cukup disebut di `coverage_note`? | Isi tabel + `coverage_note` | Bawa sebagai baris NULL (cakupan penuh, nilai kosong) |
| **D2-b** | Nama kolom status: `is_source_value_missing` vs `value_is_missing` | Nama kolom | `is_source_value_missing` |
| **D3** | Grain tabel inti supply: proyek | Kontrak `gold_supply_project_latest` | Opsi A |
| **D3-a** | Terminologi nama tabel tanpa kata "stok" | Penamaan tabel supply | `gold_supply_project_latest` |
| **D3-b** | Ambang `is_stale`: `age_months > 12` atau lain | Kolom `is_stale` | `> 12` |
| **D3-c** | Integrasi SUP-002/SUP-003 ke Silver (D3b) | Tabel snapshot turunan (opsional) | Ya, sebagai pekerjaan Silver terpisah |
| **D4** | Penyimpanan anomali Samarinda: flag di Gold, nilai sumber dipertahankan | Kontrak `gold_price_growth` | Opsi A |
| **D4-a** | Nama flag: `anomaly_rebase_2002_2018` | `anomaly_flag`, `qc_flag` | `anomaly_rebase_2002_2018` |
| **D4-b** | Apakah pengecualian forecasting cukup lewat flag atau perlu tabel/kolom terpisah | Struktur QC | Flag + kolom `is_forecasting_eligible` |
| **D4-c** | Ambang validator BI: 0,02 pp (2025Q3) vs 0,05 pp (2026Q3) | Validasi BI (bukan Gold) | Per-vintage |
| **D4-d** | Nama tabel QC: `gold_price_growth_qc` baru vs gabung ke `gold_geography_exceptions` | Tabel QC | Gabung ke `gold_geography_exceptions` (`exception_category='known_source_anomaly'`) |
| **D-3** | Kode kecamatan | Analisis tingkat kecamatan | Tidak ada join kecamatan di Gold v1 |
| **D-6 / D-7** | Bentuk backlog & perlakuan 28 kab/kota tanpa backlog | Derivasi `coverage_denominator` / `coverage_note` | Ikut D2 |
| **D-11** | `carried_forward` BI: pertahankan + flag | Derivasi `qc_flag` | Pertahankan |
| **D-12** | Definisi "kabupaten/kota" | `dim_geo` backbone | `dim_regency` (514) |
| **D-13** | Garis waktu dashboard | Filter `vintage` | `vintage` sebagai filter eksplisit |
| **D-14** | Cakupan `gold_supply_project_event` | Pembuatan tabel event penuh | Simpan penuh + tabel bulanan untuk dashboard |

---

## Lampiran — Rujukan

- `docs/gold_pre_freeze_audit.md` — audit pra-freeze D1–D4 (2026-11-18): bukti angka, temuan,
  dampaknya, dan daftar keputusan yang siap disetujui manusia.
- `data/audit/gold_pre_freeze_audit/audit_evidence.json` — hasil rekalkulasi audit.
- `data/audit/gold_pre_freeze_audit/bi_growth_recomputed.csv` — 4.104 baris perbandingan
  pertumbuhan publikasi vs rekomputasi indeks (dasar cakupan anomali D4).
- `scripts/gold_pre_freeze_audit.py` — skrip audit read-only (replikasi).
- `docs/gold_human_decision_review.md` — revisi final D1–D4 untuk tinjauan manusia (2026-11-18):
  usulan per keputusan, bukti pendukung, konsekuensi jika disetujui, item OPEN, dan daftar
  keputusan yang butuh persetujuan manusia (P1–P15).

| Artefak | Peran |
|---|---|
| `docs/gold_open_decisions.md` | Sumber kebenaran angka backlog & status keputusan (canonical). |
| `data/audit/gold_design/silver_schema_freeze.md` / `.json` | Skema Silver v3 otoritatif (jumlah baris, nama & tipe kolom, NULL counts). |
| `docs/gold_layer_design.md` | Model star, inventaris tabel, urutan build, metrik terlarang. |
| `docs/gold_data_contracts.md` | Kontrak per tabel Gold (lengkap). |
| `docs/gold_join_matrix.md` | Join yang diizinkan/dilarang + bukti kardinalitas. |
| `docs/gold_quality_rules.md` | Aturan V-xx / G-xx / M-xx dan severity. |
| `docs/gold_open_decisions.md` | Catatan keputusan + bukti D1–D4. |
| `docs/silver_backlog_remediation_report.md` | State Silver v3 (backlog 2.212 baris, 17/17 regression PASS). |
