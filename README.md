# Indonesia Housing Market Intelligence Platform

Layer data (Raw → Bronze → Silver → **Gold**) untuk menilai harga properti,
backlog & kondisi perumahan, dan supply perumahan di Indonesia.
Sumber primer: **Bank Indonesia** (SHPR/IHPR Primer), **BPS** (StatPer 2026,
IHPP 2025), **BP Tapera** (Data Supply Perumahan SUP-001 s.d. SUP-007).

Versi ini adalah hasil kerja **Anggota 1 (Data Engineering)**, versi siap dipakai
Anggota 2 (Data Analyst & Frontend Developer) tanpa perlu menjalankan pipeline
dari awal.

---

## 1. Tujuan proyek

1. Menyediakan tabel Gold tervalidasi (Parquet) untuk analisis harga properti,
   backlog perumahan, kondisi perumahan, dan supply Tapera.
2. Menyediakan API lokal stabil untuk dashboard, dengan inti dispatch yang bisa
   dipindahkan ke Azure Functions tanpa mengubah frontend.
3. Menjaga jejak audit penuh: provenance per baris, keputusan data terdokumentasi,
   dan validator kontrak otomatis.

## 2. Pembagian jobdesk

| Anggota | Jobdesk | Status |
|---|---|---|
| Anggota 1 | Pipeline Raw→Bronze→Silver→Gold, validator, kamus data, API inti, dokumentasi | **Selesai (local-first)** |
| Anggota 2 | Analisis data, dashboard/frontend, model prediksi, interpretasi | **Mulai di repo ini** |
| Tim infra (Ops) | Deployment Azure, CI/CD, scheduling, hardening API | Tertunda (lihat `docs/person_1_completion_report.md` §7) |

Anggota 2 **tidak perlu** menjalankan ulang Raw→Silver→Gold. Dataset Gold sudah
siap di `data/gold/parquet/`.

## 3. Struktur direktori

```
.
├── data/
│   ├── gold/parquet/        # 10 tabel Gold (Parquet, snappy)  <- inti untuk Anggota 2
│   ├── metadata/            # source registry, checksum raw
│   └── audit/gold/          # log, fingerprint, hasil validator
├── docs/                    # panduan pipeline, kamus data, handoff, laporan uji
├── scripts/                 # pipeline, builder Gold, validator, API
├── libs/                    # jar Delta (untuk pipeline Silver penuh)
├── requirements.txt            # dependency inti (pandas/pyarrow/numpy)
├── requirements-pipeline.txt   # opsional: pyspark untuk pipeline penuh
└── .env.example
```

Tabel Gold:

| Tabel | Isi | Baris |
|---|---|---|
| `dim_geo` | Dimensi wilayah (level, kode, status) | 3.235 |
| `dim_wilayah_successor` | Metadata perubahan nama wilayah | 32 |
| `dim_period` | Periode unified (quarter/month/annual) | 117 |
| `gold_price_index` | Indeks harga properti (BI) | 2.680 |
| `gold_price_growth` | Pertumbuhan qoq/yoy (BI) | 4.864 |
| `gold_housing_backlog` | Backlog 1 & 2 (BPS) | 2.212 |
| `gold_housing_condition` | Kondisi perumahan (BPS) | 1.148 |
| `gold_socioeconomic` | Daya beli & kepemilikan (BPS) | 623 |
| `gold_supply_project_latest` | Status terakhir proyek (Tapera) | 34.470 |
| `gold_geography_exceptions` | Karantina baris bermasalah | 13 |

> Dua tabel turunan Bank Indonesia (`gold_price_index`, `gold_price_growth`) berada
> di jalur distribusi terpisah - baca `docs/data_distribution_policy.md`.

## 4. Persyaratan

- Python 3.10+ (terverifikasi 3.12)
- `pandas`, `pyarrow`, `numpy` (lihat `requirements.txt`). Dependency pipeline
  penuh (pyspark) dipisah di `requirements-pipeline.txt`
- JDK 17 **hanya** bila menjalankan pipeline Silver/Gold penuh (Spark 3.4.4 +
  Delta 2.4.0 tidak kompatibel JDK 21). Untuk baca Parquet + API, JDK tidak
  diperlukan.
- Tidak ada Azure / akun cloud / biaya berbayar.

## 5. Clone & environment

