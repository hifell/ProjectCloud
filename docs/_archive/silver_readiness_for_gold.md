# Silver Readiness for Gold — Indonesia Housing Market Intelligence Platform

Tanggal: 2026-11-18 · Silver **v3** (post-remediasi backlog) · Status: **Silver siap, dengan 4
keputusan manusia yang masih terbuka** (lihat §4). Tidak ada tabel Gold yang dibuat.
Tahap lanjutan (2026-11-18): *Gold Decision Freeze Preparation* — D1–D4 **diajukan sebagai
usulan (PROPOSED)** dan diterapkan ke dokumen desain Gold; belum disetujui manusia.
Legenda status: **APPROVED** (bukti memadai + disetujui manusia) · **PROPOSED** (rekomendasi
diajukan, belum disetujui) · **OPEN** (bukti belum cukup).

Silver **v3** = Silver v2 + remediasi tabel backlog (2026-11-18): ekstraksi NA-aware berbasis
posisi, 30 baris yang hilang dipulihkan sebagai NULL, 12 baris kolom tergeser diperbaiki,
jejak sumber per baris. **Tabel Silver non-backlog tidak berubah** (fingerprint identik),
`data/raw` tidak berubah (checksum 33/33).

Sumber kebenaran: `docs/silver_backlog_remediation_report.md`, `docs/silver_remediation_report.md`,
`data/audit/backlog_regression_report.md` (17/17 PASS), `data/audit/backlog_reconciliation.csv`,
`data/audit/silver_validation_summary.md`.

---

## 1. Ringkasan kesiapan

| Aspek | Status v1 | Status v2 | Status v3 (2026-11-18) |
|---|---|---|---|
| Baris Silver yang hilang | — | 0 | **0** (30 baris backlog yang hilang di v2 dipulihkan) |
| Bug transformasi Silver terbuka | 5 (v1) + 2 regresi v2 | 0 | **0** (2 cacat backlog 2026-11-18 diperbaiki & diuji) |
| ERROR validasi Silver | 0 | 0 — 210 PASS / 11 WARNING / 0 ERROR | **0** — 210 PASS / 11 WARNING / 0 ERROR (validasi penuh 2026-11-18) |
| Delta read-back di Spark session baru | 18/18 OK | 18/18 OK | **18/18 OK** (T17) |
| Checksum `data/raw` berubah | — | 0 | **0** — 33/33 cocok (T16) |
| Baris karantina | 0 | 28 (backlog, label sumber terpotong) | 28 (tidak berubah) + **0** karantina ekstraksi baru |
| Baris dengan `geography_code` NULL | 524 + 950 + 20 | 0 + 3 + 36 | 0 + 3 + 36 (36 backlog = 9 wilayah: 2 struktural + 7 label terpotong) |
| Baris Silver backlog | 2.182 | 2.182 | **2.212** (+30) |
| Regression test backlog | — | — | **17/17 PASS** |
| Tabel Silver non-backlog berubah | — | — | **0 dari 17** (fingerprint baris + SHA-256 identik) |

---

## 2. Kesiapan per tabel Gold

