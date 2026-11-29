# Data Handoff untuk Anggota 2 (Data Analyst & Frontend Developer)

Dokumen ini adalah kontrak akses data untuk layer Gold. Target pembaca:
Anggota 2 yang membangun dashboard/analisis. **Person 1 tidak membangun
frontend** - berikut adalah data yang tersedia, cara membacanya, dan batas
pemakaiannya.

> **Batas dokumen ini.** Isinya mencakup data, query, dan visualisasi.
> Pembuatan model prediksi, evaluasi model, drift/retraining, dan API
> prediksi adalah jobdesk **Anggota 3** - lihat
> `docs/anggota_3_ml_handoff.md`. Kalau kamu butuh angka prediksi untuk
> ditampilkan di dashboard, ambil dari API prediksi milik Anggota 3, bukan
> menghitung sendiri di frontend.

---

## 1. Di mana datanya

| Kebutuhan | Lokasi |
|---|---|
| Data siap pakai | `data/gold/parquet/<nama_tabel>.parquet` (Parquet + snappy) |
| Kamus data lengkap | `docs/gold_final_data_dictionary.md` |
| Panduan pipeline | `docs/local_pipeline_guide.md` |
| API lokal (opsional) | `python3 scripts/gold_api.py --serve --port 8080` |
| Contoh query | Bagian 5 dokumen ini |

Semua tabel Gold **sudah divalidasi** (validator kontrak: 124 PASS / 4 WARNING /
0 FAIL; WARNING = keputusan manusia yang belum ditandatangani). Status keputusan
manusia ada di kolom `decision_status` - baca bagian 7.

Dua tabel turunan Bank Indonesia (`gold_price_index`, `gold_price_growth`) **sudah
ikut di-commit** ke repo (keputusan owner 2026-11-29; repo tetap private - lihat
`docs/data_distribution_policy.md`). Jadi seluruh 10 tabel Gold tersedia setelah
clone, endpoint harga aktif, dan validator tidak menandai SKIPPED.

---

## 2. Tabel yang tersedia

| Tabel | Isi | Baris | Grain |
|---|---|---|---|
| `dim_geo` | Dimensi wilayah (level, kode, status) | 3.235 | satu baris per wilayah |
| `dim_period` | Periode unified (quarter/month/annual) | 117 | satu baris per (period_type, period_key) |
| `dim_wilayah_successor` | Metadata perubahan nama wilayah | 32 | satu baris per (nama_baru, nama_lama) |
| `gold_price_index` | Indeks harga properti BI | 2.680 | (area, building_type, period, vintage) |
| `gold_price_growth` | Pertumbuhan indeks (qoq/yoy) | 4.864 | (…, growth_type) |
| `gold_housing_backlog` | Backlog 1 & 2 | 2.212 | (wilayah, occurrence, tipe backlog, tahun) |
| `gold_housing_condition` | Kondisi perumahan | 1.148 | (wilayah, indikator, tahun) |
| `gold_socioeconomic` | Daya beli & kepemilikan | 623 | (wilayah, indikator, subkategori, tahun) |
| `gold_supply_project_latest` | Status terakhir proyek Tapera | 34.470 | (perumahan, pengembang, tipe, kecamatan) |
| `gold_geography_exceptions` | Karantina baris bermasalah | 14 | per (tabel, jenis, wilayah) |

---

## 3. Kunci dan relasi antar tabel

```
dim_geo (geography_code)  <-- join fact Gold (hanya bila is_official_code = true)
dim_period (period_key)   <-- gold_price_index / gold_price_growth (period_type='quarter')
                            <-- gold_supply_project_latest (period_type='month', dari state_as_of)
dim_geo (regency_code)    <-- gold_supply_project_latest
dim_wilayah_successor     -- TIDAK boleh dipakai sebagai kunci join
```

Aturan join yang wajib dijaga:

1. Join geografi **hanya** lewat `geography_code` yang `is_official_code=true`.
2. Join tidak boleh_generate baris ganda. Verifikasi: jumlah baris sebelum join
   = jumlah baris sesudah join (sudah diuji untuk semua fact Gold).
3. `geography_code` NULL berarti **tidak ada kode resmi** - jangan diisi
   sendiri, jangan dicocokkan dengan fuzzy match di sisi consumption.
4. Tabel fact BPS tidak punya `period_key` triwulan; pakai
   `observation_year` + `observation_period_type='annual'`.
5. **Jangan join dengan kode NULL.** `pandas.merge` mencocokkan NULL dengan
   NULL, jadi `dim_geo` (2.682 baris tanpa kode) x `gold_supply_project_latest`
   (10 baris tanpa kode) menghasilkan fanout. Filter NULL dulu, atau pakai
   `how='left'` lalu filter hasil dengan kode tidak null.
