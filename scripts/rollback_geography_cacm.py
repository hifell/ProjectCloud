"""Rollback remediasi geografi CACM ke kondisi Silver sebelum perubahan.

Memulihkan Delta table dan CSV dimensi geografi dari backup, mengembalikan file
audit yang berubah, dan menghapus artefak yang hanya ada setelah CACM.

Syarat: tidak boleh ada writer Silver yang sedang berjalan.

Jalankan:
    python3 scripts/rollback_geography_cacm.py --backup <direktori backup> --confirm
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SILVER_DIMS = ROOT / "data" / "silver" / "dimensions"
AUDIT = ROOT / "data" / "audit"

DELTA_TABLES = ("dim_province", "dim_regency", "dim_district", "dim_geography")
CSV_FILES = (
    "dim_province.csv",
    "dim_regency.csv",
    "dim_district.csv",
    "dim_geography.csv",
    "mapping_tapera_geography.csv",
)
# File audit yang dipulihkan dari backup (ada sebelum CACM).
RESTORE_AUDIT = ("geography_master_build.json", "unmatched_geography.csv")
# File audit yang hanya dibuat oleh CACM -> dihapus saat rollback.
REMOVE_AUDIT = ("geography_mapping_audit.csv", "geography_cacm_regression_unit.json",
                "geography_cacm_regression_silver.json")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def writer_aktif() -> list[str]:
    """Proses yang sedang menulis Silver."""
    out = subprocess.run(
        ["pgrep", "-af", "scripts/(build_|map_tapera|run_silver_pipeline|validate_silver)"],
        capture_output=True, text=True,
    )
    return [line for line in out.stdout.splitlines() if line.strip()]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backup", required=True)
    ap.add_argument("--confirm", action="store_true")
    args = ap.parse_args()
    backup = Path(args.backup)

    if not backup.exists():
        print(f"FAIL: backup tidak ditemukan: {backup}")
        return 1
    if not args.confirm:
        print("FAIL: jalankan ulang dengan --confirm")
        return 1

    proses = writer_aktif()
    if proses:
        print("FAIL: ada proses Silver aktif, hentikan dulu:")
        for p in proses:
            print("  ", p)
        return 1

    for name in DELTA_TABLES:
        src = backup / name
        dst = SILVER_DIMS / name
        if not src.exists():
            print(f"FAIL: backup Delta tidak lengkap: {src}")
            return 1
    for name in CSV_FILES:
        if not (backup / name).exists():
            print(f"FAIL: backup CSV tidak lengkap: {backup / name}")
            return 1

    print("=== restore Delta table ===")
    for name in DELTA_TABLES:
        src = backup / name
        dst = SILVER_DIMS / name
        tmp = dst.with_name(dst.name + ".rollback_tmp")
        if tmp.exists():
            shutil.rmtree(tmp)
        shutil.copytree(src, tmp)
        if dst.exists():
            shutil.rmtree(dst)
        tmp.rename(dst)
        n_parquet = len(list(dst.glob("*.parquet")))
        print(f"  {name}: restore, {n_parquet} file parquet, _delta_log "
              f"{'ada' if (dst / '_delta_log').exists() else 'HILANG'}")

    print("=== restore CSV dimensi ===")
    for name in CSV_FILES:
        src = backup / name
        dst = SILVER_DIMS / name
        shutil.copy2(src, dst)
        print(f"  {name}: restore sha256={sha256(dst)[:16]} backup_sha256={sha256(src)[:16]} "
              f"identik={sha256(dst) == sha256(src)}")

    print("=== restore file audit ===")
    for name in RESTORE_AUDIT:
        src = backup / "audit" / name
        if src.exists():
            shutil.copy2(src, AUDIT / name)
            print(f"  {name}: restore")
        else:
            print(f"  {name}: tidak ada di backup, dilewati")
    for name in REMOVE_AUDIT:
        p = AUDIT / name
        if p.exists():
            p.unlink()
            print(f"  {name}: dihapus (artefak khusus CACM)")

    print("=== verifikasi ===")
    ok = True
    for name in DELTA_TABLES:
        src = backup / name
        dst = SILVER_DIMS / name
        sama = all(
            sha256(src / f.name) == sha256(dst / f.name)
            for f in src.rglob("*") if f.is_file()
        ) and set(f.relative_to(src) for f in src.rglob("*") if f.is_file()) == \
            set(f.relative_to(dst) for f in dst.rglob("*") if f.is_file())
        ok &= sama
        print(f"  {name}: file Delta identik backup = {sama}")
    for name in CSV_FILES:
        sama = sha256(backup / name) == sha256(SILVER_DIMS / name)
        ok &= sama
        print(f"  {name}: CSV identik backup = {sama}")
    print("ROLLBACK", "BERHASIL" if ok else "GAGAL - periksa manual")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
