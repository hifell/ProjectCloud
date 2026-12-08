"""Helper runtime cloud (Synapse Spark).

Dipakai oleh notebook di azure/synapse/notebooks/. Tidak berisi logika bisnis -
hanya pengaturan lingkungan: mount container ADLS, environment variable, dan
pen locating folder repo.

Idempoten: aman dipanggil berulang di session yang sama.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

# Marker untuk mengenali folder repo. Dipakai juga oleh notebook sebelum
# module ini bisa di-import, karena path repo harus diketahui lebih dulu.
REPO_MARKER = Path("scripts/_cloud_lib.py")

# Konfigurasi cloud non-secret. Env var tetap menang kalau di-set.
CONFIG_RELPATH = Path("config/cloud.json")

# Container ADLS -> subfolder di bawah PROJECTCLOUD_DATA_ROOT. Subfoldernya
# disamakan dengan layout lokal supaya script tidak perlu diubah.
CONTAINERS = {
    "bronze": "raw",
    "silver": "silver",
    "gold": "gold",
    "audit": "audit",
    "metadata": "metadata",
}

_CONFIG_CACHE: dict | None = None


def _config() -> dict:
    """Baca config/cloud.json (dicek ulang kalau repo ketemu belakangan)."""
    global _CONFIG_CACHE
    if _CONFIG_CACHE is not None:
        return _CONFIG_CACHE
    repo = find_repo_root()
    if repo is None:
        return {}
    path = repo / CONFIG_RELPATH
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    _CONFIG_CACHE = data
    return data


def storage_account() -> str | None:
    """Nama storage account ADLS: env var dulu, lalu config/cloud.json."""
    value = os.environ.get("PROJECTCLOUD_STORAGE_ACCOUNT")
    if value:
        return value
    return _config().get("storage_account")


def container_map() -> dict:
    cfg = _config().get("containers")
    return cfg if isinstance(cfg, dict) and cfg else CONTAINERS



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
    env = os.environ.get("PROJECTCLOUD_DATA_ROOT")
    if env:
        return Path(env)
    cfg = _config().get("data_root")
    return Path(cfg) if cfg else Path("/mnt/projectcloud/data")


def ensure_repo_on_node(spark=None) -> Path:
    """Pastikan folder repo ada di node Spark.

    Kalau repo tidak ada (mis. workspace Synapse tidak di-link ke GitHub),
    ambil bundle tar.gz dari container `metadata` lalu ekstrak ke /tmp.
    """
    repo = find_repo_root()
    if repo is not None:
        return repo

    bundle = os.environ.get("PROJECTCLOUD_REPO_BUNDLE") or _config().get("repo_bundle")
    if not bundle:
        raise RuntimeError(
            "Folder repo tidak ditemukan dan PROJECTCLOUD_REPO_BUNDLE tidak di-set. "
            "Link workspace Synapse ke GitHub, atau upload bundle repo ke container "
            "metadata lalu set PROJECTCLOUD_REPO_BUNDLE."
        )

    import shutil
    import tarfile
    import tempfile

    account = storage_account()
    if not account:
        raise RuntimeError("PROJECTCLOUD_STORAGE_ACCOUNT belum di-set dan config/cloud.json tidak ada")

    from synapseutils.mount import mount

    mount_point = "/mnt/projectcloud/metadata"
    mounted = {m.name for m in mount("all")}
    if mount_point not in mounted:
        mount(mount_point, mount_point, f"abfss://metadata@{account}.dfs.core.windows.net")

    local_tar = Path(tempfile.gettempdir()) / Path(bundle).name
    # Bundle disimpan di dalam container sebagai `repo/<nama>.tar.gz`,
    # jadi path relatif di container harus ikut, bukan cuma nama file.
    blob_rel = bundle.split(".dfs.core.windows.net/", 1)[-1]
    shutil.copyfile(f"{mount_point}/{blob_rel}", local_tar)

    target = Path("/tmp/projectcloud")
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(local_tar) as tar:
        tar.extractall(target)
    return target


def setup(enable_spark_mode: bool = True) -> Path:
    """Siapkan environment: mount container, set env var, kembalikan repo root.

    `enable_spark_mode`=True aktifkan PROJECTCLOUD_SPARK_MODE=synapse, yang
    membuat spark_session() memakai session pool yang sudah ada dan langkah
    pipeline jalan in-process (bukan subprocess).
    """
    account = storage_account()
    if not account:
        raise RuntimeError(
            "PROJECTCLOUD_STORAGE_ACCOUNT belum di-set dan config/cloud.json tidak "
            "terbaca. Tambahkan di konfigurasi Spark pool (Environment variables) "
            "atau pastikan folder repo ada di node."
        )

    root = data_root()
    os.environ["PROJECTCLOUD_DATA_ROOT"] = str(root)
    os.environ["PROJECTCLOUD_STORAGE_ACCOUNT"] = account
    if enable_spark_mode:
        os.environ["PROJECTCLOUD_SPARK_MODE"] = "synapse"

    from synapseutils.mount import mount

    mounted = {m.name for m in mount("all")}
    for container, subdir in container_map().items():
        target = str(root / subdir)
        if target in mounted:
            continue
        mount(
            target,
            target,
            f"abfss://{container}@{account}.dfs.core.windows.net",
        )

    repo = find_repo_root() or ensure_repo_on_node()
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

