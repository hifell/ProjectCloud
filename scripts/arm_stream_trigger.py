"""Nyalakan trigger streaming Silver untuk jendela waktu tertentu.

Trigger `TR_Silver_5Min` sengaja tidak dibiarkan jalan tanpa batas: satu
run notebook Synapse memakan biaya pool Spark, dan jadwal tiap 5 menit
sepanjang hari akan melampaui batas biaya akun. Trigger punya `endTime`,
jadi ADF berhenti memicunya sendiri setelah jendela habis.

Untuk verifikasi atau demo, jendela itu dibuat ulang lewat skrip ini -
bukan dengan mengedit JSON di repo, karena `startTime`/`endTime` trigger
tidak boleh diubah setelah trigger dibuat (ADF menolak dengan
`TumblingWindowTriggerStartTimeUpdateNotAllowed` untuk trigger jadwal).
Skrip ini menghapus trigger lama lalu membuat ulang dengan jendela baru.

Contoh:
    python scripts/arm_stream_trigger.py --minutes 60
    python scripts/arm_stream_trigger.py --minutes 120 --dry-run
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRIGGER_FILE = ROOT / "azure" / "adf" / "trigger" / "TR_Silver_5Min.json"

RG = "rg-projectcloud"
FACTORY = "adf-projectcloud"
TRIGGER_NAME = "TR_Silver_5Min"

API_VERSION = "2018-06-01"


def az(*args: str) -> str:
    """Jalankan az CLI dan kembalikan stdout."""
    proc = subprocess.run(["az", *args], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout).strip()[:400])
    return proc.stdout


def arm_url(suffix: str) -> str:
    subscription = az(
        "account", "show",
        "--query", "id",
        "-o", "tsv",
    ).strip()
    return (
        f"https://management.azure.com/subscriptions/{subscription}"
        f"/resourceGroups/{RG}"
        f"/providers/Microsoft.DataFactory/factories/{FACTORY}/{suffix}"
        f"?api-version={API_VERSION}"
    )


def arm_delete(suffix: str) -> None:
    proc = subprocess.run(
        ["az", "rest", "--method", "delete", "--url", arm_url(suffix)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        message = (proc.stderr or proc.stdout).strip()
        if "404" in message or "not found" in message.lower():
            return
        raise RuntimeError(message[:400])


def arm_put(suffix: str, body: dict) -> None:
    proc = subprocess.run(
        [
            "az", "rest",
            "--method", "put",
            "--url", arm_url(suffix),
            "--body", json.dumps(body),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout).strip()[:400])


def arm_post(suffix: str) -> None:
    proc = subprocess.run(
        [
            "az", "rest",
            "--method", "post",
            "--url", arm_url(suffix),
            "--body", "{}",
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout).strip()[:400])


def arm_stop(suffix: str) -> None:
    """Stop trigger. Trigger yang aktif tidak boleh di-update atau dihapus."""
    proc = subprocess.run(
        [
            "az", "rest",
            "--method", "post",
            "--url", arm_url(suffix),
            "--body", "{}",
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        message = (proc.stderr or proc.stdout).strip()
        # Trigger yang sudah tidak aktif tetap dianggap sukses oleh pemanggil.
        if "404" in message or "not found" in message.lower():
            return
        raise RuntimeError(message[:400])


def build_trigger(start: datetime, end: datetime) -> dict:
    """Buat definisi trigger dari template repo dengan jendela baru."""
    doc = json.loads(TRIGGER_FILE.read_text(encoding="utf-8"))
    recurrence = doc["properties"]["typeProperties"]["recurrence"]
    recurrence["startTime"] = start.strftime("%Y-%m-%dT%H:%M:%SZ")
    recurrence["endTime"] = end.strftime("%Y-%m-%dT%H:%M:%SZ")
    return doc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--minutes",
        type=int,
        default=60,
        help="panjang jendela dalam menit (default: 60)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="tampilkan definisi trigger tanpa mengubah Azure",
    )
    args = parser.parse_args(argv)

    if args.minutes < 5:
        print("jendela minimal 5 menit (frekuensi trigger)", file=sys.stderr)
        return 2

    start = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    end = start + timedelta(minutes=args.minutes)
    doc = build_trigger(start, end)

    if args.dry_run:
        print(json.dumps(doc["properties"]["typeProperties"], indent=2))
        return 0

    # Trigger yang aktif tidak boleh di-update atau dihapus, jadi stop dulu.
    # Setelah itu `startTime`/`endTime` masih immutable, jadi trigger lama
    # harus dihapus dan dibuat ulang.
    arm_stop(f"triggers/{TRIGGER_NAME}/stop")
    arm_delete(f"triggers/{TRIGGER_NAME}")
    arm_put(f"triggers/{TRIGGER_NAME}", {"properties": doc["properties"]})
    arm_post(f"triggers/{TRIGGER_NAME}/start")
    print(
        f"{TRIGGER_NAME} aktif: {start:%Y-%m-%d %H:%M}Z sampai "
        f"{end:%Y-%m-%d %H:%M}Z ({args.minutes} menit)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
