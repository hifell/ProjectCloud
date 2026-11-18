# Laporan Remediasi Backlog Silver — BPS Statistik Perumahan 2026

Tanggal: **2026-11-18** · Tahap: *Silver Backlog Remediation & Geography Evidence Recheck*
Status: **selesai** untuk bagian Silver; **tidak ada tabel Gold yang dibuat**.
Cakupan: tabel `bps/fact_housing_backlog` saja. Tabel Silver lain **tidak berubah** (fingerprint identik).

Artefak yang dihasilkan:

| Artefak | Isi |
|---|---|
| `scripts/extract_sp2026_backlog.py` | ekstraktor baru (basis posisi, NA-aware, bisa ditelusuri) |
| `scripts/build_silver_bps.py` | kolom status sumber + jejak sumber per baris backlog |
| `scripts/backlog_reconciliation.py` | rekonsiliasi sebelum/sesudah/sumber |
| `scripts/test_backlog_remediation.py` | 17 regression test |
| `scripts/silver_fingerprint.py` | fingerprint isi 18 tabel Silver |
| `data/audit/backlog_reconciliation.csv` | rekonsiliasi per wilayah/tahun (2.224 baris) |
| `data/audit/backlog_reconciliation_summary.json` | ringkasan rekonsiliasi |
| `data/audit/backlog_regression_report.md` / `.json` | hasil 17 regression test |
| `data/audit/silver_fingerprint_before.json` | fingerprint Silver sebelum remediasi |

---

## 1. Cacat yang ditemukan (evidence)

Sumber tunggal: `data/raw/bps/bps_statistik_perumah_2026.pdf` (read-only), Tabel 2.1–2.4.
Ekstraktor lama (`scripts/extract_sp2026_backlog.py`, versi sebelum 2026-11-18) hanya mengenali
angka desimal (`NUM_RE`) dan membuang baris dengan <2 angka.

| ID | Cacat | Dampak di Silver lama | Bukti |
|---|---|---|---|
| C-1 | **Kolom tergeser** — token `NA` membuat angka berikutnya masuk ke kolom persen | 12 baris `backlog_1`: `value_pct` berisi jumlah RT (ribu), `households_thousand` = NULL | PDF baris `Kab. Bojonegoro 0,97 NA 3,38 NA`; Silver lama (Delta v0): `value_pct(2025)=0.97`, `value_pct(2026)=3.38`, `households_thousand=NaN` — sama untuk Kapuas Hulu, Konawe Kepulauan, Malaka, Pegunungan Arfak, Pegunungan Bintang |
| C-2 | **Baris hilang** — baris dengan <2 angka dibuang | 15 wilayah × 2 tahun = **30 baris** hilang, semuanya `backlog_1` | 15 wilayah: Deiyai, Dogiyai, Gianyar, Intan Jaya, Kolaka Timur, Konawe Utara, Lanny Jaya, Maybrat, Nduga, Puncak, Puncak Jaya, Tolikara, Yalimo, Mamberamo Tengah, Paniai |
| C-3 | **Nama wilayah rusak** — angka `NA` ikut masuk ke kolom nama | 12 baris dengan `geography_name_source = "Kab. <nama> NA NA"` | Delta v0 (query 2026-11-18) |
| C-4 | **Nilai sumber yang tidak bisa diparse tidak dibedakan** | tidak ada status sel; NULL (= 0 saat agregasi) tidak dapat dibedakan dari "tidak ada data" | Silver lama: `value_pct` NULL = 0 baris, `households_thousand` NULL = 0 baris (kotak hitam) |
| C-5 | **Tidak ada jejjak sumber per baris** | tidak bisa ditelusuri ke halaman/baris PDF | Silver lama tidak punya `source_page`/`source_line`/`source_text` |

---

## 2. Aturan ekstraksi baru (eksplisit)

Sel diidentifikasi **berdasarkan posisi**, bukan urutan token. Posisi kolom diambil dari baris
header `(1) (2) (3) (4) (5)` yang berulang di setiap halaman tabel; toleransi ±5 karakter.
Akibatnya sel kosong / `NA` / `–` / `…` tetap menempati kolomnya sendiri.

Notasi sumber (Statistik Perumahan 2026, halaman 26 "notasi") dan perlakuannya:

