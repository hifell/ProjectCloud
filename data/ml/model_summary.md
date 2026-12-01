# Laporan Evaluasi Model Forecasting IHPR — Tahap 2 (Tanpa Test-Set Selection Leakage)

- **Waktu training (UTC):** 2026-11-29T17:24:37+00:00
- **Dataset utama:** `data/ml/features_lag_only.parquet`
- **Protokol Seleksi Model:** Konfigurasi final (eksperimen fitur, formulasi target, algoritma, dan hyperparameter) dipilih **sepenuhnya berdasarkan Expanding-Window CV pada data training (`target <= 2025Q4`)** sebelum menyentuh test set `2026Q1–2026Q3`. Setelah terpilih, model di-fit ulang pada seluruh data training dan dievaluasi satu kali pada final test.

## 1. Ukuran Sampel Train & Test per Horizon

| Horizon | Baris Train (`<= 2025Q4`) | Baris Test (`2026Q1-Q3`) | Kota (Train / Test) | Tipe Bangunan |
|---|---:|---:|---:|---:|
| h=1 | 650 | 126 | 17 / 16 | 4 |
| h=2 | 611 | 119 | 17 / 15 | 4 |
| h=4 | 513 | 116 | 17 / 14 | 4 |

> **Keterbatasan cakupan test set:** Test set hanya mencakup 3 triwulan (`2026Q1–2026Q3`) dan tidak mencakup seluruh 17 kota BI pada setiap horizon (`16` kota di `h=1`, `15` kota di `h=2`, `14` kota di `h=4`) akibat baris `carried_forward` yang dikeluarkan.

## 2. Hasil Expanding-Window CV Training (`target <= 2025Q4`) — Dasar Pemilihan Model

Peringkat top-5 konfigurasi per horizon + baseline Naive pada 4 fold validasi expanding-window (`2025Q1`, `2025Q2`, `2025Q3`, `2025Q4`):

| Horizon | Konfigurasi | Eksperimen | Formulasi | Mean CV MAE | Mean CV RMSE | Dipilih CV? |
|---|---|---|---|---:|---:|---|
| h=1 | NaivePersistence (CV) | `baseline` | `persistence` | 0.4642 | 0.7541 | Baseline |
| h=1 | `Ridge_a1` | `exp2_compact_broad` | `direct_level` | 0.4248 | 0.6364 | **YA (Terpilih)** |
| h=1 | `Ridge_a1` | `exp2_compact_broad` | `residual_delta` | 0.4289 | 0.6387 |  |
| h=1 | `ElasticNet_a0.01` | `exp2_compact_broad` | `direct_level` | 0.4326 | 0.6393 |  |
| h=1 | `ElasticNet_a0.05` | `exp1_lag_full` | `direct_level` | 0.4428 | 0.6415 |  |
| h=1 | `Ridge_a10` | `exp2_compact_broad` | `residual_delta` | 0.4395 | 0.6416 |  |
| h=2 | NaivePersistence (CV) | `baseline` | `persistence` | 0.7882 | 1.2005 | Baseline |
| h=2 | `Ridge_a10` | `exp2_compact_broad` | `direct_level` | 0.6505 | 0.9048 | **YA (Terpilih)** |
| h=2 | `ElasticNet_a0.01` | `exp2_compact_broad` | `direct_level` | 0.6742 | 0.9088 |  |
| h=2 | `Ridge_a10` | `exp1_lag_full` | `direct_level` | 0.6621 | 0.9099 |  |
| h=2 | `Ridge_a10` | `exp2_compact_broad` | `residual_delta` | 0.6812 | 0.9108 |  |
| h=2 | `RF_d5` | `exp1_lag_full` | `residual_delta` | 0.6694 | 0.9135 |  |
| h=4 | NaivePersistence (CV) | `baseline` | `persistence` | 1.4158 | 1.8761 | Baseline |
| h=4 | `Ridge_a10` | `exp2_compact_broad` | `direct_level` | 0.8093 | 1.0628 | **YA (Terpilih)** |
| h=4 | `RF_d5` | `exp2_compact_broad` | `residual_delta` | 0.7937 | 1.0668 |  |
| h=4 | `Ridge_a10` | `exp2_compact_broad` | `residual_delta` | 0.8415 | 1.0730 |  |
| h=4 | `ElasticNet_a0.05` | `exp2_compact_broad` | `residual_delta` | 0.8605 | 1.0778 |  |
| h=4 | `ElasticNet_a0.05` | `exp2_compact_broad` | `direct_level` | 0.8441 | 1.0833 |  |

