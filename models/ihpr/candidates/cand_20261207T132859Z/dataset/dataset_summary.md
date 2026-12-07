# Ringkasan Dataset ML — Forecasting IHPR Regional

- **Waktu build (UTC):** 2026-12-07T13:29:00+00:00
- **Vintage target:** `2026Q3`
- **Status seluruh pemeriksaan otomatis:** PASS

## 1. Funnel Filter (6 Aturan Wajib)

| Tahap Filter | Jumlah Baris | Catatan |
|---|---:|---|
| `raw_gold_price_index` | 2680 |  |
| `filter_vintage_eq_2026Q3` | 1492 |  |
| `filter_series_type_eq_city` | 1224 |  |
| `filter_join_eligible_true` | 1224 |  |
| `filter_qc_flag_eq_ok` | 971 |  |
| `filter_geography_match_status_matched` | 971 |  |
| `exclude_samarinda_growth_anomalies` | 965 | dikecualikan: 6 baris |

> **Penjelasan selisih terhadap angka handoff (`971` baris):** docs/anggota_3_ml_handoff.md snippet yields 971 rows because it filters gold_price_index without cross-checking gold_price_growth anomalies. Excluding the 6 Samarinda anomaly rows from 2022Q3/2023Q2 yields 965 clean rows.

## 2. Profil Panel Bersih

| Metrik | Nilai Aktual |
|---|---:|
| Jumlah baris `panel_clean` | 965 |
| Jumlah baris `features_lag_only` | 965 (40 kolom) |
| Jumlah baris `features_lag_plus_city_context` | 965 (53 kolom) |
| Jumlah kota BI | 17 |
| Jumlah `building_type` | 4 |
| Jumlah seri `(kota x tipe)` | 68 |
| Panjang seri (min / median / max) | 2 / 16.0 / 18 triwulan |
| Rentang periode | 2022Q2 s.d. 2026Q3 (18 triwulan kalender) |

## 3. Ringkasan Pemeriksaan Kualitas & Leakage

| Pemeriksaan | Status | Detail Kunci |
|---|---|---|
| Keunikan grain `(geography_code, building_type, period)` | PASS | Duplikat = 0 |
| Invarian filter & anomali Samarinda | PASS | Anomali tersisa = 0 |
| Urutan kronologis per seri | PASS | Monotonic `q_idx` = True |
| Pencegahan data leakage lag & target | PASS | Mismatch lag = 0, Mismatch target = 0, Target non-null di ujung seri = 0 |

## 4. Ketersediaan Fitur Utama & Target (`features_lag_only`)

| Kolom | Terisi | NULL | Keterangan |
|---|---:|---:|---|
| `index_value` | 965 | 0 | Nilai IHPR periode t (sekaligus baseline naive persistence) |
| `index_lag_1` | 776 | 189 | Lag eksak t-1 triwulan kalender |
| `index_lag_2` | 730 | 235 | Lag eksak t-2 triwulan kalender |
| `index_lag_4` | 629 | 336 | Lag eksak t-4 triwulan kalender |
| `qoq_computed_pct` | 776 | 189 | Pertumbuhan QoQ kausal dari index_value bersih |
| `yoy_computed_pct` | 629 | 336 | Pertumbuhan YoY kausal dari index_value bersih |
| `rolling_mean_qoq_4q` | 716 | 249 | Rata-rata bergerak 4 triwulan terakhir (kausal, min_periods=2) |
| `bi_qoq_pct` | 965 | 0 | Pertumbuhan QoQ terpublikasi BI (gold_price_growth) |
| `bi_yoy_pct` | 965 | 0 | Pertumbuhan YoY terpublikasi BI (gold_price_growth) |
| `target_index_h1` | 776 | 189 | Target horizon h=1 triwulan ke depan (t+1) |
| `target_index_h2` | 730 | 235 | Target horizon h=2 triwulan ke depan (t+2) |
| `target_index_h4` | 629 | 336 | Target horizon h=4 triwulan ke depan (t+4) |

## 5. Peringatan Eksperimen Konteks Kota (BPS & Tapera)

> BPS (2025/2026) and Tapera latest-state features post-date historical 2022-2025 quarters; use features_lag_only.parquet for leak-free historical backtesting and features_lag_plus_city_context.parquet strictly for cross-sectional ablation experiments.
> Jumlah baris dengan tahun observasi < 2026 (`ctx_is_future_snapshot_for_row=True`): **813 dari 965 baris**.
