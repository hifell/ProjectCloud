"""Paketkan repo lalu upload ke container `metadata` di ADLS.

Dipakai supaya script pipeline (`scripts/`) tersedia di node Spark tanpa
perlu link GitHub ke workspace Synapse dan tanpa menyimpan kredensial
GitHub di Azure. Bundle hanya berisi file non-secret.

Contoh:
    python3 scripts/publish_repo_bundle.py --account stgprojectcloud
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INCLUDE_DIRS = ("scripts", "config", "synapse", "libs")
INCLUDE_FILES = ("requirements.txt", "requirements-pipeline.txt", "README.md")
BLOB_NAME = "repo/projectcloud.tar.gz"


def collect(dest: Path) -> None:
    for rel in INCLUDE_DIRS:
        src = ROOT / rel
        if not src.exists():
            continue
        for path in sorted(src.rglob("*")):
            if not path.is_file():
                continue
            if "__pycache__" in path.parts or path.suffix in {".pyc", ".pyo"}:
                continue
            target = dest / path.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
    for rel in INCLUDE_FILES:
        src = ROOT / rel
        if src.exists():
            shutil.copy2(src, dest / rel)


def build_bundle() -> tuple[Path, str]:
    staging = Path(tempfile.mkdtemp(prefix="projectcloud-bundle-"))
    collect(staging)
    tar_path = staging.parent / "projectcloud.tar.gz"
    with tarfile.open(tar_path, "w:gz") as tar:
        for path in sorted(staging.rglob("*")):
            if path.is_file():
                tar.add(path, arcname=path.relative_to(staging))
    digest = hashlib.sha256(tar_path.read_bytes()).hexdigest()
    shutil.rmtree(staging, ignore_errors=True)
    return tar_path, digest


def upload(tar_path: Path, account: str, container: str) -> None:
    cmd = [
        "az", "storage", "blob", "upload",
        "--account-name", account,
        "--container-name", container,
        "--file", str(tar_path),
        "--name", BLOB_NAME,
        "--overwrite", "true",
        "--auth-mode", "login",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip())
    print(proc.stdout.strip())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--account", default="stgprojectcloud")
    ap.add_argument("--container", default="metadata")
    ap.add_argument("--out", default="data/audit/repo_bundle.json")
    ap.add_argument(
        "--build-only",
        action="store_true",
        help="Bangun bundle tanpa upload ke ADLS (dipakai CI/CD tanpa kredensial).",
    )
    args = ap.parse_args()

    tar_path, digest = build_bundle()
    size_mb = tar_path.stat().st_size / 1024 / 1024
    print(f"bundle: {tar_path.name} ({size_mb:.2f} MB) sha256={digest[:16]}")

    if not args.build_only:
        upload(tar_path, args.account, args.container)
        print(
            f"uploaded -> https://{args.account}.dfs.core.windows.net"
            f"/{args.container}/{BLOB_NAME}"
        )
    else:
        print("build-only: bundle tidak diupload ke ADLS (mode CI).")

    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "built_at_utc": subprocess.run(
            ["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"], capture_output=True, text=True
        ).stdout.strip(),
        "storage_account": args.account,
        "container": args.container,
        "blob": BLOB_NAME,
        "sha256": digest,
        "size_bytes": tar_path.stat().st_size,
        "uploaded": not args.build_only,
    }, indent=2) + "\n")
    print(f"manifest: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
