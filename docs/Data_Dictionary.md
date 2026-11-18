# Data Dictionary

> **Catatan versi (2026-11-15):** kamus data lengkap (semua sumber, semua kolom, contoh nilai aktual,
> definisi, satuan) ada di `data/audit/data_dictionary.xlsx` — 346 baris dari 34 file.
> Dokumen ini khusus tabel long SHPR (Source A).

---

## A. Tabel long SHPR (hasil normalisasi `scripts/audit_shpr.py`)

### A.1 `shpr_index_<vintage>.csv` — indeks harga properti residensial primer

| Kolom | Definisi | Tipe | Satuan | Contoh | Sumber |
|---|---|---|---|---|---|
| `level` | Tingkat agregasi seri | string enum `national` \| `city` | — | `city` | turunan (TABEL 1 → national, TABEL 2 → city) |
| `area` | Kota/wilayah yang diukur. Untuk `national` = `NASIONAL`; untuk `city` = 18 kota + `GABUNGAN 18 KOTA` (agregat nasional). Nama dalam huruf kapital, tanpa spasi ganda | string | — | `BANDUNG`, `JABODEBEK-BANTEN` | TABEL 1/2 |
| `building_type` | Klasifikasi tipe rumah menurut luas bangunan (metadata §2.2): `KECIL` ≤36 m², `MENENGAH` >36–70 m², `BESAR` >70 m², `TOTAL` = gabungan semua tipe | string enum | — | `MENENGAH` | TABEL 1/2 |
| `period` | Periode triwulan, format `YYYYQn` | string | triwulan | `2026Q3` | header file |
| `index_2018_100` | Indeks Harga Properti Residensial (IHPR) Primer, basis tahun 2018 = 100. Chain index: `IHPRt = IHPRt-1 + (IHPRt-1 × ΔPt/100)`. Indeks komposit nasional dibobot bobot kota dari nilai agunan KPR 2018 | float | indeks (tanpa satuan harga) | `111.02` (NASIONAL/TOTAL/2026Q3), `108.96` (BANDUNG/KECIL/2022Q2) | TABEL 1/2 |

Catatan: **nilai indeks bukan harga**. `111.02` berarti harga properti primer tipe total di agregat
nasional pada 2026Q3 = 11,02% lebih tinggi dari rata-rata 2018 (bukan Rp11.020).

### A.2 `shpr_growth_<vintage>.csv` — pertumbuhan harga

| Kolom | Definisi | Tipe | Satuan | Contoh | Sumber |
|---|---|---|---|---|---|
| `area` | Sama dengan A.1 | string | — | `SAMARINDA` | TABEL 3 |
| `building_type` | Sama dengan A.1 | string enum | — | `KECIL` | TABEL 3 |
| `period` | Periode triwulan `YYYYQn` | string | triwulan | `2024Q2` | header file |
| `growth_type` | Jenis pertumbuhan: `qoq_pct` = perubahan terhadap triwulan sebelumnya; `yoy_pct` = perubahan terhadap triwulan sama tahun sebelumnya | string enum | — | `yoy_pct` | TABEL 3 |
| `value` | Nilai pertumbuhan. `qoq_pct` = `((IHPRt / IHPRt-1) − 1) × 100`; `yoy_pct` = `((IHPRt / IHPRt-4) − 1) × 100` | float | persen | `5.75` (SAMARINDA/KECIL/2024Q2 YoY), `-3.19` (nilai terendah), `13.84` (nilai tertinggi) | TABEL 3 |

Nilai `0` berarti "tidak teramati perubahan harga" (bukan harga pasti tidak bergerak) — 321 baris
pada vintage 2026Q3.

### A.3 Provenance (ditambahkan saat ingestion, belum di tabel long)

| Kolom | Definisi | Contoh |
|---|---|---|
| `source_url` | URL ZIP asal | `https://www.bi.go.id/id/publikasi/laporan/Documents/Data-Series-SHPR_Tw_III_2026.zip` |
| `source_file` | Nama file di dalam ZIP | `Data-Series-SHPR_Tw_III_2026.xlsx` |
| `vintage` | Kwonter rilis | `2026Q3` |
| `retrieved_at` | Tanggal & waktu unduh (UTC) | `2026-11-14T17:00:00Z` |
| `raw_sha256` | Hash file untuk deteksi perubahan | hex digest |
| `qc_flag` | Flag kualitas turunan | `carried_forward` \| `ok` |
| `qc_notes` | Catatan bebas | `nilai identik 3 triwulan berturut-turut` |

### A.4 Metadata survei (dari `bi_shpr_metadata_2022.pdf`)

| Item | Nilai |
|---|---|
| Nama data | Indeks Harga Properti Residensial (IHPR) Primer |
| Waxulanan | Triwulanan |
| Jeda rilis | ±6 minggu setelah periode survei |
| Sampel | ±1.700 developer, 18 kota, face-to-face interview |
| Kelasifikasi tipe | KECIL ≤36 m²; MENENGAH >36–70 m²; BESAR >70 m² |
| Metode indeks | Chain index, tahun dasar 2018 = 100 |
| Bobot komposit nasional | Bobot kota dari nilai agunan KPR tahun 2018 |
| Konsistensi seri | s.d. 2022Q2 basis 2002 = 100; sejak 2022Q3 basis 2018 = 100 |
| Rahasia data | BI wajib merahasiakan sumber & data individual; data agregat dipublikasikan |
| ARC | Advance Release Calendar terbit tiap Desember |

---

## B. BPS IHPP — belum

Tabel akan diisi setelah audit PDF `bps_ihpp_2025.pdf` selesai.

## C. BP Tapera SUP-001 / SUP-007 — belum

## D. Dataset listing rumah individual — belum
