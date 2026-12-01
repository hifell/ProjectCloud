"""Dataset builder and causal feature engineering for IHPR regional forecasting.

Reads Gold Parquet tables strictly in read-only mode and outputs ML-ready
datasets, validation JSON reports, and Markdown summaries into ``data/ml/``.
Does not modify any Raw, Silver, or Gold artifacts or ETL pipelines.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

TARGET_VINTAGE = "2026Q3"
PANEL_GRAIN = ["geography_code", "building_type", "period"]
SERIES_KEYS = ["geography_code", "building_type"]
LAG_QUARTERS = (1, 2, 4)
TARGET_HORIZONS = (1, 2, 4)


def parse_period_to_year_quarter(period: str) -> tuple[int, int]:
    """Parse quarter string such as '2022Q2' into (year, quarter)."""
    if not isinstance(period, str) or "Q" not in period:
        raise ValueError(f"Invalid quarter period string: {period!r}")
    year_str, q_str = period.split("Q", maxsplit=1)
    year = int(year_str)
    quarter = int(q_str)
    if quarter not in (1, 2, 3, 4):
        raise ValueError(f"Invalid quarter number in period: {period!r}")
    return year, quarter


def generate_quarter_sequence(min_period: str, max_period: str) -> list[str]:
    """Generate a contiguous chronological list of quarters from min to max inclusive."""
    y_min, q_min = parse_period_to_year_quarter(min_period)
    y_max, q_max = parse_period_to_year_quarter(max_period)
    if (y_min, q_min) > (y_max, q_max):
        raise ValueError(f"min_period {min_period} > max_period {max_period}")
    quarters: list[str] = []
    y, q = y_min, q_min
    while (y, q) <= (y_max, q_max):
        quarters.append(f"{y}Q{q}")
        q += 1
        if q > 4:
            q = 1
            y += 1
    return quarters


def extract_anomaly_keys(
    price_growth: pd.DataFrame,
    vintage: str = TARGET_VINTAGE,
) -> tuple[set[tuple[str, str, str]], list[dict[str, Any]]]:
    """Identify anomaly keys from gold_price_growth that are ineligible for forecasting."""
    vg = price_growth[price_growth["vintage"] == vintage].copy()
    mask = (vg["anomaly_flag"] != "none") | (~vg["is_forecasting_eligible"].astype(bool))
    flagged = vg.loc[mask].copy()
    flagged_valid = flagged[flagged["geography_code"].notna()]
    keys = {
        (str(row.geography_code), str(row.building_type), str(row.period))
        for row in flagged_valid.itertuples(index=False)
    }
    records = (
        flagged_valid[
            [
                "area",
                "geography_code",
                "building_type",
                "period",
                "growth_type",
                "anomaly_flag",
                "is_forecasting_eligible",
                "qc_flag",
            ]
        ]
        .sort_values(["area", "building_type", "period", "growth_type"])
        .to_dict(orient="records")
    )
    return keys, records


def filter_clean_panel(
    price_index: pd.DataFrame,
    price_growth: pd.DataFrame,
    vintage: str = TARGET_VINTAGE,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Apply all 6 mandatory filters to produce the clean city IHPR panel."""
    funnel: list[dict[str, Any]] = []
    qc_before = {
        str(k): int(v)
        for k, v in price_index["qc_flag"].value_counts(dropna=False).items()
    }
    funnel.append({"step": "raw_gold_price_index", "rows": int(len(price_index))})

    df = price_index[price_index["vintage"] == vintage].copy()
    funnel.append({"step": f"filter_vintage_eq_{vintage}", "rows": int(len(df))})

    df = df[df["series_type"] == "city"].copy()
    funnel.append({"step": "filter_series_type_eq_city", "rows": int(len(df))})

    df = df[df["join_eligible"].astype(bool)].copy()
    funnel.append({"step": "filter_join_eligible_true", "rows": int(len(df))})

    df = df[df["qc_flag"] == "ok"].copy()
    funnel.append({"step": "filter_qc_flag_eq_ok", "rows": int(len(df))})

    df = df[df["geography_match_status"] == "matched"].copy()
    funnel.append({"step": "filter_geography_match_status_matched", "rows": int(len(df))})

    anomaly_keys, anomaly_records = extract_anomaly_keys(price_growth, vintage=vintage)
    is_anomaly = [
        (str(r.geography_code), str(r.building_type), str(r.period)) in anomaly_keys
        for r in df.itertuples(index=False)
    ]
    excluded_df = df.loc[is_anomaly].copy()
    df = df.loc[~pd.Series(is_anomaly, index=df.index)].copy()
    funnel.append(
        {
            "step": "exclude_samarinda_growth_anomalies",
            "rows": int(len(df)),
            "excluded_rows": int(len(excluded_df)),
        }
    )

    df = df.sort_values(PANEL_GRAIN).reset_index(drop=True)

    meta = {
        "funnel": funnel,
        "qc_flag_before_filter": qc_before,
        "qc_flag_after_filter": {
            str(k): int(v) for k, v in df["qc_flag"].value_counts(dropna=False).items()
        },
        "anomaly_keys_in_growth": len(anomaly_keys),
        "anomaly_growth_records": anomaly_records,
        "excluded_index_rows": (
            excluded_df[["area", "geography_code", "building_type", "period", "index_value", "qc_flag"]]
            .sort_values(["area", "building_type", "period"])
            .to_dict(orient="records")
        ),
    }
    return df, meta


