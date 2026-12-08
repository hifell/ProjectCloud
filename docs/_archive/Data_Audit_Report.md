# Data Audit Report

> **Catatan versi (2026-11-15):** dokumen ini adalah laporan fase-1 (khusus sumber A - Bank Indonesia SHPR).
> Laporan audit **lengkap** untuk semua sumber (BI, BPS, BP Tapera) berada di `data/audit/audit_summary.md`,
> dengan rincian per dataset di `data/audit/dataset_audit.xlsx`, `data/audit/quality_report.xlsx`,
> `data/audit/data_dictionary.xlsx`, dan `data/audit/dataset_inventory.csv`.

Fase 1 (sumber A — Bank Indonesia SHPR) selesai dan diverifikasi terhadap file nyata.
Fase berikutnya (BPS IHPP, BP Tapera, dataset individual) menyusul.

Script audit: `scripts/audit_shpr.py` · perbandingan vintage: `scripts/compare_shpr_vintages.py`
Output mentah: `data/audit/shpr_audit_2026Q3.json`, `data/audit/shpr_audit_2025Q3.json`
Output long: `data/processed/shpr_index_2026Q3.csv`, `data/processed/shpr_growth_2026Q3.csv`

---

## A. Bank Indonesia — SHPR Pasar Primer (IHPR Primer)

### A.1 File yang diaudit

| File | Peran | Ukuran | Periode |
|---|---|---|---|
| `data/raw/bronze/shpr_series_2026Q3.xlsx` | vintage terbaru, dari `Data-Series-SHPR_Tw_III_2026.zip` (mtime member 2026-11-06) | 91.226 B | nas. 2019Q1–2026Q3; kota 2022Q2–2026Q3 |
| `data/raw/bronze/shpr_series_2025Q3.xlsx` | vintage lama, dari `shpr.zip` (mtime member 2025-11-06) | 97.044 B | nas. 2018Q1–2025Q3; kota 2022Q2–2025Q3 |
| `data/raw/bronze/bi_shpr_metadata_2022.pdf` | metadata survei (4 hlm) | 51.726 B | status update Desember 2022 |

### A.2 Struktur file (grid asli, apa adanya)

| Sheet | Baris × Kolom | Isi | Periode |
|---|---|---|---|
| TABEL 1 | 104 × 39 | Indeks harga nasional × tipe bangunan (KECIL/MENENGAH/BESAR/TOTAL) | 2019Q1–2026Q3 (31 triwulan) |
| TABEL 2 | 200 × 26 | Indeks harga per kota (18 kota + "GABUNGAN 18 KOTA") × tipe bangunan | 2022Q2–2026Q3 (18 triwulan) |
| TABEL 3 | 199 × 49 | Pertumbuhan QoQ (blok kiri) dan YoY (blok kanan) per kota × tipe | 2022Q2–2026Q3 |

Catatan: file Excel BI **berantakan secara struktural** — tahun ada di baris 6, label kuartal di baris 7
dengan ejaan tidak konsisten (`Q I`, `Q II`, `QIII`, `QIV`); baris judul kota menaruh nama di kolom C
sementara baris data tipe menaruh label di kolom D; ada blok terjemahan Inggris di kolom kanan
(`THE TYPE OF BUILDING`, `CITY`) yang menduplikasi data; baris "No." terlewat pada 2 kota
(Pekanbaru, Samarinda). Semua ini ditangani normalisasi di `scripts/audit_shpr.py`.

### A.3 Hasil ekstraksi

Tabel long yang dihasilkan (vintage 2026Q3):

| Tabel | Baris | Keterangan |
|---|---|---|
| `shpr_index_2026Q3.csv` | 1.492 | 124 nasional (4 seri × 31 triwulan) + 1.368 kota (76 seri × 18 triwulan) |
| `shpr_growth_2026Q3.csv` | 2.736 | 76 seri × 18 triwulan × 2 jenis pertumbuhan (QoQ, YoY) |

Kolom: `level`, `area`, `building_type`, `period`, `index_2018_100` (dan `growth_type`, `value`).

### A.4 Temuan kualitas

| No | Pemeriksaan | Hasil | Status |
|---|---|---|---|
| 1 | Jumlah baris × kolom | TABEL 1: 104×39, TABEL 2: 200×26, TABEL 3: 199×49 | OK |
| 2 | Missing value | 0 sel kosong pada tabel long (1.492 × 5 dan 2.736 × 5) | OK |
| 3 | Duplikasi | 0 duplikat kunci (`level`,`area`,`building_type`,`period`) pada index; 0 pada growth | OK |
| 4 | Nilai tidak valid (index ≤ 0 / > 300) | 0 nilai non-positif; rentang 97,18 – 132,70 | OK |
| 5 | Konsistensi satuan | Semua indeks dalam basis 2018=100; growth dalam persen | OK |
| 6 | Outlier pertumbuhan | 44 baris di luar pagar 3×IQR; rentang −3,19% … +13,84%; mayoritas `YoY` tipe KECIL/BESAR di 2024 (mis. SAMARINDA KECIL 2024Q2 +5,75%, BATAM BESAR 2023Q1 +5,82%) | PERHATIAN |
| 7 | Pertumbuhan nol | 321 baris bernilai 0,00% (perubahan harga nihil / pembulatan) | PERHATIAN |
| 8 | Nilai beruntun identik (carry-forward) | 46 dari 76 seri kota punya ≥2 triwulan beruntun dengan indeks identik; total 101 rangkaian | PERHATIAN |
| 9 | Konsistensi internal | Pertumbuhan yang dipublikasikan mereproduksi indeks: selisih maks **0,012 poin persentase** (hanya pembulatan 2 desimal), median 0,002 pp, 1.080 pasangan dicek | OK |
| 10 | Konsistensi antar-tabel | `NASIONAL` (TABEL 1) vs `GABUNGAN 18 KOTA` (TABEL 2): selisih maks **0,005 titik indeks** pada 14 triwulan yang sama | OK |
| 11 | Target ML tersedia? | **Tidak.** Hanya indeks. Tidak ada harga absolut (Rp/m2), luas tanah/bangunan, jumlah kamar, atau harga transaksi | FATAL untuk target |
| 12 | Kontinuitas seri | Vintage terbaru **membuang 2018Q1–Q4** (tahun dasar) → 16 baris nasional hilang dibanding vintage lama | PERHATIAN |
| 13 | Revisi antar-vintage | 1.168 dari 1.172 nilai overlap berubah, maks selisih **0,0101 titik indeks** → perubahan **hanya pembulatan** (vintage 2026 bulat 2 desimal, vintage 2025 presisi penuh). Tidak ada revisi metodologis | OK |

