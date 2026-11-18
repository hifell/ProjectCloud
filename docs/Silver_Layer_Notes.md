# Silver Layer Notes — Indonesia Housing Market Intelligence Platform

Dokumen ini menjelaskan keputusan teknis Silver Layer: environment, format, semantik data,
dan yang masih perlu diselesaikan sebelum masuk Azure.

---

## 1. Environment (terverifikasi 2026-11-15, lokal)

| Komponen | Versi/Status | Catatan |
|---|---|---|
| Python | 3.12 | env anaconda yang sudah ada |
| PySpark | 3.4.4 | terpasang |
| Delta Lake | **delta-core_2.12 2.4.0 + delta-storage 2.4.0** (JAR di `libs/`) | Spark 3.4 **tidak** kompatibel dengan Delta 3.x (Delta 3.x dibangun untuk Spark 3.5) |
| JDK | **Temurin 17.0.21 lokal di `tools/jdk-17.0.21+9`** | Spark 3.4 **gagal** dengan JDK 21 sistem (`java.nio.DirectByteBuffer.<init>(long,int)` dihapus di JDK 21). Pipeline mem-pin `JAVA_HOME` ke JDK 17 lokal, tidak mengubah sistem |
| Spark config | `local[2]`, driver 1500 MB, shuffle 4 partisi, UI off | agar muat di mesin 15 GB |
| Internet | dipakai hanya saat unduhan; pipeline Silver sepenuhnya offline | |

Mengapa Delta 2.4.0 dan bukan 3.x: Delta 3.0/3.1/3.2/3.3 semuanya menarik `spark-catalyst 3.5.0`
saat resolusi Ivy, bentrok dengan Spark 3.4.4 (`NoSuchMethodException: UnresolvedLeafNode`).
Delta 2.4.0 untuk Spark 3.4 diverifikasi **baca-tulis berhasil** (uji tulis/baca + `DESCRIBE DETAIL`).
Artefak JAR diambil dari Maven Central; salinan ada di `libs/` agar pipeline tetap offline.

**Langkah ke Azure**: di Databricks/ADF, Spark 3.4 tidak dipakai — pilih runtime Spark 3.5+
dengan Delta 3.2.x/3.3.x, atau naikkan Spark lokal ke 3.5.x lalu ganti coordinate Delta ke 3.2.1.
Kode tabel (nama kolom, tipe, partisi) tidak berubah, hanya coordinate JAR.

## 2. Struktur keluaran

```
data/silver/
├── bank_indonesia/   fact_price_index, fact_price_growth (+ sample CSV)
├── bps/              fact_housing_backlog, fact_housing_condition, fact_socioeconomic (+ sample CSV)
├── bp_tapera/        fact_supply_event, fact_supply_project_latest,
│                     fact_supply_province_latest_state, fact_supply_regency_latest_state,
│                     fact_supply_developer_latest_state,
│                     fact_supply_province_monthly_events, fact_supply_type_monthly_events
├── dimensions/       dim_province, dim_regency, dim_district, dim_geography,
│                     dim_period, dim_property_type, mapping_tapera_geography (+ CSV mirror)
└── validation/       silver_quality_report.xlsx, silver_validation_summary.md,
                      unmatched_geography.csv, mapping_tapera_geography.csv
```

Semua tabel Silver ditulis sebagai **Delta table** (mode overwrite + overwriteSchema) plus CSV
sample 50 baris agar mudah diperiksa tanpa Spark.

## 3. Master geografi

| Dimensi | Sumber kode | Jumlah | Status |
|---|---|---|---|
| `dim_province` | kode 2 digit BPS (payload statistics-table huntaputra provinsi) | 38 | verified |
| `dim_regency` | kode 4 digit BPS (payload statistics-table huntaputra kab/kota) | 514 | verified |
| `dim_district` | **tanpa kode resmi** — nama kecamatan dari Tapera, parent regency hasil mapping | 2.682 (2.561 terpetakan) | `name_matched_no_official_code` |
| `dim_geography` | gabungan + baris nasional (kode `99`) | 3.235 | verified |

