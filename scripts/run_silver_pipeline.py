"""Orkestrator Silver Layer - menjalankan semua tahap berurutan dan bisa diulang.

Tahapan:
  0. verifikasi checksum data/raw (gagal = berhenti)
  1. build_geography_master      -> dim_province / dim_regency / dim_district / dim_geography
  2. audit_shpr                  -> processed/shpr_{index,growth}_<vintage>.csv
  3. map_tapera_geography        -> mapping wilayah + daftar unresolved
  4. analyze_tapera_semantics    -> fact_supply_event, fact_supply_project_latest + semantics doc
  5. build_silver_bi             -> fact_price_index, fact_price_growth, dim_period, dim_property_type
  6. build_silver_bps            -> fact_housing_backlog / condition / socioeconomic
  7. build_silver_tapera         -> agregat supply (metric_basis eksplisit)
  8. validate_silver             -> silver_quality_report.xlsx + silver_validation_summary.md

Idempotent: setiap tabel ditulis ulang (mode overwrite + overwriteSchema), file raw
tidak pernah disentuh.

Run: python3 scripts/run_silver_pipeline.py [--clean]
     --clean  hapus tabel Silver lama sebelum jalan (berguna bila skema berubah)
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _silver_lib import AUDIT, SILVER, log, now_utc, verify_raw_checksums  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"

STEPS = [
    ("build_geography_master", "master geografi (kode resmi BPS + nama kecamatan)"),
    ("audit_shpr", "ekstraksi workbook BI SHPR -> processed CSV"),
    ("map_tapera_geography", "pemetaan nama wilayah -> kode"),
    ("analyze_tapera_semantics", "semantik + fact supply Tapera"),
    ("build_silver_bi", "Silver Bank Indonesia"),
    ("build_silver_bps", "Silver BPS"),
    ("build_silver_tapera", "agregat Silver Tapera"),
    ("validate_silver", "validasi Silver"),
]

SILVER_TABLES = [
    "bank_indonesia/fact_price_index",
    "bank_indonesia/fact_price_growth",
    "bps/fact_housing_backlog",
    "bps/fact_housing_condition",
    "bps/fact_socioeconomic",
    "bp_tapera/fact_supply_event",
    "bp_tapera/fact_supply_project_latest",
    "bp_tapera/fact_supply_province_latest_state",
    "bp_tapera/fact_supply_regency_latest_state",
    "bp_tapera/fact_supply_developer_latest_state",
    "bp_tapera/fact_supply_province_monthly_events",
    "bp_tapera/fact_supply_type_monthly_events",
    "dimensions/dim_province",
    "dimensions/dim_regency",
    "dimensions/dim_district",
    "dimensions/dim_geography",
    "dimensions/dim_period",
    "dimensions/dim_property_type",
]


def clean_tables() -> None:
    for rel in SILVER_TABLES:
        p = SILVER / rel
        if p.exists():
            shutil.rmtree(p)
            log(f"deleted stale table: {rel}")


def run_step(name: str, desc: str) -> tuple[str, int, float]:
    cmd = [sys.executable, str(SCRIPTS / f"{name}.py")]
    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))
    dt = time.time() - t0
    out = proc.stdout or ""
    for line in out.splitlines():
        if "[INFO]" in line or "[ERROR]" in line:
            log(f"  {line.split('] ', 1)[-1] if '] ' in line else line}")
    if proc.returncode != 0:
        log(f"STEP GAGAL: {name}\n{proc.stderr[-1500:]}", "ERROR")
    return name, proc.returncode, dt


def main(do_clean: bool) -> int:
    log("=== run_silver_pipeline ===")
    checks = verify_raw_checksums()
    log(f"raw checksum: dicek={checks['checked']} cocok={checks['ok']} "
        f"mismatch={checks['mismatch']} hilang={checks['missing']}")
    if checks["mismatch"] or checks["missing"]:
        log("data raw berubah / hilang - pipeline dihentikan", "ERROR")
        return 2

    if do_clean:
        clean_tables()

    results = []
    for name, desc in STEPS:
        log(f"STEP {name} ({desc})")
        n, code, dt = run_step(name, desc)
        results.append({"step": n, "status": "OK" if code == 0 else "FAILED", "seconds": round(dt, 1)})
        if code != 0:
            log(f"pipeline berhenti di langkah {n}", "ERROR")
            break

    import csv

    manifest = AUDIT / "silver_pipeline_runs.csv"
    exists = manifest.exists()
    with manifest.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["run_at_utc", "step", "status", "seconds"])
        if not exists:
            w.writeheader()
        for r in results:
            w.writerow({"run_at_utc": now_utc(), **r})
    log(f"pipeline selesai: {sum(1 for r in results if r['status'] == 'OK')}/{len(STEPS)} langkah OK")
    return 0 if all(r["status"] == "OK" for r in results) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--clean", action="store_true")
    a = ap.parse_args()
    raise SystemExit(main(a.clean))
