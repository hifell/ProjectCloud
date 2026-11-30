"""Audit Data Series SHPR Primer (Bank Indonesia).

Raw input : data/raw/bronze/shpr_series_2026Q3.xlsx  (also supports the older
            shpr_series_2025Q3.xlsx and the legacy bi_legacy_shpr.zip bundle)
Outputs   : data/processed/shpr_index_long.csv
            data/processed/shpr_growth_long.csv
            data/audit/shpr_audit.json

Run: python3 scripts/audit_shpr.py [path-to-xlsx]
"""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

import numpy as np
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
# Folder data bisa di-override (Synapse Spark: ADLS yang di-mount).
DATA = Path(os.environ.get("PROJECTCLOUD_DATA_ROOT") or (ROOT / "data"))
RAW = DATA / "raw" / "bronze"
RAW_DIRS = [RAW, DATA / "raw" / "bank_indonesia"]
PROC = DATA / "processed"
AUDIT = DATA / "audit"

TYPES = ("KECIL", "MENENGAH", "BESAR", "TOTAL")
INDEX_FILENAME_RE = re.compile(r"(Data-Series-SHPR|Data Series SHPR|shpr_series).*\.xlsx$", re.I)


def find_sources(explicit: str | None = None) -> list[Path]:
    """All SHPR workbooks to process (one per vintage)."""
    if explicit:
        p = Path(explicit)
        if not p.exists():
            raise SystemExit(f"not found: {p}")
        return [p]
    out: list[Path] = []
    for d in RAW_DIRS:
        if not d.exists():
            continue
        for c in sorted(d.glob("*.xlsx")):
            if INDEX_FILENAME_RE.match(c.name):
                out.append(c)
    if not out:
        raise SystemExit(f"No SHPR .xlsx found in {RAW_DIRS}")
    return out


def find_source(explicit: str | None = None) -> Path:
    return find_sources(explicit)[0]


def norm_quarter(v) -> str | None:
    if v is None:
        return None
    s = str(v).upper().replace(" ", "").replace(".", "")
    return {"QI": "Q1", "QII": "Q2", "QIII": "Q3", "QIV": "Q4"}.get(s)


def period_map(ws, year_row: int, quarter_row: int) -> dict[int, str]:
    """Map 1-based column index -> 'YYYYQn' using year row + quarter row (forward fill)."""
    years = {}
    for col in range(1, ws.max_column + 1):
        y = ws.cell(row=year_row, column=col).value
        if y is not None and re.fullmatch(r"(19|20)\d{2}", str(y).strip()):
            years[col] = int(str(y).strip())
    out: dict[int, str] = {}
    current_year = None
    for col in range(1, ws.max_column + 1):
        if col in years:
            current_year = years[col]
        q = norm_quarter(ws.cell(row=quarter_row, column=col).value)
        if current_year is not None and q:
            out[col] = f"{current_year}{q}"
    return out


def to_float(v):
    if v is None:
        return np.nan
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "")
    try:
        return float(s)
    except ValueError:
        return np.nan


def split_growth_blocks(pmap: dict[int, str]) -> tuple[dict[int, str], dict[int, str]]:
    """TABEL 3 repeats each period twice: first occurrence = QoQ, second = YoY."""
    seen: dict[str, int] = {}
    qoq: dict[int, str] = {}
    yoy: dict[int, str] = {}
    for col in sorted(pmap):
        period = pmap[col]
        seen[period] = seen.get(period, 0) + 1
        (qoq if seen[period] == 1 else yoy)[col] = period
    return qoq, yoy


def vintage_tag(name: str) -> str:
    year = re.search(r"(20\d{2})", name)
    q = re.search(r"(?:Tw|Triwulan|Q)[\s_-]*(I{1,3}|IV|1|2|3|4)\b", name, re.I)
    if not year:
        return "unknown"
    qm = {"I": "Q1", "II": "Q2", "III": "Q3", "IV": "Q4", "1": "Q1", "2": "Q2", "3": "Q3", "4": "Q4"}
    qq = qm.get(q.group(1).upper(), "") if q else ""
    return f"{year.group(1)}{qq}" if qq else year.group(1)


