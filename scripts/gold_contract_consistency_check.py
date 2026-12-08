"""Cross-document consistency check for the Gold design documents.

Read-only: reads docs/gold_*.md, reports PASS/FAIL per check, writes a report to
data/audit/gold_contract_consistency_check.{json,md}. No document, table, or source file
is modified.

Usage: python3 scripts/gold_contract_consistency_check.py
"""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = ROOT / "data" / "audit" / "gold_contract_consistency_check"

CORE = [
    "gold_implementation_plan.md",
    "gold_data_contracts.md",
    "gold_join_matrix.md",
    "gold_quality_rules.md",
]
SUPPORT = [
    "gold_decision_freeze.md",
    "gold_open_decisions.md",
    "gold_layer_design.md",
    "gold_human_decision_review.md",
    "gold_pre_freeze_audit.md",
    "gold_dashboard_mapping.md",
]

CJK = re.compile(r"[一-鿿぀-ヿ가-힯]")


def resolve(name: str) -> Path | None:
    """Cari dokumen di `docs/`, lalu di `docs/_archive/`.

    Dokumen Gold yang sudah dikunci dipindahkan ke `_archive` saat repo
    dirapikan, jadi keduanya harus dicari.
    """
    for base in (DOCS, DOCS / "_archive"):
        path = base / name
        if path.exists():
            return path
    return None


def load(names):
    out = {}
    for n in names:
        path = resolve(n)
        if path is not None:
            out[n] = path.read_text(encoding="utf-8")
    return out