Temuan #12+#13 konsekuensinya: jangan membangun tabel long dari satu vintage saja.
Strategi: ambil vintage terbaru (data terkini) + arsipkan vintage lama untuk memulihkan 2018,
lalu harmonisasi presisi (bulat 2 desimal) agar delta revisi tidak terlihat sebagai perubahan harga.

### A.5 Kesesuaian dengan tujuan proyek

| Tujuan | Kesesuaian | Alasan |
|---|---|---|
| Regional Property Market Intelligence (tren harga per wilayah & periode) | **Ya, kuat** | Indeks bulanan? tidak — triwulanan, tapi cakupan 18 kota × 3 tipe × 18 triwulan + nasional sejak 2019Q1 (2022Q2 untuk kota) |
| Analisis supply & demand | **Tidak** | SHPR tidak memuat jumlah unit terjual dalam bulk data series (hanya di lampiran/laporan PDF); belum diekstrak |
| Individual Property Price Prediction | **Tidak** | Tidak ada variabel target harga per properti, tidak ada fitur properti individual (luas, kamar, lokasi granular). Indeks bersifat agregat per kota |

### A.6 Skor kelayakan (skala 0–4 per kriteria, bobot dalam persen)

Konteks penilaian: **Regional Property Market Intelligence**.

| Kriteria | Bobot | Skor | Kontribusi | Catatan |
|---|---|---|---|---|
| Relevansi dengan tujuan | 25% | 4 | 25,0 | Indikator resmi pasar primer, langsung merepresentasikan target analisis regional |
| Kelengkapan variabel | 20% | 2 | 8,0 | Ada area, tipe bangunan, periode, indeks, pertumbuhan; **tidak ada** harga absolut, luas, supply, transaksi |
| Kualitas & konsistensi | 20% | 3 | 15,0 | Nol missing/duplikat, konsistensi internal tinggi; risiko carry-forward (46 seri) dan pembulatan |
| Periode historis & jumlah observasi | 15% | 3 | 9,0 | 31 triwulan nasional, 18 triwulan kota (cukup, bukan panjang) |
| Kredibilitas sumber & legalitas | 10% | 3 | 6,0 | Sumber primer resmi, data agregat dinyatakan publik; **hak redistribusi belum eksplisit** |
| Kemudahan akses & otomatisasi | 10% | 4 | 10,0 | Static ZIP, URL berpola, tanpa API, tanpa autentikasi → ADF Web/Linked Service |
| **TOTAL** | 100% | — | **73,0 / 100** | — |

### A.7 Keputusan

| Sasaran keputusan | Hasil |
|---|---|
| Regional Property Market Intelligence | **FIT WITH FIXES** (73/100) |
| Individual Property Price Prediction (sebagai sumber fitur) | **FIT WITH FIXES** — hanya bisa jadi fitur makro per kota/periode (indeks harga kota, YoY) |
| Individual Property Price Prediction (sebagai target) | **NOT FIT** — tidak ada label harga per properti |

### A.8 Perbaikan yang wajib dikerjakan sebelum masuk Silver Layer

1. **Simpan dua vintage** (terbaru + arsip 2025) untuk memulihkan 2018Q1–Q4; buat tabel long dengan
   `vintage` sebagai kolom provenance.
2. **Harmonisasi presisi** ke 2 desimal (standar tampilan BI terbaru) dan catat aturan pembulatan.
3. **Beri flag quality** pada baris beruntun identik (`qc_flag = 'carried_forward'`) — jangan perlakukan
   sebagai kenaikan harga riil; opsi:konstruksi time-series (LOCF) untuk model.
4. **Jangan pakai sebagai target harga**;Jika target mutlak dibutuhkan, harus dari sumber harga per-unit (bagian D).
5. **Jangan pakai `shpr.zip` (bulk lama)** sebagai sumber primer — file itu tertinggal 4 triwulan
   (terakhir 2025Q3) meski laporan sudah terbit sampai 2026Q3. Ambil ZIP per-triwulan.
6. Tandai `0,00%` pada tabel pertumbuhan sebagai "perubahan tidak teramati", bukan "harga tetap persis".
7. Verifikasi hak penggunaan ulang (redistribusi) dengan BI sebelum publikasi/dashboard publik.
