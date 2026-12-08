# Laporan Retraining Walk-Forward Multi-Siklus

- **Waktu eksekusi (UTC):** 2026-12-08T14:52:49+00:00
- **Jumlah siklus:** 5
- **Origin quarter:** 2024Q3, 2024Q4, 2025Q1, 2025Q2, 2025Q3
- **Champion disentuh:** `True` | **Auto-promoted:** `False`

Setiap siklus dilatih ulang hanya dengan label yang sudah teramati pada origin quarter tersebut, lalu dievaluasi ke depan (forward test) pada periode berikutnya.

## 1. Metrik per Siklus

| Origin | h | n_train | n_eval | Config | MAE Challenger | MAE Naive | Menang vs Naive | MAE Champion(ref) |
|---|---|---|---|---|---|---|---|---|
| 2024Q3 | 1 | 444 | 50 | `RF_d5` | 0.2812 | 0.3416 | `True` | 0.2617 |
| 2024Q3 | 2 | 383 | 49 | `ElasticNet_a0.05` | 0.5154 | 0.7229 | `True` | 0.4370 |
| 2024Q3 | 4 | 292 | 43 | `ElasticNet_a0.05` | 1.0336 | 1.5684 | `True` | 0.8208 |
| 2024Q4 | 1 | 494 | 42 | `Ridge_a50` | 0.3018 | 0.3990 | `True` | 0.2801 |
| 2024Q4 | 2 | 435 | 45 | `ElasticNet_a0.05` | 0.5999 | 0.5409 | `False` | 0.4675 |
| 2024Q4 | 4 | 338 | 40 | `ElasticNet_a0.05` | 1.1852 | 1.4145 | `True` | 0.9140 |
| 2025Q1 | 1 | 536 | 39 | `Ridge_a50` | 0.4486 | 0.3236 | `False` | 0.3773 |
| 2025Q1 | 2 | 484 | 42 | `Ridge_a50` | 0.7966 | 0.9707 | `True` | 0.7084 |
| 2025Q1 | 4 | 383 | 37 | `RF_d5` | 1.3024 | 1.2978 | `False` | 1.0820 |
| 2025Q2 | 1 | 575 | 40 | `ElasticNet_a0.05` | 0.7159 | 0.7402 | `True` | 0.6501 |
| 2025Q2 | 2 | 529 | 40 | `Ridge_a50` | 0.9504 | 0.9185 | `False` | 0.8199 |
| 2025Q2 | 4 | 430 | 40 | `RF_d5` | 1.0413 | 1.4203 | `True` | 1.0118 |
| 2025Q3 | 1 | 615 | 35 | `ElasticNet_a0.05` | 0.3764 | 0.3940 | `True` | 0.2880 |
| 2025Q3 | 2 | 571 | 38 | `Ridge_a10` | 0.8017 | 0.7521 | `False` | 0.8130 |
| 2025Q3 | 4 | 473 | 39 | `ElasticNet_a0.05` | 0.9143 | 1.1954 | `True` | 0.8592 |

## 2. Ringkasan per Horizon

| Horizon | Siklus | Rata-rata MAE Challenger | Rata-rata MAE Naive | Siklus menang atas Naive |
|---|---|---|---|---|
| h=1 | 5 | 0.4248 | 0.4397 | 4/5 |
| h=2 | 5 | 0.7328 | 0.7810 | 2/5 |
| h=4 | 5 | 1.0954 | 1.3793 | 4/5 |

## 3. Catatan Governance

- Tidak ada satu pun siklus yang menulis ke `models/ihpr/model_h*.joblib` atau `registry.json` (Champion utuh).
- Promosi model tetap manual; artefak tiap siklus terpisah di `data/ml/retraining_cycles/cycle_<origin>/`.
- Kolom `champion_reference_*` memakai model Champion tetap. Untuk origin sebelum `2026Q1` model itu masih in-sample, jadi nilainya optimistic dan hanya dipakai sebagai pembanding kasar.
- Statistik Champion pada tabel per siklus bukan hasil backtest walk-forward Champion.