| # | Tabel Gold | Sumber Silver v2 | Kesiapan | Catatan wajib |
|---|---|---|---|---|
| A | `gold_price_index` | `bank_indonesia/fact_price_index` (2.680 baris) | **SIAP** | 128 baris agregat 18 kota tanpa `geography_code` (`aggregate_group`); `NASIONAL` = `'99'`. Filter `geography_code IS NOT NULL` bila hanya wilayah wanted |
| B | `gold_price_growth` | `bank_indonesia/fact_price_growth` (4.864 baris) | **SIAP** | 19 label area; 256 baris formerly fragmented kini 1 seri `GABUNGAN 18 KOTA`, label asal di `area_label_variant`. Anomali Samarinda 2022Q3 (8 sel) **belum** ditandai — wajib flag dari audit BI |
| C | `gold_housing_backlog` | `bps/fact_housing_backlog` (**2.212** baris) | **SIAP DENGAN BATASAN** | 28 baris karantina (2 label PDF terpotong, `candidate_codes` tersedia); 8 baris tanpa kode (Pasangkayu, Kepulauan Tanimbar). **Cakupan sumber kedua tipe identik: 514 wilayah untuk `backlog_1` maupun `backlog_2`** (remediasi 2026-11-18; sebelumnya `backlog_1` hanya 499 karena 15 wilayah bernilai NA di sumber). **21 baris wilayah sumber dengan celah nilai** (15 wilayah tanpa nilai + 6 parsial, semua `backlog_1`) = **36 baris fact Silver NULL** (18 per tahun) — **wajib `coverage_denominator`/`coverage_note` + `is_source_value_missing`**, NULL tidak boleh jadi 0 (lihat `docs/gold_open_decisions.md` §2.7). Cacat Silver backlog (12 kolom tergeser + 30 baris hilang) **sudah diperbaiki & diuji 17/17** — `docs/silver_backlog_remediation_report.md` |
| D | `gold_housing_condition` | `bps/fact_housing_condition` (1.148 baris) | **SIAP TERBATAS** | 1.028 regency + 114 province + 3 national + 3 `settlement_type` (non-geografis, `geography_code=NULL`) |
| E | `gold_socioeconomic` | `bps/fact_socioeconomic` (623 baris) | **SIAP TERBATAS** | 514 regency + 106 province + 3 national; 0 baris tanpa kode. Cakupan tabel statistik BPS tidak identik dengan 514 kabupaten (106 province + 3 national) |
| F1 | `gold_supply_project_event` | `bp_tapera/fact_supply_event` (274.825) | **SIAP** | `bulan` kini teks `YYYY-MM` (bukan `GregorianCalendar`); `metric_basis='event_sum_not_stock'`, `is_stock_snapshot=false` — jangan dijumlahkan lintas bulan |
| F2 | `gold_supply_province_monthly` | `bp_tapera/fact_supply_province_monthly_events` (3.238) | **SIAP** | 78 grup dobel → tetap flag `duplicate_grain_flag` |
| F3 | `gold_supply_province_latest` | `bp_tapera/fact_supply_province_latest_state` (**287**) | **SIAP** | Grain kini termasuk `state_year` (v1 = 51 baris tanpa tahun). Silver `metric_basis` bercampur → Gold wajib menyimpan `metric_basis` di setiap baris |
| F4 | `gold_supply_regency_latest` | `bp_tapera/fact_supply_regency_latest_state` (**2.014**) | **SIAP** | idem F3 (v1 = 483) |
| F5 | `gold_supply_developer_latest` | `bp_tapera/fact_supply_developer_latest_state` (15.096) | **SIAP** | 6 grup dobel (15.090 kombinasi unik) → wajib `duplicate_grain_flag` |
| Q | `gold_geography_exceptions` | semua Silver | **WAJIB** | Sumber karantina: 28 baris backlog (label PDF terpotong) + 8 baris backlog tanpa master (2 wilayah × 2 tipe × 2 tahun) + 3 baris `settlement_type`. `qc_flag`/`geography_match_status` Silver adalah bahan baku tabel ini. Tambahan Silver v3: 21 baris bernilai sumber kosong → kategori `source_value_missing` |
| — | `dim_geo` | `dim_geography`, `dim_province`, `dim_regency`, `dim_district` | **SIAP DENGAN CATATAN** | `dim_regency` = 514 kode / 488 kunci nama (26 grup duplikat) → join WAJIB berbasis kode. `dim_district.district_code` NULL 100% (2.682 baris) → **kecamatan tidak boleh jadi kunci join**. `dim_regency` tidak memuat Pasangkayu & Kepulauan Tanimbar |
| — | `dim_period` | `dim_period` + turunan | **SIAP** | `bulan` silver = teks `YYYY-MM`; period BI = triwulan (`2026Q3`) |

---

## 3. Aturan Gold yang berubah karena Silver v2

1. **Tidak ada pemulihan tanggal di Gold.** Silver v2 sudah menyimpan `bulan`/`state_as_of` sebagai
   teks `YYYY-MM`; `event_id` cocok 274.825/274.825. `month_recovery_method` tidak perlu ada
   (bila tetap ada, nilainya `'already_clean_in_silver_v2'`).
2. **Tidak ada normalisasi geografi di Gold.** `geography_code` + `geography_level` sudah dibawa dari
   `kode_mentah`; Gold cukup memverifikasi `geography_code ∈ dim_geography`.
3. **Tidak ada karantina fragmen BI.** 3 fragmen sudah jadi 1 seri di Silver.
4. **`GABUNGAN 18 KOTA` tidak pernah boleh tampil sebagai "Indonesia".** Silver: `geography_code=NULL`,
   `geography_level='aggregate_group'`. Gold: `is_official_code=false`, `aggregate_group=true`.
   `NASIONAL` satu-satunya yang memakai `'99'`.
5. **Grain F3/F4 harus memuat `state_year`.** Silver v2 mengembalikan dimensi tahun (287 / 2.014).
6. **Backlog wajib kolom cakupan.** Silver v3: cakupan kedua tipe identik (**514 wilayah untuk
   `backlog_1` dan `backlog_2`**); 21 baris bernilai NULL di sumber (semua `backlog_1`) harus
   ditandai `is_source_value_missing=true` dan **tidak** dihitung sebagai 0. Angka cakupan harus
   dihitung ulang dari Silver, bukan ditulis konstanta.
7. **Label sumber repaired / terpotong wajib diteruskan**, bukan dirapikan lagi: `geography_name_source`,
   `qc_flag`, `candidate_codes`, `geography_name_occurrence`.
8. **Status sel sumber wajib diteruskan** (Silver v3): `value_pct_status` /
   `households_thousand_status` membedakan `value`, `missing_source_na`, `missing_source_dash`,
   `missing_source_ellipsis`, `missing_source_empty`, `approx_zero_source`. `~0` **bukan** missing
   (nilai mendekati nol), sedangkan `–` **ambigu di sumber** → tetap NULL.