Referensi: BPS Statistics Table (https://www.bps.go.id/id/statistics-table/2/MjY5OSMy/...),
referensi tahun 2025.

**Keterbatasan yang terverifikasi**: host `kemendagri.go.id`, `data.kemendagri.go.id`, dan
`kodewilayah.bps.go.id` tidak dapat diakses dari lingkungan ini (DNS gagal), dan BPS tidak
menyediakan daftar kode wilayah dalam format yang bisa diunduh. Karena itu **kode kecamatan
resmi tidak tersedia** dan sengaja tidak dikarang — `dim_district.geography_code` = NULL.
Menutupnya butuh master wilayah resmi (Kepmendagri 300.2.2-2430 Tahun 2025) atau API key BPS.

## 4. Pemetaan wilayah antar sumber

`mapping_tapera_geography.csv` memuat 4.147 baris (sumber: Tapera SUP-001/002/003,
BPS Statistik Perumahan 2026, BI SHPR dua vintage) dengan metode:

| Metode | Arti |
|---|---|
| `exact` | nama identik dengan nama resmi BPS |
| `normalized_prefix` / `compact` | identik setelah normalisasi (prefiks KAB/KOTA, spasi, titik) |
| `prefix_disambiguated` | kandidat jamak (mis. "Kota Bandung" vs "Kabupaten Bandung") diselesaikan memakai prefiks sumber |
| `manual_verified` | override manual, satu per satu diverifikasi terhadap daftar resmi BPS |
| `ambiguous` / `ambiguous_multi_region` | lebih dari satu kandidat → **tidak dipaksakan**, masuk daftar unresolved |
| `unmatched` | tidak ada kandidat → tetap unresolved |

Wilayah yang tidak terpetakan (tetap di `data/audit/unmatched_geography.csv`):
Tapera: `KAB KOTABARU`, `KAB KEPULAUAN TANIMBAR`, `KAB PASANGKAYU`; BPS: `Kab. Pasangkayu`,
`Kab. Kepulauan Tanimbar`; BI: `JABODEBEK-BANTEN` (multi-wilayah → ambiguous),
`GABUNGAN 18 KOTA` (agregat nasional → kode `99`).

## 5. Semantik BP Tapera (hasil audit, `data/audit/supply_data_semantics.md`)

- `updatedAt: Month` = **waktu pencatatan/pembaruan status**, bukan periode stok.
- Satu proyek muncul di banyak bulan (median 6, maks 62); `Subsidi-Terjual` **naik dan turun**
  antar bulan pada mayoritas proyek → baris-baris itu tidak menggambarkan satu populasi unit yang sama.
- Menjumlahkan antar bulan memberi angka **1,735×** lebih besar dari jumlah unit unik.
- Tidak ada id unit (id lokasi pun tidak dipublikasikan) → **stok historis tidak dapat direkonstruksi**.
- Yang boleh dibuat: `fact_supply_event` (rekaman status per proyek-bulan) dan
  `fact_supply_project_latest` (state terakhir per proyek).
- Semua agregat membawa `metric_basis` (`latest_recorded_state` / `event_sum_not_stock`) dan
  `is_stock_snapshot = false` agar tidak salah dipakai sebagai stok.
- `fact_supply_snapshot` historis **tidak dibuat** — membuatnya berarti data palsu.
- 29 kelompok kunci duplikat (59 baris) berasal dari dua `id_lokasi` berbeda dengan nama
 housing yang sama; ditandai `duplicate_grain_flag = true`, tidak dijumlahkan diam-diam.

Rekonsiliasi total rekaman unit: **3.390.013** (vintage terbaru) vs 3.390.002 pada audit
sebelumnya — selisih 11 unit karena data Tapera diperbarui di server (file diunduh ulang).

## 6. BI SHPR

- Dua vintage (2025Q3 dan 2026Q3) disimpan **terpisah** lewat kolom `vintage`; key
  `(period, area, building_type, vintage)`.
- Kedua vintage sudah pada tahun dasar yang sama (2018 = 100) sehingga tidak ada penggabungan
  lintas tahun dasar. Tahun dasar dicatat eksplisit di kolom `base_year`.
- Nilai berulang beruntun (carry-forward) **tidak dihapus**, ditandai `qc_flag = carried_forward`
  (417 baris index).
- Anomali sumber: 4 sel (SAMARINDA 2022Q3, keempat tipe) pertumbuhan QoQ tidak rekonstruksi dari
  indeks (selisih maks 0,3399 pp). Terjadi di kedua vintage dan tepat pada triwulan perubahan
  tahun dasar → berasal dari BI, bukan transformasi. Nilai dipertahankan apa adanya.
- Rekonsiliasi baris: sumber = Silver (2.680 index; 4.864 growth), nol baris hilang.

## 7. BPS

- Semua indikator **tahunan**; tidak ada konversi ke triwulanan.
- `geography_level` memisahkan provinsi dan kabupaten/kota; keduanya tidak digabung.
- Wilayah hilang dari ekstraksi PDF **tidak diisi estimasi**: 494 dari 514 wilayah BPS hadir pada
  Tabel 2.2/2.4, 28 hilang akibat pemenggalan watermark BPS di dalam PDF.
- Indikator: backlog 1 & 2 (persen + ribu RT), hunian layak, luas lantai ≥7,2 m², sanitasi layak,
  air minum layak, status kepemilikan, pengeluaran per kapita, proporsi milik vs sewa kontrak.

## 8. Validasi

`scripts/validate_silver.py` menjalankan 11 kelompok pemeriksaan: schema, data type (kode
wilayah string, tanpa akhiran `.0`, tanpa stringified-null/artefak pickle), null, duplicate key,
referential integrity, pemetaan geografi, validasi periode, rekonsiliasi baris sumber→Silver,
rekonsiliasi nilai numerik, Delta read-back di Spark session BARU, dan checksum raw.

Laporan final (lokasi utama sesuai permintaan):

| File | Isi |
|---|---|
| `data/audit/silver_validation_summary.md` | ringkasan 11 kelompok pemeriksaan + status per kategori |
| `data/audit/silver_quality_report.xlsx` | sheet: checks, reconciliation, schema, delta_readback, table_inventory, mapping_audit |
| `data/audit/silver_reconciliation.csv` | rekonsiliasi sumber→Silver (baris & nilai) |
| `data/audit/silver_schema_report.csv` | per kolom: tipe Spark, null, sampel nilai, penanda kolom kode |
| `data/audit/unmatched_geography.csv` | wilayah yang belum terpetakan |

Salinan disimpan juga di `data/silver/validation/`. Pipeline tidak boleh lolos kalau ada ERROR.

## 9. Menjalankan ulang

```bash
python3 scripts/run_silver_pipeline.py           # idempotent
python3 scripts/run_silver_pipeline.py --clean   # hapus tabel lama lalu bangun ulang
```

Setiap langkah juga bisa dijalankan sendiri, misalnya:
`python3 scripts/build_silver_bi.py`.
Log lengkap: `data/audit/silver_pipeline.log`; riwayat run: `data/audit/silver_pipeline_runs.csv`.

## 10. Yang belum selesai sebelum masuk Azure

1. Master wilayah resmi (kode kecamatan) — butuh dokumen Kemendagri atau API key BPS.
2. API key BPS untuk seri multi-tahun (IHPP, backlog per tahun).
3. Representativitas tabel BPS 514 yang tidak memuat 3 wilayah Tapera → perlu konfirmasi terhadap
   Kepmendagri 2025.
4. `id_lokasi` Tapera tidak dipublikasikan → duplikasi grain 29 kelompok perlu aturan bisnis
   (pilih mana yang benar) sebelum agregasi final.
5. Definisi stok Tapera masih perlu konfirmasi ke BP Tapera (portal tidak memuat halaman
   "Ketentuan Penggunaan"; menu "Panduan" adalah tautan mati).
6. Pemisahan tabel Silver untuk market-segment primer vs sekunder (saat ini baru primer).
