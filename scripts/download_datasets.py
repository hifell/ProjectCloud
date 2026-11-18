"""Tahap 2 - Dataset acquisition.

Downloads the official files listed in the source registry into data/raw/<institution>/.
Never overwrites an existing file unless --force is given, never deletes anything,
never modifies the downloaded bytes (ZIP members are extracted as-is).

Run: python3 scripts/download_datasets.py [--force] [--only <dataset_id>]
"""

from __future__ import annotations

import argparse
import shutil
import zipfile

from _pipeline_lib import (
    INSTITUTION_DIRS,
    METADATA,
    RAW,
    append_csv,
    curl,
    ensure_dirs,
    log,
    now_utc,
    sha256_file,
)
from discover_sources import SOURCES

LOG_FIELDS = [
    "timestamp_utc", "dataset_id", "institution", "download_url",
    "local_path", "status", "bytes", "sha256", "message",
]


def target_dir(institution: str) -> "object":
    return RAW / INSTITUTION_DIRS.get(institution, "other_official_sources")


def do_download(src: dict, force: bool) -> tuple[str, str, str, int]:
    """Return (status, path, message, bytes)."""
    outdir = target_dir(src["institution"])
    outdir.mkdir(parents=True, exist_ok=True)
    final = outdir / src["local_filename"]

    if final.exists() and not force:
        return ("SKIPPED_EXISTS", str(final), "file already present, not re-downloaded", final.stat().st_size)

    url = src["download_url"]
    if "<" in url:
        return ("FAILED_NO_URL", str(final), "URL requires a session token; download manually", 0)

    tmp_zip = outdir / (src["local_filename"] + ".download")
    ok, msg = curl(url, tmp_zip)
    if not ok:
        return ("FAILED", str(final), msg, 0)

    if src.get("extract_from_zip"):
        try:
            with zipfile.ZipFile(tmp_zip) as zf:
                names = [n for n in zf.namelist() if not n.endswith("/")]
                if not names:
                    return ("FAILED", str(final), "zip contains no file", 0)
                member = names[0]
                with zf.open(member) as src_f, final.open("wb") as dst_f:
                    shutil.copyfileobj(src_f, dst_f)
            tmp_zip.unlink(missing_ok=True)
            return ("OK", str(final), f"extracted '{member}' from zip", final.stat().st_size)
        except Exception as exc:  # noqa: BLE001
            return ("FAILED", str(final), f"zip extract error: {exc}", 0)

    tmp_zip.replace(final)
    return ("OK", str(final), "downloaded", final.stat().st_size)


def main(force: bool, only: str | None) -> None:
    ensure_dirs()
    log_path = METADATA / "download_log.csv"
    for src in SOURCES:
        if only and src["dataset_id"] != only:
            continue
        status, path, msg, size = do_download(src, force)
        sha = ""
        try:
            sha = sha256_file(RAW / path.split("data/raw/")[-1]) if status != "FAILED" else ""
        except Exception:  # noqa: BLE001
            sha = ""
        rel = path.replace(str(RAW) + "/", "") if path.startswith(str(RAW)) else path
        append_csv(
            log_path,
            {
                "timestamp_utc": now_utc(),
                "dataset_id": src["dataset_id"],
                "institution": src["institution"],
                "download_url": src["download_url"],
                "local_path": rel,
                "status": status,
                "bytes": size,
                "sha256": sha,
                "message": msg,
            },
            LOG_FIELDS,
        )
        log(f"  {status:14s} {src['dataset_id']:28s} {msg}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    main(a.force, a.only)