def audit(src: Path | None = None):
    src = find_source(src)
    wb = openpyxl.load_workbook(src, data_only=True)
    report: dict = {
        "source_file": src.name,
        "source_bytes": src.stat().st_size,
        "sheets": wb.sheetnames,
        "tables": {},
    }

    index_rows: list[dict] = []
    growth_rows: list[dict] = []

    # ---------------- TABEL 1 : national index ----------------
    ws = wb["TABEL 1"]
    pmap = period_map(ws, 6, 7)
    t1_rows = 0
    for row in range(9, ws.max_row + 1):
        label = ws.cell(row=row, column=3).value
        if label is None:
            continue
        label = str(label).strip()
        btype = label.strip().upper()
        if btype in {"TOTAL", "KECIL", "MENENGAH", "BESAR"}:
            for col, period in pmap.items():
                val = to_float(ws.cell(row=row, column=col).value)
                index_rows.append(
                    {
                        "level": "national",
                        "area": "NASIONAL",
                        "area_label_variant": "",
                        "area_label_source": "NASIONAL",
                        "area_label_source_en": "",
                        "building_type": btype,
                        "period": period,
                        "index_2018_100": val,
                    }
                )
                t1_rows += 1
    report["tables"]["TABEL 1 (indeks nasional per tipe)"] = {
        "sheet": "TABEL 1",
        "grid_rows": ws.max_row,
        "grid_cols": ws.max_column,
        "observations_extracted": t1_rows,
        "period_first": min(pmap.values()) if pmap else None,
        "period_last": max(pmap.values()) if pmap else None,
        "n_periods": len(pmap),
    }

    # ---------------- TABEL 2 : city index ----------------
    ws2 = wb["TABEL 2"]
    pmap2 = period_map(ws2, 6, 7)
    t2_rows = 0
    area = None
    area_type = None
    area_label_source = ""
    en_lines: list[str] = []
    for row in range(8, ws2.max_row + 1):
        no = ws2.cell(row=row, column=2).value
        name = ws2.cell(row=row, column=3).value
        name_s = str(name).strip() if name is not None else ""
        if name_s and name_s.upper() not in {"KECIL", "MENENGAH", "BESAR", "TOTAL"}:
            area = name_s.upper()
            area_label_source = name_s
            area_type = None
            en_lines = []
            continue
        if name_s.upper() in {"KECIL", "MENENGAH", "BESAR", "TOTAL"}:
            area_type = name_s.upper()
            if area is None:
                continue
            en = ws2.cell(row=row, column=23).value
            if en is not None:
                en_s = " ".join(str(en).split())
                # only descriptive English labels (more than one word); a bare city
                # name in the English mirror carries no extra information
                if len(en_s.split()) > 1 and en_s not in en_lines:
                    en_lines.append(en_s)
            for col, period in pmap2.items():
                val = to_float(ws2.cell(row=row, column=col).value)
                index_rows.append(
                    {
                        "level": "city",
                        "area": area,
                        "area_label_variant": "",
                        "area_label_source": area_label_source,
                        "area_label_source_en": " ".join(en_lines),
                        "building_type": area_type,
                        "period": period,
                        "index_2018_100": val,
                    }
                )
                t2_rows += 1
    report["tables"]["TABEL 2 (indeks kota x tipe)"] = {
        "sheet": "TABEL 2",
        "grid_rows": ws2.max_row,
        "grid_cols": ws2.max_column,
        "observations_extracted": t2_rows,
        "period_first": min(pmap2.values()) if pmap2 else None,
        "period_last": max(pmap2.values()) if pmap2 else None,
        "n_periods": len(pmap2),
    }

    # ---------------- TABEL 3 : growth (qoq + yoy) ----------------
    # The Indonesian area label can span SEVERAL rows of one block (the composite
    # block carries "GABUNGAN 16 KOTA" / "(Termasuk Jabodebek " / "dan Banten)").
    # Silver v1 treated every one of those lines as a separate area, which split
    # one series into three.  The parser therefore works block-wise: the block
    # header (col D on the header row) is the canonical area, the column C lines
    # are the source row label and are kept as `area_label_variant`.
    ws3 = wb["TABEL 3"]
    pmap3 = period_map(ws3, 5, 6)
    qoq_cols, yoy_cols = split_growth_blocks(pmap3)
    t3_rows = 0
    TYPES = {"KECIL", "MENENGAH", "BESAR", "TOTAL"}
    block_header = ""
    block_lines: list[str] = []
    block_rows: list[dict] = []

    def cell3(col, row):
        v = ws3.cell(row=row, column=col).value
        return str(v).strip().upper() if v is not None else ""

    def flush_block():
        nonlocal block_header, block_lines, block_rows, t3_rows
        if not block_rows:
            block_header, block_lines = "", []
            return
        source_label = " ".join(block_lines) if block_lines else block_header
        canonical = block_header or source_label
        variant = source_label if source_label != canonical else ""
        for r in block_rows:
            r["area"] = canonical
            r["area_label_variant"] = variant
            r["area_label_source"] = source_label
            r["area_label_source_en"] = ""
            growth_rows.append(r)
        t3_rows += len(block_rows)
        block_header, block_lines, block_rows = "", [], []

    for row in range(7, ws3.max_row + 1):
        d, c_ = cell3(4, row), cell3(3, row)
        if d in TYPES:
            if c_ and c_ not in TYPES:
                block_lines.append(c_)
            if not block_header:
                continue
            for col, period in qoq_cols.items():
                block_rows.append(
                    {
                        "area": "",
                        "building_type": d,
                        "period": period,
                        "growth_type": "qoq_pct",
                        "value": to_float(ws3.cell(row=row, column=col).value),
                    }
                )
            for col, period in yoy_cols.items():
                block_rows.append(
                    {
                        "area": "",
                        "building_type": d,
                        "period": period,
                        "growth_type": "yoy_pct",
                        "value": to_float(ws3.cell(row=row, column=col).value),
                    }
                )
        elif d or c_:
            flush_block()
            block_header = d or c_
    flush_block()
    report["tables"]["TABEL 3 (pertumbuhan qoq & yoy)"] = {
        "sheet": "TABEL 3",
        "grid_rows": ws3.max_row,
        "grid_cols": ws3.max_column,
        "observations_extracted": t3_rows,
        "period_first": min(qoq_cols.values()) if qoq_cols else None,
        "period_last": max(qoq_cols.values()) if qoq_cols else None,
        "n_periods": len(qoq_cols),
    }

    PROC.mkdir(parents=True, exist_ok=True)
    AUDIT.mkdir(parents=True, exist_ok=True)

    import pandas as pd

    tag = vintage_tag(src.name)
    idx = pd.DataFrame(index_rows)
    gro = pd.DataFrame(growth_rows)
    idx.to_csv(PROC / f"shpr_index_{tag}.csv", index=False)
    gro.to_csv(PROC / f"shpr_growth_{tag}.csv", index=False)

    # ---------------- quality checks ----------------
    q: dict = {}
    q["index_rows"] = len(idx)
    q["index_cols"] = int(idx.shape[1])
    q["index_dtypes"] = {c: str(t) for c, t in idx.dtypes.items()}
    q["index_missing_cells"] = int(idx.isna().sum().sum())
    q["index_missing_by_col"] = {c: int(v) for c, v in idx.isna().sum().items()}
    q["index_duplicate_keys"] = int(
        idx.duplicated(subset=["level", "area", "building_type", "period"]).sum()
    )
    q["index_rows_with_null_value"] = int(idx["index_2018_100"].isna().sum())

    # period coverage per area
    cov = (
        idx.groupby(["level", "area", "building_type"])["period"]
        .agg(["min", "max", "count"])
        .reset_index()
    )
    q["period_coverage_per_series"] = cov.to_dict("records")

    nat = idx[idx["level"] == "national"]
    city = idx[idx["level"] == "city"]
    q["n_national_series"] = int(nat["building_type"].nunique())
    q["n_areas_city_level"] = int(city["area"].nunique())
    q["areas_city_level"] = sorted(city["area"].unique().tolist())
    q["national_period_count"] = int(nat["period"].nunique())
    q["city_period_count"] = int(city["period"].nunique())

    # unit consistency: index values must be positive and near 100 range
    vals = idx["index_2018_100"].dropna()
    q["index_min"] = float(vals.min())
    q["index_max"] = float(vals.max())
    q["index_nonpositive_count"] = int((vals <= 0).sum())
    q["index_gt_300_count"] = int((vals > 300).sum())

    # outlier check on growth values
    gv = gro["value"].dropna()
    q1, q3 = gv.quantile([0.25, 0.75])
    iqr = q3 - q1
    lo, hi = q1 - 3 * iqr, q3 + 3 * iqr
    outl = gro[(gro["value"] < lo) | (gro["value"] > hi)]
    q["growth_min"] = float(gv.min())
    q["growth_max"] = float(gv.max())
    q["growth_outlier_threshold"] = [float(lo), float(hi)]
    q["growth_outlier_count"] = int(len(outl))
    q["growth_outlier_examples"] = outl.sort_values("value").head(5).to_dict("records")
    q["growth_zero_count"] = int((gro["value"] == 0).sum())
    q["growth_duplicate_keys"] = int(
        gro.duplicated(subset=["area", "building_type", "period", "growth_type"]).sum()
    )

    # cross-check: does growth reproduce the index?
    chk = idx.merge(
        gro[gro["growth_type"] == "qoq_pct"], on=["area", "building_type", "period"], how="inner"
    )
    chk = chk.dropna(subset=["index_2018_100", "value"])
    chk = chk.sort_values(["area", "building_type", "period"])
    prev = idx.sort_values(["area", "building_type", "period"]).copy()
    prev["index_prev"] = prev.groupby(["area", "building_type"])["index_2018_100"].shift(1)
    m = prev.merge(
        gro[gro["growth_type"] == "qoq_pct"], on=["area", "building_type", "period"], how="inner"
    ).dropna(subset=["index_prev", "index_2018_100", "value"])
    m = m[(m["period"] >= "2023Q1")]
    m["recomputed_qoq"] = (m["index_2018_100"] / m["index_prev"] - 1) * 100
    diff = (m["recomputed_qoq"] - m["value"]).abs()
    q["growth_vs_index_max_abs_diff_pct"] = float(diff.max()) if len(diff) else None
    q["growth_vs_index_n_checked"] = int(len(diff))
    q["growth_vs_index_median_abs_diff_pct"] = float(diff.median()) if len(diff) else None

    # repeated-value runs (forward-fill / carried-forward values)
    rep = []
    for (a, t), grp in idx.sort_values("period").groupby(["area", "building_type"]):
        v = grp["index_2018_100"].to_numpy()
        run = 0
        for i in range(1, len(v)):
            if not np.isnan(v[i]) and not np.isnan(v[i - 1]) and v[i] == v[i - 1]:
                run += 1
            else:
                if run >= 2:
                    rep.append({"area": a, "building_type": t, "run_length": run})
                run = 0
        if run >= 2:
            rep.append({"area": a, "building_type": t, "run_length": run})
    q["series_with_repeated_value_runs"] = len(rep)
    q["repeated_value_examples"] = sorted(rep, key=lambda x: -x["run_length"])[:5]
    q["repeated_value_total_runs"] = sum(r["run_length"] for r in rep)
    q["repeated_value_affected_series"] = sorted({f"{r['area']}|{r['building_type']}" for r in rep})
    q["growth_outlier_rows"] = (
        outl.sort_values("value").to_dict("records") if len(outl) else []
    )
    q["growth_outlier_by_area"] = (
        {
            f"{k[0]}|{k[1]}": int(v)
            for k, v in outl.groupby(["area", "building_type"]).size().items()
        }
        if len(outl)
        else {}
    )

    # cross-check: NASIONAL (TABEL 1) vs GABUNGAN 18 KOTA (TABEL 2)
    a = nat[nat["building_type"] == "TOTAL"].set_index("period")["index_2018_100"]
    b = (
        city[(city["area"] == "GABUNGAN 18 KOTA") & (city["building_type"] == "TOTAL")]
        .set_index("period")["index_2018_100"]
    )
    common = a.index.intersection(b.index)
    q["national_vs_gabungan18_n_compared"] = len(common)
    q["national_vs_gabungan18_max_abs_diff"] = (
        float((a.loc[common] - b.loc[common]).abs().max()) if len(common) else None
    )

    report["quality"] = q
    report["vintage_tag"] = tag
    (AUDIT / f"shpr_audit_{tag}.json").write_text(json.dumps(report, indent=2, default=str))
    return report, idx, gro


