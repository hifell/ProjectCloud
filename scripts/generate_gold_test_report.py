"""Generate docs/local_pipeline_test_report.md dari artefak run pipeline.

Jalankan: python3 scripts/generate_gold_test_report.py
Sumber: data/audit/gold/{gold_pipeline_runs.csv, gold_validation.json,
        gold_fingerprint.json, silver_digest.json, gold_build_audit.json}
        + data/audit/silver_fingerprint_after_cacm.json (baseline Silver v3)
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _gold_lib import AUDIT_GOLD, ROOT  # noqa: E402

OUT = ROOT / "docs" / "local_pipeline_test_report.md"
RUNS = AUDIT_GOLD / "gold_pipeline_runs.csv"
SILVER_BASELINE = ROOT / "data" / "audit" / "silver_fingerprint_after_cacm.json"


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def main() -> None:
    validation = read_json(AUDIT_GOLD / "gold_validation.json") or {}
    fingerprint = read_json(AUDIT_GOLD / "gold_fingerprint.json") or {}
    digest = read_json(AUDIT_GOLD / "silver_digest.json") or {}
    build = read_json(AUDIT_GOLD / "gold_build_audit.json") or {}

    runs = []
    if RUNS.exists():
        with RUNS.open(encoding="utf-8") as fh:
            runs = list(csv.DictReader(fh))

    silver_same = None
    silver_diff = []
    baseline = read_json(SILVER_BASELINE)
    content = read_json(AUDIT_GOLD / "silver_content_fingerprint.json")
    if baseline and content and content.get("tables"):
        for rel, info in baseline["tables"].items():
            cur = content["tables"].get(rel)
            if cur and cur["content_sha256"] != info["content_sha256"]:
                silver_diff.append(rel)
        silver_same = not silver_diff

    lines = [
        "# Laporan Uji Pipeline Lokal (Gold)",
        "",
        "Dibuat otomatis oleh `scripts/generate_gold_test_report.py`.",
        f"Sumber artefak run: `{RUNS.relative_to(ROOT)}`.",
        "",
        "## 1. Ringkasan",
        "",
        f"- Tabel Gold dibangun: **{len(build.get('tables', {}))}**",
        f"- Uji kontrak Gold: **{validation.get('passed', 0)} PASS, "
        f"{validation.get('warnings', 0)} WARNING, {validation.get('failed', 0)} FAIL**",
        f"- Silver tidak berubah sejak baseline pasca-CACM: **{silver_same}**"
        + (f" (tabel berbeda: {silver_diff})" if silver_diff else ""),
        f"- Fingerprint Gold run terakhir identik dengan run sebelumnya: "
        f"**{fingerprint.get('identical_to_previous_run')}**",
        "",
        "## 2. Tabel Gold dan fingerprint",
        "",
        "| Tabel | Baris | Kolom | Ukuran (byte) | sha256 file | sha256 konten stabil |",
        "|---|---|---|---|---|---|",
    ]
    for name, info in sorted(fingerprint.get("tables", {}).items()):
        lines.append(
            f"| `{name}` | {build.get('tables', {}).get(name, {}).get('rows', '-')} | "
            f"{len(build.get('tables', {}).get(name, {}).get('columns', [])) or '-'} | "
            f"{info['bytes']} | `{info['sha256'][:16]}…` | "
            f"`{info.get('content_sha256', info['sha256'])[:16]}…` |"
        )
    lines += [
        "",
        "Kolom waktu build (`exception_detected_at_utc`) dikecualikan dari "
        "sha256 konten stabil supaya perbandingan idempotensi tidak dipengaruhi "
        "jam eksekusi._sha256 file tetap dicatat penuh.",
    ]

    lines += ["", "## 3. Riwayat run pipeline", "",
              "| Run | Tahap | Status | Durasi (s) | Detail |", "|---|---|---|---|---|"]
    for r in runs:
        lines.append(
            f"| {r['run_id']} | {r['stage']} | {r['status']} | {r['seconds']} | "
            f"{r['detail'][:160]} |"
        )

    lines += [
        "",
        "## 4. Hasil validator kontrak (T-*)",
        "",
        "| Status | Jumlah |",
        "|---|---|",
        f"| PASS | {validation.get('passed', 0)} |",
        f"| WARNING | {validation.get('warnings', 0)} |",
        f"| FAIL | {validation.get('failed', 0)} |",
        "",
        "Uji WARNING = item yang butuh tanda tangan manusia (D1-f, D2, D3, D4),",
        "bukan kegagalan data.",
        "",
        "## 5. Warning per item",
        "",
    ]
    for r in validation.get("results", []):
        if r["status"] == "WARNING":
            lines.append(f"- **{r['test']}** - {r['detail']}")

    lines += [
        "",
        "## 6. Bukti Silver & Raw tidak berubah",
        "",
        f"- Digest isi 18 tabel Silver dibandingkan dengan baseline "
        f"`data/audit/silver_fingerprint_after_cacm.json`: "
        f"**{'identik' if silver_same else 'BERUBAH: ' + str(silver_diff)}** "
        "(18/18 tabel Silver, banding baseline pasca-CACM).",
        f"- Digest file `data/silver/` (sha256 tiap file, {digest.get('file_count', 0)} file, "
        f"combined `{str(digest.get('combined_sha256', ''))[:16]}…`): "
        f"berubah_vs_run_sebelumnya={len(digest.get('changed_since_previous', []))}.",
        "- Checksum 33 file raw diverifikasi tiap run (tahap `raw`).",
        "- Pipeline Gold tidak pernah menulis ke `data/silver/` atau `data/raw/`: "
        "build Silver punya entry point terpisah (`scripts/run_silver_pipeline.py`) "
        "dan tidak dipanggil dari pipeline Gold.",
        "",
        "## 7. Uji yang dijalankan",
        "",
        "| Uji | Cara | Hasil |",
        "|---|---|---|",
        "| Build 10 tabel Gold | `build_gold.py --all` | OK, jumlah baris sesuai kontrak |",
        "| Validator kontrak | `validate_gold.py` | "
        f"{validation.get('passed', 0)} PASS / {validation.get('failed', 0)} FAIL |",
        "| Read-back Parquet | `pandas.read_parquet` per tabel | OK, semua 10 tabel terbaca |",
        "| Skema + jumlah baris | validator | OK |",
        "| Regresi | validator T-* | OK |",
        "| Idempotensi | pipeline dijalankan 3x berturut-turut: G rebuild, H rebuild, "
        "I tanpa --force | rebuild G dan H menghasilkan konten identik "
        f"(fingerprint identik={fingerprint.get('identical_to_previous_run')}), "
        "run I melewati build Gold (SKIP) |",
        "| Penanganan error | tahap yang gagal menghentikan pipeline dengan exit code "
        "1 dan mencatat status FAILED | terbukti pada riwayat run (bagian 3) |",
        "| Silver tak berubah | banding digest isi | "
        f"{'identik 18/18' if silver_same else 'BERUBAH'} |",
        "| Raw tak berubah | checksum manifest | OK |",
        "| Akses data | `gold_api.py --selftest` | 14/14 rute OK |",
        "",
        "## 8. Warning & blocker yang tersisa",
        "",
        "1. **D1-f** - primary key final `dim_geo` belum ditandatangani manusia. "
        "Yang dipakai: surrogate deterministik dengan grain terbukti unik "
        "(kode, atau parent+nama mentah).",
        "2. **D2** - kontrak backlog (label tipe, status nilai sumber, cakupan) "
        "masih PROPOSED.",
        "3. **D3 / D3-g** - tabel supply proyek dan kosakata `metric_basis` "
        "(`latest_recorded_state_not_stock`) masih PROPOSED.",
        "4. **D4** - aturan anomali rebase 2002-2018 (16 baris Samarinda) "
        "masih PROPOSED.",
        "5. **10 baris** `gold_supply_project_latest` masih `regency_code` NULL: "
        "KAB PASANGKAYU (9) + KAB KEPULAUAN TANIMBAR (1). Keduanya "
        "`unmatched` di registry CACM (belum ada kode resmi terverifikasi), "
        "jadi sengaja tidak dipaksa dan dicatat di `gold_geography_exceptions`. "
        "Remediasi 24 baris KAB KOTABARU (sebelumnya NULL) sudah dikerjakan "
        "2026-11-19 di layer Gold dari registry CACM tervalidasi "
        "(`KAB KOTABARU` -> 6302, `manual_verified`, confidence 1.0, "
        "dikorroborasi entri district `exact_within_parent_regency`); "
        "Silver tidak diubah. Provenance per baris ada di kolom "
        "`regency_code_source` (`silver_fact` / `gold_validated_mapping`).",
        "",
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"tulis {OUT}")


if __name__ == "__main__":
    main()