def _filter_clean_growth(
    price_growth: pd.DataFrame,
    vintage: str = TARGET_VINTAGE,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Filter forecasting-eligible city growth series split into QoQ and YoY."""
    g = price_growth[
        (price_growth["vintage"] == vintage)
        & (price_growth["series_type"] == "city")
        & (price_growth["join_eligible"].astype(bool))
        & (price_growth["is_forecasting_eligible"].astype(bool))
        & (price_growth["anomaly_flag"] == "none")
        & (price_growth["geography_code"].notna())
    ][PANEL_GRAIN + ["growth_type", "growth_value_pct", "qc_flag"]].copy()

    g_qoq = (
        g[g["growth_type"] == "qoq"]
        .drop(columns=["growth_type"])
        .rename(columns={"growth_value_pct": "bi_qoq_pct", "qc_flag": "bi_qoq_qc_flag"})
    )
    g_yoy = (
        g[g["growth_type"] == "yoy"]
        .drop(columns=["growth_type"])
        .rename(columns={"growth_value_pct": "bi_yoy_pct", "qc_flag": "bi_yoy_qc_flag"})
    )
    return g_qoq, g_yoy


def build_lag_features(
    clean_panel: pd.DataFrame,
    price_growth: pd.DataFrame,
    vintage: str = TARGET_VINTAGE,
) -> pd.DataFrame:
    """Build strictly causal lag/rolling features and multi-horizon targets on an exact calendar grid.

    Instead of row-positional shifting (which skips across excluded ``carried_forward``
    or anomaly gaps), observations are aligned onto a contiguous quarterly calendar grid
    per ``(geography_code, building_type)`` before computing lags, rolling averages,
    and forward horizon targets.
    """
    if clean_panel.empty:
        raise ValueError("clean_panel is empty; cannot build lag features.")

    base_cols = [
        "price_index_key",
        "geography_code",
        "area",
        "geography_name",
        "building_type",
        "building_type_label",
        "period",
        "year",
        "quarter",
        "vintage",
        "index_value",
        "base_year",
        "qc_flag",
        "decision_status",
    ]
    df = clean_panel[base_cols].copy()

    g_qoq, g_yoy = _filter_clean_growth(price_growth, vintage=vintage)
    before_rows = len(df)
    df = df.merge(g_qoq, on=PANEL_GRAIN, how="left", validate="one_to_one")
    df = df.merge(g_yoy, on=PANEL_GRAIN, how="left", validate="one_to_one")
    if len(df) != before_rows:
        raise RuntimeError(f"Unexpected row count change after growth join: {before_rows} -> {len(df)}")

    min_period = str(df["period"].min())
    max_period = str(df["period"].max())
    quarters = generate_quarter_sequence(min_period, max_period)
    q_to_idx = {q: idx for idx, q in enumerate(quarters)}
    idx_to_q = {idx: q for q, idx in q_to_idx.items()}
    df["q_idx"] = df["period"].map(q_to_idx).astype("int64")

    # Build contiguous calendar grid per (geography_code, building_type)
    series_df = df[SERIES_KEYS].drop_duplicates().reset_index(drop=True)
    cal_df = pd.DataFrame({"period": quarters, "q_idx": np.arange(len(quarters), dtype="int64")})
    grid = series_df.merge(cal_df, how="cross")
    grid = grid.merge(
        df[PANEL_GRAIN + ["index_value", "bi_qoq_pct", "bi_yoy_pct"]],
        on=PANEL_GRAIN,
        how="left",
        validate="one_to_one",
    )
    grid = grid.sort_values(SERIES_KEYS + ["q_idx"]).reset_index(drop=True)
    grp = grid.groupby(SERIES_KEYS, sort=False)

    # Exact calendar lags (strictly causal: uses t-k only)
    for k in LAG_QUARTERS:
        grid[f"index_lag_{k}"] = grp["index_value"].shift(k)

    grid["qoq_computed_pct"] = ((grid["index_value"] / grid["index_lag_1"]) - 1.0) * 100.0
    grid["yoy_computed_pct"] = ((grid["index_value"] / grid["index_lag_4"]) - 1.0) * 100.0
    grid["qoq_computed_lag_1"] = grp["qoq_computed_pct"].shift(1)
    grid["yoy_computed_lag_1"] = grp["yoy_computed_pct"].shift(1)
    grid["bi_qoq_lag_1"] = grp["bi_qoq_pct"].shift(1)
    grid["bi_yoy_lag_1"] = grp["bi_yoy_pct"].shift(1)

    # Causal trailing 4-quarter rolling means (uses [t-3, t-2, t-1, t] only)
    grid["rolling_mean_qoq_4q"] = grp["qoq_computed_pct"].transform(
        lambda s: s.rolling(window=4, min_periods=2).mean()
    )
    grid["rolling_mean_bi_qoq_4q"] = grp["bi_qoq_pct"].transform(
        lambda s: s.rolling(window=4, min_periods=2).mean()
    )
    grid["trend_4q_diff"] = grid["index_value"] - grid["index_lag_4"]

    # Exact calendar horizon targets (never imputed)
    for h in TARGET_HORIZONS:
        grid[f"target_index_h{h}"] = grp["index_value"].shift(-h)
        grid[f"period_h{h}"] = grid["q_idx"].map(lambda i, step=h: idx_to_q.get(int(i) + step))

    engineered_cols = [
        "index_lag_1",
        "index_lag_2",
        "index_lag_4",
        "qoq_computed_pct",
        "yoy_computed_pct",
        "qoq_computed_lag_1",
        "yoy_computed_lag_1",
        "bi_qoq_lag_1",
        "bi_yoy_lag_1",
        "rolling_mean_qoq_4q",
        "rolling_mean_bi_qoq_4q",
        "trend_4q_diff",
        "target_index_h1",
        "period_h1",
        "target_index_h2",
        "period_h2",
        "target_index_h4",
        "period_h4",
    ]

    out = df.merge(
        grid[PANEL_GRAIN + engineered_cols],
        on=PANEL_GRAIN,
        how="left",
        validate="one_to_one",
    )

    # Seasonal encoding (cyclical representation of quarter) and naive baseline
    out["quarter_sin"] = np.sin(2.0 * math.pi * out["quarter"].astype(float) / 4.0)
    out["quarter_cos"] = np.cos(2.0 * math.pi * out["quarter"].astype(float) / 4.0)
    out["baseline_naive_index"] = out["index_value"].astype(float)
    out = out.sort_values(SERIES_KEYS + ["q_idx"]).reset_index(drop=True)
    return out


def build_city_context_table(
    city_codes: list[str],
    backlog: pd.DataFrame,
    condition: pd.DataFrame,
    socioeconomic: pd.DataFrame,
    supply: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate city-level cross-sectional context features strictly for the target cities.

    Respects all Gold semantic rules:
    - backlog_1 and backlog_2 remain separate columns (never summed).
    - gold_supply_project_latest uses project counts and ratios only; total_units_recorded
      is never summed as housing stock.
    - All NULL city codes are filtered prior to grouping/joining.
    """
    codes_set = sorted({str(c) for c in city_codes if pd.notna(c)})
    ctx = pd.DataFrame({"geography_code": codes_set})

    # 1. Backlog (2025 & 2026, backlog_1 vs backlog_2 strictly separated)
    hb = backlog[
        backlog["geography_code"].isin(codes_set)
        & backlog["join_eligible"].astype(bool)
    ].copy()
    if not hb.empty:
        hb["col_name"] = (
            "ctx_" + hb["backlog_type"].astype(str) + "_pct_" + hb["observation_year"].astype(str)
        )
        hb_piv = hb.pivot_table(
            index="geography_code",
            columns="col_name",
            values="backlog_pct",
            aggfunc="first",
        ).reset_index()
        ctx = ctx.merge(hb_piv, on="geography_code", how="left", validate="one_to_one")

    # 2. Housing condition (2025)
    hc = condition[
        condition["geography_code"].isin(codes_set)
        & condition["join_eligible"].astype(bool)
    ].copy()
    if not hc.empty:
        hc["col_name"] = (
            "ctx_" + hc["indicator_code"].astype(str) + "_pct_" + hc["observation_year"].astype(str)
        )
        hc_piv = hc.pivot_table(
            index="geography_code",
            columns="col_name",
            values="value",
            aggfunc="first",
        ).reset_index()
        ctx = ctx.merge(hc_piv, on="geography_code", how="left", validate="one_to_one")

    # 3. Socioeconomic (2026 per capita expenditure only for cities)
    so = socioeconomic[
        socioeconomic["geography_code"].isin(codes_set)
        & socioeconomic["join_eligible"].astype(bool)
        & (socioeconomic["indicator_code"] == "pengeluaran_per_kapita")
    ].copy()
    if not so.empty:
        so["col_name"] = "ctx_pengeluaran_per_kapita_ribu_rp_" + so["observation_year"].astype(str)
        so_piv = so.pivot_table(
            index="geography_code",
            columns="col_name",
            values="value",
            aggfunc="first",
        ).reset_index()
        ctx = ctx.merge(so_piv, on="geography_code", how="left", validate="one_to_one")

    # 4. Tapera supply latest recorded project activity (NOT housing stock)
    sup = supply[
        supply["regency_code"].notna()
        & supply["regency_code"].isin(codes_set)
        & supply["join_eligible"].astype(bool)
    ].copy()
    if not sup.empty:
        sup_agg = (
            sup.groupby("regency_code", as_index=False)
            .agg(
                ctx_supply_projects_recorded=("supply_project_latest_key", "count"),
                ctx_supply_projects_active=("is_stale", lambda s: int((~s.astype(bool)).sum())),
                ctx_supply_projects_stale=("is_stale", lambda s: int(s.astype(bool).sum())),
                ctx_supply_share_tapak=("tipe_rumah", lambda s: float((s == "tapak").mean())),
            )
            .rename(columns={"regency_code": "geography_code"})
        )
        sup_agg["ctx_supply_share_active"] = (
            sup_agg["ctx_supply_projects_active"] / sup_agg["ctx_supply_projects_recorded"]
        )
        ctx = ctx.merge(sup_agg, on="geography_code", how="left", validate="one_to_one")

    return ctx


def build_lag_plus_context_dataset(
    lag_df: pd.DataFrame,
    city_context: pd.DataFrame,
) -> pd.DataFrame:
    """Join city cross-sectional context features onto the lag-only panel."""
    before_rows = len(lag_df)
    merged = lag_df.merge(city_context, on="geography_code", how="left", validate="many_to_one")
    if len(merged) != before_rows:
        raise RuntimeError(
            f"Fan-out detected when joining city context: {before_rows} -> {len(merged)}"
        )
    # Mark rows where static 2025/2026 city context post-dates the observation year
    merged["ctx_is_future_snapshot_for_row"] = merged["year"].astype(int) < 2026
    return merged


def _null_summary(df: pd.DataFrame) -> dict[str, dict[str, Any]]:
    n = len(df)
    out: dict[str, dict[str, Any]] = {}
    for col in df.columns:
        cnt = int(df[col].isna().sum())
        out[col] = {
            "null_count": cnt,
            "null_pct": round((cnt / n) * 100.0, 2) if n > 0 else 0.0,
        }
    return out


def validate_datasets(
    clean_panel: pd.DataFrame,
    lag_df: pd.DataFrame,
    context_df: pd.DataFrame,
    filter_meta: dict[str, Any],
    target_vintage: str = TARGET_VINTAGE,
) -> dict[str, Any]:
    """Run automated structural, quality, ordering, and leakage validations."""
    checks: dict[str, Any] = {}

    # 1. Grain uniqueness
    dup_panel = int(clean_panel.duplicated(subset=PANEL_GRAIN).sum())
    dup_lag = int(lag_df.duplicated(subset=PANEL_GRAIN).sum())
    dup_ctx = int(context_df.duplicated(subset=PANEL_GRAIN).sum())
    checks["grain_uniqueness"] = {
        "panel_clean_duplicates": dup_panel,
        "features_lag_only_duplicates": dup_lag,
        "features_lag_plus_context_duplicates": dup_ctx,
        "passed": (dup_panel == 0 and dup_lag == 0 and dup_ctx == 0),
    }

    # 2. Filter invariants (vintage, city, eligibility, qc_flag, Samarinda)
    vintages = sorted(clean_panel["vintage"].dropna().unique().tolist())
    series_types = sorted(clean_panel["series_type"].dropna().unique().tolist())
    qc_flags = sorted(clean_panel["qc_flag"].dropna().unique().tolist())
    match_statuses = sorted(clean_panel["geography_match_status"].dropna().unique().tolist())
    all_join_eligible = bool(clean_panel["join_eligible"].astype(bool).all())

    anom_keys = {
        (str(r["geography_code"]), str(r["building_type"]), str(r["period"]))
        for r in filter_meta.get("anomaly_growth_records", [])
    }
    remaining_anom = sum(
        1
        for r in clean_panel.itertuples(index=False)
        if (str(r.geography_code), str(r.building_type), str(r.period)) in anom_keys
    )
    checks["filter_invariants"] = {
        "vintages_present": vintages,
        "series_types_present": series_types,
        "qc_flags_present": qc_flags,
        "geography_match_statuses_present": match_statuses,
        "all_join_eligible": all_join_eligible,
        "samarinda_anomalies_remaining": int(remaining_anom),
        "passed": (
            vintages == [target_vintage]
            and series_types == ["city"]
            and qc_flags == ["ok"]
            and match_statuses == ["matched"]
            and all_join_eligible
            and remaining_anom == 0
        ),
    }

    # 3. Chronological ordering per series
    is_sorted_monotonic = True
    for _, grp in lag_df.groupby(SERIES_KEYS, sort=False):
        if not grp["q_idx"].is_monotonic_increasing:
            is_sorted_monotonic = False
            break
    checks["chronological_ordering"] = {
        "monotonic_q_idx_per_series": is_sorted_monotonic,
        "passed": is_sorted_monotonic,
    }

    # 4. Exact-calendar lag & target leakage audit
    lookup = lag_df.set_index(["geography_code", "building_type", "q_idx"])["index_value"].to_dict()
    lag_mismatch = 0
    for k in LAG_QUARTERS:
        col = f"index_lag_{k}"
        valid_rows = lag_df[lag_df[col].notna()]
        for r in valid_rows.itertuples(index=False):
            expected = lookup.get((r.geography_code, r.building_type, int(r.q_idx) - k))
            if expected is None or not np.isclose(float(getattr(r, col)), float(expected), atol=1e-9):
                lag_mismatch += 1

    target_mismatch = 0
    for h in TARGET_HORIZONS:
        col = f"target_index_h{h}"
        valid_rows = lag_df[lag_df[col].notna()]
        for r in valid_rows.itertuples(index=False):
            expected = lookup.get((r.geography_code, r.building_type, int(r.q_idx) + h))
            if expected is None or not np.isclose(float(getattr(r, col)), float(expected), atol=1e-9):
                target_mismatch += 1

    # Verify target at max period is strictly NULL (no future leakage / no imputation)
    max_q_idx = int(lag_df["q_idx"].max())
    max_q_non_null_targets = int(
        lag_df.loc[lag_df["q_idx"] == max_q_idx, [f"target_index_h{h}" for h in TARGET_HORIZONS]]
        .notna()
        .sum()
        .sum()
    )

    checks["leakage_prevention"] = {
        "exact_calendar_lag_mismatches": int(lag_mismatch),
        "exact_calendar_target_mismatches": int(target_mismatch),
        "max_period_non_null_targets": max_q_non_null_targets,
        "city_context_temporal_leakage_rows": int(
            context_df["ctx_is_future_snapshot_for_row"].sum()
        ),
        "city_context_experiment_only_warning": (
            "BPS (2025/2026) and Tapera latest-state features post-date historical "
            "2022-2025 quarters; use features_lag_only.parquet for leak-free historical "
            "backtesting and features_lag_plus_city_context.parquet strictly for "
            "cross-sectional ablation experiments."
        ),
        "passed": (
            lag_mismatch == 0
            and target_mismatch == 0
            and max_q_non_null_targets == 0
        ),
    }

    series_counts = clean_panel.groupby(SERIES_KEYS).size()
    max_year_quarter_count = len(
        generate_quarter_sequence(str(clean_panel["period"].min()), str(clean_panel["period"].max()))
    )
    summary_stats = {
        "panel_rows": int(len(clean_panel)),
        "lag_only_rows": int(len(lag_df)),
        "lag_plus_context_rows": int(len(context_df)),
        "lag_only_columns": int(lag_df.shape[1]),
        "lag_plus_context_columns": int(context_df.shape[1]),
        "cities_count": int(clean_panel["geography_code"].nunique()),
        "building_types_count": int(clean_panel["building_type"].nunique()),
        "series_count": int(len(series_counts)),
        "series_length_min": int(series_counts.min()),
        "series_length_median": float(series_counts.median()),
        "series_length_max": int(series_counts.max()),
        "period_min": str(clean_panel["period"].min()),
        "period_max": str(clean_panel["period"].max()),
        "contiguous_quarter_span": int(max_year_quarter_count),
        "handoff_row_count_note": (
            "docs/anggota_3_ml_handoff.md snippet yields 971 rows because it filters "
            "gold_price_index without cross-checking gold_price_growth anomalies. "
            "Excluding the 6 Samarinda anomaly rows from 2022Q3/2023Q2 yields "
            f"{len(clean_panel)} clean rows."
        ),
    }

    all_passed = all(bool(v.get("passed", False)) for v in checks.values())
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "target_vintage": target_vintage,
        "all_checks_passed": all_passed,
        "summary": summary_stats,
        "filter_funnel": filter_meta["funnel"],
        "qc_flag_before_filter": filter_meta["qc_flag_before_filter"],
        "qc_flag_after_filter": filter_meta["qc_flag_after_filter"],
        "excluded_samarinda_index_rows": filter_meta["excluded_index_rows"],
        "checks": checks,
        "missing_values": {
            "panel_clean": _null_summary(clean_panel),
            "features_lag_only": _null_summary(lag_df),
            "features_lag_plus_city_context": _null_summary(context_df),
        },
    }


