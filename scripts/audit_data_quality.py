"""Tahap 4 - Data quality audit.

Runs the required checks (missing values, duplicates, value validation, time
series validation, geographic validation, target availability) on every inspected
dataset and stores the findings per dataset.

Run: python3 scripts/audit_data_quality.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from inspect_datasets import read_csv_any  # noqa: E402
from _pipeline_lib import (  # noqa: E402
    AUDIT,
    PROCESSED,
    PREVIEW,
    dataset_id,
    detect_roles,
    ensure_dirs,
    institution_of,
    log,
    now_utc,
    raw_files,
    write_csv,
    write_json,
)

QUAL_DIR = AUDIT / "per_dataset"
FINDINGS_FIELDS = [
    "dataset_id", "category", "check", "severity", "detail", "value",
]


def qfind(rows: list[dict], did: str, category: str, check: str, severity: str, detail: str, value=None) -> None:
    rows.append({"dataset_id": did, "category": category, "check": check,
                 "severity": severity, "detail": detail, "value": value})


# --------------------------------------------------------------------------- generic
def audit_frame(df: pd.DataFrame, did: str, rows: list[dict], label: str) -> dict:
    res = {"label": label, "rows": int(df.shape[0]), "cols": int(df.shape[1])}
    if df.empty:
        return res
    cols = [str(c) for c in df.columns]
    roles = detect_roles(cols)

    miss = {c: int(df[c].isna().sum()) for c in df.columns}
    total_cells = int(df.size)
    miss_total = int(sum(miss.values()))
    res["missing_total"] = miss_total
    res["missing_pct_total"] = round(100 * miss_total / total_cells, 2) if total_cells else 0.0
    res["missing_by_column"] = {k: v for k, v in miss.items() if v}
    if miss_total:
        worst = max(miss, key=lambda k: miss[k])
        qfind(rows, did, "missing", "missing_by_column", "INFO",
              f"{miss_total} sel kosong; kolom terparah {worst} ({miss[worst]} sel)", miss_total)

    dup_full = int(df.duplicated().sum())
    res["duplicate_full_rows"] = dup_full
    if dup_full:
        qfind(rows, did, "duplicate", "duplicate_full_row", "WARNING",
              f"{dup_full} baris identik penuh", dup_full)

    # candidate key duplication: first period-like + first geographic-like + label-like
    key_cols = []
    for cand in (roles["geographic_like"], roles["period_like"]):
        if cand:
            key_cols.append(cand[0])
    label_like = [c for c in cols if re.search(r"(?i)(type|tipe|jenis|kategori|building)", c)]
    if label_like:
        key_cols.append(label_like[0])
    if len(key_cols) >= 2:
        dup_key = int(df.duplicated(subset=key_cols).sum())
        res["duplicate_on_key"] = dup_key
        res["key_columns"] = key_cols
        if dup_key:
            qfind(rows, did, "duplicate", "duplicate_on_candidate_key", "WARNING",
                  f"{dup_key} duplikat pada kunci kandidat {key_cols}", dup_key)

    num = df.select_dtypes(include=[np.number])
    desc = {}
    for c in num.columns:
        s = num[c].dropna()
        if not len(s):
            continue
        q1, q3 = s.quantile([0.25, 0.75])
        iqr = q3 - q1
        lo, hi = q1 - 3 * iqr, q3 + 3 * iqr
        outliers = int(((s < lo) | (s > hi)).sum())
        desc[str(c)] = {
            "min": round(float(s.min()), 4), "max": round(float(s.max()), 4),
            "mean": round(float(s.mean()), 4), "median": round(float(s.median()), 4),
            "n_negative": int((s < 0).sum()), "n_outlier_3iqr": outliers,
            "outlier_bounds": [round(float(lo), 4), round(float(hi), 4)],
        }
        if desc[str(c)]["n_negative"]:
            qfind(rows, did, "value", "negative_values", "WARNING",
                  f"kolom {c} punya {desc[str(c)]['n_negative']} nilai negatif", desc[str(c)]["n_negative"])
        if outliers:
            qfind(rows, did, "value", "outlier_3iqr", "INFO",
                  f"kolom {c}: {outliers} nilai di luar pagar 3xIQR {desc[str(c)]['outlier_bounds']}", outliers)
    res["numeric_profile"] = desc
    res["roles"] = roles
    res["target_like_columns"] = roles["value_like"]
    res["has_property_level_target"] = bool(
        [c for c in roles["value_like"] if re.search(r"(?i)(harga|price|nilai)", c)]
    ) and not re.search(r"(?i)(index|ihpp|ihpr)", " ".join(roles["value_like"]))
    return res


# --------------------------------------------------------------------------- time series
def audit_timeseries(df: pd.DataFrame, did: str, rows: list[dict], period_col: str,
                     value_cols: list[str]) -> dict:
    out = {}
    periods = df[period_col].dropna().astype(str)
    out["n_periods"] = int(periods.nunique())
    out["period_first"] = periods.min() if len(periods) else None
    out["period_last"] = periods.max() if len(periods) else None

    parsed = sorted(periods.unique())
    out["period_list"] = parsed[:80]
    dup_period = int(periods.duplicated().sum())
    out["duplicate_periods"] = dup_period

    # continuity for YYYYQn style periods
    def to_index(p: str):
        m = re.fullmatch(r"(\d{4})Q([1-4])", str(p).strip())
        if m:
            return int(m.group(1)) * 4 + (int(m.group(2)) - 1)
        m = re.fullmatch(r"(\d{4})", str(p).strip())
        if m:
            return int(m.group(1)) * 4
        return None

    idxs = [to_index(p) for p in parsed]
    idxs = [i for i in idxs if i is not None]
    gaps = []
    if len(idxs) > 1:
        for a, b in zip(idxs, idxs[1:]):
            if b - a > 1:
                gaps.append({"after": a, "steps": b - a})
    out["gaps"] = gaps
    out["period_contiguous"] = not gaps
    if gaps:
        qfind(rows, did, "time_series", "period_gap", "WARNING",
              f"{len(gaps)} celah periode pada {period_col}", gaps[:5])

    # repeated-value runs (carry-forward detection), per series not per value
    runs = []
    series_keys = [c for c in df.columns
                   if str(c).lower() in {"area", "building_type", "wilayah", "jenis", "level"}]
    for c in value_cols:
        if c not in df.columns:
            continue
        g = (df.sort_values(period_col).groupby(series_keys)
             if series_keys else df.sort_values(period_col).groupby(c))
        for key, grp in g:
            v = grp[c].to_numpy(dtype="float64", na_value=np.nan)  # noqa: E501
            run = 0
            for i in range(1, len(v)):
                if not np.isnan(v[i]) and not np.isnan(v[i - 1]) and abs(v[i] - v[i - 1]) < 1e-12:
                    run += 1
                else:
                    if run >= 2:
                        runs.append({"series": str(key), "run_length": run})
                    run = 0
            if run >= 2:
                runs.append({"series": str(key), "run_length": run})
    out["repeated_value_runs"] = len(runs)
    out["repeated_value_examples"] = sorted(runs, key=lambda x: -x["run_length"])[:10]
    if runs:
        qfind(rows, did, "time_series", "repeated_values", "INFO",
              f"{len(runs)} rangkaian nilai identik beruntun (indikasi carry-forward)", runs[:3])

    out["sufficient_for_forecasting"] = out["n_periods"] >= 12
    if out["n_periods"] < 12:
        qfind(rows, did, "time_series", "forecast_history", "WARNING",
              f"hanya {out['n_periods']} periode - historis pendek untuk forecasting", out["n_periods"])
    return out


# --------------------------------------------------------------------------- main
def main() -> None:
    ensure_dirs()
    QUAL_DIR.mkdir(parents=True, exist_ok=True)
    findings: list[dict] = []
    results: dict = {}

    for path in raw_files():
        did = dataset_id(path)
        inst = institution_of(path)
        # BP Tapera publishes the same table as CSV and XLSX; audit the CSV only
        csv_twins = [q for q in path.parent.glob("*.csv") if q.stem[:7] == path.stem[:7]]
        if path.suffix.lower() == ".xlsx" and csv_twins:
            entry_x = {"dataset_id": did, "institution": inst, "file": path.name,
                       "bytes": path.stat().st_size, "audited_at_utc": now_utc(),
                       "tables": {}, "skipped": "duplikat format CSV dengan isi identik"}
            results[did] = entry_x
            write_json(QUAL_DIR / f"quality_{did}.json", entry_x)
            continue
        log(f"auditing {path.name}")
        entry = {"dataset_id": did, "institution": inst, "file": path.name,
                 "bytes": path.stat().st_size, "audited_at_utc": now_utc()}
        try:
            if path.suffix.lower() == ".csv":
                df = read_csv_any(path)
                entry["tables"] = {"csv": audit_frame(df, did, findings, "csv")}
            elif path.suffix.lower() == ".xlsx":
                entry["tables"] = {}
                for name in pd.ExcelFile(path).sheet_names:
                    grid = pd.read_excel(path, sheet_name=name, header=None).dropna(how="all")
                    grid.columns = [f"col_{i+1}" for i in range(grid.shape[1])]
                    entry["tables"][name] = audit_frame(grid, did, findings, name)
            elif path.suffix.lower() == ".pdf":
                entry["tables"] = {}
                entry["note"] = "PDF: struktur tabel diekstrak manual, bukan diparse numerik"
            else:
                entry["tables"] = {}
        except Exception as exc:  # noqa: BLE001
            entry["error"] = f"{type(exc).__name__}: {exc}"
        results[did] = entry
        write_json(QUAL_DIR / f"quality_{did}.json", entry)

    # SHPR long tables get a dedicated time-series audit
    for idx_path in sorted(PROCESSED.glob("shpr_index_*.csv")):
        did = idx_path.stem
        df = pd.read_csv(idx_path)
        rows: list[dict] = []
        res = {}
        res["index_table"] = audit_frame(df, did, rows, "shpr_index_long")
        res["time_series"] = audit_timeseries(
            df, did, rows, "period",
            ["index_2018_100"],
        )
        # continuity per city x type
        gaps_series = []
        for (area, btype), grp in df.groupby(["area", "building_type"]):
            ps = sorted(grp["period"].unique())
            def to_i(p):
                m = re.fullmatch(r"(\d{4})Q([1-4])", p)
                return int(m.group(1)) * 4 + int(m.group(2)) - 1 if m else None
            ii = [to_i(p) for p in ps]
            ii = [x for x in ii if x is not None]
            for a, b in zip(ii, ii[1:]):
                if b - a > 1:
                    gaps_series.append({"area": area, "type": btype, "after": a, "steps": b - a})
        res["per_series_gaps"] = gaps_series[:20]
        res["n_series_with_gaps"] = len(gaps_series)
        if gaps_series:
            qfind(rows, did, "time_series", "per_series_gap", "WARNING",
                  f"{len(gaps_series)} seri kota punya celah triwulan", gaps_series[:3])
        findings.extend(rows)
        results[did] = {"dataset_id": did, "institution": "Bank Indonesia",
                         "file": idx_path.name, "tables": res}
        write_json(QUAL_DIR / f"quality_{did}.json", results[did])

    write_csv(QUAL_DIR / "quality_findings.csv", findings, FINDINGS_FIELDS)
    write_json(QUAL_DIR / "quality_all.json", results)
    log(f"done: {len(results)} datasets audited, {len(findings)} findings")


if __name__ == "__main__":
    main()