## 3. Evaluasi Final Test (`2026Q1–2026Q3`) — Model Terpilih CV vs Baseline Naive Persistence

| Horizon | Model Terpilih (dari CV Training) | MAE ML (Test) | RMSE ML (Test) | MAPE ML (%) | MAE Naive | RMSE Naive | Keunggulan vs Naive |
|---|---|---:|---:|---:|---:|---:|---|
| h=1 | `Ridge_a1` (`exp2_compact_broad`, `direct_level`) | 0.4966 | 0.7810 | 0.4366 | 0.4652 | 0.7877 | Unggul pada RMSE saja (MAE kalah dari Naive) |
| h=2 | `Ridge_a10` (`exp2_compact_broad`, `direct_level`) | 0.7408 | 1.0735 | 0.6469 | 0.7725 | 1.1934 | Unggul pada MAE & RMSE |
| h=4 | `Ridge_a10` (`exp2_compact_broad`, `direct_level`) | 0.9829 | 1.3581 | 0.8580 | 1.3056 | 1.9491 | Unggul pada MAE & RMSE |

## 4. Perbandingan Lengkap Semua Kandidat Diagnostik pada Final Test (`2026Q1–2026Q3`)

| Horizon | Konfigurasi | Eksperimen | Formulasi | Scope | n | MAE | RMSE | MAPE (%) | Dipilih CV? |
|---|---|---|---|---|---:|---:|---:|---:|---|
| h=1 | `NaivePersistence` | `baseline` | `persistence` | `full_test` | 126 | 0.4652 | 0.7877 | 0.4067 |  |
| h=1 | `ElasticNet_a0.01` | `exp2_compact_broad` | `direct_level` | `full_test` | 126 | 0.4836 | 0.7600 | 0.4252 |  |
| h=1 | `Ridge_a1` | `exp2_compact_broad` | `direct_level` | `full_test` | 126 | 0.4966 | 0.7810 | 0.4366 | YA |
| h=1 | `Ridge_a1` | `exp2_compact_broad` | `residual_delta` | `full_test` | 126 | 0.5018 | 0.7851 | 0.4412 |  |
| h=1 | `ElasticNet_a0.01` | `exp2_compact_broad` | `residual_delta` | `full_test` | 126 | 0.5029 | 0.7733 | 0.4421 |  |
| h=1 | `ElasticNet_a0.01` | `exp1_lag_full` | `residual_delta` | `full_test` | 126 | 0.5034 | 0.7815 | 0.4426 |  |
| h=1 | `Ridge_a10` | `exp1_lag_full` | `direct_level` | `full_test` | 126 | 0.5080 | 0.7959 | 0.4444 |  |
| h=1 | `Ridge_a50` | `exp1_lag_full` | `residual_delta` | `full_test` | 126 | 0.5092 | 0.7845 | 0.4475 |  |
| h=1 | `RF_d6` | `exp2_compact_broad` | `residual_delta` | `full_test` | 126 | 0.5249 | 0.7800 | 0.4611 |  |
| h=1 | `ElasticNet_a0.05` | `exp1_lag_full` | `direct_level` | `full_test` | 126 | 0.5264 | 0.8063 | 0.4600 |  |
| h=1 | `HGBR_d3` | `exp1_lag_full` | `residual_delta` | `full_test` | 126 | 0.5375 | 0.8098 | 0.4742 |  |
| h=1 | `RF_d6` | `exp1_lag_full` | `residual_delta` | `full_test` | 126 | 0.5381 | 0.7972 | 0.4726 |  |
| h=1 | `HGBR_d4` | `exp2_compact_broad` | `residual_delta` | `full_test` | 126 | 0.5399 | 0.8024 | 0.4759 |  |
| h=1 | `RF_d5` | `exp2_compact_broad` | `direct_level` | `full_test` | 126 | 0.6665 | 1.1487 | 0.5746 |  |
| h=1 | `RF_d5` | `exp1_lag_full` | `direct_level` | `full_test` | 126 | 0.6955 | 1.1643 | 0.5996 |  |
| h=1 | `HGBR_d3` | `exp2_compact_broad` | `direct_level` | `full_test` | 126 | 0.9193 | 1.7046 | 0.7733 |  |
| h=1 | `HGBR_d3` | `exp1_lag_full` | `direct_level` | `full_test` | 126 | 0.9239 | 1.6937 | 0.7788 |  |
| h=1 | `SeasonalNaive_Fallback` | `baseline` | `seasonal_lag4_or_naive` | `full_test` | 126 | 1.1667 | 1.8544 | 1.0058 |  |
| h=1 | `SeasonalNaive_ExactOnly` | `baseline` | `seasonal_lag4` | `seasonal_available_subset` | 107 | 1.3353 | 2.0070 | 1.1509 |  |
| h=2 | `Ridge_a10` | `exp2_compact_broad` | `direct_level` | `full_test` | 119 | 0.7408 | 1.0735 | 0.6469 | YA |
| h=2 | `ElasticNet_a0.01` | `exp2_compact_broad` | `direct_level` | `full_test` | 119 | 0.7666 | 1.0923 | 0.6701 |  |
| h=2 | `Ridge_a10` | `exp1_lag_full` | `direct_level` | `full_test` | 119 | 0.7693 | 1.0980 | 0.6725 |  |
| h=2 | `ElasticNet_a0.01` | `exp1_lag_full` | `direct_level` | `full_test` | 119 | 0.7708 | 1.0921 | 0.6746 |  |
| h=2 | `NaivePersistence` | `baseline` | `persistence` | `full_test` | 119 | 0.7725 | 1.1934 | 0.6690 |  |
| h=2 | `Ridge_a10` | `exp2_compact_broad` | `residual_delta` | `full_test` | 119 | 0.7744 | 1.1020 | 0.6768 |  |
| h=2 | `ElasticNet_a0.01` | `exp1_lag_full` | `residual_delta` | `full_test` | 119 | 0.7812 | 1.0936 | 0.6835 |  |
| h=2 | `ElasticNet_a0.01` | `exp2_compact_broad` | `residual_delta` | `full_test` | 119 | 0.7821 | 1.1085 | 0.6839 |  |
| h=2 | `Ridge_a50` | `exp1_lag_full` | `residual_delta` | `full_test` | 119 | 0.7939 | 1.1133 | 0.6935 |  |
| h=2 | `HGBR_d4` | `exp2_compact_broad` | `residual_delta` | `full_test` | 119 | 0.8198 | 1.1389 | 0.7169 |  |
| h=2 | `RF_d5` | `exp2_compact_broad` | `residual_delta` | `full_test` | 119 | 0.8215 | 1.1486 | 0.7204 |  |
| h=2 | `HGBR_d4` | `exp1_lag_full` | `residual_delta` | `full_test` | 119 | 0.8218 | 1.1664 | 0.7171 |  |
| h=2 | `RF_d5` | `exp1_lag_full` | `residual_delta` | `full_test` | 119 | 0.8269 | 1.1611 | 0.7242 |  |
| h=2 | `RF_d5` | `exp2_compact_broad` | `direct_level` | `full_test` | 119 | 1.1174 | 1.6722 | 0.9617 |  |
| h=2 | `RF_d5` | `exp1_lag_full` | `direct_level` | `full_test` | 119 | 1.1363 | 1.6889 | 0.9775 |  |
| h=2 | `HGBR_d3` | `exp1_lag_full` | `direct_level` | `full_test` | 119 | 1.2052 | 1.9542 | 1.0285 |  |
| h=2 | `SeasonalNaive_Fallback` | `baseline` | `seasonal_lag4_or_naive` | `full_test` | 119 | 1.2887 | 1.9557 | 1.1088 |  |
| h=2 | `HGBR_d4` | `exp2_compact_broad` | `direct_level` | `full_test` | 119 | 1.2897 | 2.1278 | 1.0998 |  |
| h=2 | `SeasonalNaive_ExactOnly` | `baseline` | `seasonal_lag4` | `seasonal_available_subset` | 104 | 1.3522 | 2.0253 | 1.1623 |  |
| h=4 | `Ridge_a10` | `exp2_compact_broad` | `direct_level` | `full_test` | 116 | 0.9829 | 1.3581 | 0.8580 | YA |
| h=4 | `RF_d5` | `exp2_compact_broad` | `residual_delta` | `full_test` | 116 | 1.0277 | 1.3830 | 0.9039 |  |
| h=4 | `Ridge_a50` | `exp1_lag_full` | `direct_level` | `full_test` | 116 | 1.0360 | 1.4161 | 0.9062 |  |
| h=4 | `Ridge_a10` | `exp2_compact_broad` | `residual_delta` | `full_test` | 116 | 1.0388 | 1.3946 | 0.9099 |  |
| h=4 | `ElasticNet_a0.05` | `exp2_compact_broad` | `direct_level` | `full_test` | 116 | 1.0427 | 1.4107 | 0.9097 |  |
| h=4 | `RF_d5` | `exp1_lag_full` | `residual_delta` | `full_test` | 116 | 1.0517 | 1.4198 | 0.9235 |  |
| h=4 | `ElasticNet_a0.05` | `exp1_lag_full` | `direct_level` | `full_test` | 116 | 1.0676 | 1.4090 | 0.9348 |  |
| h=4 | `HGBR_d4` | `exp2_compact_broad` | `residual_delta` | `full_test` | 116 | 1.0807 | 1.4578 | 0.9475 |  |
| h=4 | `HGBR_d4` | `exp1_lag_full` | `residual_delta` | `full_test` | 116 | 1.0896 | 1.4838 | 0.9552 |  |
| h=4 | `Ridge_a50` | `exp1_lag_full` | `residual_delta` | `full_test` | 116 | 1.1000 | 1.4695 | 0.9605 |  |
| h=4 | `ElasticNet_a0.05` | `exp2_compact_broad` | `residual_delta` | `full_test` | 116 | 1.1142 | 1.4491 | 0.9766 |  |
| h=4 | `ElasticNet_a0.05` | `exp1_lag_full` | `residual_delta` | `full_test` | 116 | 1.1231 | 1.4617 | 0.9837 |  |
| h=4 | `HGBR_d4` | `exp1_lag_full` | `direct_level` | `full_test` | 116 | 1.2941 | 2.0605 | 1.1156 |  |
| h=4 | `NaivePersistence` | `baseline` | `persistence` | `full_test` | 116 | 1.3056 | 1.9491 | 1.1287 |  |
| h=4 | `SeasonalNaive_Fallback` | `baseline` | `seasonal_lag4_or_naive` | `full_test` | 116 | 1.3056 | 1.9491 | 1.1287 |  |
| h=4 | `HGBR_d4` | `exp2_compact_broad` | `direct_level` | `full_test` | 116 | 1.3381 | 2.1374 | 1.1522 |  |
| h=4 | `RF_d5` | `exp1_lag_full` | `direct_level` | `full_test` | 116 | 1.4796 | 2.1500 | 1.2736 |  |
| h=4 | `RF_d5` | `exp2_compact_broad` | `direct_level` | `full_test` | 116 | 1.4971 | 2.1788 | 1.2888 |  |
| h=4 | `SeasonalNaive_ExactOnly` | `baseline` | `seasonal_lag4` | `seasonal_available_subset` | 116 | 1.3056 | 1.9491 | 1.1287 |  |

