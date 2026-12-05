"""Akses ADLS Gen2 dari node Spark tanpa synapseutils.

`synapseutils` tidak pernah ada di PyPI publik, dan image Spark Synapse 3.4
tidak menyediakannya, jadi tidak ada cara memasang lewat pip. Synapse sendiri
sudah bisa membaca dan menulis `abfss://` lewat Spark, karena itu file disalin
pakai Hadoop FileSystem API (JVM) - bukan lewat mount FUSE.

`FileUtil.copy` versi 5-argumen sudah dihapus di Hadoop 3, jadi salinan
dilakukan sendiri: buka stream dari filesystem sumber, tulis ke filesystem
tujuan. Cara ini juga aman untuk Delta Lake karena file `_delta_log` dan
parquet-nya tetap utuh.

Pola pakainya: pipeline tetap jalan di disk lokal node (script pakai path
POSIX), lalu hasilnya dikirim ke container ADLS lewat `publish_dir`.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

_CHUNK = 1 << 16


def spark_session():
    """Ambil SparkSession yang sedang jalan (Synapse sudah menyediakan satu)."""
    from pyspark.sql import SparkSession

    return SparkSession.builder.getOrCreate()


def adls_uri(account: str, container: str, path: str = "") -> str:
    """Bentuk URI abfss:// untuk container ADLS Gen2."""
    suffix = path.strip("/")
    return f"abfss://{container}@{account}.dfs.core.windows.net/{suffix}"


def _fs(spark, uri: str):
    """Hadoop FileSystem untuk sebuah URI (abfss:// atau file://)."""
    jvm = spark._jvm
    conf = spark._jsc.hadoopConfiguration()
    return jvm.org.apache.hadoop.fs.FileSystem.get(jvm.java.net.URI(uri), conf)


def _jpath(spark, path):
    return spark._jvm.org.apache.hadoop.fs.Path(str(path))


def _copy_file(spark, src_fs, src_path, dst_fs, dst_path) -> None:
    """Salin satu file antar filesystem Hadoop."""
    jvm = spark._jvm
    src = src_fs.open(src_path)
    out = dst_fs.create(dst_path, True)
    # IOUtils.copyBytes(len, close) streamed byte per byte di dalam Java,
    # jadi tidak perlu mengirim byte[] lewat py4j.
    jvm.org.apache.hadoop.io.IOUtils.copyBytes(src, out, _CHUNK, True)


def pull_file(spark, account: str, container: str, remote_path: str, local_path: str) -> None:
    """Salin satu file dari ADLS ke path lokal."""
    local = Path(local_path)
    local.parent.mkdir(parents=True, exist_ok=True)
    uri = adls_uri(account, container, remote_path)
    remote_fs = _fs(spark, uri)
    local_fs = _fs(spark, "file:///")
    _copy_file(spark, remote_fs, _jpath(spark, uri), local_fs, _jpath(spark, local))


def pull_dir(spark, account: str, container: str, remote_prefix: str, local_dir: str) -> int:
    """Salin isi container ADLS ke folder lokal. Balikin jumlah file yang disalin."""
    local = Path(local_dir)
    local.mkdir(parents=True, exist_ok=True)
    uri = adls_uri(account, container, remote_prefix)
    remote_fs = _fs(spark, uri)
    local_fs = _fs(spark, "file:///")
    return _pull_tree(spark, remote_fs, _jpath(spark, uri), local_fs, local)


def _pull_tree(spark, remote_fs, remote_path, local_fs, local_dir: Path) -> int:
    count = 0
    for status in remote_fs.listStatus(remote_path):
        name = status.getPath().getName()
        if not name:
            continue
        target = local_dir / name
        if status.isDirectory():
            target.mkdir(parents=True, exist_ok=True)
            count += _pull_tree(spark, remote_fs, status.getPath(), local_fs, target)
        else:
            _copy_file(spark, remote_fs, status.getPath(), local_fs, _jpath(spark, target))
            count += 1
    return count


def publish_dir(spark, account: str, container: str, local_dir: str, remote_prefix: str = "") -> int:
    """Kirim isi folder lokal ke container ADLS (file yang sama ditimpa)."""
    local = Path(local_dir)
    if not local.exists():
        return 0
    uri = adls_uri(account, container, remote_prefix)
    remote_fs = _fs(spark, uri)
    local_fs = _fs(spark, "file:///")
    count = 0
    for path in sorted(local.rglob("*")):
        if not path.is_file():
            continue
        # File .crc adalah sidecar checksum Hadoop untuk filesystem lokal.
        # Tidak ada artinya di ADLS dan hanya mengotori layer Bronze.
        if path.name.endswith(".crc"):
            continue
        rel = path.relative_to(local).as_posix()
        remote_path = f"{uri}/{rel}"
        parent = remote_path.rsplit("/", 1)[0]
        remote_fs.mkdirs(_jpath(spark, parent))
        _copy_file(spark, local_fs, _jpath(spark, path), remote_fs, _jpath(spark, remote_path))
        count += 1
    return count


def has_internet(timeout: float = 8.0) -> bool:
    """Cek apakah node bisa menghubungi internet (dipakai untuk menentukan
    apakah unduhan sumber data bisa jalan di cloud)."""
    import socket

    try:
        socket.create_connection(("www.bps.go.id", 443), timeout=timeout).close()
        return True
    except OSError:
        return False


def local_stage_root() -> Path:
    """Folder kerja lokal di node Spark."""
    return Path(os.environ.get("PROJECTCLOUD_LOCAL_STAGE", "/tmp/projectcloud/data"))


def reset_local_stage() -> Path:
    """Kosongkan folder kerja lokal supaya tiap activity mulai bersih."""
    root = local_stage_root()
    if root.exists():
        shutil.rmtree(root)
    for sub in ("raw", "processed", "silver", "gold", "audit", "metadata"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root
