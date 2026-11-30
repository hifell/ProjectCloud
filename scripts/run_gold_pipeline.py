"""Pipeline data lokal: Raw -> Bronze -> Silver -> Gold -> Parquet.

Tahap:
  1. raw      - verifikasi checksum file raw (tidak ada unduhan di tahap ini)
  2. silver   - hitung digest file data/silver/ (sha256 per file) dan deteksi
                perubahan Silver tanpa memuat tabel ke memori
  3. gold     - build tabel Gold ke Parquet (dilewati bila Silver tidak berubah
                dan hasil Gold valid, kecuali --force)
  4. validate - validator kontrak Gold (T-* dari dokumen kontrak)
  5. finger   - fingerprint Gold (sha256 tiap file) + ringkasan run

Aturan:
  * Silver TIDAK dibangun ulang. Pipeline Silver punya entry point sendiri
    (scripts/run_silver_pipeline.py) dan tidak dipanggil di sini.
  * Sebelum Gold ditimpa, artefak Gold yang ada dicadangkan ke backup dir.
  * Setiap tahap menulis log, durasi, status, dan lokasi output.
  * Exit code: 0 sukses, 1 tahap gagal, 2 salah pakai.

Jalankan:
    python3 scripts/run_gold_pipeline.py                    # semua tahap
    python3 scripts/run_gold_pipeline.py --stages gold validate
    python3 scripts/run_gold_pipeline.py --force             # paksa build ulang
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _gold_lib import (  # noqa: E402
    AUDIT_GOLD,
    PARQUET,
    fingerprint_table,
    json_dump,
    log,
    now_utc,
    sha256_file,
)

ROOT = Path(__file__).resolve().parent.parent
BACKUP_ROOT = Path(os.environ.get("PROJECTCLOUD_BACKUP_ROOT", ROOT / "backups"))
SILVER_DIGEST = AUDIT_GOLD / "silver_digest.json"
GOLD_FINGERPRINT = AUDIT_GOLD / "gold_fingerprint.json"
RUNS_CSV = AUDIT_GOLD / "gold_pipeline_runs.csv"

STAGES = ["raw", "silver", "gold", "validate", "finger"]


def run_record(stage: str, status: str, seconds: float, detail: str) -> None:
    RUNS_CSV.parent.mkdir(parents=True, exist_ok=True)
    new = not RUNS_CSV.exists()
    with RUNS_CSV.open("a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["run_id", "started_at_utc", "stage", "status", "seconds", "detail"])
        w.writerow([RUN_ID, RUN_STARTED, stage, status, round(seconds, 2), detail[:500]])


def stage_raw() -> tuple[bool, str]:
    """Verifikasi checksum file raw terhadap manifest (tidak mengubah apa pun)."""
    from _silver_lib import verify_raw_checksums

    res = verify_raw_checksums()
    if res.get("error"):
        return False, res["error"]
    detail = (f"checked={res['checked']} ok={res['ok']} mismatch={len(res['mismatch'])} "
              f"missing={len(res['missing'])}")
    if res["mismatch"] or res["missing"]:
        return False, detail + f" mismatch={res['mismatch'][:5]} missing={res['missing'][:5]}"
    return True, detail


def silver_file_hashes() -> dict:
    """SHA256 tiap file di data/silver (Delta + mirror CSV).

    Detektor perubahan Silver tanpa memuat tabel ke memori.
    """
    from _silver_lib import SILVER

    out = {}
    for p in sorted(SILVER.rglob("*")):
        if p.is_file():
            out[str(p.relative_to(SILVER))] = sha256_file(p)
    return out


def stage_silver() -> tuple[bool, str]:
    """Digest Silver berbasis hash file; deteksi perubahan vs run sebelumnya."""
    tables = silver_file_hashes()
    combined = hashlib.sha256(
        "\n".join(f"{k}:{v}" for k, v in sorted(tables.items())).encode("utf-8")
    ).hexdigest()

    previous = {}
    first_run = True
    format_changed = False
    if SILVER_DIGEST.exists():
        import json
        prev_doc = json.loads(SILVER_DIGEST.read_text(encoding="utf-8"))
        previous = prev_doc.get("tables", {})
        first_run = not previous
        # digest lama (hash isi per tabel) dan digest baru (hash file) tidak
        # sebanding -> perlakukan sebagai perubahan supaya build tetap jalan.
        format_changed = prev_doc.get("method") != "sha256 per file data/silver (Delta + mirror CSV)"
    changed = [rel for rel, sha in tables.items() if rel in previous and previous[rel] != sha]
    added = [rel for rel in tables if rel not in previous]
    removed = [rel for rel in previous if rel not in tables]
    json_dump(
        {
            "generated_at_utc": now_utc(),
            "method": "sha256 per file data/silver (Delta + mirror CSV)",
            "combined_sha256": combined,
            "file_count": len(tables),
            "tables": tables,
            "changed_since_previous": changed,
            "added": added,
            "removed": removed,
            "first_run": first_run,
            "format_changed": format_changed,
        },
        SILVER_DIGEST,
    )
    detail = (f"file={len(tables)} combined={combined[:16]} berubah={len(changed)} "
              f"ditambah={len(added)} dihapus={len(removed)} first_run={first_run} "
              f"format_changed={format_changed}")
    if changed or added or removed:
        detail += f" {changed[:3]} {added[:3]} {removed[:3]}"
    return True, detail


def silver_berubah() -> bool:
    """True bila Silver berubah sejak digest sebelumnya, atau belum pernah didigest."""
    if not SILVER_DIGEST.exists():
        return True
    import json
    doc = json.loads(SILVER_DIGEST.read_text(encoding="utf-8"))
    if doc.get("first_run", False) or doc.get("format_changed", False):
        return True
    return bool(doc.get("changed_since_previous") or doc.get("added") or doc.get("removed"))


def backup_gold() -> str:
    """Cadangkan artefak Gold yang ada sebelum ditimpa."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    dest = BACKUP_ROOT / f"ProjectCloud_gold_{stamp}"
    dest.mkdir(parents=True, exist_ok=True)
    if PARQUET.exists():
        shutil.copytree(PARQUET, dest / "parquet")
    for name in ("gold_fingerprint.json", "gold_validation.json", "gold_build_audit.json"):
        p = AUDIT_GOLD / name
        if p.exists():
            shutil.copy2(p, dest / name)
    log(f"backup Gold -> {dest}")
    return str(dest)


