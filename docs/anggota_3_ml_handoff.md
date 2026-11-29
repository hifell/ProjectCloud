# Data Handoff untuk Anggota 3 (Data Scientist & Backend/ML Engineer)

Dokumen ini adalah kontrak akses data untuk **model prediksi**. Berbeda dengan
`docs/anggota_2_data_handoff.md` (untuk dashboard/analisis), dokumen ini
berisi tabel, filter, dan batasan yang relevan khusus untuk **training,
evaluasi, drift, dan retraining**.

Semua angka di bawah ini sudah diverifikasi terhadap isi Parquet saat
2026-11-29. Table data Gold tidak berubah tanpa versioning; kalau rebuild,
cek `data/audit/gold/gold_fingerprint.json`.

---

## 1. Ringkasan: apa yang bisa dan tidak bisa diprediksi

| Tujuan | Status | Catatan |
|---|---|---|
| Tren harga regional per kota | **Bisa** | Ini target paling realistis. `gold_price_index` = indeks 2018=100 per kota x tipe bangunan x triwulan |
| Prediksi harga **individual** (per unit properti) | **Belum bisa** | Tidak ada data harga satuan di repo. Data sumber = indeks, backlog, kondisi, supply. Sumber listing satuan ditolak (`docs/Dataset_Decision.md`) |
| Klasifikasi/segmentasi wilayah | **Bisa** | Fitur sosial-ekonomi + backlog + kondisi per kota |

**Konsekuensi untuk desain model:** target yang tersedia hanyalah
`index_value` (indeks) dan `growth_value_pct` (pertumbuhan), bukan rupiah.
Prediksi "harga individual" harus didefinisikan ulang sebagai prediksi indeks
untuk (kota x tipe bangunan x horizon), atau sebagai prediksi pertumbuhan
percen. Menyebut hasilnya "prediksi harga" tanpa penjelasan ini akan
menyesatkan dosen.

---

## 2. Tabel yang dipakai

| Tabel | Peran | Baris | Grain | Cakupan untuk 17 kota BI |
|---|---|---|---|---|
| `gold_price_index` | **Target** | 2.680 | (area, building_type, period, vintage) | 1.224 baris (17 kota x 4 tipe x 18 triwulan 2022Q2-2026Q3) |
| `gold_price_growth` | Fitur (lagged) | 4.864 | (…, growth_type) | 2.440 baris (1.220 qoq + 1.220 yoy) |
| `gold_housing_backlog` | Fitur | 2.212 | (level, nama, occurrence, tipe backlog, tahun) | 68 baris - 17 kota ter-cover penuh, tahun 2025 & 2026, `backlog_1` & `backlog_2` |
| `gold_housing_condition` | Fitur | 1.148 | (level, nama, indikator, tahun) | 34 baris - 17 kota, tahun 2025, indikator `hunian_layak` & `luas_lantai_ge7_2` |
| `gold_socioeconomic` | Fitur | 623 | (level, nama, indikator, subkategori, tahun) | 17 baris - 17 kota, tahun 2026, **hanya** `pengeluaran_per_kapita` |
| `gold_supply_project_latest` | Fitur (supply) | 34.470 | (perumahan, pengembang, tipe, kecamatan) | 2.947 baris via `regency_code` |
| `dim_geo` | Master join | 3.235 | satu baris per wilayah | 17 kode kota + district-nya |

Lokasi file: `data/gold/parquet/<nama_tabel>.parquet` (Parquet + snappy).
Skema lengkap: `docs/gold_final_data_dictionary.md`.

**Keterbatasan cakupan fitur yang harus/work with:**

- `gold_socioeconomic`: indikator `proporsi_milik_dan_sewa` **tidak** mencakup
  17 kota BI (hanya wilayah lain). Untuk kota, satu-satunya fitur sosial-ekonomi
  yang tersedia = `pengeluaran_per_kapita` (tahun 2026).
- `gold_housing_condition` hanya tersedia untuk tahun 2025. Tidak ada seri waktu kondisi.
- `gold_housing_backlog` 2 tahun (2025, 2026) - bukan panel waktu panjang.

