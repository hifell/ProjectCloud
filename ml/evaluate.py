"""Evaluation utilities, leakage-safe temporal splitters, and visualizations for IHPR forecasting."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin, clone
from sklearn.metrics import mean_absolute_error, root_mean_squared_error


class DeltaForecastRegressor(BaseEstimator, RegressorMixin):
    """Wraps a regression estimator to predict index change (y - index_value) and reconstruct level.

    This prevents tree-based models from hitting a training-ceiling cap on rising
    index levels while ensuring ``.predict(X)`` always returns IHPR index values.
    """

    def __init__(self, estimator: BaseEstimator, anchor_col: str = "index_value") -> None:
        self.estimator = estimator
        self.anchor_col = anchor_col

    def fit(self, X: pd.DataFrame, y: pd.Series | np.ndarray) -> "DeltaForecastRegressor":
        anchor = np.asarray(X[self.anchor_col], dtype=float)
        y_arr = np.asarray(y, dtype=float)
        delta_y = y_arr - anchor
        self.estimator_ = clone(self.estimator)
        self.estimator_.fit(X, delta_y)
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        anchor = np.asarray(X[self.anchor_col], dtype=float)
        delta_pred = self.estimator_.predict(X)
        return anchor + np.asarray(delta_pred, dtype=float)


def compute_metrics(y_true: np.ndarray | pd.Series, y_pred: np.ndarray | pd.Series) -> dict[str, Any]:
    """Compute MAE, RMSE, MAPE (%), and sample count with finite-value guards."""
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
    if yt.shape != yp.shape:
        raise ValueError(f"Shape mismatch: y_true={yt.shape}, y_pred={yp.shape}")
    if len(yt) == 0:
        return {"n_eval": 0, "mae": None, "rmse": None, "mape_pct": None}
    if not (np.all(np.isfinite(yt)) and np.all(np.isfinite(yp))):
        raise ValueError("Non-finite values encountered in metric calculation.")

    mae = float(mean_absolute_error(yt, yp))
    rmse = float(root_mean_squared_error(yt, yp))
    nonzero = yt != 0.0
    mape = float(np.mean(np.abs((yt[nonzero] - yp[nonzero]) / yt[nonzero])) * 100.0) if np.any(nonzero) else None
    return {
        "n_eval": int(len(yt)),
        "mae": round(mae, 6),
        "rmse": round(rmse, 6),
        "mape_pct": round(mape, 6) if mape is not None else None,
    }


def temporal_split_by_target(
    df: pd.DataFrame,
    horizon: int,
    train_target_end: str = "2025Q4",
    test_target_start: str = "2026Q1",
    test_target_end: str = "2026Q3",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split dataset strictly by target period (``period_h{horizon}``), never imputing targets."""
    target_col = f"target_index_h{horizon}"
    period_col = f"period_h{horizon}"

    valid = df[df[target_col].notna() & df[period_col].notna()].copy()
    train_df = valid[valid[period_col] <= train_target_end].copy()
    test_df = valid[(valid[period_col] >= test_target_start) & (valid[period_col] <= test_target_end)].copy()

    if not train_df.empty and not test_df.empty:
        max_train_target = str(train_df[period_col].max())
        min_test_target = str(test_df[period_col].min())
        if max_train_target >= min_test_target:
            raise RuntimeError(
                f"Target period leakage for h={horizon}: train max {max_train_target} >= test min {min_test_target}"
            )
    return train_df.reset_index(drop=True), test_df.reset_index(drop=True)


def expanding_window_splits(
    train_df: pd.DataFrame,
    horizon: int,
    val_target_periods: tuple[str, ...] = ("2025Q1", "2025Q2", "2025Q3", "2025Q4"),
    min_train_rows: int = 80,
) -> list[tuple[str, pd.DataFrame, pd.DataFrame]]:
    """Create expanding-window splits strictly inside training data based on target period."""
    period_col = f"period_h{horizon}"
    if not train_df.empty and str(train_df[period_col].max()) > "2025Q4":
        raise RuntimeError("expanding_window_splits received target periods beyond 2025Q4.")

    folds: list[tuple[str, pd.DataFrame, pd.DataFrame]] = []
    for val_p in val_target_periods:
        tr_fold = train_df[train_df[period_col] < val_p].copy()
        va_fold = train_df[train_df[period_col] == val_p].copy()
        if len(tr_fold) >= min_train_rows and len(va_fold) > 0:
            folds.append((val_p, tr_fold.reset_index(drop=True), va_fold.reset_index(drop=True)))
    return folds


