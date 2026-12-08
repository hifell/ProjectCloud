"""Uji windowing + exactly-once untuk job streaming Silver.

Yang diuji:
  * file yang mendarat di dalam window diproses dan masuk ledger;
  * file yang mendarat SELEPAS `windowEnd` ditunda ke tabel tertunda,
    lalu di-drain di window berikutnya (tidak ada data hilang);
  * file yang sama (nama + mtime sama) tidak diproses dua kali
    (exactly-once tingkat file);
  * window log tertulis dan gap window terdeteksi.

Jalankan: PYTHONPATH=. python3 -m pytest tests/test_stream_windowing.py -v
"""

from __future__ import annotations

import os
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

spark = None


def _spark_available() -> bool:
    """Uji ini butuh pyspark + JDK 17 + jar Delta.

    Di runner CI (Python 3.12, tanpa pyspark) test ini dilewati, bukan
    gagal: jalur streaming yang dibuktikan di Azure, bukan di runner GitHub.
    """
    if not list((ROOT / "libs").glob("*.jar")):
        return False
    try:
        import pyspark  # noqa: F401
    except Exception:
        return False
    return shutil.which("java") is not None


def _spark_session():
    global spark
    if spark is None:
        from _silver_lib import spark_session

        spark = spark_session("test-stream-windowing")
    return spark