---

## 3. Kunci join

Semua tabel fitur punya `geography_code` = kode kabupaten/kota BPS (2 digit
kota + 2 digit provinsi, mis. Surabaya `3578`). `gold_price_index` dan
`gold_price_growth` juga punya `geography_code` yang sama.

```python
KOTA_BI = set(
    price_index[(price_index.series_type == "city")
                & (price_index.vintage == "2026Q3")]
    .geography_code.dropna()
)
```

- **17 kota** punya kode di vintage 2026Q3, semuanya `geography_match_status ==
  "matched"` dan `is_official_code == True`.
- Ada 18 area kota kalau kedua vintage digabung; 1 area hanya punya seri di
  vintage 2025Q3. Pakai satu vintage saja (lihat §4).
- `dim_geo` punya `geography_code` yang sama untuk level `regency`; pakai
  `dim_geo[dim_geo.geography_level == "regency"]` kalau butuh atribut wilayah.
- `gold_supply_project_latest` memakai nama kolom `regency_code` (bukan
  `geography_code`).

**Jebakan pandas:** `merge` mencocokkan NULL dengan NULL, jadi join `dim_geo`
dengan baris berkode NULL akan fan-out (baris mengganda). Selalu filter
`notna()` sebelum join. Ini sudah pernah jadi bug di layer Silver.

---

## 4. Filter wajib (6 jebakan)

Kalau dilewati, angka modelmu jadi bohong. Semuanya sudah dipoles di
`gold_price_growth`, tapi tidak di-`gold_price_index`.

| # | Jebakan | Gejala kalau dilanggar | Filter |
|---|---|---|---|
| 1 | **Indeks, bukan harga** | `index_value` basis 2018=100 (`base_year` seragam 2018). Tidak ada rupiah | Jangan namai output "harga" tanpa catatan bahwa itu indeks |
| 2 | **Dua vintage tumpang tindih** | 1.492 baris (2026Q3) + 1.188 baris (2025Q3). Periode sama muncul 2x -> model dilatih data duplikat | `vintage == "2026Q3"` |
| 3 | **16 baris SAMARINDA** | Rebase metodologi 2002->2018 bikin lompatan palsu; model belajar artefak, bukan pasar | `is_forecasting_eligible == True` (di growth), `anomaly_flag == "none"` |
| 4 | **256 baris multi-kota** | `series_type == "multi_city_aggregate"` (GABUNGAN 18 KOTA, JABODEBEK-BANTEN). Bukan entitas kota, `geography_code` NULL | `series_type == "city"` |
| 5 | **253 baris `carried_forward`** | Nilai bukan observasi baru (diteruskan periode sebelumnya), hanya di vintage 2026Q3 | `qc_flag == "ok"` |
| 6 | **Growth published vs recomputed** | `growth_value_pct` (dipublikasikan BI) lengkap, 0 NULL. `growth_recomputed_pct` (hitung ulang dari index) **NULL untuk 612 dari 2.440 baris (25%)** - tidak bisa dihitung tanpa observasi sebelumnya. `delta_pp` mengukur selisihnya, dan **1.585 dari 2.440 baris punya selisih ≠ 0** | Pakai `growth_value_pct` + hitung qoq/yoy sendiri dari `index_value`. Simpan `growth_recomputed_pct` hanya sebagai kolom konsistensi, bukan fitur utama |

Contoh: baris YOGYAKARTA MENENGAH 2025Q3 -> published `4.112709`,
recomputed `4.112709`, `delta_pp = 0`. Tapi baris lain punya selisih
(`0.370` vs `0.373167`, `delta_pp = -0.003167`).

---

## 5. Contoh prepping panel (siap jalan)

