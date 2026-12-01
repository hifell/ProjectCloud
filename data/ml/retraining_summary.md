# Laporan Retraining & Champion–Challenger — Tahap 3

- **Waktu eksekusi (UTC):** 2026-11-29T17:38:59+00:00
- **Candidate ID:** `cand_20261129T173749Z`
- **Vintage sebelumnya (Champion):** `2026Q3` | **Vintage terbaru (Gold):** `2026Q3`
- **Kelayakan retraining:** `not_required_no_new_vintage_or_period`
- **Dry-run / Simulasi verifikasi mekanisme:** `True`
- **Auto-promoted:** `False` *(Promosi wajib persetujuan manual)*
- **Rekomendasi:** **`keep_champion_no_new_vintage`**
  > No new Gold vintage or post-2026Q3 periods detected; challenger run is a verification dry-run. Keep current Champion.

## 1. Perbandingan Champion vs Challenger vs Naive Persistence

| Horizon | Model Champion (Test MAE / RMSE) | Model Challenger (CV-Selected & Test MAE / RMSE) | Naive Persistence (MAE / RMSE) | Status Challenger vs Champion |
|---|---|---|---|---|
| h=1 | `Ridge_a1` (0.4966 / 0.7810) | `Ridge_a1` (0.4966 / 0.7810) | 0.4652 / 0.7877 | `equivalent` |
| h=2 | `Ridge_a10` (0.7408 / 1.0735) | `Ridge_a10` (0.7408 / 1.0735) | 0.7725 / 1.1934 | `equivalent` |
| h=4 | `Ridge_a10` (0.9829 / 1.3581) | `Ridge_a10` (0.9829 / 1.3581) | 1.3056 / 1.9491 | `equivalent` |

## 2. Proteksi Artefak & Tata Kelola

- Champion tetap utuh di `models/ihpr/registry.json` (`champion_untouched=True`).
- Artefak Challenger disimpan terpisah di `models/ihpr/candidates/cand_20261129T173749Z`.
- Status governance Gold (`gold_price_growth`): `['provisional_pending_D4']`.