6. Join `dim_geo` untuk supply sebaiknya filter `geography_level='regency'`
   (kode kabupaten). Kode di `dim_geo` unik, jadi tanpa filter ini tidak terjadi
   fanout - tapi hasil join tetap lebih mudah dibaca kalau dibatasi ke regency.

---

## 4. Contoh kasus penggunaan yang didukung

| Kebutuhan | Tabel | Catatan penting |
|---|---|---|
| Indeks harga per kota | `gold_price_index` | filter `area` (label area BI) + `building_type` + `vintage` |
| Perbandingan antar kota & tipe bangunan | `gold_price_index` | `series_type` = `city` / `national` / `multi_city_aggregate` |
| Pertumbuhan harga | `gold_price_growth` | `growth_type` = `qoq` / `yoy`, `growth_value_pct` = persen |
| Tren historis | `gold_price_index` + `gold_price_growth` | join via `period` (quarter) |
| Backlog & kondisi perumahan | `gold_housing_backlog`, `gold_housing_condition` | dua tipe backlog **tidak boleh dijumlahkan** |
| Data supply valid | `gold_supply_project_latest` | status terakhir tercatat, **bukan stok** |
| Data prediksi | - | **belum ada model tervalidasi** - itu keluaran API prediksi milik **Anggota 3** (`docs/anggota_3_ml_handoff.md`). Sambil menunggu, pakai `is_forecasting_eligible` pada `gold_price_growth` sebagai pagar |
| Filter wajib saat pakai tabel harga | `gold_price_index`, `gold_price_growth` | `vintage` (jangan gabung 2 vintage), `series_type`, `qc_flag`, `is_forecasting_eligible` - detail lengkap di `docs/anggota_3_ml_handoff.md` §4 |

---

## 5. Contoh query

```python
import pandas as pd
P = "data/gold/parquet/"

# a. Indeks harga Bandung, tipe TOTAL, vintage terbaru
idx = pd.read_parquet(P + "gold_price_index.parquet")
a = idx[(idx.area == "BANDUNG") & (idx.building_type == "TOTAL")
        & (idx.vintage == "2026Q3")][["period", "year", "quarter", "index_value"]]
a.sort_values("period")

# b. Perbandingan semua kota pada triwulan tertentu
b = idx[(idx.building_type == "TOTAL") & (idx.period == "2026Q3")
        & (idx.vintage == "2026Q3") & (idx.series_type == "city")]
b[["area", "geography_code", "index_value"]]

# c. PertumbuhanYoY + pengecualian anomali
g = pd.read_parquet(P + "gold_price_growth.parquet")
c = g[(g.area == "SAMARINDA") & (g.growth_type == "yoy")
      & (g.vintage == "2026Q3")][["period", "growth_value_pct",
                                 "anomaly_flag", "is_forecasting_eligible"]]

# d. Backlog per wilayah (tipe terpisah!)
bl = pd.read_parquet(P + "gold_housing_backlog.parquet")
d = bl[(bl.geography_level == "regency") & (bl.backlog_type == "backlog_1")
       & (bl.observation_year == 2026)][["geography_name", "geography_code",
                                          "backlog_pct", "backlog_households_thousand"]]

# e. Supply Tapera per kabupaten (status terakhir, bukan stok)
sup = pd.read_parquet(P + "gold_supply_project_latest.parquet")
e = sup[(sup.regency_code == "3273") & (sup.state_year == 2026)]

# f. Periode terunified
per = pd.read_parquet(P + "dim_period.parquet")
per[per.period_type == "month"].head()
```

API HTTP (setelah `python3 scripts/gold_api.py --serve --port 8080`):

```bash
curl "http://127.0.0.1:8080/price-index?area=BANDUNG&building_type=TOTAL&limit=50"
curl "http://127.0.0.1:8080/price-trend?area=BANDUNG&building_type=TOTAL"
curl "http://127.0.0.1:8080/backlog?observation_year=2026&backlog_type=backlog_1&limit=20"
curl "http://127.0.0.1:8080/tables"
```

---

## 6. NULL dan batas penggunaan