| Notasi sumber | Makna (kutipan sumber) | Nilai di Silver | `value_status_*` |
|---|---|---|---|
| angka (`12,34`) | nilai | angka | `value` |
| `NA` | "Not Applicable atau data tidak dapat ditampilkan" (RSE > 50%) | **NULL** | `missing_source_na` |
| `–` (en dash) | "nilai bernilai nol mutlak **atau** tidak ada data/nilai estimasi" → ambigu di sumber | **NULL** (tidak dipaksa 0) | `missing_source_dash` |
| `…` | "data tidak tersedia" | **NULL** | `missing_source_ellipsis` |
| `~0` | "data/nilai sangat kecil/mendekati nol" → **bukan** missing | 0 dengan status khusus | `approx_zero_source` |
| sel kosong | tidak ada sel | **NULL** | `missing_source_empty` |

Aturan tambahan:

1. **Missing tidak pernah diubah menjadi 0.** Tidak ada satu pun baris dengan status missing yang
   bernilai 0 (regression test T05 & T10).
2. **Baris tak pasti masuk karantina**, tidak dipaksakan: jumlah sel ≠ 4, nilai di luar kolom,
   nilai ganda pada satu kolom, baris nilai tanpa nama, nama kosong.
   Pada run ini karantina ekstraksi = **0 baris**.
3. **Baris dapat ditelusuri**: setiap baris menyimpan `source_page`, `source_line`, `source_text`
   (baris PDF mentah). Regression test T14 mencocokkan `source_text` dengan baris PDF pada
   `source_line` untuk **seluruh 2.212 baris** → 0 tidak cocok.
4. Nama wilayah dibaca sebagai teks **sebelum** token nilai pertama, sehingga label dengan tanda
   hubung (mis. `Una-Una`) tidak rusak.
5. Fragmen watermark BPS (`bps.go.id`) yang disisipkan PDF diabaikan hanya bila cocok sebagai
   token utuh, sehingga tidak merusak nama wilayah.
6. Label PDF yang sama beberapa kali dalam satu tabel (label terpotong) **tidak** dipaksakan ke
   satu kode wilayah; baris tersebut tetap karantina di Silver dengan `qc_flag='ambiguous_truncated_source_name'`.

---

## 3. Angka sebelum → sesudah

### 3.1 Hasil ekstraksi (PDF → `data/processed/`)

| Metrik | Sebelum | Sesudah |
|---|---|---|
| Tabel 2.1 (`backlog_1`, provinsi) | 39 baris | 39 baris |
| Tabel 2.2 (`backlog_1`, kab/kota) | **499** baris | **514** baris |
| Tabel 2.3 (`backlog_2`, provinsi) | 39 baris | 39 baris |
| Tabel 2.4 (`backlog_2`, kab/kota) | 514 baris | 514 baris |
| Total file `sp2026_backlog_provinsi.csv` | 78 baris | 78 baris |
| Total file `sp2026_backlog_kabkota.csv` | 1.013 baris | **1.028** baris |
| Baris karantina ekstraksi | (tidak ada konsep) | **0** |
| Baris dengan ≥1 sel missing | (tidak tercatat) | **21** (15 semua-sel-kosong + 6 parsial), semuanya `backlog_1` |
| Status sel per kolom (kab/kota, 2.212 sel per kolom) | — | 2025: `value` 1.010, `missing_source_na` 12, `missing_source_dash` 6 · 2026: `value` 1.010, `missing_source_na` 15, `missing_source_dash` 3 |

Jumlah baris sumber dicocokkan dengan jangkar independen: Tabel 2.2 & 2.4 = **514** = jumlah
kode `dim_regency`; Tabel 2.1 & 2.3 = **39** = 38 provinsi + 1 baris `Indonesia` (regression T02).

### 3.2 Silver `bps/fact_housing_backlog`

