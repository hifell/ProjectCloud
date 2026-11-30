"""Helper runtime cloud (Synapse Spark).

Dipakai oleh notebook di synapse/notebooks/. Tidak berisi logika bisnis -
hanya pengaturan lingkungan: mount container ADLS, environment variable, dan
pen locating folder repo.

Idempoten: aman dipanggil berulang di session yang sama.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Marker untuk mengenali folder repo. Dipakai juga oleh notebook sebelum
# module ini bisa di-import, karena path repo harus diketahui lebih dulu.
REPO_MARKER = Path("scripts/_cloud_lib.py")

# Container ADLS -> subfolder di bawah PROJECTCLOUD_DATA_ROOT. Subfoldernya
# disamakan dengan layout lokal supaya script tidak perlu diubah.
CONTAINERS = {
    "bronze": "raw",
    "silver": "silver",
    "gold": "gold",
    "audit": "audit",
    "metadata": "metadata",
}


def find_repo_root() -> Path | None:
    """Cari folder repo yang berisi script pipeline.

    Synapse workspace yang di-link ke GitHub menaruh isi repo di workspace
    storage, dan path persisnya bergantung cara link-nya dibuat - jadi cari
    sendiri dengan beberapa kandidat, jangan hardcode satu path.
    """
    candidates: list[Path] = []
    env = os.environ.get("PROJECTCLOUD_REPO_ROOT")
    if env:
        candidates.append(Path(env))
    candidates.extend(
        [
            Path("/mnt/projectcloud/repo"),
            Path("/workspace/ProjectCloud"),
            Path("/home/code/projectcloud"),
        ]
    )
    try:
        here = Path.cwd().resolve()
        candidates.extend([here, *here.parents])
    except OSError:
        pass

    for cand in candidates:
        try:
            if (cand / REPO_MARKER).exists():
                return cand
        except OSError:
            continue
    return None


def data_root() -> Path:
    """Lokasi folder data - mount ADLS di cloud, <repo>/data di lokal."""
    return Path(os.environ.get("PROJECTCLOUD_DATA_ROOT") or "/mnt/projectcloud/data")


def setup(enable_spark_mode: bool = True) -> Path:
    """Siapkan environment: mount container, set env var, kembalikan repo root.

    `enable_spark_mode`=True aktifkan PROJECTCLOUD_SPARK_MODE=synapse, yang
    membuat spark_session() memakai session pool yang sudah ada dan langkah
    pipeline jalan in-process (bukan subprocess).
    """
    account = os.environ.get("PROJECTCLOUD_STORAGE_ACCOUNT")
    if not account:
        raise RuntimeError(
            "PROJECTCLOUD_STORAGE_ACCOUNT belum di-set. Tambahkan di konfigurasi "
            "Spark pool (Environment variables), nilainya nama storage account, "
            "bukan connection string."
        )

    root = data_root()
    os.environ["PROJECTCLOUD_DATA_ROOT"] = str(root)
    if enable_spark_mode:
        os.environ["PROJECTCLOUD_SPARK_MODE"] = "synapse"

    from synapseutils.mount import mount

    mounted = {m.name for m in mount("all")}
    for container, subdir in CONTAINERS.items():
        target = str(root / subdir)
        if target in mounted:
            continue
        mount(
            target,
            target,
            f"abfss://{container}@{account}.dfs.core.windows.net",
        )

    repo = find_repo_root()
    if repo is None:
        raise RuntimeError(
            "Folder repo tidak ditemukan. Set PROJECTCLOUD_REPO_ROOT di konfigurasi "
            "Spark pool, atau pastikan workspace Synapse ter-link ke repo GitHub."
        )
    os.environ["PROJECTCLOUD_REPO_ROOT"] = str(repo)
    scripts = str(repo / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    return repo