```python
import pandas as pd

GOLD = "data/gold/parquet"

price = pd.read_parquet(f"{GOLD}/gold_price_index.parquet")
growth = pd.read_parquet(f"{GOLD}/gold_price_growth.parquet")

KEY = ["geography_code", "building_type", "period"]

# --- Target: panel indeks kota, satu vintage, bersih ---
panel = price[
    (price.vintage == "2026Q3")
    & (price.series_type == "city")
    & (price.join_eligible)
    & (price.qc_flag == "ok")
    & (price.geography_match_status == "matched")
].copy()

# 971 baris | 17 kota | 4 building_type | 18 triwulan (2022Q2-2026Q3)
panel = panel.sort_values(KEY).reset_index(drop=True)

# --- Urutan kronologis global (string "2022Q3" bukan urutan kronologis) ---
QUARTERS = sorted(panel.period.unique())
q_idx = {q: i for i, q in enumerate(QUARTERS)}
panel["q_idx"] = panel.period.map(q_idx)

# --- Fitur growth: hitung sendiri dari index (93% tersedia) ---
grp = panel.groupby(["geography_code", "building_type"], sort=False)
panel["qoq_pct"] = grp["index_value"].pct_change() * 100
panel["yoy_pct"] = grp["index_value"].pct_change(4) * 100
panel["trend_8q"] = grp["index_value"].transform(lambda s: s.diff(8))
panel["growth_mean_4q"] = grp["qoq_pct"].transform(
    lambda s: s.rolling(4).mean())

# --- Fitur growth dari tabel Gold (published lengkap; recomputed 25% NULL) ---
g = growth[
    (growth.vintage == "2026Q3")
    & (growth.series_type == "city")
    & (growth.is_forecasting_eligible)
    & (growth.join_eligible)
][["geography_code", "building_type", "period", "growth_type",
   "growth_value_pct", "growth_recomputed_pct", "delta_pp"]].copy()

g_qoq = g[g.growth_type == "qoq"].drop(columns="growth_type").rename(
    columns={"growth_value_pct": "bi_qoq_pct",
             "growth_recomputed_pct": "bi_qoq_recomputed_pct",
             "delta_pp": "bi_qoq_delta_pp"})
g_yoy = g[g.growth_type == "yoy"].drop(columns="growth_type").rename(
    columns={"growth_value_pct": "bi_yoy_pct",
             "growth_recomputed_pct": "bi_yoy_recomputed_pct",
             "delta_pp": "bi_yoy_delta_pp"})

panel = panel.merge(g_qoq, on=KEY, how="left").merge(g_yoy, on=KEY, how="left")

# --- Target horizon h (naive persistence = baseline wajib) ---
for h in (1, 2, 4):
    panel[f"target_h{h}"] = grp["index_value"].shift(-h)
    panel[f"period_h{h}"] = panel.q_idx.map(
        lambda i: QUARTERS[i + h] if (i + h) < len(QUARTERS) else None)
```

Hasil terverifikasi di repo ini (2026-11-29):

| Cek | Nilai (dalam panel 971 baris) |
|---|---|
| Baris panel setelah merge | 971 - tidak ada fan-out dari join growth |
| `qoq_pct` (dihitung dari index) | 903 terisi |
| `target_h1` terisi | 903 dari 971 |
| `target_h4` terisi | 701 dari 971 |
| `bi_qoq_pct` (published BI) | 967 terisi - 4 kombinasi panel tidak ada di tabel growth |
| `bi_qoq_recomputed_pct` | 687 terisi (284 NULL) |

**Jangan pakai `target_h*` untuk horizon yang melewati ujung seri** - nilainya
NULL, dan `NaN` tidak sama dengan "tidak ada prediksi". Filter baris dengan
target NULL saat split train/test, jangan di-impute.

Untuk horizon shift jangan pakai string period langsung. String "2022Q3" bukan
urutan kronologis; pakai `QUARTERS` + `q_idx` seperti di atas.

---

## 6. Batasan keras untuk desain model

- **Panjang seri pendek.** 18 triwulan per seri (2022Q2-2026Q3), median 16,
  minimum 3 (panel tidak balance). Jumlah observasi efektif setelah filter =
  **971 baris**. Ini cukup untuk panel regression dengan fitur-fitur di atas,
  **tidak cukup** untuk LSTM/TFT/prophet per-seri.