## 5. Breakdown Performa per Tipe Bangunan (Model Terpilih CV vs Naive)

| Horizon | Tipe Bangunan | n | MAE ML | RMSE ML | MAE Naive | RMSE Naive |
|---|---|---:|---:|---:|---:|---:|
| h=1 | BESAR | 25 | 0.5299 | 0.8797 | 0.6452 | 1.0380 |
| h=1 | KECIL | 29 | 0.6943 | 0.8284 | 0.4866 | 0.7787 |
| h=1 | MENENGAH | 31 | 0.4423 | 0.9218 | 0.4555 | 0.8593 |
| h=1 | TOTAL | 41 | 0.3775 | 0.5240 | 0.3478 | 0.5126 |
| h=2 | BESAR | 25 | 0.6130 | 0.8587 | 0.6264 | 0.9933 |
| h=2 | KECIL | 26 | 1.0719 | 1.2543 | 1.0100 | 1.5946 |
| h=2 | MENENGAH | 28 | 0.8472 | 1.3922 | 0.8368 | 1.2215 |
| h=2 | TOTAL | 40 | 0.5310 | 0.7669 | 0.6645 | 0.9608 |
| h=4 | BESAR | 22 | 0.8408 | 1.0627 | 1.1736 | 1.5019 |
| h=4 | KECIL | 26 | 1.8212 | 2.1245 | 2.1369 | 3.2849 |
| h=4 | MENENGAH | 28 | 1.0757 | 1.4653 | 0.9946 | 1.2405 |
| h=4 | TOTAL | 40 | 0.4511 | 0.5396 | 1.0555 | 1.2981 |