| Kasus | Arti | Aturan |
|---|---|---|
| `geography_code` NULL | tidak ada kode wilayah resmi | jangan dipaksa; lihat `gold_geography_exceptions` |
| `backlog_pct` / `backlog_households_thousand` NULL (36 baris) | nilai sumber hilang (NA/dash/ellipsis) | **NULL bukan 0**; abaikan, jangan dijumlahkan sebagai 0 |
| `gold_price_growth.growth_value_pct` | tidak pernah NULL | aman |
| `gold_supply_project_latest.regency_code` NULL (10 baris) | KAB PASANGKAYU (9) + KAB KEPULAUAN TANIMBAR (1): belum ada kode resmi di registry CACM | jangan di-fill |
| `gold_supply_project_latest.asosiasi` NULL (475 baris) | asosiasi tidak diisi sumber | normal |
| `dim_geo.geography_code` NULL (2.682 district) | kecamatan tidak punya kode resmi | district tidak pernah join-eligible |

Kolom `regency_code_source` pada `gold_supply_project_latest` menandai asal kode:
`silver_fact` (kode dari Silver) atau `gold_validated_mapping` (kode diisi di
layer Gold dari registry CACM tervalidasi - 24 baris KAB KOTABARU -> 6302).
Keduanya sudah terverifikasi terhadap `dim_geo` dan bisa di-join.

Batas yang **tidak boleh** dilanggar:

1. **Indeks tidak additive** - jangan `sum`/`avg` `index_value` antar kota.
2. **Backlog 1 + Backlog 2 tidak boleh dijumlahkan** - dua indikator berbeda.
3. **Persen tidak boleh dijumlahkan** (kondisi perumahan, sosioekonomi).
4. **`total_units_recorded` di tabel supply bukan stok** - jangan dijumlahkan
   menjadi "rumah belum terjual".
5. **Dua panel sosioekonomi berbeda tahun** (2026 expenditures vs 2023 ownership)
   tidak boleh digabung dalam satu analisis tanpa menyebut unitnya.
6. **16 baris anomali SAMARINDA** (`anomaly_flag='anomaly_rebase_2002_2018'`)
   sebaiknya dikeluarkan dari model/forecast (`is_forecasting_eligible=false`).
7. **GABUNGAN 18 KOTA dan JABODEBEK-BANTEN** adalah agregat multi-wilayah:
   `geography_code` NULL, `series_type='multi_city_aggregate'`. Jangan
   diperlakukan sebagai satu kota.

---

## 7. Provenance

Setiap baris fact Gold membawa `source_table`, `source_file`, `source_dataset`,
`source_institution`, `retrieved_at_utc`, dan `metric_class`/`metric_basis`.
Sumber primer: Bank Indonesia (SHPR/IHPR Primer), BPS (StatPer & tabel
statistik), BP Tapera (SUP-001). Raw source tetap ada di `data/raw/` dan
checksum-nya diverifikasi tiap run pipeline (`data/metadata/checksums.csv`).

---

## 8. Status keputusan yang belum final

Tabel berikut dibangun dengan substansi keputusan yang **terdokumentasi**,
tetapi belum ditandatangani manusia. Kolom `decision_status` menandainya:

| Tabel | `decision_status` | Yang belum final |
|---|---|---|
| `dim_geo` | `provisional_pending_D1f` | primary key final (D1-f). Grain & surrogate dipakai nilai terbukti-unik |
| `dim_wilayah_successor` | `provisional_pending_D1` | status masuk Gold (D1-b) |
| `dim_period` | `provisional_pending_D1` | persetujuan masuk Gold |
| `gold_price_index` | `approved_contract_A` | kontrak disetujui |
| `gold_price_growth` | `provisional_pending_D4` | aturan anomali rebase 2002-2018 (D4) |
| `gold_housing_backlog` | `provisional_pending_D2` | kontrak backlog (D2) |
| `gold_housing_condition` | `approved_contract_D` | kontrak disetujui |
| `gold_socioeconomic` | `approved_contract_E` | kontrak disetujui |
| `gold_supply_project_latest` | `provisional_pending_D3_D3g` | tabel proyek (D3) + kosakata `metric_basis` (D3-g) |

Perubahan keputusan di masa depan hanya mengubah build Gold (bukan Silver),
jadi re-run `python3 scripts/run_gold_pipeline.py --force` cukup.

---

## 9. Yang belum tersedia (bisa diminta ke Person 1)

- Model prediksi harga (belum ada model tervalidasi) - jobdesk Anggota 3,
  keluaran lewat API prediksinya.
- Tabel supply event bulanan (`gold_supply_project_event`) dan agregat
  provinsi/kabupaten per bulan (butuh D3 disetujui).
- Snapshot resmi Tapera per wilayah (SUP-002/003) - status OPEN.
- Data BI di luar SHPR Primer (IHPP CPI, dsb.) - tidak diimpor.
- Harga satuan per unit properti (data listing) - ditolak di
  `docs/Dataset_Decision.md`; yang tersedia hanya indeks.