9. **Jejak sumber per baris boleh dipakai audit**: `source_page`, `source_line`, `source_text`
   (baris PDF mentah) — 2.212 baris Silver terverifikasi cocok dengan baris PDF (T14).

---

## 4. Keputusan manusia yang masih terbuka (blocking / non-blocking)

| # | Pertanyaan | Dampak | Saran |
|---|---|---|---|
| K1 | Master wilayah: pakai 514 wilayah dari BPS Statistics Table, atau tunggu master BPS resmi yang memuat Pasangkayu & Kepulauan Tanimbar? | 8 baris backlog tanpa `geography_code`; `dim_geo` tidak lengkap | **Recheck bukti selesai 2026-11-18** (`docs/gold_open_decisions.md` §1.0): Opsi A — master v1 514 + tabel suksesor berbasis nama. Klaim lama "Pasangkayu = Kalimantan Tengah" **dibatalkan** (satu-satunya kode BPS yang menyebut Pasangkayu = 7605, blok 76 Sulawesi Barat). **Belum disetujui** |
| K2 | Bentuk kanonik `gold_housing_backlog`: satu tabel + kolom cakupan, atau dua tabel per tipe backlog? | Kontrak Gold §C | Satu tabel + `backlog_type` + `coverage_denominator` + `coverage_note` + `is_source_value_missing`. Silver v3 sudah benar (angka & cakupan) → keputusan ini murni desain Gold |
| K2b | Apakah **21 baris wilayah sumber dengan celah nilai** (= 36 baris fact Silver NULL) ikut dibawa ke Gold sebagai baris NULL, atau cukup disebut di `coverage_note`? | Ukuran & interpretasi tabel Gold | Bawa sebagai NULL + status sumber (rekonsiliasi penuh, tidak ada data hilang) |
| K3 | Grain `gold_supply_*_latest`: pertahankan `state_year` (287 / 2.014) atau agregasi ke tahun terakhir? | Ukuran F3/F4 dan logika dashboard | Pertahankan `state_year` di Silver; agregasi performed di Gold/serve layer |
| K4 | Anomali Samarinda (**16 baris** = 8 `qoq` 2022Q3 + 8 `yoy` 2023Q2 — koreksi audit pra-freeze 2026-11-18): tandai di Gold, atau karantina? | 16 baris dari 4.864 baris pertumbuhan | Tandai `qc_flag='anomaly_rebase_2002_2018'` di Gold (bukan dihapus) |
| K5 | IHPP | — | **Sudah diputuskan** (2026-11-17): tidak masuk Silver/Gold v1, didokumentasikan sebagai limitasi |

**Status 2026-11-18 (setelah tahap Silver Backlog Remediation dan Gold Decision Freeze
Preparation):** K1–K4 dibahas ulang dengan
bukti sumber di `docs/gold_open_decisions.md` (rekomendasi dort **belum disetujui**). Dua cacat
Silver backlog yang ditemukan saat review (12 baris kolom tergeser, 30 baris hilang) **sudah
diperbaiki** dan terverifikasi 17/17 regression PASS — Silver backlog kini 2.212 baris dengan
cakupan 514/514 untuk kedua tipe. K1–K4 tetap **blocking** untuk Gold; 1 celah sumber
(SUP-002/SUP-003 belum masuk Silver) masih terbuka.

---

## 5. Gerbang sebelum Gold boleh dibuat

- [x] Semua bug Silver yang terkonfirmasi sudah diperbaiki di layer Silver (bukan di Gold) —
      termasuk 2 cacat backlog 2026-11-18 (remediasi extractor + rebuild Silver backlog).
- [x] Backlog Silver: 2.212 baris, 514/514 wilayah per tipe, 21 baris NULL dengan status sumber,
      0 missing→0, 0 baris tanpa jejak sumber.
- [x] Regression test backlog 17/17 PASS (`data/audit/backlog_regression_report.md`).
- [x] Rekonsiliasi sebelum/sesudah/sumber lengkap (`data/audit/backlog_reconciliation.csv`,
      2.224 baris; 0 baris `NILAI_BERUBAH`).
- [x] Validasi Silver penuh: **210 PASS / 11 WARNING / 0 ERROR** (2026-11-17T05:41Z),
      Delta read-back OK 18/18 tabel di Spark session baru.
- [x] Checksum `data/raw` tidak berubah (33/33 cocok).
- [x] Baris karantina/pemetaan ambigu bertanda dan bisa ditelusuri.
- [x] Dokumen Gold (`gold_layer_design.md`, `gold_data_contracts.md`, `gold_join_matrix.md`) sudah
      direvisi agar sesuai Silver v2.
- [ ] K1–K4 (D1–D4) **usulan sudah diajukan (PROPOSED)**, belum diputuskan manusia.
- [ ] Baru setelah itu: implementasi tabel Gold.