def stage_gold(force: bool) -> tuple[bool, str]:
    """Build Gold (dilewati bila Silver tak berubah dan hasil Gold masih ada)."""
    have_output = PARQUET.exists() and any(PARQUET.glob("*.parquet"))
    if have_output and not force and not silver_berubah():
        return True, "SKIP: Silver tidak berubah dan artefak Gold ada (gunakan --force untuk rebuild)"
    backup_gold()
    rc = _run_script("build_gold.py", ["--all"])
    if rc != 0:
        return False, f"build_gold.py exit={rc}"
    n = len(list(PARQUET.glob("*.parquet")))
    return True, f"build_gold selesai, {n} file parquet"


def _run_script(name: str, args: list[str]) -> int:
    """Jalankan script lain dan kembalikan exit code-nya.

    Di Synapse, script dijalankan di proses yang sama (session Spark hanya ada
    di proses notebook), jadi subproses baru akan punya session tanpa master.
    """
    if os.environ.get("PROJECTCLOUD_SPARK_MODE") == "synapse":
        import importlib
        import io
        from contextlib import redirect_stderr, redirect_stdout

        buf, err = io.StringIO(), io.StringIO()
        try:
            module = importlib.import_module(name[:-3])
            importlib.reload(module)
            old_argv = sys.argv
            sys.argv = [name, *args]
            try:
                with redirect_stdout(buf), redirect_stderr(err):
                    rc = module.main()
            finally:
                sys.argv = old_argv
        except SystemExit as exc:
            rc = exc.code if isinstance(exc.code, int) else 1
        except Exception:  # noqa: BLE001
            import traceback

            traceback.print_exc(file=err)
            rc = 1
        print(buf.getvalue())
        return rc or 0

    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / name), *args],
        cwd=str(ROOT),
    ).returncode


def stage_validate() -> tuple[bool, str]:
    rc = _run_script("validate_gold.py", [])
    if rc != 0:
        return False, f"validate_gold.py exit={rc}"
    import json
    rep = json.loads((AUDIT_GOLD / "gold_validation.json").read_text(encoding="utf-8"))
    return True, (f"PASS={rep['passed']} WARN={rep['warnings']} FAIL={rep['failed']}")


def stage_finger() -> tuple[bool, str]:
    """Fingerprint Gold: sha256 tiap file Parquet + audit."""
    files = sorted(PARQUET.glob("*.parquet"))
    if not files:
        return False, "tidak ada file parquet Gold"
    fps = {}
    for f in files:
        fps[f.stem] = fingerprint_table(f)
    previous = {}
    if GOLD_FINGERPRINT.exists():
        import json
        prev_tables = json.loads(GOLD_FINGERPRINT.read_text(encoding="utf-8")).get("tables", {})
        if isinstance(prev_tables, list):
            previous = {e.get("table", f"table{i}"): e for i, e in enumerate(prev_tables)}
        else:
            previous = prev_tables

    def _content(entry: dict) -> str:
        return entry.get("content_sha256") or entry.get("sha256", "")

    ident = set(previous) == set(fps) and all(
        _content(previous.get(k, {})) == _content(v) for k, v in fps.items()
    )
    json_dump(
        {"generated_at_utc": now_utc(), "tables": fps,
         "identical_to_previous_run": ident},
        GOLD_FINGERPRINT,
    )
    return True, (f"{len(fps)} tabel, identik_dengan_run_sebelumnya={ident} "
                  f"(banding konten stabil, kolom waktu build dikecualikan)")


def main() -> int:
    global RUN_ID, RUN_STARTED
    ap = argparse.ArgumentParser()
    ap.add_argument("--stages", nargs="+", default=STAGES, choices=STAGES,
                    help="tahap yang dijalankan (default: semua)")
    ap.add_argument("--force", action="store_true",
                    help="paksa build ulang Gold walau Silver tidak berubah")
    args = ap.parse_args()

    RUN_ID = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    RUN_STARTED = now_utc()
    log(f"=== run pipeline {RUN_ID} (stages={args.stages}) ===")

    handlers = {
        "raw": lambda: stage_raw(),
        "silver": lambda: stage_silver(),
        "gold": lambda: stage_gold(args.force),
        "validate": lambda: stage_validate(),
        "finger": lambda: stage_finger(),
    }

    for stage in STAGES:
        if stage not in args.stages:
            continue
        t0 = time.time()
        log(f"--- tahap {stage} ---")
        try:
            ok, detail = handlers[stage]()
        except Exception as exc:  # noqa: BLE001
            ok, detail = False, f"{type(exc).__name__}: {exc}"
            log(f"tahap {stage} GAGAL: {detail}", "ERROR")
            run_record(stage, "ERROR", time.time() - t0, detail)
            return 1
        secs = time.time() - t0
        run_record(stage, "OK" if ok else "FAILED", secs, detail)
        log(f"tahap {stage} {'OK' if ok else 'GAGAL'} ({secs:.1f}s): {detail}",
            "INFO" if ok else "ERROR")
        if not ok:
            return 1

    log(f"=== run pipeline {RUN_ID} selesai ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