def render_markdown_summary(report: dict[str, Any]) -> str:
    """Render a human-readable Markdown dataset and validation summary."""
    s = report["summary"]
    lines = [
        "# Ringkasan Dataset ML — Forecasting IHPR Regional",
        "",
        f"- **Waktu build (UTC):** {report['generated_at_utc']}",
        f"- **Vintage target:** `{report['target_vintage']}`",
        f"- **Status seluruh pemeriksaan otomatis:** {'PASS' if report['all_checks_passed'] else 'FAIL'}",
        "",
        "## 1. Funnel Filter (6 Aturan Wajib)",
        "",
        "| Tahap Filter | Jumlah Baris | Catatan |",
        "|---|---:|---|",
    ]
    for step in report["filter_funnel"]:
        note = f"dikecualikan: {step['excluded_rows']} baris" if "excluded_rows" in step else ""
        lines.append(f"| `{step['step']}` | {step['rows']} | {note} |")

    lines.extend([
        "",
        f"> **Penjelasan selisih terhadap angka handoff (`971` baris):** {s['handoff_row_count_note']}",
        "",
        "## 2. Profil Panel Bersih",
        "",
        "| Metrik | Nilai Aktual |",
        "|---|---:|",
        f"| Jumlah baris `panel_clean` | {s['panel_rows']} |",
        f"| Jumlah baris `features_lag_only` | {s['lag_only_rows']} ({s['lag_only_columns']} kolom) |",
        f"| Jumlah baris `features_lag_plus_city_context` | {s['lag_plus_context_rows']} ({s['lag_plus_context_columns']} kolom) |",
        f"| Jumlah kota BI | {s['cities_count']} |",
        f"| Jumlah `building_type` | {s['building_types_count']} |",
        f"| Jumlah seri `(kota x tipe)` | {s['series_count']} |",
        f"| Panjang seri (min / median / max) | {s['series_length_min']} / {s['series_length_median']} / {s['series_length_max']} triwulan |",
        f"| Rentang periode | {s['period_min']} s.d. {s['period_max']} ({s['contiguous_quarter_span']} triwulan kalender) |",
        "",
        "## 3. Ringkasan Pemeriksaan Kualitas & Leakage",
        "",
        "| Pemeriksaan | Status | Detail Kunci |",
        "|---|---|---|",
    ])
    c = report["checks"]
    lines.append(
        f"| Keunikan grain `(geography_code, building_type, period)` | "
        f"{'PASS' if c['grain_uniqueness']['passed'] else 'FAIL'} | "
        f"Duplikat = {c['grain_uniqueness']['panel_clean_duplicates']} |"
    )
    lines.append(
        f"| Invarian filter & anomali Samarinda | "
        f"{'PASS' if c['filter_invariants']['passed'] else 'FAIL'} | "
        f"Anomali tersisa = {c['filter_invariants']['samarinda_anomalies_remaining']} |"
    )
    lines.append(
        f"| Urutan kronologis per seri | "
        f"{'PASS' if c['chronological_ordering']['passed'] else 'FAIL'} | "
        f"Monotonic `q_idx` = {c['chronological_ordering']['monotonic_q_idx_per_series']} |"
    )
    lines.append(
        f"| Pencegahan data leakage lag & target | "
        f"{'PASS' if c['leakage_prevention']['passed'] else 'FAIL'} | "
        f"Mismatch lag = {c['leakage_prevention']['exact_calendar_lag_mismatches']}, "
        f"Mismatch target = {c['leakage_prevention']['exact_calendar_target_mismatches']}, "
        f"Target non-null di ujung seri = {c['leakage_prevention']['max_period_non_null_targets']} |"
    )

    lines.extend([
        "",
        "## 4. Ketersediaan Fitur Utama & Target (`features_lag_only`)",
        "",
        "| Kolom | Terisi | NULL | Keterangan |",
        "|---|---:|---:|---|",
    ])
    lag_nulls = report["missing_values"]["features_lag_only"]
    total = s["lag_only_rows"]
    key_cols = [
        ("index_value", "Nilai IHPR periode t (sekaligus baseline naive persistence)"),
        ("index_lag_1", "Lag eksak t-1 triwulan kalender"),
        ("index_lag_2", "Lag eksak t-2 triwulan kalender"),
        ("index_lag_4", "Lag eksak t-4 triwulan kalender"),
        ("qoq_computed_pct", "Pertumbuhan QoQ kausal dari index_value bersih"),
        ("yoy_computed_pct", "Pertumbuhan YoY kausal dari index_value bersih"),
        ("rolling_mean_qoq_4q", "Rata-rata bergerak 4 triwulan terakhir (kausal, min_periods=2)"),
        ("bi_qoq_pct", "Pertumbuhan QoQ terpublikasi BI (gold_price_growth)"),
        ("bi_yoy_pct", "Pertumbuhan YoY terpublikasi BI (gold_price_growth)"),
        ("target_index_h1", "Target horizon h=1 triwulan ke depan (t+1)"),
        ("target_index_h2", "Target horizon h=2 triwulan ke depan (t+2)"),
        ("target_index_h4", "Target horizon h=4 triwulan ke depan (t+4)"),
    ]
    for col, desc in key_cols:
        null_c = lag_nulls[col]["null_count"]
        lines.append(f"| `{col}` | {total - null_c} | {null_c} | {desc} |")

    lines.extend([
        "",
        "## 5. Peringatan Eksperimen Konteks Kota (BPS & Tapera)",
        "",
        f"> {c['leakage_prevention']['city_context_experiment_only_warning']}",
        f"> Jumlah baris dengan tahun observasi < 2026 (`ctx_is_future_snapshot_for_row=True`): "
        f"**{c['leakage_prevention']['city_context_temporal_leakage_rows']} dari {s['lag_plus_context_rows']} baris**.",
        "",
    ])
    return "\n".join(lines)


