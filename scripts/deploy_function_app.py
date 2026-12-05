"""Paketkan dan deploy Function App API Gold + dashboard statik.

Isi paket (zip) diletakkan di root situs Function App:

  host.json, function_app.py, gold_api.py, _gold_lib.py, requirements.txt
  static/          -> hasil build Vite (frontend-public/dist)
  data/gold/parquet -> 10 tabel Gold (read-only)

Contoh:
    python3 scripts/deploy_function_app.py --app func-ihmi --build
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RG = "rg-projectcloud"
PKG_DIR = ROOT / "build" / "func_ihmi"


def build_package(frontend_dist: Path) -> Path:
    if PKG_DIR.exists():
        shutil.rmtree(PKG_DIR)
    PKG_DIR.mkdir(parents=True)

    shutil.copy2(ROOT / "azure_gold_api" / "host.json", PKG_DIR / "host.json")
    shutil.copy2(ROOT / "azure_gold_api" / "function_app.py", PKG_DIR / "function_app.py")
    shutil.copy2(ROOT / "azure_gold_api" / "requirements.txt", PKG_DIR / "requirements.txt")
    # Logika API tetap di scripts/; yang di-deploy hanya salinannya.
    shutil.copy2(ROOT / "scripts" / "gold_api.py", PKG_DIR / "gold_api.py")
    shutil.copy2(ROOT / "scripts" / "_gold_lib.py", PKG_DIR / "_gold_lib.py")

    static_dir = PKG_DIR / "static"
    shutil.copytree(frontend_dist, static_dir)

    parquet_src = ROOT / "data" / "gold" / "parquet"
    parquet_dst = PKG_DIR / "data" / "gold" / "parquet"
    parquet_dst.mkdir(parents=True)
    for path in sorted(parquet_src.glob("*.parquet")):
        shutil.copy2(path, parquet_dst / path.name)

    # API Prediksi jalan in-process di app yang sama, jadi paketnya ikut.
    shutil.copytree(ROOT / "prediction_api", PKG_DIR / "prediction_api",
                    ignore=shutil.ignore_patterns("__pycache__"))
    models_dst = PKG_DIR / "models" / "ihpr"
    models_dst.mkdir(parents=True)
    for path in sorted((ROOT / "models" / "ihpr").glob("*")):
        if path.is_file():
            shutil.copy2(path, models_dst / path.name)
    # API prediksi butuh dataset fitur (parquet) dan laporan (json).
    shutil.copytree(ROOT / "data" / "ml", PKG_DIR / "data" / "ml",
                    ignore=shutil.ignore_patterns("__pycache__", "figures"))

    manifest = {
        "static_files": sum(1 for _ in static_dir.rglob("*") if _.is_file()),
        "parquet_files": len(list(parquet_dst.glob("*.parquet"))),
        "model_files": len(list(models_dst.glob("*"))),
    }
    (PKG_DIR / "package_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return PKG_DIR


def zip_package(pkg_dir: Path) -> Path:
    zip_path = pkg_dir.with_suffix(".zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(pkg_dir.rglob("*")):
            if path.is_file() and path.suffix != ".zip":
                zf.write(path, path.relative_to(pkg_dir).as_posix())
    return zip_path


def clear_run_from_package(app_name: str) -> None:
    """Matikan mode run-from-package sebelum deploy.

    Kudu menulis `SCM_RUN_FROM_PACKAGE` setiap kali zipdeploy sukses, dan
    selama setting itu aktif Kudu menolak deployment berikutnya dengan 400.
    """
    proc = subprocess.run(
        [
            "az", "functionapp", "config", "appsettings", "delete",
            "--resource-group", RG,
            "--name", app_name,
            "--setting-names", "SCM_RUN_FROM_PACKAGE", "WEBSITE_RUN_FROM_PACKAGE",
            "--output", "none",
        ],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        print("peringatan: gagal membersihkan run-from-package:",
              (proc.stderr or "").strip()[:200])


def deploy(zip_path: Path, app_name: str) -> None:
    """Unggah paket lewat Kudu API memakai token AAD.

    `az functionapp deployment source config-zip` tidak dipakai: di CLI 2.93
    perintah itu diam-diam memasang mode run-from-package tanpa mengunggah
    isi paket, jadi situs tetap memakai halaman bawaan Azure.
    """
    clear_run_from_package(app_name)

    token = subprocess.run(
        ["az", "account", "get-access-token", "--resource",
         "https://management.azure.com", "--query", "accessToken", "-o", "tsv"],
        capture_output=True, text=True,
    ).stdout.strip()
    if not token:
        raise RuntimeError("gagal ambil token AAD")

    scm = f"https://{app_name}.scm.azurewebsites.net/api/zipdeploy"
    request = urllib.request.Request(scm, data=zip_path.read_bytes(), method="POST")
    request.add_header("Authorization", f"Bearer {token}")
    request.add_header("Content-Type", "application/zip")
    try:
        with urllib.request.urlopen(request, timeout=900) as response:
            print("zipdeploy:", response.status)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"zipdeploy gagal: HTTP {exc.code} {exc.read()[:200]!r}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--app", default="func-ihmi")
    ap.add_argument("--dist", default="frontend-public/dist")
    ap.add_argument("--build", action="store_true", help="deploy juga (tidak hanya paket)")
    args = ap.parse_args()

    dist = ROOT / args.dist
    if not dist.is_dir():
        raise SystemExit(f"folder build frontend tidak ada: {dist}")
    pkg = build_package(dist)
    zip_path = zip_package(pkg)
    size = zip_path.stat().st_size / 1024 / 1024
    print(f"paket: {zip_path.name} ({size:.2f} MB)")
    if args.build:
        deploy(zip_path, args.app)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
