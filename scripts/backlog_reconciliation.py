"""Rekonsiliasi backlog BPS StatPer 2026: sebelum vs sesudah vs sumber PDF.

Sebelum  : Delta `bps/fact_housing_backlog` versi 0 (build Silver asli).
Sesudah  : Delta `bps/fact_housing_backlog` versi terakhir.
Sumber   : data/processed/sp2026_backlog_{provinsi,kabkota}.csv hasil ekstraksi
           NA-aware (scripts/extract_sp2026_backlog.py) - dibaca dari PDF.

Perbandingan dilakukan per (backlog_type, level, wilayah, tahun). Dalam satu
kelompok bisa ada >1 baris bila label PDF terpotong (mis. 'Kab. Ogan Komering
Ulu' untuk 3 kabupaten); baris di dalam kelompok dipasangkan menurut nilai
(pasangan unik), bukan urutan file.

Keluaran : data/audit/backlog_reconciliation.csv        (1 baris per wilayah/tahun)
           data/audit/backlog_reconciliation_summary.json

Tidak mengubah data/raw, tidak mengubah tabel Silver.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

from _silver_lib import SILVER, now_utc, spark_session  # noqa: E402

PROC = Path("data/processed")
AUDIT = Path("data/audit")
TABLE = "bps/fact_housing_backlog"
OUT_CSV = AUDIT / "backlog_reconciliation.csv"
OUT_JSON = AUDIT / "backlog_reconciliation_summary.json"

LEVEL_MAP = {"kabkota": "regency", "provinsi": "province"}
VALUE_COLS = {
    2025: ("persentase_2025", "jumlah_rt_ribu_2025"),
    2026: ("persentase_2026", "jumlah_rt_ribu_2026"),
}


def load_source() -> pd.DataFrame:
    """Sumber (hasil ekstraksi PDF) panjang: satu baris per wilayah/tahun."""
    df = pd.concat(
        [
            pd.read_csv(PROC / "sp2026_backlog_provinsi.csv"),
            pd.read_csv(PROC / "sp2026_backlog_kabkota.csv"),
        ],
        ignore_index=True,
    ).rename(columns={"backlog": "backlog_type"})
    rows = []
    for r in df.itertuples():
        for year, (pct_col, hh_col) in VALUE_COLS.items():
            level = LEVEL_MAP.get(r.level, r.level)
            if str(r.wilayah).strip() == "Indonesia":
                level = "national"
            rows.append(
                {
                    "backlog_type": r.backlog_type,
                    "level": level,
                    "wilayah": str(r.wilayah).strip(),
                    "observation_year": year,
                    "src_pct": getattr(r, pct_col),
                    "src_hh": getattr(r, hh_col),
                    "src_pct_status": getattr(r, f"value_status_{pct_col}"),
                    "src_hh_status": getattr(r, f"value_status_{hh_col}"),
                    "src_page": r.source_page,
                    "src_line": r.source_line,
                    "src_text": r.source_text,
                }
            )
    return pd.DataFrame(rows)


def read_silver(spark, version: int | None) -> pd.DataFrame:
    reader = spark.read.format("delta")
    if version is not None:
        reader = reader.option("versionAsOf", version)
    df = reader.load(str(SILVER / TABLE)).toPandas()
    keep = [
        "geography_level",
        "geography_code",
        "geography_name",
        "geography_name_source",
        "geography_match_status",
        "qc_flag",
        "backlog_type",
        "observation_year",
        "value_pct",
        "households_thousand",
        "value_pct_status",
        "households_thousand_status",
        "source_page",
        "source_line",
    ]
    df = df[[c for c in keep if c in df.columns]]
    df["level"] = df["geography_level"].map(LEVEL_MAP).fillna(df["geography_level"])
    df["wilayah"] = df["geography_name_source"].astype(str).str.strip()
    return df


def sort_key(row: dict) -> tuple:
    """Urutan stabil: nilai tidak-null dulu, lalu nilai."""
    pct = row.get("pct")
    hh = row.get("hh")
    return (
        0 if pd.notna(pct) else 1,
        float(pct) if pd.notna(pct) else 0.0,
        0 if pd.notna(hh) else 1,
        float(hh) if pd.notna(hh) else 0.0,
    )


def group_rows(df: pd.DataFrame, pct_col: str, hh_col: str,
               pct_status_col: str, hh_status_col: str) -> dict:
    out: dict[tuple, list[dict]] = {}
    for r in df.itertuples():
        key = (
            str(r.backlog_type),
            str(r.level),
            str(r.wilayah),
            int(r.observation_year),
        )
        out.setdefault(key, []).append(
            {
                "pct": getattr(r, pct_col),
                "hh": getattr(r, hh_col),
                "pct_status": getattr(r, pct_status_col, None),
                "hh_status": getattr(r, hh_status_col, None),
                "row": r,
            }
        )
    for key in out:
        out[key].sort(key=sort_key)
    return out


def main() -> None:
    src = load_source()
    spark = spark_session("backlog-reconciliation")
    try:
        versions = spark.sql(f"DESCRIBE HISTORY delta.`{SILVER / TABLE}`").collect()
        v_before = 0
        v_after = max(int(r.version) for r in versions)
        before = read_silver(spark, v_before)
        after = read_silver(spark, None)
    finally:
        spark.stop()

    src = src.rename(
        columns={
            "src_pct": "pct",
            "src_hh": "hh",
            "src_pct_status": "pct_status_pct",
            "src_hh_status": "hh_status_hh",
            "src_page": "page",
            "src_line": "line",
            "src_text": "text",
        }
    )
    before = before.rename(
        columns={
            "value_pct": "pct",
            "households_thousand": "hh",
            "value_pct_status": "pct_status_pct",
            "households_thousand_status": "hh_status_hh",
            "source_page": "page",
            "source_line": "line",
        }
    )
    after = after.rename(
        columns={
            "value_pct": "pct",
            "households_thousand": "hh",
            "value_pct_status": "pct_status_pct",
            "households_thousand_status": "hh_status_hh",
            "source_page": "page",
            "source_line": "line",
        }
    )

    g_src = group_rows(src, "pct", "hh", "pct_status_pct", "hh_status_hh")
    g_before = group_rows(before, "pct", "hh", "pct_status_pct", "hh_status_hh")
    g_after = group_rows(after, "pct", "hh", "pct_status_pct", "hh_status_hh")

    all_keys = sorted(set(g_src) | set(g_before) | set(g_after))
    out_rows = []
    for key in all_keys:
        btype, level, wilayah, year = key
        s_rows = g_src.get(key, [])
        b_rows = g_before.get(key, [])
        a_rows = g_after.get(key, [])
        n = max(len(s_rows), len(b_rows), len(a_rows))
        for i in range(n):
            s = s_rows[i] if i < len(s_rows) else None
            b = b_rows[i] if i < len(b_rows) else None
            a = a_rows[i] if i < len(a_rows) else None

            def val(x, field):
                return None if x is None else x.get(field)

            b_pct, a_pct = val(b, "pct"), val(a, "pct")
            b_hh, a_hh = val(b, "hh"), val(a, "hh")
            has_b = b is not None and (pd.notna(b_pct) or pd.notna(b_hh))
            has_a = a is not None and (pd.notna(a_pct) or pd.notna(a_hh))
            if not has_b and has_a:
                cat = "BARIS_BARU"
            elif has_b and not has_a:
                cat = "HILANG"
            elif not has_b and not has_a:
                cat = "TIDAK_BERUBAH_MISSING"
            elif b_pct != a_pct or b_hh != a_hh:
                cat = "NILAI_BERUBAH"
            else:
                cat = "TIDAK_BERUBAH"

            def diff(x, y):
                if x is None or y is None or pd.isna(x) or pd.isna(y):
                    return None
                return round(float(y) - float(x), 6)

            sr = s["row"] if s else None
            ar = a["row"] if a else None
            br = b["row"] if b else None
            sisi = "+".join(
                x for x, flag in (("src", s is not None), ("before", b is not None),
                                  ("after", a is not None)) if flag
            )
            catatan = ""
            bw = getattr(br, "wilayah", None)
            if b is not None and bw is not None and str(bw) != str(wilayah):
                catatan = (
                    f"nama wilayah pada Silver lama rusak: '{bw}' "
                    f"(angka NA ikut terambil sebagai nama; kolom persen/RT bergeser)"
                )
            elif cat == "BARIS_BARU":
                catatan = "baris baru ada di Silver setelah remediasi"
            elif cat == "HILANG":
                catatan = "baris tidak ada lagi di Silver setelah remediasi"

            out_rows.append(
                {
                    "backlog_type": btype,
                    "level": level,
                    "wilayah": wilayah,
                    "before_wilayah": getattr(br, "wilayah", None),
                    "observation_year": year,
                    "sisi_baris": sisi,
                    "catatan": catatan,
                    "kategori": cat,
                    "source_value_pct": val(s, "pct"),
                    "source_households_thousand": val(s, "hh"),
                    "source_pct_status": val(s, "pct_status"),
                    "source_hh_status": val(s, "hh_status"),
                    "before_value_pct": b_pct,
                    "before_households_thousand": b_hh,
                    "after_value_pct": a_pct,
                    "after_households_thousand": a_hh,
                    "after_value_pct_status": val(a, "pct_status"),
                    "after_households_thousand_status": val(a, "hh_status"),
                    "after_geography_code": getattr(ar, "geography_code", None),
                    "after_geography_match_status": getattr(ar, "geography_match_status", None),
                    "after_qc_flag": getattr(ar, "qc_flag", None),
                    "before_geography_code": getattr(br, "geography_code", None),
                    "perbedaan_value_pct": diff(b_pct, a_pct),
                    "perbedaan_households_thousand": diff(b_hh, a_hh),
                    "source_page": getattr(sr, "page", None),
                    "source_line": getattr(sr, "line", None),
                    "source_text": getattr(sr, "text", None),
                }
            )

    out = pd.DataFrame(out_rows)
    AUDIT.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_CSV, index=False)

    changed = out[out["kategori"].isin(["BARIS_BARU", "NILAI_BERUBAH", "HILANG"])]
    summary = {
        "generated_at_utc": now_utc(),
        "table": TABLE,
        "delta_version_before": v_before,
        "delta_version_after": v_after,
        "source_rows": int(len(src)),
        "before_rows": int(len(before)),
        "after_rows": int(len(after)),
        "reconciliation_rows": int(len(out)),
        "kategori_counts": {k: int(v) for k, v in out["kategori"].value_counts().items()},
        "perubahan_detail": changed.to_dict("records"),
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")

    print(f"rekonsiliasi: {len(out)} baris -> {OUT_CSV}")
    for k, v in summary["kategori_counts"].items():
        print(f"  {k}: {v}")
    print(f"sumber={summary['source_rows']} sebelum={summary['before_rows']} sesudah={summary['after_rows']}")


if __name__ == "__main__":
    main()