| Metrik | Sebelum (Delta v0) | Sesudah | Sumber |
|---|---|---|---|
| Total baris | 2.182 | **2.212** (+30) | T07, T15 |
| `backlog_1` / `backlog_2` | 1.076 / 1.106 | **1.106 / 1.106** | Silver |
| `qc_flag='ok'` | 2.142 | **2.148** | Silver |
| `qc_flag='source_label_repaired'` (nama rusak) | 12 | **0** | Silver |
| `qc_flag='source_value_missing'` | 0 | **36** | Silver |
| `qc_flag='ambiguous_truncated_source_name'` | 28 | 28 (tidak berubah) | Silver |
| `value_pct` NULL | 0 | **36** | T08 |
| `households_thousand` NULL | 0 | **36** | T08 |
| Baris tanpa `geography_code` | — | **36** = 9 wilayah (2 struktural + 7 dari label terpotong) | T12 |
| Baris dengan sumber tak tertelusur | semua (kolom jejak tidak ada) | **0** | T14 |

### 3.3 Rekonsiliasi per wilayah (`data/audit/backlog_reconciliation.csv`, 2.224 baris)

| Kategori | Jumlah | Arti |
|---|---|---|
| `TIDAK_BERUBAH` | 2.170 | nilai sebelum = sesudah = sumber (termasuk baris `Indonesia` nasional) |
| `TIDAK_BERUBAH_MISSING` | 36 | nilai kosong di kedua sisi (15 wilayah semua-sel-kosong × 2 tahun + 6 baris parsial) — **bukan** kehilangan data |
| `HILANG` | 12 | baris Silver lama dengan nama rusak `"Kab. X NA NA"` (C-3) |
| `BARIS_BARU` | 6 | baris dengan nama bersih untuk 6 wilayah yang sebelumnya bernama rusak |
| `NILAI_BERUBAH` | **0** | tidak ada angka yang berubah nilainya |

Contoh sebelum → sesudah (6 wilayah parsial, `backlog_1`):

| Wilayah | Silver lama | Silver sesudah | Sumber (PDF) |
|---|---|---|---|
| Kab. Bojonegoro | `value_pct` 2025 = 0,97; 2026 = 3,38; `households_thousand` NULL | 2025 = 0,97 & RT 3,38; 2026 = NULL (`missing_source_na`) | `Kab. Bojonegoro 0,97 NA 3,38 NA` |
| Kab. Malaka | `value_pct` 2025 = 2,63; 2026 = 1,27; RT NULL | 2025 = NULL; 2026 = 2,63 & RT 1,27 | `Kab. Malaka NA 2,63 NA 1,27` |
| Kab. Kapuas Hulu | `value_pct` 2025 = 0,60; 2026 = 0,45; RT NULL | 2025 = 0,60 & RT 0,45; 2026 = NULL | `Kab. Kapuas Hulu 0,60 NA 0,45 NA` |

Perbaikan ini **mengembalikan nilai sumber ke kolom yang benar**; tidak ada angka sumber yang
dibuat, diubah, atau dihapus.

---

## 4. Verifikasi

### 4.1 Regression test (`data/audit/backlog_regression_report.md`) — **17/17 PASS**

| Test | Yang diuji |
|---|---|
| T01 | jumlah baris sumber per tabel PDF (39/514/39/514) |
| T02 | jangkar baris sumber vs dimensi (514 = `dim_regency`; 39 = 38 provinsi + 1 nasional) |
| T03 | baris karantina ekstraksi = 0 |
| T04 | jumlah baris missing (21 = 15 + 6) |
| T05 | tidak ada sel missing bernilai 0 di hasil ekstraksi |
| T06 | kosakuma status sel terbatas pada notasi sumber |
| T07 | jumlah baris Silver = 2.212 = (39 + 514) × 2 tipe × 2 tahun |
| T08 | jumlah NULL di Silver sama dengan jumlah sel missing sumber (36 + 36) |
| T09 | **nilai per wilayah**: 0 baris tidak terpasangkan, 0 beda `value_pct`, 0 beda `households_thousand`, 0 beda status |
| T10 | tidak ada sel missing bernilai 0 di Silver |
| T11 | coverage per `backlog_type`: 514/514 wilayah untuk kedua tipe; himpunan wilayah backlog_1 = backlog_2 |
| T12 | wilayah tanpa kode: 4 label / 36 baris = 2 struktural (8 baris) + 2 label terpotong (28 baris) |
| T13 | satuan & rentang: `value_pct` ∈ [0,100], `households_thousand` ≥ 0, unit `persen` & `ribu rumah tangga` |
| T14 | keterlacakan: `source_text` cocok dengan baris PDF pada `source_line` untuk 2.212 baris |
| T15 | hanya `bps/fact_housing_backlog` yang berubah; 17 tabel lain identik (baris + SHA-256 isi) |
| T16 | checksum `data/raw`: 33/33 cocok, 0 mismatch, 0 hilang, 0 tambahan |
| T17 | Delta read-back 18 tabel Silver berhasil, jumlah baris sama dengan fingerprint |