def print_summary(report, idx, gro):
    print("=" * 78)
    print("SHPR PRIME DATA AUDIT")
    print("=" * 78)
    print(f"file: {report['source_file']}")
    for k, v in report["tables"].items():
        print(f"\n[{k}]")
        for kk, vv in v.items():
            print(f"  {kk}: {vv}")
    q = report["quality"]
    print("\n[QUALITY]")
    for k in (
        "index_rows",
        "index_cols",
        "index_missing_cells",
        "index_rows_with_null_value",
        "index_duplicate_keys",
        "n_national_series",
        "n_areas_city_level",
        "national_period_count",
        "city_period_count",
        "index_min",
        "index_max",
        "index_nonpositive_count",
        "growth_min",
        "growth_max",
        "growth_outlier_count",
        "growth_zero_count",
        "growth_duplicate_keys",
        "growth_vs_index_max_abs_diff_pct",
        "growth_vs_index_median_abs_diff_pct",
        "growth_vs_index_n_checked",
        "series_with_repeated_value_runs",
    ):
        print(f"  {k}: {q.get(k)}")
    print(f"\n  areas: {q.get('areas_city_level')}")
    print("\n[PERIOD COVERAGE PER SERIES]")
    for r in q["period_coverage_per_series"]:
        print(
            f"  {r['level']:9s} {r['area']:16s} {r['building_type']:8s} "
            f"{r['min']}..{r['max']} n={r['count']}"
        )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx", nargs="?", default=None)
    a = ap.parse_args()
    for src in find_sources(a.xlsx):
        rep, i, g = audit(str(src))
        print_summary(rep, i, g)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
