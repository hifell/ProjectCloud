"""Regression test remediasi backlog Silver (StatPer 2026).

Membandingkan: jumlah baris sumber -> hasil ekstraksi -> Silver, jumlah missing,
jumlah karantina, nilai per wilayah, coverage per backlog_type. Plus: tabel
non-backlog tidak berubah, checksum raw tidak berubah, Delta read-back berhasil.

Jalankan: python3 scripts/test_backlog_remediation.py
Keluaran : data/audit/backlog_regression_report.md
           data/audit/backlog_regression_report.json
Keluar dengan kode != 0 bila ada test yang gagal.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

from _silver_lib import SILVER, now_utc, spark_session, verify_raw_checksums  # noqa: E402
from silver_fingerprint import TABLES as FP_TABLES  # noqa: E402
from silver_fingerprint import fingerprint  # noqa: E402

PROC = Path("data/processed")
AUDIT = Path("data/audit")
PDF = Path("data/raw/bps/bps_statistik_perumah_2026.pdf")
TABLE = "bps/fact_housing_backlog"

# Nilai emas (golden values) dari run 2026-11-18 setelah remediasi.
GOLDEN = {
    "rows_tabel_2_1": 39,
    "rows_tabel_2_2": 514,
    "rows_tabel_2_3": 39,
    "rows_tabel_2_4": 514,
    "rows_provinsi": 78,
    "rows_kabkota": 1028,
    "karantina": 0,
    "baris_missing": 21,
    "missing_semua": 15,
    "missing_partial": 6,
    "silver_rows": 2212,
    "silver_value_pct_null": 36,
    "silver_households_null": 36,
    "silver_unmatched_wilayah": 4,
    "silver_unmatched_rows": 36,
    "silver_unmapped_structural": 2,
    "silver_unmapped_structural_rows": 8,
    "silver_truncated_labels": 2,
    "silver_truncated_rows": 28,
    "distinct_wilayah_names": 509,
}

LEVEL_MAP = {"kabkota": "regency", "provinsi": "province"}

STATUS_COLS = [
    "value_status_persentase_2025",
    "value_status_persentase_2026",
    "value_status_jumlah_rt_ribu_2025",
    "value_status_jumlah_rt_ribu_2026",
]

RESULTS: list[dict] = []


def check(name: str, ok: bool, detail: str, nilai=None) -> bool:
    RESULTS.append(
        {"test": name, "status": "PASS" if ok else "FAIL", "detail": detail, "nilai": nilai}
    )
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    return ok


def pdf_lines() -> list[str]:
    proc = subprocess.run(
        ["pdftotext", "-layout", str(PDF), "-"], capture_output=True, text=True, timeout=600
    )
    if proc.returncode != 0:
        raise SystemExit("pdftotext gagal")
    lines: list[str] = []
    for page in proc.stdout.split("\f"):
        lines.extend(page.split("\n"))
    return lines


def main() -> None:
    kab = pd.read_csv(PROC / "sp2026_backlog_kabkota.csv")
    prov = pd.read_csv(PROC / "sp2026_backlog_provinsi.csv")
    quar = pd.read_csv(PROC / "sp2026_backlog_quarantine.csv")

    # --- T01 jumlah baris sumber per tabel PDF ------------------------------
    counts = (
        pd.concat([prov, kab], ignore_index=True)
        .groupby(["tabel", "level"]).size().to_dict()
    )
    got = {
        "rows_tabel_2_1": int(counts.get(("Tabel 2.1", "provinsi"), 0)),
        "rows_tabel_2_2": int(counts.get(("Tabel 2.2", "kabkota"), 0)),
        "rows_tabel_2_3": int(counts.get(("Tabel 2.3", "provinsi"), 0)),
        "rows_tabel_2_4": int(counts.get(("Tabel 2.4", "kabkota"), 0)),
        "rows_provinsi": int(len(prov)),
        "rows_kabkota": int(len(kab)),
    }
    check(
        "T01_SOURCE_ROW_COUNTS",
        all(got[k] == GOLDEN[k] for k in got),
        f"baris hasil ekstraksi per tabel PDF: {got}",
        got,
    )

    # --- T02 baris sumber = jumlah wilayah resmi ----------------------------
    dim_reg = pd.read_csv(SILVER / "dimensions" / "dim_regency.csv", dtype=str)
    dim_prov = pd.read_csv(SILVER / "dimensions" / "dim_province.csv", dtype=str)
    anchor_ok = (
        got["rows_tabel_2_2"] == len(dim_reg)
        and got["rows_tabel_2_4"] == len(dim_reg)
        and got["rows_tabel_2_1"] == len(dim_prov) + 1
        and got["rows_tabel_2_3"] == len(dim_prov) + 1
    )
    check(
        "T02_SOURCE_ANCHOR_DIM",
        anchor_ok,
        f"Tabel 2.2/2.4 == dim_regency ({len(dim_reg)}), Tabel 2.1/2.3 == dim_province+1 "
        f"({len(dim_prov)}+1 = {len(dim_prov) + 1})",
        {"dim_regency": len(dim_reg), "dim_province": len(dim_prov)},
    )

    # --- T03 karantina kosong ------------------------------------------------
    check(
        "T03_QUARANTINE_EMPTY",
        len(quar) == GOLDEN["karantina"],
        f"baris karantina: {len(quar)} (harus 0; baris tak pasti dibuang, bukan dipaksakan)",
        {"karantina": len(quar)},
    )

    # --- T04 jumlah missing --------------------------------------------------
    allrows = pd.concat([prov, kab], ignore_index=True)
    nmiss = (allrows[STATUS_COLS] != "value").sum(axis=1)
    missing_rows = int((nmiss > 0).sum())
    semu = int((nmiss == 4).sum())
    partial = int(((nmiss > 0) & (nmiss < 4)).sum())
    check(
        "T04_MISSING_COUNTS",
        missing_rows == GOLDEN["baris_missing"]
        and semu == GOLDEN["missing_semua"]
        and partial == GOLDEN["missing_partial"],
        f"baris >=1 sel missing: {missing_rows} (semua sel missing: {semu}, parsial: {partial})",
        {"missing_rows": missing_rows, "semua": semu, "partial": partial},
    )

    # --- T05 missing tidak pernah jadi nol ----------------------------------
    miss_mask = allrows[STATUS_COLS].apply(lambda s: s != "value")
    zeros = (
        allrows[miss_mask.values]
        .loc[lambda d: d[["persentase_2025", "persentase_2026",
                          "jumlah_rt_ribu_2025", "jumlah_rt_ribu_2026"]].eq(0).any(axis=1)]
    )
    check(
        "T05_NO_MISSING_AS_ZERO",
        len(zeros) == 0,
        f"sel berstatus missing yang bernilai 0: {len(zeros)} (harus 0)",
        {"baris": len(zeros)},
    )

    # --- T06 status missing hanya dari notasi sumber -------------------------
    allowed = {
        "missing_source_na",
        "missing_source_dash",
        "missing_source_ellipsis",
        "missing_source_empty",
        "approx_zero_source",
    }
    seen = set()
    for c in STATUS_COLS:
        seen |= set(allrows[c].dropna().unique())
    bad = seen - allowed - {"value"}
    check(
        "T06_STATUS_VOCABULARY",
        not bad,
        f"status yang dipakai: {sorted(seen)}",
        {"status_asing": sorted(bad)},
    )

    spark = spark_session("backlog-regression")
    try:
        silver = spark.read.format("delta").load(str(SILVER / TABLE)).toPandas()
        after_fp = {rel: fingerprint(spark, rel) for rel in FP_TABLES}
    finally:
        spark.stop()

    # --- T07 jumlah baris Silver --------------------------------------------
    check(
        "T07_SILVER_ROW_COUNT",
        len(silver) == GOLDEN["silver_rows"],
        f"baris Silver fact_housing_backlog: {len(silver)} "
        f"(39 provinsi + 514 kab/kota) x 2 tipe backlog x 2 tahun = {GOLDEN['silver_rows']})",
        {"silver_rows": len(silver)},
    )

    # --- T08 jumlah missing di Silver ---------------------------------------
    null_pct = int(silver["value_pct"].isna().sum())
    null_hh = int(silver["households_thousand"].isna().sum())
    check(
        "T08_SILVER_MISSING_MATCHES_SOURCE",
        null_pct == GOLDEN["silver_value_pct_null"]
        and null_hh == GOLDEN["silver_households_null"],
        f"value_pct null: {null_pct}, households_thousand null: {null_hh} "
        f"(sumber: 18 sel 2025 + 18 sel 2026 = 36 per kolom)",
        {"null_pct": null_pct, "null_hh": null_hh},
    )

    # --- T09 nilai per wilayah -----------------------------------------------
    def same(a, b) -> bool:
        if pd.isna(a) and pd.isna(b):
            return True
        if pd.isna(a) or pd.isna(b):
            return False
        return abs(float(a) - float(b)) < 1e-9

    src_long = []
    for r in allrows.itertuples():
        for yr, pct, hh, spct, shh in (
            (2025, r.persentase_2025, r.jumlah_rt_ribu_2025,
             r.value_status_persentase_2025, r.value_status_jumlah_rt_ribu_2025),
            (2026, r.persentase_2026, r.jumlah_rt_ribu_2026,
             r.value_status_persentase_2026, r.value_status_jumlah_rt_ribu_2026),
        ):
            level = LEVEL_MAP.get(r.level, r.level)
            if str(r.wilayah).strip() == "Indonesia":
                level = "national"
            src_long.append(
                {
                    "backlog_type": r.backlog,
                    "level": level,
                    "wilayah": str(r.wilayah).strip(),
                    "observation_year": yr,
                    "src_pct": pct,
                    "src_hh": hh,
                    "src_pct_status": spct,
                    "src_hh_status": shh,
                }
            )
    src_long = pd.DataFrame(src_long)
    silver_long = silver.copy()
    silver_long["level"] = silver_long["geography_level"].map(LEVEL_MAP).fillna(
        silver_long["geography_level"]
    )
    silver_long["wilayah"] = silver_long["geography_name_source"].astype(str).str.strip()

    def groups(df, pct_col, hh_col):
        out = {}
        for r in df.itertuples():
            key = (str(r.backlog_type), str(r.level), str(r.wilayah), int(r.observation_year))
            out.setdefault(key, []).append(r)
        for key in out:
            out[key].sort(key=lambda x: (
                0 if pd.notna(getattr(x, pct_col)) else 1,
                float(getattr(x, pct_col)) if pd.notna(getattr(x, pct_col)) else 0.0,
                0 if pd.notna(getattr(x, hh_col)) else 1,
                float(getattr(x, hh_col)) if pd.notna(getattr(x, hh_col)) else 0.0,
            ))
        return out

    g_src = groups(src_long, "src_pct", "src_hh")
    g_silver = groups(silver_long, "value_pct", "households_thousand")
    unmatched_join = 0
    val_mismatch = 0
    hh_mismatch = 0
    status_mismatch = 0
    for key in set(g_src) | set(g_silver):
        s_rows = g_src.get(key, [])
        a_rows = g_silver.get(key, [])
        unmatched_join += abs(len(s_rows) - len(a_rows))
        for s, a in zip(s_rows, a_rows):
            if not same(s.src_pct, a.value_pct):
                val_mismatch += 1
            if not same(s.src_hh, a.households_thousand):
                hh_mismatch += 1
            if (s.src_pct_status != a.value_pct_status) or (
                s.src_hh_status != a.households_thousand_status
            ):
                status_mismatch += 1
    check(
        "T09_VALUE_PER_REGION",
        unmatched_join == 0 and val_mismatch == 0 and hh_mismatch == 0 and status_mismatch == 0,
        f"baris tidak ter-pasangkan: {unmatched_join}, beda value_pct: {val_mismatch}, "
        f"beda households_thousand: {hh_mismatch}, beda status: {status_mismatch}",
        {"unmatched_join": unmatched_join, "val": val_mismatch, "hh": hh_mismatch,
         "status": status_mismatch},
    )

    # --- T10 missing di Silver tidak bernilai 0 -----------------------------
    zero_rows = int(
        silver[silver["value_pct"].isna() | silver["households_thousand"].isna()]
        .loc[lambda d: d["value_pct"].eq(0).fillna(False) | d["households_thousand"].eq(0).fillna(False)]
        .shape[0]
    )
    check(
        "T10_SILVER_NO_MISSING_AS_ZERO",
        zero_rows == 0,
        f"baris Silver dengan sel missing bernilai 0: {zero_rows} (harus 0)",
        {"baris": zero_rows},
    )

    # --- T11 coverage per backlog_type ---------------------------------------
    rows_src = allrows.groupby(["backlog", "level"]).size().to_dict()
    names_src = allrows.groupby(["backlog", "level"])["wilayah"].nunique().to_dict()
    rows_silver = silver.groupby(["backlog_type", "geography_level"]).size().to_dict()
    s1 = set(allrows[allrows["backlog"] == "backlog_1"]["wilayah"])
    s2 = set(allrows[allrows["backlog"] == "backlog_2"]["wilayah"])
    cov_ok = (
        rows_src.get(("backlog_1", "kabkota")) == 514
        and rows_src.get(("backlog_2", "kabkota")) == 514
        and rows_src.get(("backlog_1", "provinsi")) == 39
        and rows_src.get(("backlog_2", "provinsi")) == 39
        and rows_silver.get(("backlog_1", "regency")) == 1028
        and rows_silver.get(("backlog_2", "regency")) == 1028
        and rows_silver.get(("backlog_1", "province")) == 76
        and rows_silver.get(("backlog_2", "province")) == 76
        and rows_silver.get(("backlog_1", "national")) == 2
        and rows_silver.get(("backlog_2", "national")) == 2
        and names_src.get(("backlog_1", "kabkota")) == GOLDEN["distinct_wilayah_names"]
        and names_src.get(("backlog_2", "kabkota")) == GOLDEN["distinct_wilayah_names"]
        and s1 == s2
    )
    check(
        "T11_COVERAGE_PER_BACKLOG_TYPE",
        cov_ok,
        f"baris sumber {rows_src}; nama distinct sumber {names_src}; baris Silver {rows_silver}; "
        f"himpunan wilayah backlog_1 == backlog_2: {s1 == s2}",
        {"baris_sumber": {str(k): v for k, v in rows_src.items()},
         "nama_sumber": {str(k): v for k, v in names_src.items()},
         "baris_silver": {str(k): v for k, v in rows_silver.items()}},
    )

    # --- T12 wilayah tanpa kode (karantina Silver) ---------------------------
    unmatched = silver[silver["geography_code"].isna()]
    uniq = sorted(unmatched["geography_name_source"].unique())
    structural = sorted(
        unmatched[unmatched["geography_match_status"] == "unmatched"]["geography_name_source"].unique()
    )
    truncated = sorted(
        unmatched[unmatched["geography_match_status"] == "ambiguous_truncated_name"][
            "geography_name_source"
        ].unique()
    )
    n_struct = int((unmatched["geography_match_status"] == "unmatched").sum())
    n_trunc = int((unmatched["geography_match_status"] == "ambiguous_truncated_name").sum())
    check(
        "T12_SILVER_UNMAPPED_REGIONS",
        len(uniq) == GOLDEN["silver_unmatched_wilayah"]
        and len(unmatched) == GOLDEN["silver_unmatched_rows"]
        and len(structural) == GOLDEN["silver_unmapped_structural"]
        and n_struct == GOLDEN["silver_unmapped_structural_rows"]
        and len(truncated) == GOLDEN["silver_truncated_labels"]
        and n_trunc == GOLDEN["silver_truncated_rows"],
        f"tanpa kode: {uniq} ({len(unmatched)} baris). Struktural (perubahan nama wilayah BPS): "
        f"{structural} ({n_struct} baris). Label PDF terpotong: {truncated} ({n_trunc} baris)",
        {"wilayah": uniq, "baris": len(unmatched), "struktural": structural,
         "terpotong": truncated},
    )

    # --- T13 satuan & rentang nilai -----------------------------------------
    pct = silver["value_pct"].dropna()
    hh = silver["households_thousand"].dropna()
    unit_pct = sorted(silver["unit_pct"].dropna().unique())
    unit_hh = sorted(silver["unit_households"].dropna().unique())
    range_ok = (
        (pct >= 0).all() and (pct <= 100).all() and (hh >= 0).all()
        and unit_pct == ["persen"] and unit_hh == ["ribu rumah tangga"]
    )
    check(
        "T13_UNITS_AND_RANGES",
        range_ok,
        f"value_pct dalam [0,100]: {bool(((pct >= 0) & (pct <= 100)).all())}; "
        f"households_thousand >= 0: {bool((hh >= 0).all())}; unit_pct={unit_pct}; "
        f"unit_households={unit_hh}",
        {"unit_pct": unit_pct, "unit_households": unit_hh},
    )

    # --- T14 keterlacakan ke PDF --------------------------------------------
    lines = pdf_lines()
    trace_bad = 0
    for r in silver.itertuples():
        ln = r.source_line
        if ln is None or pd.isna(ln) or int(ln) < 1 or int(ln) > len(lines):
            trace_bad += 1
            continue
        src = " ".join(str(r.source_text or "").split())
        hay = " ".join(lines[int(ln) - 1].split())
        if src and src not in hay:
            trace_bad += 1
    check(
        "T14_TRACEABILITY_TO_PDF",
        trace_bad == 0,
        f"baris Silver yang source_text-nya tidak cocok dengan baris PDF pada source_line: "
        f"{trace_bad}",
        {"tidak_cocok": trace_bad, "total_baris_pdf": len(lines)},
    )

    # --- T15 tabel non-backlog tidak berubah --------------------------------
    before_fp = json.loads((AUDIT / "silver_fingerprint_before.json").read_text())
    changed = []
    for rel in FP_TABLES:
        b = before_fp["tables"][rel]
        a = after_fp[rel]
        if b["rows"] != a["rows"] or b["content_sha256"] != a["content_sha256"]:
            changed.append(
                {
                    "tabel": rel,
                    "baris_sebelum": b["rows"],
                    "baris_sesudah": a["rows"],
                    "hash_sebelum": b["content_sha256"][:12],
                    "hash_sesudah": a["content_sha256"][:12],
                }
            )
    non_backlog_changed = [c for c in changed if c["tabel"] != TABLE]
    check(
        "T15_NON_BACKLOG_UNCHANGED",
        len(non_backlog_changed) == 0 and len(changed) == 1,
        f"tabel yang berubah: {[c['tabel'] for c in changed]}; "
        f"baris backlog {changed[0]['baris_sebelum'] if changed else '?'} -> "
        f"{changed[0]['baris_sesudah'] if changed else '?'}; "
        f"tabel non-backlog berubah: {len(non_backlog_changed)}",
        changed,
    )

    # --- T16 checksum raw tidak berubah --------------------------------------
    ck = verify_raw_checksums()
    check(
        "T16_RAW_CHECKSUMS_UNCHANGED",
        not ck.get("mismatch") and not ck.get("missing") and not ck.get("extra")
        and ck.get("ok") == ck.get("checked"),
        f"raw dicek={ck.get('checked')} cocok={ck.get('ok')} "
        f"mismatch={len(ck.get('mismatch', []))} hilang={len(ck.get('missing', []))} "
        f"tambahan={len(ck.get('extra', []))}",
        {k: (len(v) if isinstance(v, list) else v) for k, v in ck.items()},
    )

    # --- T17 Delta read-back semua tabel Silver -----------------------------
    spark = spark_session("backlog-regression-readback")
    try:
        readback = {}
        for rel in FP_TABLES:
            readback[rel] = int(spark.read.format("delta").load(str(SILVER / rel)).count())
    finally:
        spark.stop()
    bad_rb = {k: v for k, v in readback.items() if v != after_fp[k]["rows"]}
    check(
        "T17_DELTA_READBACK",
        not bad_rb,
        f"Delta read-back {len(readback)} tabel; jumlah baris tidak sama dengan fingerprint: "
        f"{bad_rb or 'tidak ada'}",
        {"tabel": len(readback)},
    )

    # --- ringkasan ------------------------------------------------------------
    failed = [r for r in RESULTS if r["status"] == "FAIL"]
    report = {
        "generated_at_utc": now_utc(),
        "total": len(RESULTS),
        "passed": len(RESULTS) - len(failed),
        "failed": len(failed),
        "golden_values": GOLDEN,
        "tests": RESULTS,
    }
    AUDIT.mkdir(parents=True, exist_ok=True)
    (AUDIT / "backlog_regression_report.json").write_text(
        json.dumps(report, indent=2, default=str), encoding="utf-8"
    )

    md = [
        "# Laporan Regression Test - Remediasi Backlog Silver (StatPer 2026)",
        "",
        f"- Dibuat: {report['generated_at_utc']}",
        f"- Hasil: {report['passed']}/{report['total']} PASS, {report['failed']} FAIL",
        "",
        "| Test | Status | Detail |",
        "|---|---|---|",
    ]
    for r in RESULTS:
        md.append(f"| {r['test']} | {r['status']} | {r['detail']} |")
    md += ["", "## Nilai emas (golden values)", "", "```json",
           json.dumps(GOLDEN, indent=2), "```", ""]
    (AUDIT / "backlog_regression_report.md").write_text("\n".join(md), encoding="utf-8")

    print(f"\n{report['passed']}/{report['total']} PASS, {report['failed']} FAIL")
    print("tulis data/audit/backlog_regression_report.md")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