- **Saran model:** panel regression (ridge/elastic-net) dengan fitur lagged
  (lag 1-4 qoq, lag 1-4 yoy, median growth 4 triwulan, tren 8
  triwulan) + fitur cross-sectional (backlog 2025/2026 per tipe, condition
  2025, pengeluaran per kapita 2026, jumlah proyek supply aktif). Bandingkan
  selalu dengan baseline **naive persistence** (`index_value(t) =
  index_value(t-1)`). Kalau model tidak mengalahkan naive, jangan claims
  prediktif.
- **Panel tidak balance & ada vintage lama.** Kalau nanti ditambah vintage
  2027Q3, vintage-vintage itu akan tumpang tindih lagi. Terapkan filter vintage di
  awal pipeline, bukan di akhir.
- **Tidak ada harga nominal.** Kalau target harus rupiah, butuh sumber baru -
  bukan tersedia di repo ini.
- **`gold_price_growth` masih `provisional_pending_D4`.** Kolom
  `decision_status` di tabel mana pun menandai keputusan manusia yang belum
  ditandatangani. Cek sebelum mempublikasikan hasil.
- **Tidak boleh mengklaim stok rumah.** `gold_supply_project_latest` adalah
  *latest recorded state*, bukan snapshot stok
  (`metric_basis='latest_recorded_state_not_stock'`, `is_stock_snapshot=False`).
  Ada `age_months` dan `is_stale` - pakai untuk bobot atau filter.

---

## 7. Yang harus kamu bangun sendiri

Person 1 (pipeline) **tidak** membangun model. Yang tersedia untukmu:

| Kebutuhan | Status | Sumber |
|---|---|---|
| API data (read-only, untuk dashboard) | Ada | `scripts/gold_api.py --serve --port 8080`, inti `route(method, path, params)` portabel ke Azure Functions |
| API prediksi | **Harus kamu bangun** | Azure Functions, backend prediksi (jobdesk Anggota 3) |
| Dashboard yang mengonsumsi API | Tugas Anggota 2 | Konsumsi output API prediksi kamu |
| Model prediksi, evaluasi, drift, retraining | **Harus kamu bangun** | Full jobdesk Anggota 3 |

`gold_api.py` Endpoint yang relevan untuk fitur:
`/price-index`, `/price-growth`, `/price-trend`, `/city-comparison`,
plus tabel Gold lain. Jalankan `python3 scripts/gold_api.py --selftest` untuk
cek 14/14 rute OK.

---

## 8. Aturan pemecahan data (splittrain-test)

Data ini **panel per wilayah**, bukan i.i.d. Random split bikin leakage: baris
dari kota yang sama ada di train dan test, dan model bisa hafal pola kota
sekaligus pola waktu.

Pilihan yang benar:

1. **Time-based split** - train 2022Q2-2025Q4, test 2026Q1-2026Q3. Mengukur
   kemampuan generalisasi ke masa depan. Ini default yang paling jujur.
2. **Group split per kota** (leave-one-city-out) - mengukur generalisasi ke
   kota yang belum pernah dilihat. Relevan kalau model dipakai untuk kota
   baru.
3. **Blocked time split** per seri - rolling origin evaluation.

Hindari `train_test_split` random tanpa grouping.

---

## 9. Provenance

Setiap tabel Gold membawa kolom `source_table`, `source_file`,
`source_dataset`, `source_institution`, `retrieved_at_utc`, `metric_class`,
`metric_basis`, `decision_status`. Untuk laporan/dashboard, wajib sertakan
atribusi sumber:

- Bank Indonesia: "Sumber: Bank Indonesia, Survei Harga Properti Residensial
  (SHPR), triwulan 2026Q3"
- BPS: "Sumber: Badan Pusat Statistik (BPS), Statistik Perumahan 2026 / IHPP
  2025"
- BP Tapera: "Sumber: BP Tapera, Data Supply Perumahan (SUP-001 s.d. SUP-007),
  lisensi CC-BY-4.0"

Kebijakan distribusi data (repo private, wajib): `docs/data_distribution_policy.md`.