def evaluate_predictions_breakdown(
    pred_df: pd.DataFrame,
    group_cols: list[str],
) -> pd.DataFrame:
    """Compute evaluation metrics grouped by arbitrary breakdown columns."""
    rows: list[dict[str, Any]] = []
    for keys, grp in pred_df.groupby(group_cols, sort=True):
        if not isinstance(keys, tuple):
            keys = (keys,)
        m = compute_metrics(grp["y_true"], grp["y_pred"])
        entry = dict(zip(group_cols, keys))
        entry.update(m)
        entry["n_cities"] = int(grp["geography_code"].nunique())
        entry["n_building_types"] = int(grp["building_type"].nunique())
        rows.append(entry)
    return pd.DataFrame(rows)


def _setup_plot_style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9.5,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
        "axes.facecolor": "#FAFAFC",
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
    })


def generate_visualizations(
    comparison_df: pd.DataFrame,
    predictions_df: pd.DataFrame,
    selected_models_by_horizon: dict[int, dict[str, Any]],
    figures_dir: Path,
) -> list[str]:
    """Generate evaluation charts into ``figures_dir`` and return filenames."""
    figures_dir = Path(figures_dir)
    figures_dir.mkdir(parents=True, exist_ok=True)
    _setup_plot_style()
    created: list[str] = []

    comp_full = comparison_df[comparison_df["eval_scope"] == "full_test"].copy()
    comp_full["label"] = comp_full.apply(
        lambda r: r["model_name"]
        if r["experiment"] == "baseline"
        else f"{r['config_id']} ({r['target_mode']})",
        axis=1,
    )

    for metric, fname, title in [
        ("mae", "fig1_mae_comparison_by_horizon.png", "Perbandingan MAE Antar-Model & Baseline pada Final Test (2026Q1-Q3)"),
        ("rmse", "fig2_rmse_comparison_by_horizon.png", "Perbandingan RMSE Antar-Model & Baseline pada Final Test (2026Q1-Q3)"),
    ]:
        fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.4), dpi=220, sharey=False)
        for ax, h in zip(axes, [1, 2, 4]):
            sel = selected_models_by_horizon[h]
            sub = comp_full[
                (comp_full["horizon"] == h)
                & (
                    comp_full["experiment"].isin(["baseline", sel["experiment"]])
                    | comp_full["is_cv_selected"].astype(bool)
                )
            ].drop_duplicates(subset=["model_key"]).sort_values(metric, ascending=True)
            colors = [
                "#64748B"
                if exp == "baseline"
                else ("#16A34A" if mk == sel["model_key"] else "#2563EB")
                for exp, mk in zip(sub["experiment"], sub["model_key"])
            ]
            bars = ax.barh(sub["label"], sub[metric], color=colors, height=0.65)
            ax.invert_yaxis()
            ax.set_title(f"Horizon h={h} (n={int(sub['n_eval'].iloc[0])})")
            ax.set_xlabel(metric.upper())
            for bar, val in zip(bars, sub[metric]):
                ax.text(val + max(sub[metric]) * 0.015, bar.get_y() + bar.get_height() / 2, f"{val:.3f}", va="center", fontsize=8)
            ax.set_xlim(0, max(sub[metric]) * 1.24)
        fig.suptitle(title + " | Hijau = Model Terpilih CV Training", fontsize=12.0, fontweight="bold")
        fig.tight_layout(rect=[0, 0, 1, 0.94])
        out_path = figures_dir / fname
        fig.savefig(out_path, bbox_inches="tight")
        plt.close(fig)
        created.append(fname)

    # 3. Actual vs Predicted (CV-selected model vs Naive Persistence)
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=220)
    for ax, h in zip(axes, [1, 2, 4]):
        sel_info = selected_models_by_horizon[h]
        sub_ml = predictions_df[
            (predictions_df["horizon"] == h) & (predictions_df["model_key"] == sel_info["model_key"])
        ]
        sub_nv = predictions_df[
            (predictions_df["horizon"] == h) & (predictions_df["model_name"] == "NaivePersistence")
        ]
        ax.scatter(sub_nv["y_true"], sub_nv["y_pred"], alpha=0.45, s=22, color="#94A3B8", label="Naive Persistence")
        ax.scatter(sub_ml["y_true"], sub_ml["y_pred"], alpha=0.65, s=26, color="#16A34A", label=f"CV-Selected ({sel_info['config_id']})")
        lims = [
            min(float(sub_ml["y_true"].min()), float(sub_ml["y_pred"].min())) - 1.0,
            max(float(sub_ml["y_true"].max()), float(sub_ml["y_pred"].max())) + 1.0,
        ]
        ax.plot(lims, lims, "k--", linewidth=1.1, label="Ideal (y=x)")
        ax.set_xlim(lims)
        ax.set_ylim(lims)
        ax.set_title(f"h={h}: {sel_info['config_id']} (MAE={sel_info['mae']:.3f})")
        ax.set_xlabel("Aktual IHPR")
        ax.set_ylabel("Prediksi IHPR")
        ax.legend(fontsize=8, loc="upper left")
    fig.suptitle("Aktual vs Prediksi Indeks IHPR — Model Terpilih CV vs Naive (Test 2026Q1-Q3)", fontsize=12.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    p3 = figures_dir / "fig3_actual_vs_predicted.png"
    fig.savefig(p3, bbox_inches="tight")
    plt.close(fig)
    created.append(p3.name)

    # 4. City and building_type MAE breakdown
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.8), dpi=220)
    sel_h4_key = selected_models_by_horizon[4]["model_key"]
    h4_ml = predictions_df[(predictions_df["horizon"] == 4) & (predictions_df["model_key"] == sel_h4_key)]
    h4_nv = predictions_df[(predictions_df["horizon"] == 4) & (predictions_df["model_name"] == "NaivePersistence")]
    city_ml = evaluate_predictions_breakdown(h4_ml, ["area"]).rename(columns={"mae": "ml_mae"})
    city_nv = evaluate_predictions_breakdown(h4_nv, ["area"]).rename(columns={"mae": "naive_mae"})
    city_cmp = city_ml.merge(city_nv[["area", "naive_mae"]], on="area").sort_values("naive_mae", ascending=True)

    y_pos = np.arange(len(city_cmp))
    ax1.barh(y_pos - 0.18, city_cmp["naive_mae"], height=0.35, color="#94A3B8", label="Naive Persistence")
    ax1.barh(y_pos + 0.18, city_cmp["ml_mae"], height=0.35, color="#16A34A", label=f"CV-Selected ({selected_models_by_horizon[4]['config_id']})")
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels([f"{a} (n={n})" for a, n in zip(city_cmp["area"], city_cmp["n_eval"])], fontsize=8.5)
    ax1.set_xlabel("MAE (poin indeks)")
    ax1.set_title("MAE per Kota pada Horizon h=4 (Test 2026Q1-Q3)")
    ax1.legend(fontsize=8.5)

    bt_rows = []
    for h in [1, 2, 4]:
        bk = selected_models_by_horizon[h]["model_key"]
        sub_ml = predictions_df[(predictions_df["horizon"] == h) & (predictions_df["model_key"] == bk)]
        b_ml = evaluate_predictions_breakdown(sub_ml, ["building_type"])
        b_ml["horizon"] = h
        bt_rows.append(b_ml)
    bt_df = pd.concat(bt_rows, ignore_index=True)
    btypes = sorted(bt_df["building_type"].unique())
    x = np.arange(len(btypes))
    width = 0.25
    for idx, h in enumerate([1, 2, 4]):
        sub = bt_df[bt_df["horizon"] == h].set_index("building_type").reindex(btypes)
        ax2.bar(x + (idx - 1) * width, sub["mae"], width=width, label=f"CV-Selected h={h}")
    ax2.set_xticks(x)
    ax2.set_xticklabels(btypes)
    ax2.set_ylabel("MAE (poin indeks)")
    ax2.set_title("MAE Model Terpilih CV per Tipe Bangunan & Horizon")
    ax2.legend(fontsize=8.5)

    fig.suptitle("Analisis Error Model Terpilih CV per Kota dan Tipe Bangunan", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    p4 = figures_dir / "fig4_error_by_city_and_building_type.png"
    fig.savefig(p4, bbox_inches="tight")
    plt.close(fig)
    created.append(p4.name)

    return created


def render_model_summary_md(
    metrics_payload: dict[str, Any],
    cv_df: pd.DataFrame,
    comparison_df: pd.DataFrame,
    city_breakdown_h1: pd.DataFrame,
    city_breakdown_h4: pd.DataFrame,
    btype_breakdown: pd.DataFrame,
) -> str:
    """Render comprehensive Markdown evaluation report separating CV selection from final test."""
    lines = [
        "# Laporan Evaluasi Model Forecasting IHPR — Tahap 2 (Tanpa Test-Set Selection Leakage)",
        "",
        f"- **Waktu training (UTC):** {metrics_payload['generated_at_utc']}",
        f"- **Dataset utama:** `{metrics_payload['input_dataset']}`",
        "- **Protokol Seleksi Model:** Konfigurasi final (eksperimen fitur, formulasi target, algoritma, dan hyperparameter) dipilih **sepenuhnya berdasarkan Expanding-Window CV pada data training (`target <= 2025Q4`)** sebelum menyentuh test set `2026Q1–2026Q3`. Setelah terpilih, model di-fit ulang pada seluruh data training dan dievaluasi satu kali pada final test.",
        "",
        "## 1. Ukuran Sampel Train & Test per Horizon",
        "",
        "| Horizon | Baris Train (`<= 2025Q4`) | Baris Test (`2026Q1-Q3`) | Kota (Train / Test) | Tipe Bangunan |",
        "|---|---:|---:|---:|---:|",
    ]
    for h_str, info in metrics_payload["splits"].items():
        lines.append(
            f"| h={h_str} | {info['train_rows']} | {info['test_rows']} | "
            f"{info['train_cities']} / {info['test_cities']} | {info['test_building_types']} |"
        )

    lines.extend([
        "",
        "> **Keterbatasan cakupan test set:** Test set hanya mencakup 3 triwulan (`2026Q1–2026Q3`) dan tidak mencakup seluruh 17 kota BI pada setiap horizon (`16` kota di `h=1`, `15` kota di `h=2`, `14` kota di `h=4`) akibat baris `carried_forward` yang dikeluarkan.",
        "",
        "## 2. Hasil Expanding-Window CV Training (`target <= 2025Q4`) — Dasar Pemilihan Model",
        "",
        "Peringkat top-5 konfigurasi per horizon + baseline Naive pada 4 fold validasi expanding-window (`2025Q1`, `2025Q2`, `2025Q3`, `2025Q4`):",
        "",
        "| Horizon | Konfigurasi | Eksperimen | Formulasi | Mean CV MAE | Mean CV RMSE | Dipilih CV? |",
        "|---|---|---|---|---:|---:|---|",
    ])
    for h in [1, 2, 4]:
        sub_cv = cv_df[cv_df["horizon"] == h].sort_values(["mean_cv_rmse", "mean_cv_mae"])
        nv_cv = metrics_payload["cv_naive_baselines"][str(h)]
        lines.append(
            f"| h={h} | NaivePersistence (CV) | `baseline` | `persistence` | {nv_cv['mean_cv_mae']:.4f} | {nv_cv['mean_cv_rmse']:.4f} | Baseline |"
        )
        for r in sub_cv.head(5).itertuples(index=False):
            sel_str = "**YA (Terpilih)**" if r.is_cv_selected else ""
            lines.append(
                f"| h={h} | `{r.config_id}` | `{r.experiment}` | `{r.target_mode}` | {r.mean_cv_mae:.4f} | {r.mean_cv_rmse:.4f} | {sel_str} |"
            )

    lines.extend([
        "",
        "## 3. Evaluasi Final Test (`2026Q1–2026Q3`) — Model Terpilih CV vs Baseline Naive Persistence",
        "",
        "| Horizon | Model Terpilih (dari CV Training) | MAE ML (Test) | RMSE ML (Test) | MAPE ML (%) | MAE Naive | RMSE Naive | Keunggulan vs Naive |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ])
    for h in [1, 2, 4]:
        b = metrics_payload["selected_models_by_horizon"][str(h)]
        nv = metrics_payload["naive_baselines"][str(h)]
        mae_diff = nv["mae"] - b["mae"]
        rmse_diff = nv["rmse"] - b["rmse"]
        if mae_diff > 0 and rmse_diff > 0:
            verdict = "Unggul pada MAE & RMSE"
        elif rmse_diff > 0:
            verdict = "Unggul pada RMSE saja (MAE kalah dari Naive)"
        elif mae_diff > 0:
            verdict = "Unggul pada MAE saja (RMSE kalah dari Naive)"
        else:
            verdict = "Tidak mengungguli Naive"
        lines.append(
            f"| h={h} | `{b['config_id']}` (`{b['experiment']}`, `{b['target_mode']}`) | "
            f"{b['mae']:.4f} | {b['rmse']:.4f} | {b['mape_pct']:.4f} | {nv['mae']:.4f} | {nv['rmse']:.4f} | {verdict} |"
        )

    lines.extend([
        "",
        "## 4. Perbandingan Lengkap Semua Kandidat Diagnostik pada Final Test (`2026Q1–2026Q3`)",
        "",
        "| Horizon | Konfigurasi | Eksperimen | Formulasi | Scope | n | MAE | RMSE | MAPE (%) | Dipilih CV? |",
        "|---|---|---|---|---|---:|---:|---:|---:|---|",
    ])
    sorted_comp = comparison_df.sort_values(["horizon", "eval_scope", "mae", "rmse"])
    for r in sorted_comp.itertuples(index=False):
        mape_str = f"{r.mape_pct:.4f}" if pd.notna(r.mape_pct) else "N/A"
        sel_mark = "YA" if r.is_cv_selected else ""
        lines.append(
            f"| h={r.horizon} | `{r.config_id}` | `{r.experiment}` | `{r.target_mode}` | "
            f"`{r.eval_scope}` | {r.n_eval} | {r.mae:.4f} | {r.rmse:.4f} | {mape_str} | {sel_mark} |"
        )

    lines.extend([
        "",
        "## 5. Breakdown Performa per Tipe Bangunan (Model Terpilih CV vs Naive)",
        "",
        "| Horizon | Tipe Bangunan | n | MAE ML | RMSE ML | MAE Naive | RMSE Naive |",
        "|---|---|---:|---:|---:|---:|---:|",
    ])
    for r in btype_breakdown.itertuples(index=False):
        lines.append(
            f"| h={r.horizon} | {r.building_type} | {r.n_eval} | {r.ml_mae:.4f} | {r.ml_rmse:.4f} | "
            f"{r.naive_mae:.4f} | {r.naive_rmse:.4f} |"
        )

    lines.extend([
        "",
        "## 6. Breakdown Performa per Kota (Horizon h=1 & h=4 — Model Terpilih CV vs Naive)",
        "",
        "### Horizon h=1",
        "| Kota | n | MAE ML | MAE Naive |",
        "|---|---:|---:|---:|",
    ])
    for r in city_breakdown_h1.sort_values("ml_mae", ascending=False).itertuples(index=False):
        lines.append(f"| {r.area} | {r.n_eval} | {r.ml_mae:.4f} | {r.naive_mae:.4f} |")

    lines.extend([
        "",
        "### Horizon h=4",
        "| Kota | n | MAE ML | MAE Naive |",
        "|---|---:|---:|---:|",
    ])
    for r in city_breakdown_h4.sort_values("ml_mae", ascending=False).itertuples(index=False):
        lines.append(f"| {r.area} | {r.n_eval} | {r.ml_mae:.4f} | {r.naive_mae:.4f} |")

    lines.append("")
    return "\n".join(lines)
