"""Shared helpers for the dataset acquisition / audit pipeline.

Raw data is never modified: everything here only reads from data/raw and writes
to data/preview, data/audit, data/metadata.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
PREVIEW = DATA / "preview"
PROCESSED = DATA / "processed"
AUDIT = DATA / "audit"
METADATA = DATA / "metadata"

INSTITUTION_DIRS = {
    "Bank Indonesia": "bank_indonesia",
    "BPS": "bps",
    "BP Tapera": "bp_tapera",
    "Other official": "other_official_sources",
}

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0 Safari/537.36"
)

PERIOD_HINTS = re.compile(
    r"(?i)(tahun|year|thn|periode|period|triwulan|quarter|qtr|bulan|month|date|tanggal)"
)
GEO_HINTS = re.compile(
    r"(?i)(wilayah|provinsi|province|kabupaten|kab\.?|kota|city|region|area|daerah|kabkota|kecamatan)"
)
TARGET_HINTS = re.compile(r"(?i)(harga|price|nilai|ihpp|ihpr|amount|jumlah unit|unit|backlog|stock|supply)")


# --------------------------------------------------------------------------- utils
def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ensure_dirs() -> None:
    for d in (RAW, PREVIEW, AUDIT, METADATA):
        d.mkdir(parents=True, exist_ok=True)
    for sub in INSTITUTION_DIRS.values():
        (RAW / sub).mkdir(parents=True, exist_ok=True)
        (PREVIEW / sub).mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def raw_files() -> list[Path]:
    out: list[Path] = []
    for p in sorted(RAW.rglob("*")):
        if p.is_file() and p.name != "manifest.json":
            out.append(p)
    return out


def institution_of(path: Path) -> str:
    rel = path.relative_to(RAW)
    sub = rel.parts[0] if len(rel.parts) > 1 else "other_official_sources"
    for inst, d in INSTITUTION_DIRS.items():
        if d == sub:
            return inst
    return "Other official"


def dataset_id(path: Path) -> str:
    """Stable id per file. When the same table exists in two formats (BP Tapera
    publishes CSV + XLSX with the same stem), the extension is appended so the
    two files never share an id."""
    stem = path.stem.lower().replace(" ", "_").replace("-", "_")
    siblings = [q for q in path.parent.glob(path.stem + ".*") if q.is_file()]
    if len(siblings) > 1:
        return f"{stem}_{path.suffix.lstrip('.').lower()}"
    return stem


def append_csv(path: Path, row: dict, fieldnames: list[str]) -> None:
    exists = path.exists()
    with path.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        if not exists:
            writer.writeheader()
        writer.writerow(row)


def write_csv(path: Path, rows: list[dict], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = fieldnames or list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def curl(url: str, out: Path, timeout: int = 300) -> tuple[bool, str]:
    """Download with browser UA; retry over HTTP/1.1 when the peer resets."""
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".part")
    for extra in ([], ["--http1.1"]):
        cmd = [
            "curl", "-sS", "-L", "--fail", "-A", UA,
            "--max-time", str(timeout), "-o", str(tmp), *extra, url,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode == 0 and tmp.exists() and tmp.stat().st_size > 0:
            tmp.replace(out)
            return True, f"ok ({out.stat().st_size} bytes)"
        err = (proc.stderr or "").strip().splitlines()
        last = err[-1] if err else f"curl exit {proc.returncode}"
        tmp.unlink(missing_ok=True)
        if "Connection reset by peer" not in last:
            return False, last
    return False, last


def pdf_text(path: Path) -> tuple[str, int]:
    try:
        proc = subprocess.run(
            ["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, timeout=300
        )
        txt = proc.stdout or ""
    except Exception as exc:  # noqa: BLE001
        return f"__ERROR__ {exc}", 0
    pages = txt.count("\f") + (1 if txt.strip() else 0)
    return txt, pages


# --------------------------------------------------------------------------- profiling
def profile_frame(df) -> dict:
    import pandas as pd

    cols = []
    for c in df.columns:
        s = df[c]
        nn = s.dropna()
        sample = [str(v) for v in nn.head(3).tolist()]
        cols.append(
            {
                "column": str(c),
                "dtype": str(s.dtype),
                "non_null": int(s.notna().sum()),
                "missing": int(s.isna().sum()),
                "missing_pct": round(float(s.isna().mean()) * 100, 2) if len(s) else 0.0,
                "n_unique": int(s.nunique(dropna=True)),
                "examples": sample,
                "min": (str(nn.min()) if len(nn) and pd.api.types.is_numeric_dtype(s) else None),
                "max": (str(nn.max()) if len(nn) and pd.api.types.is_numeric_dtype(s) else None),
                "mean": (round(float(nn.mean()), 4) if len(nn) and pd.api.types.is_numeric_dtype(s) else None),
                "median": (round(float(nn.median()), 4) if len(nn) and pd.api.types.is_numeric_dtype(s) else None),
            }
        )
    return {
        "rows": int(df.shape[0]),
        "cols": int(df.shape[1]),
        "columns": cols,
        "full_row_duplicates": int(df.duplicated().sum()),
    }


def detect_roles(columns: list[str]) -> dict:
    return {
        "period_like": [c for c in columns if PERIOD_HINTS.search(c)],
        "geographic_like": [c for c in columns if GEO_HINTS.search(c)],
        "value_like": [c for c in columns if TARGET_HINTS.search(c)],
    }


def build_preview(df, parts=("first", "last", "sample")) -> "object":
    """Return a preview frame: 20 first + 20 last + 10 sampled rows, tagged."""
    import pandas as pd

    n = len(df)
    rows = []
    if "first" in parts and n:
        for _, r in df.head(20).iterrows():
            rows.append(r.to_dict() | {"preview_part": "first_20"})
    if "last" in parts and n:
        for _, r in df.tail(20).iterrows():
            rows.append(r.to_dict() | {"preview_part": "last_20"})
    if "sample" in parts and n > 40:
        for _, r in df.sample(n=10, random_state=42).iterrows():
            rows.append(r.to_dict() | {"preview_part": "random_10"})
    out = pd.DataFrame(rows)
    return out


def log(msg: str) -> None:
    print(msg, flush=True)


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr, flush=True)
