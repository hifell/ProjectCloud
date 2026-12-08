"""Deploy notebook Synapse dari folder `azure/synapse/notebooks/` ke workspace.

Notebook yang dipakai pipeline ADF harus ada di repo, kalau tidak verifikasi
dosen tidak bisa mereplikasinya. Script ini meng-import setiap file `.ipynb`
di repo ke Synapse dengan nama yang sama.

Idempotent: import menimpa definisi yang ada, jadi aman dijalankan ulang.

Usage:
    python3 scripts/deploy_notebooks.py
    python3 scripts/deploy_notebooks.py --only nb_ml_spark_mlflow,nb_delta_merge_timetravel
    python3 scripts/deploy_notebooks.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_DIR = ROOT / "azure" / "synapse" / "notebooks"
DEFAULT_WORKSPACE = "ws-projectcloud"
DEFAULT_POOL = "sparkpc"


def run_az(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(["az", *args], capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip())
    return proc


def existing_notebooks(workspace: str) -> set[str]:
    proc = run_az(
        "synapse", "notebook", "list",
        "--workspace-name", workspace,
        "--query", "[].name",
        "--output", "tsv",
    )
    return {line.strip() for line in proc.stdout.splitlines() if line.strip()}


def deploy_one(path: Path, workspace: str, pool: str, dry_run: bool) -> str:
    name = path.stem
    if dry_run:
        return f"  {name}: akan di-import"
    run_az(
        "synapse", "notebook", "import",
        "--workspace-name", workspace,
        "--name", name,
        "--file", f"@{path}",
        "--spark-pool-name", pool,
    )
    return f"  {name}: ter-deploy"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", default=DEFAULT_WORKSPACE)
    ap.add_argument("--pool", default=DEFAULT_POOL)
    ap.add_argument(
        "--only",
        default="",
        help="daftar nama notebook (tanpa .ipynb) yang mau di-deploy, dipisah koma",
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="tampilkan rencana tanpa mengubah apa pun di Synapse",
    )
    args = ap.parse_args()

    if not NOTEBOOK_DIR.exists():
        print(f"folder notebook tidak ada: {NOTEBOOK_DIR}", file=sys.stderr)
        return 1

    wanted = {s.strip() for s in args.only.split(",") if s.strip()}
    files = sorted(NOTEBOOK_DIR.glob("*.ipynb"))
    if wanted:
        files = [f for f in files if f.stem in wanted]
        missing = wanted - {f.stem for f in files}
        if missing:
            print(f"notebook tidak ditemukan di repo: {sorted(missing)}", file=sys.stderr)
            return 1

    if not files:
        print("tidak ada notebook yang di-deploy")
        return 0

    try:
        current = existing_notebooks(args.workspace)
    except RuntimeError as exc:
        print(f"GAGAL membaca daftar notebook di Synapse: {exc}", file=sys.stderr)
        return 1

    print(f"workspace={args.workspace} pool={args.pool}")
    for path in files:
        state = "baru" if path.stem not in current else "timpa"
        try:
            print(deploy_one(path, args.workspace, args.pool, args.dry_run))
        except RuntimeError as exc:
            print(f"  {path.stem}: GAGAL - {str(exc)[:300]}", file=sys.stderr)
            return 1
        print(f"    ({state})")

    if not args.dry_run:
        after = existing_notebooks(args.workspace)
        print(json.dumps({
            "workspace": args.workspace,
            "deployed": [f.stem for f in files],
            "notebook_di_workspace": sorted(after),
        }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
