"""Non-destructive packager that stages a self-contained Azure Functions deployment bundle.

Copies ``azure_prediction_api`` adapter files, ``prediction_api/`` source code,
read-only champion models (``models/ihpr/``), and the 5 required runtime data/report
files from ``data/ml/`` into an isolated output directory (default:
``build/azure_prediction_api``) without touching any source files in the repository.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REQUIRED_MODEL_FILES = (
    "model_h1.joblib",
    "model_h2.joblib",
    "model_h4.joblib",
    "registry.json",
)

REQUIRED_ML_DATA_FILES = (
    "features_lag_only.parquet",
    "model_metrics.json",
    "drift_report.json",
    "performance_monitor_report.json",
    "retraining_report.json",
)

# Nested ML runtime artifacts, expressed relative to ``data/ml/``.
REQUIRED_ML_DATA_NESTED_FILES = (
    ("retraining_cycles", "cycles_summary.json"),
)

ADAPTER_FILES = (
    "function_app.py",
    "host.json",
    "requirements.txt",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage_bundle(
    repo_root: Path,
    output_dir: Path,
    overwrite: bool = True,
) -> dict[str, Any]:
    """Assemble a self-contained Azure Functions deployment directory."""
    repo_root = Path(repo_root).resolve()
    output_dir = Path(output_dir).resolve()
    adapter_dir = repo_root / "azure_prediction_api"
    api_pkg_dir = repo_root / "prediction_api"
    models_src_dir = repo_root / "models" / "ihpr"
    ml_data_src_dir = repo_root / "data" / "ml"

    # Guard against staging directly into repository source directories
    if output_dir in (repo_root, adapter_dir, api_pkg_dir, models_src_dir, ml_data_src_dir):
        raise ValueError(f"Unsafe staging output directory: {output_dir}")

    if output_dir.exists() and overwrite:
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    copied_files: list[str] = []

    # 1. Copy Azure Functions root adapter files
    for fname in ADAPTER_FILES:
        src = adapter_dir / fname
        if not src.exists():
            raise FileNotFoundError(f"Missing adapter file: {src}")
        shutil.copy2(src, output_dir / fname)
        copied_files.append(fname)

    # 2. Copy prediction_api/ Python files only (skip __pycache__)
    api_dst = output_dir / "prediction_api"
    api_dst.mkdir(parents=True, exist_ok=True)
    for py_file in sorted(api_pkg_dir.glob("*.py")):
        shutil.copy2(py_file, api_dst / py_file.name)
        copied_files.append(f"prediction_api/{py_file.name}")

    # 3. Copy champion models & registry (never copy candidates/)
    models_dst = output_dir / "models" / "ihpr"
    models_dst.mkdir(parents=True, exist_ok=True)
    champion_hashes: dict[str, dict[str, str]] = {}
    for fname in REQUIRED_MODEL_FILES:
        src = models_src_dir / fname
        if not src.exists():
            raise FileNotFoundError(f"Missing champion file: {src}")
        dst = models_dst / fname
        shutil.copy2(src, dst)
        copied_files.append(f"models/ihpr/{fname}")
        champion_hashes[fname] = {
            "source_sha256": _sha256(src),
            "staged_sha256": _sha256(dst),
        }
        if champion_hashes[fname]["source_sha256"] != champion_hashes[fname]["staged_sha256"]:
            raise RuntimeError(f"Checksum mismatch after copying {fname}")

    # 4. Copy minimal runtime ML data/monitoring files
    ml_dst = output_dir / "data" / "ml"
    ml_dst.mkdir(parents=True, exist_ok=True)
    for fname in REQUIRED_ML_DATA_FILES:
        src = ml_data_src_dir / fname
        if not src.exists():
            raise FileNotFoundError(f"Missing ML runtime file: {src}")
        shutil.copy2(src, ml_dst / fname)
        copied_files.append(f"data/ml/{fname}")

    # 4b. Copy nested ML runtime artifacts (e.g. retraining_cycles/cycles_summary.json)
    for rel_dir, fname in REQUIRED_ML_DATA_NESTED_FILES:
        src = ml_data_src_dir / rel_dir / fname
        if not src.exists():
            raise FileNotFoundError(f"Missing ML runtime file: {src}")
        nested_dst = ml_dst / rel_dir
        nested_dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, nested_dst / fname)
        copied_files.append(f"data/ml/{rel_dir}/{fname}")

    # 5. Add .funcignore to keep local artifacts clean during zip deploy
    funcignore = output_dir / ".funcignore"
    funcignore.write_text(
        "*.pyc\n__pycache__\n.venv\nlocal.settings.json\nbundle_manifest.json\n",
        encoding="utf-8",
    )

    manifest = {
        "staged_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "output_dir": str(output_dir.as_posix()),
        "python_target": "3.13",
        "files_count": len(copied_files),
        "files": copied_files,
        "champion_checksums": champion_hashes,
    }
    (output_dir / "bundle_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage a self-contained Azure Functions deployment bundle (non-destructive)."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Path to repository root",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("build/azure_prediction_api"),
        help="Target directory for the staged deployment bundle",
    )
    args = parser.parse_args(argv)

    manifest = stage_bundle(args.repo_root, args.output_dir)
    print(f"[OK] Staged {manifest['files_count']} files into {manifest['output_dir']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