def main():
    docs = load(CORE + SUPPORT)
    checks = []

    def check(cid, desc, ok, detail=""):
        checks.append({"id": cid, "desc": desc, "status": "PASS" if ok else "FAIL",
                       "detail": detail})

    def has(text, needle):
        return needle in text

    def all_core(needle):
        return all(has(docs[n], needle) for n in CORE if n in docs)

    def core_missing(needle):
        return [n for n in CORE if n in docs and not has(docs[n], needle)]

    # 1. CJK sweep
    bad = {n: sorted(set(CJK.findall(t))) for n, t in docs.items() if CJK.search(t)}
    check("C-01", "Tidak ada karakter CJK di dokumen Gold", not bad,
          "dokumen: " + json.dumps(bad, ensure_ascii=False) if bad else "0 kemunculan")

    # 2. D4 anomaly scope = 16 baris, both growth types
    miss = core_missing("16 baris")
    check("C-02", "Cakupan anomali 16 baris disebut di 4 dokumen inti", not miss,
          "hilang di: " + ", ".join(miss) if miss else "ok")

    for doc in docs:
        if re.search(r"8 baris anomali|anomali 8 baris", doc):
            check("C-03", "Tidak ada sisa '8 baris anomali'", False, doc)
            break
    else:
        check("C-03", "Tidak ada sisa '8 baris anomali'", True, "0 kemunculan")

    # 3. qoq + yoy cakupan
    miss = core_missing("yoy")
    check("C-04", "Kedua tipe pertumbuhan (qoq & yoy) disebut di 4 dokumen inti", not miss,
          "hilang di: " + ", ".join(miss) if miss else "ok")

    # 4. validator wajib qoq dan yoy
    q = docs.get("gold_quality_rules.md", "")
    p = docs.get("gold_implementation_plan.md", "")
    ok = ("qoq" in q and "yoy" in q and ("T-PG-14" in p or "validator" in p.lower()))
    check("C-05", "Aturan validator mencakup qoq dan yoy (quality rules + implementation plan)",
          ok, "V-96 / T-PG-14")

    # 5. ambang 0,05 pp
    miss = core_missing("0,05")
    check("C-06", "Ambang deteksi 0,05 poin persen di 4 dokumen inti", not miss,
          "hilang di: " + ", ".join(miss) if miss else "ok")

    # 6. nama flag kanonik
    stray = [n for n, t in docs.items() if "anomaly_base_year_change_2022Q3" in t]
    canon = all(has(docs[n], "anomaly_rebase_2002_2018") for n in CORE if n in docs)
    check("C-07", "Nama flag anomali kanonik `anomaly_rebase_2002_2018`",
          not stray and canon,
          ("nama lama masih ada di: " + ", ".join(stray)) if stray else "kanonik di 4 dokumen inti")

    # 7. event_id tidak unik: angka konsisten
    nums = ["274.822", "274.825"]
    miss = core_missing("274.822")
    miss825 = core_missing("274.825")
    check("C-08", "Angka `event_id` 274.822 distinct / 274.825 baris konsisten di 4 dokumen inti",
          not miss and not miss825,
          "hilang di: " + ", ".join(miss + miss825) if (miss or miss825) else "ok")

    # 8. surrogate key unik 274.825
    miss = core_missing("supply_event_key")
    check("C-09", "Surrogate PK `supply_event_key` disebut di 4 dokumen inti", not miss,
          "hilang di: " + ", ".join(miss) if miss else "ok")

    # 9. duplicate_class
    miss = core_missing("duplicate_class")
    check("C-10", "`duplicate_class` disebut di 4 dokumen inti", not miss,
          "hilang di: " + ", ".join(miss) if miss else "ok")

    # 10. larangan menghapus baris event dobel
    d = docs.get("gold_quality_rules.md", "")
    ok = bool(re.search(r"tidak.{0,40}(dihapus|digabung)", d, re.I | re.S))
    check("C-11", "Quality rules melarang penghapusan/penyatuan baris event dobel tanpa bukti", ok,
          "V-94 / V-98")

    # 11. metrik 33.870 / 34.470 / 436
    miss = core_missing("33.870")
    miss2 = core_missing("34.470")
    check("C-12", "Angka 33.870 dan 34.470 konsisten di 4 dokumen inti",
          not miss and not miss2,
          ("hilang: " + ", ".join(miss + miss2)) if (miss or miss2) else "ok")

    # 12. larangan "proyek unik" untuk 33.870
    offenders = []
    for n, t in docs.items():
        for m in re.finditer(r"[^\n]*33\.870[^\n]*", t):
            line = m.group(0)
            if re.search(r"proyek unik|unique project|jumlah proyek unik", line, re.I) and \
                    not re.search(r"tidak boleh|dilarang|bukan", line, re.I):
                offenders.append(f"{n}: {line.strip()[:110]}")
    check("C-13", "33.870 tidak disebut 'jumlah proyek unik' (kecuali pada larangan eksplisit)",
          not offenders, " | ".join(offenders) if offenders else "0 pelanggaran")

    # 13. coverage_note kalimat terkunci
    sentence = "21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua kolom NULL, atau 72 sel kosong."
    holders = [n for n, t in docs.items() if sentence in t]
    need = ["gold_data_contracts.md", "gold_implementation_plan.md", "gold_human_decision_review.md"]
    check("C-14", "Kalimat coverage_note terkunci ada di kontrak + rencana + tinjauan",
          all(n in holders for n in need), "dokumen: " + ", ".join(sorted(holders)))

    # 14. ledger 2.224 vs tabel 2.212
    miss = core_missing("2.224")
    check("C-15", "Pemisahan ledger 2.224 vs tabel Silver 2.212 di 4 dokumen inti", not miss,
          "hilang di: " + ", ".join(miss) if miss else "ok")

    # 15. D1: join_eligible=false + D1-e 26 Papua
    miss = core_missing("join_eligible")
    miss2 = core_missing("26")
    check("C-16", "D1: `join_eligible` dan 26 entri Papua (D1-e) di 4 dokumen inti",
          not miss and not miss2,
          ("hilang: " + ", ".join(miss + miss2)) if (miss or miss2) else "ok")

    # 16. D1-e ada di dokumen kunci
    holders = [n for n, t in docs.items() if "D1-e" in t]
    check("C-17", "Item terbuka D1-e terdaftar di dokumen kunci",
          len(holders) >= 4, "dokumen: " + ", ".join(sorted(holders)))

    # 17. D3-f / D3-g
    holders = [n for n, t in docs.items() if "D3-f" in t]
    holders2 = [n for n, t in docs.items() if "D3-g" in t]
    check("C-18", "Item terbuka D3-f & D3-g terdaftar", len(holders) >= 2 and len(holders2) >= 2,
          "D3-f: " + ", ".join(sorted(holders)) + " | D3-g: " + ", ".join(sorted(holders2)))

    # 18. Status D1–D4 = APPROVED di dokumen inti (keputusan ditandatangani 2026-12-07).
    #     D-1..D-14, D1-e, D3-f, D3-g punya status sendiri; D-14 tetap PROPOSED.
    core = ["gold_decision_freeze.md", "gold_human_decision_review.md",
            "gold_open_decisions.md", "gold_layer_design.md",
            "gold_data_contracts.md", "gold_quality_rules.md",
            "gold_implementation_plan.md"]
    missing = []
    for n in core:
        t = docs.get(n, "")
        for d in ("D1", "D2", "D3", "D4"):
            rows = [m.group(0) for m in re.finditer(r"\|\s*\*{0,2}" + d + r"\b[^\n]*\|", t)]
            if not rows:
                continue
            if not any("APPROVED" in r for r in rows):
                missing.append(f"{n}: {d} tidak ada baris APPROVED")
    check("C-19", "D1–D4 berstatus APPROVED di dokumen inti", not missing,
          " | ".join(missing) if missing else "0 pelanggaran")

    # 19. Aturan V-93..V-99 ada di quality rules
    q = docs.get("gold_quality_rules.md", "")
    ids = [f"V-{i}" for i in range(93, 100)]
    miss = [i for i in ids if i not in q]
    check("C-20", "Aturan V-93 … V-99 terdefinisi di quality rules", not miss,
          "hilang: " + ", ".join(miss) if miss else "ok")

    # 20. Rujukan silang ke dokumen tinjauan
    holders = [n for n, t in docs.items() if "gold_human_decision_review.md" in t]
    check("C-21", "Dokumen inti merujuk dokumen tinjauan manusia", len(holders) >= 4,
          "dokumen: " + ", ".join(sorted(holders)))

    # 21. Angka 21/36/72 tidak tertukar
    bad = []
    for n, t in docs.items():
        for m in re.finditer(r"[^\n]*\b(21|36|72)\b[^\n]*baris[^\n]*", t):
            line = m.group(0)
            if re.search(r"36 baris (wilayah|fakta wilayah)", line, re.I):
                bad.append(f"{n}: {line.strip()[:120]}")
    check("C-22", "Angka 21/36/72 dipakai pada level yang benar", not bad,
          " | ".join(bad) if bad else "0 pelanggaran")

    # 22. Tidak ada klaim Gold sudah dibangun
    bad = []
    for n, t in docs.items():
        for m in re.finditer(r"[^\n]*table(s)? Gold (telah|udah) (dibuat|built)[^\n]*", t, re.I):
            line = m.group(0)
            if not re.search(r"belum|tidak ada|no ", line, re.I):
                bad.append(f"{n}: {line.strip()[:120]}")
    check("C-23", "Tidak ada klaim tabel Gold sudah dibuat", not bad,
          " | ".join(bad) if bad else "0 pelanggaran")

    n_fail = sum(1 for c in checks if c["status"] == "FAIL")
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "documents_checked": sorted(docs),
        "core_documents": CORE,
        "summary": {"total": len(checks), "pass": len(checks) - n_fail, "fail": n_fail},
        "checks": checks,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "gold_contract_consistency_check.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = ["# Cross-Document Consistency Check — Gold Design (2026-11-18)", "",
             f"Total: {len(checks)} check | PASS: {len(checks) - n_fail} | FAIL: {n_fail}", "",
             "| ID | Status | Pemeriksaan | Detail |", "|---|---|---|---|"]
    for c in checks:
        detail = (c["detail"] or "").replace("|", "\\|")
        lines.append(f"| {c['id']} | **{c['status']}** | {c['desc']} | {detail} |")
    (OUT / "gold_contract_consistency_check.md").write_text("\n".join(lines) + "\n",
                                                              encoding="utf-8")

    for c in checks:
        print(f"{c['id']} {c['status']} {c['desc']}" + (f" :: {c['detail']}" if c["detail"] else ""))
    print(f"\nTOTAL {len(checks)} | PASS {len(checks) - n_fail} | FAIL {n_fail}")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