## 6. Breakdown Performa per Kota (Horizon h=1 & h=4 — Model Terpilih CV vs Naive)

### Horizon h=1
| Kota | n | MAE ML | MAE Naive |
|---|---:|---:|---:|
| SAMARINDA | 2 | 1.4331 | 0.1450 |
| PONTIANAK | 12 | 1.1139 | 1.2275 |
| PADANG | 8 | 0.6809 | 0.5650 |
| YOGYAKARTA | 12 | 0.6731 | 0.3925 |
| BANJARMASIN | 10 | 0.6558 | 0.7310 |
| BATAM | 8 | 0.5908 | 0.8650 |
| BALIKPAPAN | 7 | 0.5511 | 0.5514 |
| PEKANBARU | 3 | 0.5483 | 0.6333 |
| PALEMBANG | 4 | 0.4418 | 0.0375 |
| SURABAYA | 10 | 0.4160 | 0.3190 |
| DENPASAR | 4 | 0.3823 | 0.3750 |
| MAKASSAR | 12 | 0.2567 | 0.1642 |
| MANADO | 11 | 0.2154 | 0.2173 |
| BANDUNG | 7 | 0.1992 | 0.3229 |
| MEDAN | 6 | 0.1245 | 0.2750 |
| SEMARANG | 10 | 0.0981 | 0.1270 |

### Horizon h=4
| Kota | n | MAE ML | MAE Naive |
|---|---:|---:|---:|
| BATAM | 8 | 2.0307 | 3.5137 |
| PONTIANAK | 12 | 1.8877 | 2.6508 |
| SURABAYA | 10 | 1.5688 | 0.5620 |
| YOGYAKARTA | 12 | 1.2531 | 1.0767 |
| PALEMBANG | 3 | 1.1695 | 0.2700 |
| BANJARMASIN | 11 | 0.7517 | 1.2209 |
| PADANG | 8 | 0.7411 | 1.5075 |
| BALIKPAPAN | 7 | 0.7256 | 1.6514 |
| MEDAN | 6 | 0.6174 | 1.6217 |
| BANDUNG | 6 | 0.4956 | 0.8217 |
| DENPASAR | 6 | 0.4719 | 0.9117 |
| MAKASSAR | 9 | 0.4542 | 0.5844 |
| MANADO | 7 | 0.4471 | 0.2043 |
| SEMARANG | 11 | 0.4436 | 0.7555 |