### 4.2 Validasi Silver penuh (`scripts/validate_silver.py`, 2026-11-18 03:56 UTC)

**210 PASS · 11 WARNING · 0 ERROR** (`data/audit/silver_validation_summary.json`).
Semua tabel Silver divalidasi, bukan hanya backlog. Warning yang relevan dengan backlog:

- `bps/fact_housing_backlog` · `null_values`: 36 baris `geography_code` NULL — 9 wilayah tanpa kode
  (2 struktural + 7 baris label terpotong); **disengaja**, tidak dipaksakan.
- `bps/fact_housing_backlog` · `source_to_silver_reconciliation`: "sumber=514, silver=509, selisih=9" —
  9 **nama lama** yang tidak dipakai PDF 2026 (`Mamuju Utara`, `Maluku Tenggara Barat`, + 7 counterpart
  label terpotong). Bukan kehilangan data: baris wilayah tetap 514.
- Warning lain (null `geography_code` BI, duplikasi `event_id` Tapera, `dim_district`, `dim_geography`,
  inflasi jumlah Tapera bulanan, label area BI) sudah ada sebelum remediasi dan tidak terkait backlog.

### 4.3 Bukti integritas

- `data/raw/**` tidak disentuh: checksum **33/33 cocok** (baseline `data/metadata/checksums.csv`).
- Tabel Silver non-backlog: **17 dari 18 tabel** identik pada fingerprint baris + SHA-256 isi.
- Delta read-back: 18 tabel terbaca di sesi Spark baru, jumlah baris sama.

---

## 5. Yang **tidak** diubah

- Tidak ada tabel Gold yang dibuat.
- Tidak ada file `data/raw/**` yang ditulis.
- Tidak ada tabel Silver non-backlog yang diubah isinya.
- Tidak ada nilai sumber yang diubah, dihapus, atau diganti 0.
- Tidak ada kode wilayah baru yang dibuat; `dim_regency` (514 kode) tidak disentuh.
- Tidak ada baris yang dipaksakan ke kode wilayah yang tidak pasti (2 label PDF terpotong tetap karantina).

---

## 6. Keputusan yang masih menunggu persetujuan manusia

1. **D1 — master wilayah** (Pasangkayu, Kepulauan Tanimbar): recheck bukti selesai
   (`docs/gold_open_decisions.md` §1.0). Klaim lama "Pasangkayu = Kalimantan Tengah" **dibatalkan**;
   satu-satunya kode BPS yang menyebut Pasangkayu = 7605 di blok 76 (Sulawesi Barat). Penyebab masalah =
   **vintage** + **cakupan nilai 7605 tidak terdefinisi di sumber**. Rekomendasi Opsi A (master v1 +
   tabel suksesor berbasis nama, tanpa kode baru) **belum disetujui**.
2. **D2 — bentuk tabel backlog**: tabel tunggal + `backlog_type` + kolom cakupan. Belum disetujui.
3. **D2 — apakah 21 baris tanpa nilai sumber ikut dibawa ke Gold sebagai NULL**, atau cukup disebut
   di `coverage_note`.
4. **D2 — nama status** untuk 2 wilayah tanpa kode: `unmapped_vintage_2026_renamed` (rekomendasi
   recheck) vs `unmapped_post_2026_split` (nama lama).
5. **D3, D4** tidak berubah status (lihat `docs/gold_open_decisions.md`).

**Silver belum dinyatakan "siap Gold"** karena: (a) 2 wilayah struktural masih tanpa kode
(menunggu D1), (b) 7 baris dari label PDF terpotong tetap tanpa kode (karantina),
(c) keputusan desain Gold D2–D4 belum disetujui manusia.
