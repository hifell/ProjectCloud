"""Tahap 2 - Dataset acquisition (Bronze).

Downloads the official files listed in the source registry into data/raw/<institution>/.
Never overwrites an existing file unless --force is given, never deletes anything,
never modifies the downloaded bytes (ZIP members are extracted as-is).

Covers all 33 registry entries: Bank Indonesia (SHPR), BPS (PDF publikasi +
10 Tabel Statistik), dan BP Tapera (SUP-001..007, CSV + XLSX).

Tiga mode pengambilan:
  direct          - unduh file apa adanya (BI, Tapera); ZIP diekstrak bila perlu
  bps_publication - PDF publikasi BPS: token session diambil dari halaman
                    publikasi, lalu diunduh dengan cookie session yang sama
  bps_table       - Tabel Statistik BPS: payload JSON diambil dari HTML yang
                    disematkan di halaman statistik-table

Run:
    python3 scripts/download_datasets.py             # acquire missing files
    python3 scripts/download_datasets.py --dry-run   # list what would be fetched
    python3 scripts/download_datasets.py --only <dataset_id>
    python3 scripts/download_datasets.py --normalize-log   # align historic log ids
"""

from __future__ import annotations

import argparse
import csv
import shutil
import zipfile

from _bps_acquire import download_publication_pdf, download_table_json
from _pipeline_lib import (
    INSTITUTION_DIRS,
    METADATA,
    RAW,
    append_csv,
    curl,
    ensure_dirs,
    log,
    now_utc,
    registry_local_path,
    sha256_file,
    update_checksum_manifest,
)
from discover_sources import SOURCES, statistics_table_entries, tapera_entries


# Urutan kolom HARUS sama dengan header download_log.csv yang sudah ada di repo,
# kalau tidak baris baru akan geser kolomnya.
LOG_FIELDS = [
    "timestamp_utc", "dataset_id", "institution", "download_url", "page_url",
    "local_path", "bytes", "sha256", "status", "message",
]


def all_entries() -> list[dict]:
    """Every acquisition target in the source registry, in registry order."""
    return SOURCES + statistics_table_entries() + tapera_entries()


def target_dir(institution: str):
    return RAW / INSTITUTION_DIRS.get(institution, "other_official_sources")


def logged_url(entry: dict) -> str:
    """URL yang dicatat ke download_log.csv untuk sebuah entri registry.

    URL token publikasi BPS dan URL Tabel Statistik tidak stabil (token
    session-scoped, slug halaman diabaikan server), jadi yang dicatat adalah
    URL kanonik halamannya.
    """
    if entry.get("fetch") in ("bps_publication", "bps_table"):
        return entry.get("page_url", "")
    return entry.get("download_url", "")


def do_download(src: dict, force: bool) -> tuple[str, str, str, int]:
    """Return (status, local_path_relative, message, bytes)."""
    outdir = target_dir(src["institution"])
    outdir.mkdir(parents=True, exist_ok=True)
    final = outdir / src["local_filename"]
    rel = str(final.relative_to(RAW))

    if final.exists() and not force:
        return ("SKIPPED_EXISTS", rel, "file already present, not re-downloaded", final.stat().st_size)

    mode = src.get("fetch", "direct")
    if mode == "bps_publication":
        ok, msg = download_publication_pdf(src["page_url"], final)
        return ("DOWNLOADED" if ok else "FAILED", rel, msg, final.stat().st_size if final.exists() else 0)

    if mode == "bps_table":
        canonical = src["page_url"]
        enc = canonical.rstrip("/").split("/")[-1]
        ok, msg = download_table_json(src["download_url"], final, enc, canonical)
        return ("DOWNLOADED" if ok else "FAILED", rel, msg, final.stat().st_size if final.exists() else 0)

    url = src["download_url"]
    if "<" in url:
        return ("FAILED_NO_URL", rel, "URL requires a session token; download manually", 0)

    tmp_zip = outdir / (src["local_filename"] + ".download")
    ok, msg = curl(url, tmp_zip)
    if not ok:
        return ("FAILED", rel, msg, 0)

    if src.get("extract_from_zip"):
        try:
            with zipfile.ZipFile(tmp_zip) as zf:
                names = [n for n in zf.namelist() if not n.endswith("/")]
                if not names:
                    return ("FAILED", rel, "zip contains no file", 0)
                member = names[0]
                with zf.open(member) as src_f, final.open("wb") as dst_f:
                    shutil.copyfileobj(src_f, dst_f)
            tmp_zip.unlink(missing_ok=True)
            return ("DOWNLOADED", rel, f"extracted '{member}' from zip", final.stat().st_size)
        except Exception as exc:  # noqa: BLE001
            return ("FAILED", rel, f"zip extract error: {exc}", 0)

    tmp_zip.replace(final)
    return ("DOWNLOADED", rel, "downloaded", final.stat().st_size)


