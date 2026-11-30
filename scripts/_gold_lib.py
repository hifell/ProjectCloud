"""Helper bersama layer Gold (lokal, tanpa cloud).

Isi:
  * lokasi output Gold (Parquet) dan audit;
  * surrogate key deterministik (sha256 atas grain);
  * tulis tabel Parquet dengan urutan baris deterministik (idempoten);
  * fingerprint tabel (sha256 file + jumlah baris + daftar kolom).

Semua output hanya ke data/gold/ dan data/audit/gold/. Silver & Raw tidak
pernah disentuh oleh modul ini.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
# Lokasi folder data bisa di-override lewat env var supaya script yang sama
# bisa jalan di Synapse Spark dengan ADLS yang di-mount (lihat
# docs/cloud_architecture.md). Lokal: <repo>/data.
DATA = Path(os.environ.get("PROJECTCLOUD_DATA_ROOT") or (ROOT / "data"))
RAW = DATA / "raw"
SILVER = DATA / "silver"
GOLD = DATA / "gold"
PARQUET = GOLD / "parquet"
AUDIT = DATA / "audit"
AUDIT_GOLD = AUDIT / "gold"
LOG_PATH = AUDIT_GOLD / "gold_pipeline.log"

# Nilai tetap yang dipakai di banyak tabel fact Gold.
SOURCE_INDEX = "Bank Indonesia"
SOURCE_BPS = "BPS"
SOURCE_TAPERA = "BP Tapera"

# Lebar hash surrogate key.
HASH_LEN = 16


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(msg: str, level: str = "INFO") -> None:
    line = f"{now_utc()} [{level}] {msg}"
    print(line, flush=True)
    AUDIT_GOLD.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _norm_part(value) -> str:
    """Representasi stabil satu bagian kunci (None jadi token kosong khusus)."""
    if value is None:
        return "~"
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def surrogate_key(prefix: str, *parts) -> str:
    """Surrogate key deterministik atas grain.

    Format: <prefix>_<sha256 hex 16 karakter>. Nilai identik untuk input
    identik, dan berbeda untuk grain berbeda.
    """
    payload = "␟".join(_norm_part(p) for p in parts)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:HASH_LEN]
    return f"{prefix}_{digest}"


def source_row_key(*parts) -> str:
    """Kunci baris sumber (dokumentasi, bukan kunci join)."""
    return "␟".join(_norm_part(p) for p in parts)


def write_parquet(df: pd.DataFrame, table: str, sort_by: list[str]) -> Path:
    """Tulis tabel Gold sebagai Parquet dengan urutan baris deterministik.

    Idempoten: build ulang dengan data identik menghasilkan file byte identik.
    """
    PARQUET.mkdir(parents=True, exist_ok=True)
    out = PARQUET / f"{table}.parquet"
    work = df.copy()
    for c in work.columns:
        if work[c].dtype == "object":
            work[c] = work[c].map(lambda v: None if (isinstance(v, str) and v == "") else v)
    if sort_by:
        work = work.sort_values(sort_by, kind="mergesort").reset_index(drop=True)
    work.to_parquet(out, engine="pyarrow", index=False, compression="snappy")
    log(f"parquet written: {rel(out)} rows={len(work)} cols={len(work.columns)}")
    return out


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


VOLATILE_COLUMNS = ("exception_detected_at_utc",)


def rel(path: Path) -> str:
    """Path relatif untuk log/manifest.

    Kalau folder data berada di luar repo (mis. ADLS yang di-mount di Synapse),
    `relative_to(ROOT)` akan melempar ValueError - pakai path penuh saja.
    """
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def fingerprint_table(path: Path) -> dict:
    df = pd.read_parquet(path)
    stable_cols = [c for c in df.columns if c not in VOLATILE_COLUMNS]
    stable = df[stable_cols].to_csv(index=False, lineterminator="\n")
    return {
        "table": path.stem,
        "file": rel(path),
        "rows": int(len(df)),
        "columns": list(df.columns),
        "sha256": sha256_file(path),
        "content_sha256": hashlib.sha256(stable.encode("utf-8")).hexdigest(),
        "volatile_columns": [c for c in df.columns if c in VOLATILE_COLUMNS],
        "bytes": int(path.stat().st_size),
    }


def json_dump(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def norm_name(raw) -> str:
    """Normalisasi nama wilayah (aturan §3.13 plan Gold, deterministik)."""
    s = str(raw).strip().lower()
    for pref in ("kabupaten kota ", "kabupaten ", "kab. ", "kab ", "kotamadya ", "kota ", "city "):
        if s.startswith(pref):
            s = s[len(pref):]
            break
    out = []
    for ch in s:
        out.append(ch if ch.isalnum() else " ")
    return " ".join("".join(out).split())


def bool_true(series: pd.Series) -> pd.Series:
    return series.fillna(False).astype(bool)