def _write_csv(path: Path, rows: int, area: str, period: str) -> None:
    """Tulis CSV dengan kunci bisnis unik per baris.

    Kunci MERGE = (period, area, building_type). Area harus beda per
    baris, kalau tidak quality check menolak batch sebagai duplikat -
    dan itu memang perilaku yang benar.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "level,area,area_label_variant,area_label_source,area_label_source_en,"
        "building_type,period,index_2018_100\n"
    )
    body = "".join(
        f"provinsi,{area}{i},Kabupaten {area} {i},BPS,Regency {area} {i},"
        f"primer,{period},{100 + i}\n"
        for i in range(rows)
    )
    path.write_text(header + body, encoding="utf-8")


def _run_job(tmp_path: Path, window_start, window_end, run_id: str):
    """Jalankan job streaming di subprocess supaya env bersih per run."""
    import subprocess

    env = dict(os.environ)
    env.update(
        {
            "PROJECTCLOUD_STREAM_SOURCE": str(tmp_path / "landing"),
            "PROJECTCLOUD_STREAM_TARGET": str(tmp_path / "target"),
            "PROJECTCLOUD_STREAM_CHECKPOINT": str(tmp_path / "checkpoint"),
            "PROJECTCLOUD_STREAM_AUDIT": str(tmp_path / f"audit_{run_id}.json"),
            "PROJECTCLOUD_STREAM_LEDGER": str(tmp_path / "ledger"),
            "PROJECTCLOUD_STREAM_WINDOW_LOG": str(tmp_path / "window_log"),
            "PROJECTCLOUD_STREAM_DEFERRED": str(tmp_path / "deferred"),
            "PROJECTCLOUD_STREAM_MODE": "availableNow",
            "PROJECTCLOUD_STREAM_MAX_FILES": "1",
            "PROJECTCLOUD_STREAM_WINDOW_START": (
                window_start.isoformat() if window_start else ""
            ),
            "PROJECTCLOUD_STREAM_WINDOW_END": (
                window_end.isoformat() if window_end else ""
            ),
            "PYTHONPATH": str(ROOT),
        }
    )
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "stream_silver_delta.py")],
        env=env,
        capture_output=True,
        text=True,
        timeout=900,
    )
    return result


@pytest.fixture(scope="module")
def workspace(tmp_path_factory):
    return tmp_path_factory.mktemp("stream_window")


@pytest.mark.skipif(not _spark_available(), reason="butuh pyspark + JDK 17 + jar Delta")
def test_window_defers_late_file_then_drains_it(workspace):
    """File di luar window ditunda, lalu diproses di window berikutnya."""
    landing = workspace / "landing"
    base = datetime(2026, 12, 8, 2, 0, 0, tzinfo=timezone.utc)
    window_end = base + timedelta(minutes=5)

    # File 1: mendarat DI DALAM window -> diproses sekarang.
    inside_file = landing / "shpr_index_2025Q3.csv"
    _write_csv(inside_file, 5, "A", "2025Q3")
    inside_mtime = (base + timedelta(seconds=60)).timestamp()
    os.utime(inside_file, (inside_mtime, inside_mtime))

    # File 2: mendarat SEBELUM windowStart (terlambat) -> tetap diproses,
    # tapi ditandai late.
    late_file = landing / "shpr_index_2024Q3.csv"
    _write_csv(late_file, 3, "L", "2024Q3")
    late_mtime = (base - timedelta(hours=1)).timestamp()
    os.utime(late_file, (late_mtime, late_mtime))

    # File 3: mendarat SESUDAH windowEnd tapi masih di dalam window
    # berikutnya -> ditunda di window ini, di-drain di window berikutnya.
    future_file = landing / "shpr_index_2026Q3.csv"
    _write_csv(future_file, 7, "B", "2026Q3")
    future_mtime = (window_end + timedelta(minutes=1)).timestamp()
    os.utime(future_file, (future_mtime, future_mtime))

    res1 = _run_job(
        workspace,
        base,
        window_end,
        "run1",
    )
    assert res1.returncode == 0, res1.stdout[-4000:] + res1.stderr[-4000:]

    import json

    audit1 = json.loads((workspace / "audit_run1.json").read_text())
    assert audit1["status"] == "OK", audit1.get("error")
    # Dua file diproses (di dalam window + late), satu ditunda.
    assert audit1["counts"]["files_ingested"] == 2
    assert audit1["counts"]["files_deferred"] == 1
    assert audit1["counts"]["files_late"] == 1
    assert audit1["counts"]["rows_merged"] == 8
    assert audit1["deferred_rows_pending"] == 7

    # Window berikutnya: window bergeser ke depan, file future jadi layak.
    res2 = _run_job(
        workspace,
        window_end,
        window_end + timedelta(minutes=5),
        "run2",
    )
    assert res2.returncode == 0, res2.stdout[-4000:] + res2.stderr[-4000:]

    audit2 = json.loads((workspace / "audit_run2.json").read_text())
    assert audit2["status"] == "OK", audit2.get("error")
    assert audit2["counts"]["rows_deferred_drained"] == 7
    assert audit2["deferred_rows_pending"] == 0
    # Total baris di target = 5 (di dalam window) + 3 (late) + 7 (drained).
    assert audit2["row_count_after"] == 15

    # Window log: dua window tercatat, tidak ada gap (window 1 berakhir
    # tepat di awal window 2).
    from pyspark.sql import functions as F

    s = _spark_session()
    log_df = s.read.format("delta").load(str(workspace / "window_log"))
    rows = log_df.orderBy("window_start").collect()
    assert len(rows) == 2
    assert all(r["status"] == "OK" for r in rows)
    assert audit2["window_gaps"] == []


@pytest.mark.skipif(not _spark_available(), reason="butuh pyspark + JDK 17 + jar Delta")
def test_ledger_prevents_duplicate_ingest(workspace):
    """File yang sama tidak boleh diproses dua kali (exactly-once)."""
    import json

    landing = workspace / "landing"
    base = datetime(2026, 12, 8, 2, 0, 0, tzinfo=timezone.utc)

    # Jalankan ulang window 1 dengan checkpoint dihapus: file yang sama
    # akan terbaca lagi, tapi ledger harus menahannya.
    checkpoint = workspace / "checkpoint"
    if checkpoint.exists():
        import shutil

        shutil.rmtree(checkpoint)

    res = _run_job(
        workspace,
        base,
        base + timedelta(minutes=5),
        "run3",
    )
    assert res.returncode == 0, res.stdout[-4000:] + res.stderr[-4000:]

    audit = json.loads((workspace / "audit_run3.json").read_text())
    assert audit["status"] == "OK", audit.get("error")
    assert audit["counts"]["files_skipped_duplicate"] >= 1
    # Baris target tidak bertambah - tidak ada duplikasi.
    assert audit["row_count_after"] == 15


@pytest.mark.skipif(not _spark_available(), reason="butuh pyspark + JDK 17 + jar Delta")
def test_ledger_records_files(workspace):
    """Ledger mencatat tiap file beserta window yang memprosesnya."""
    from pyspark.sql import functions as F

    s = _spark_session()
    ledger = s.read.format("delta").load(str(workspace / "ledger"))
    rows = ledger.collect()
    names = {r["file_name"] for r in rows}
    assert "shpr_index_2025Q3.csv" in names
    assert "shpr_index_2024Q3.csv" in names
    assert "shpr_index_2026Q3.csv" in names
    assert all(r["status"] == "ingested" for r in rows)