def run_build(
    gold_dir: Path,
    output_dir: Path,
    target_vintage: str = TARGET_VINTAGE,
) -> dict[str, Any]:
    """Execute the end-to-end ML dataset build from Gold Parquet (read-only)."""
    gold_dir = Path(gold_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    price_index = pd.read_parquet(gold_dir / "gold_price_index.parquet")
    price_growth = pd.read_parquet(gold_dir / "gold_price_growth.parquet")
    backlog = pd.read_parquet(gold_dir / "gold_housing_backlog.parquet")
    condition = pd.read_parquet(gold_dir / "gold_housing_condition.parquet")
    socioeconomic = pd.read_parquet(gold_dir / "gold_socioeconomic.parquet")
    supply = pd.read_parquet(gold_dir / "gold_supply_project_latest.parquet")

    clean_panel, filter_meta = filter_clean_panel(price_index, price_growth, vintage=target_vintage)
    lag_df = build_lag_features(clean_panel, price_growth, vintage=target_vintage)

    city_codes = sorted(clean_panel["geography_code"].dropna().unique().tolist())
    city_ctx = build_city_context_table(city_codes, backlog, condition, socioeconomic, supply)
    context_df = build_lag_plus_context_dataset(lag_df, city_ctx)

    report = validate_datasets(
        clean_panel, lag_df, context_df, filter_meta, target_vintage=target_vintage
    )
    summary_md = render_markdown_summary(report)

    clean_panel.to_parquet(output_dir / "panel_clean.parquet", index=False)
    lag_df.to_parquet(output_dir / "features_lag_only.parquet", index=False)
    context_df.to_parquet(output_dir / "features_lag_plus_city_context.parquet", index=False)
    (output_dir / "dataset_validation_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (output_dir / "dataset_summary.md").write_text(summary_md, encoding="utf-8")

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build leak-free ML datasets from Gold Parquet tables (read-only on Gold)."
    )
    parser.add_argument(
        "--gold-dir",
        type=Path,
        default=Path("data/gold/parquet"),
        help="Path to Gold Parquet directory (default: data/gold/parquet)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/ml"),
        help="Output directory for ML datasets and validation reports (default: data/ml)",
    )
    args = parser.parse_args(argv)

    report = run_build(args.gold_dir, args.output_dir)
    s = report["summary"]
    print(
        f"[OK] panel_clean={s['panel_rows']} rows | "
        f"lag_only={s['lag_only_rows']}x{s['lag_only_columns']} | "
        f"lag_plus_ctx={s['lag_plus_context_rows']}x{s['lag_plus_context_columns']} | "
        f"checks_passed={report['all_checks_passed']}"
    )
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