def normalize_log() -> int:
    """Align historic download_log rows with the registry dataset_id.

    Task 1 wrote the log with ad-hoc ids (e.g. sup-001_data-supply-perumahan)
    while the registry uses tapera_sup-001_csv / tapera_sup-001_xlsx, so the log
    could not be joined to the registry. The local file name is unique across all
    33 registry entries and is present in the log, so it is a deterministic join key.
    """
    log_path = METADATA / "download_log.csv"
    if not log_path.exists():
        log("WARN download_log.csv belum ada - tidak ada yang dinormalkan")
        return 0

    by_rel = {}
    by_id = {}
    for e in all_entries():
        by_rel[registry_local_path(e)] = e["dataset_id"]
        by_id[e["dataset_id"]] = e

    with log_path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        fields = list(reader.fieldnames or LOG_FIELDS)
        rows = list(reader)

    changed = 0
    unmapped: list[str] = []
    for row in rows:
        rel = (row.get("local_path") or "").strip()
        registry_id = by_rel.get(rel)
        if registry_id is None:
            unmapped.append(rel)
            continue
        entry = by_id[registry_id]
        before = (row.get("dataset_id"), row.get("institution"),
                  row.get("download_url"), row.get("page_url"))
        row["dataset_id"] = registry_id
        row["institution"] = entry["institution"]
        row["download_url"] = logged_url(entry)
        row["page_url"] = entry.get("page_url", "")
        if before != (row["dataset_id"], row["institution"],
                      row["download_url"], row["page_url"]):
            changed += 1

    if changed:
        tmp = log_path.with_suffix(".csv.tmp")
        with tmp.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        tmp.replace(log_path)

    log(f"normalize log: {changed} baris diperbaiki, {len(unmapped)} tidak terpetakan")
    for item in unmapped:
        log(f"  WARN tidak terpetakan: {item}")
    return changed


def main(force: bool, only: str | None, dry_run: bool, do_normalize: bool) -> None:
    ensure_dirs()
    if do_normalize:
        normalize_log()
        return

    log_path = METADATA / "download_log.csv"
    refreshed = False
    for src in all_entries():
        if only and src["dataset_id"] != only:
            continue
        if dry_run:
            present = (target_dir(src["institution"]) / src["local_filename"]).exists()
            mode = src.get("fetch", "direct")
            note = {
                "direct": src["download_url"][:72],
                "bps_publication": f"token+cookie dari {src['page_url'][:60]}",
                "bps_table": f"payload JSON dari {src['download_url'][:58]}",
            }.get(mode, src["download_url"][:72])
            log(f"  {'ADA' if present else 'BELUM':6s} {src['dataset_id']:45s} "
                f"[{mode}] {note}")
            continue

        status, rel, msg, size = do_download(src, force)
        if status == "SKIPPED_EXISTS":
            # sudah tercatat di log dari run sebelumnya - jangan duplikasi baris
            log(f"  {status:14s} {src['dataset_id']:45s} {msg}")
            continue
        if status == "DOWNLOADED":
            refreshed = True

        sha = ""
        path = RAW / rel
        if path.exists():
            sha = sha256_file(path)
        # URL BPS publication (token) dan Tabel Statistik (slug) tidak stabil,
        # jadi yang dicatat ke log adalah URL kanonik halamannya.
        append_csv(
            log_path,
            {
                "timestamp_utc": now_utc(),
                "dataset_id": src["dataset_id"],
                "institution": src["institution"],
                "download_url": logged_url(src),
                "page_url": src.get("page_url", ""),
                "local_path": rel,
                "status": status,
                "bytes": size,
                "sha256": sha,
                "message": msg,
            },
            LOG_FIELDS,
        )
        log(f"  {status:14s} {src['dataset_id']:45s} {msg}")

    if refreshed:
        changed = update_checksum_manifest()
        log(f"checksums.csv diperbarui: {changed} entri berubah")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default=None)
    ap.add_argument("--dry-run", action="store_true", help="tampilkan rencana tanpa mengunduh")
    ap.add_argument("--normalize-log", action="store_true",
                    help="selaraskan dataset_id pada download_log.csv dengan registry")
    a = ap.parse_args()
    main(a.force, a.only, a.dry_run, a.normalize_log)
