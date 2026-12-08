"""Siapkan file `landing` untuk stream Silver dan unggah ke ADLS.

Stream Structured Streaming membaca folder `bronze/landing` di ADLS. File
di sana harus punya skema tetap (8 kolom, lihat SOURCE_COLUMNS di
scripts/stream_silver_delta.py) supaya `readStream` tidak perlu menebak
skema.

Sumber filenya `data/processed/shpr_index_<vintage>.csv` - file yang sudah
dihasilkan tahap Bronze/audit SHPR, jadi tidak ada data yang dicatat ulang
di sini.

Usage:
  python3 scripts/stage_stream_landing.py --vintage 2026Q3
  python3 scripts/stage_stream_landing.py --vintage 2026Q3 --upload
  python3 scripts/stage_stream_landing.py --vintage 2025Q3 --vintage 2026Q3 --upload
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from _silver_lib import DATA, log  # noqa: E402

LANDING_DIR = DATA / "landing"
SOURCE_COLUMNS = [
    "level",
    "area",
    "area_label_variant",
    "area_label_source",
    "area_label_source_en",
    "building_type",
    "period",
    "index_2018_100",
]
ACCOUNT = "stgprojectcloud"
BRONZE_CONTAINER = "bronze"


def stage(vintage: str, upload: bool) -> Path:
    src = DATA / "processed" / f"shpr_index_{vintage}.csv"
    if not src.exists():
        raise FileNotFoundError(f"sumber tidak ada: {src}")

    import pandas as pd

    df = pd.read_csv(src)
    missing = [c for c in SOURCE_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"kolom hilang di sumber: {missing}")

    LANDING_DIR.mkdir(parents=True, exist_ok=True)
    dst = LANDING_DIR / f"shpr_index_{vintage}.csv"
    # Kolom dan urutan tetap - stream butuh skema yang tidak berubah.
    df[SOURCE_COLUMNS].to_csv(dst, index=False)
    log(f"landing: {dst.name} ({len(df)} baris)")

    if upload:
        upload_to_adls(dst)
    return dst


def upload_to_adls(path: Path) -> None:
    """Unggah satu file ke `bronze/landing` di ADLS.

    Pakai `az storage blob upload` - `publish_dir` di _adls_io butuh
    Spark session, sedangkan file ini cuma satu blob.
    """
    import subprocess

    # `--name` adalah path RELATIF di dalam container. Menaruh nama
    # container di depan membuat path jadi `bronze/bronze/landing/...`.
    target = f"landing/{path.name}"
    out = subprocess.run(
        ["az", "storage", "blob", "upload",
         "--account-name", ACCOUNT,
         "--container-name", BRONZE_CONTAINER,
         "--file", str(path),
         "--name", target,
         "--auth-mode", "login",
         "--overwrite", "true"],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        raise RuntimeError(f"gagal unggah {target}: {out.stderr.strip()[:300]}")
    log(f"terunggah: abfss://{BRONZE_CONTAINER}@{ACCOUNT}.dfs.core.windows.net/{target}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--vintage", action="append", required=True,
                    help="label vintage, mis. 2026Q3 (boleh diulang)")
    ap.add_argument("--upload", action="store_true",
                    help="unggah ke ADLS bronze/landing")
    args = ap.parse_args()

    for vintage in args.vintage:
        stage(vintage, args.upload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