```bash
git clone https://github.com/hifell/ProjectCloud.git
cd ProjectCloud

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Repository ini **Private**: akses butuh collaborator (lihat §12).

## 6. Mendapatkan dataset Gold

Dataset Gold sudah ada di repo pada `data/gold/parquet/` (8 dari 10 tabel).

Dua tabel turunan BI (`gold_price_index.parquet`, `gold_price_growth.parquet`)
tidak ikut di-commit karena hak redistribusinya belum terverifikasi
(`docs/data_distribution_policy.md`). Setelah dua file itu ada di folder,
seluruh endpoint dan seluruh uji validator aktif penuh.

Cara memperolehnya (pilih salah satu):

1. **Transfer terpisah dari Anggota 1** (paling cepat):

   ```bash
   cp <jalur>/gold_price_index.parquet  data/gold/parquet/
   cp <jalur>/gold_price_growth.parquet data/gold/parquet/
   ```

2. **Unduh ulang dari sumber publik BI**, lalu bangun ulang dengan pipeline
   (`docs/local_pipeline_guide.md`).

Sebelum dua file itu tersedia:
- `python3 scripts/gold_api.py --selftest` tetap **14/14 OK**; endpoint harga
  (`/price-index`, `/price-growth`, `/price-trend`, `/city-comparison`)
  membalas HTTP 503 dengan pesan `table_not_available_in_repo`.
- `python3 scripts/validate_gold.py` melaporkan **2 SKIPPED** (bukan FAIL) untuk
  dua tabel tersebut; sisanya tetap diuji.

Cek isi folder:

```bash
ls -la data/gold/parquet/
```

## 7. Menjalankan API

```bash
python3 scripts/gold_api.py --serve --port 8080
```

Endpoint utama:

| Endpoint | Fungsi |
|---|---|
| `/health` | Status layanan |
| `/tables` | Daftar tabel + jumlah baris |
| `/price-index` | Indeks harga per kota |
| `/price-growth` | Pertumbuhan qoq/yoy |
| `/price-trend` | Tren historis |
| `/city-comparison` | Perbandingan kota |
| `/backlog` | Backlog perumahan |
| `/housing-condition` | Kondisi perumahan |
| `/socioeconomic` | Data sosioekonomi |
| `/supply` | Supply Tapera (status terakhir) |
| `/geo`, `/periods`, `/exceptions` | Dimensi & karantina |

Contoh:

```bash
curl "http://127.0.0.1:8080/tables"
curl "http://127.0.0.1:8080/price-index?area=BANDUNG&building_type=TOTAL&limit=50"
curl "http://127.0.0.1:8080/price-trend?area=BANDUNG&building_type=TOTAL"
curl "http://127.0.0.1:8080/backlog?observation_year=2026&backlog_type=backlog_1&limit=20"
```

Inti API ada di fungsi `route(method, path, params)` pada `scripts/gold_api.py`,
dipakai oleh handler stdlib. Fungsi inilah yang dipetakan 1:1 ke Azure Functions
nanti tanpa mengubah frontend.

## 8. Selftest

```bash
# selftest API (14 rute)
python3 scripts/gold_api.py --selftest

# validator kontrak Gold (127+ uji: schema, join, NULL, anomaly, provenance)
python3 scripts/validate_gold.py
```

Validator menulis hasil ke `data/audit/gold/gold_validation.json`.
Status terakhir (lengkap, 10 tabel): **PASS=124, WARNING=4, FAIL=0**.
WARNING = keputusan data yang masih menunggu tanda tangan manusia, bukan
kegagalan. Jika dua tabel BI belum tersedia, hasilnya **PASS=97, WARNING=3,
SKIPPED=2, FAIL=0**.

## 9. Baca Gold Parquet langsung

```python
import pandas as pd

P = "data/gold/parquet/"
idx = pd.read_parquet(P + "gold_price_index.parquet")
bl = pd.read_parquet(P + "gold_housing_backlog.parquet")
sup = pd.read_parquet(P + "gold_supply_project_latest.parquet")

bandung = idx[(idx.area == "BANDUNG") & (idx.building_type == "TOTAL")
              & (idx.vintage == "2026Q3")][["period", "index_value"]]
```

## 10. Dokumentasi

| Dokumen | Isi |
|---|---|
| `docs/gold_final_data_dictionary.md` | Kamus data lengkap per tabel (kolom, tipe, NULL, peran, contoh) |
| `docs/anggota_2_data_handoff.md` | Kontrak akses data, relasi, contoh query, aturan agregasi |
| `docs/local_pipeline_guide.md` | Cara menjalankan pipeline, idempotensi, backup, troubleshooting |
| `docs/local_pipeline_test_report.md` | Hasil uji end-to-end + bukti Silver/Raw tak berubah |
| `docs/person_1_completion_report.md` | Ringkasan penyelesaian, backlog, item deferred ke cloud |
| `docs/data_distribution_policy.md` | Kebijakan lisensi & jalur distribusi per sumber |

## 11. Aturan penggunaan data (WAJIB dibaca)

**Backlog**
- Jangan menjumlahkan `backlog_1` dan `backlog_2` - dua indikator berbeda.
- 36 baris NULL **bukan** nilai nol; abaikan, jangan dijumlahkan sebagai 0.
- Definisi backlog masih **provisional** (menunggu keputusan D2).

**Supply**
- `gold_supply_project_latest` = **status terakhir tercatat**, bukan stok rumah
  tersedia. Jangan menjumlahkannya menjadi "rumah belum terjual".
- 10 baris tanpa `regency_code` (KAB PASANGKAYU 9 + KAB KEPULAUAN TANIMBAR 1)
  tetap dikecualikan dari agregasi kabupaten.
- Jangan memaksakan mapping untuk wilayah yang belum terverifikasi.

**Forecasting**
- Baris SAMARINDA dengan `is_forecasting_eligible=false` (16 baris, anomali
  rebase 2002-2018) harus dikeluarkan dari model forecasting.

**Join**
- Filter nilai NULL **sebelum** `pandas.merge`.
- `pandas.merge` dapat mencocokkan NULL dengan NULL dan menyebabkan fanout.
- Validasi jumlah baris sebelum dan sesudah join.

**Governance**
- D1-f, D2, D3/D3-g, D4 masih menunggu keputusan final.
- Jangan mengubah definisi metrik tanpa persetujuan.
- Jangan membuat klaim stok, keterjangkauan, atau return investasi yang tidak
  didukung data.

Rincian lengkap: `docs/anggota_2_data_handoff.md`.

## 12. Contributor baru

Repository private: pemilik perlu menambahkan collaborator melalui
**GitHub → Settings → Collaborators** (menu "Add people"), lalu collaborator
melakukan clone dengan akun GitHub-nya.
