"""Perbandingan pasca-rebuild remediasi geografi CACM.

Membandingkan fingerprint sebelum/sesudah (18 tabel Silver), checksum file fact
table, dan isi dim_district/dim_geography/mapping.

Jalankan: python3 scripts/verify_geography_cacm.py
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

import pandas as pd

ROOT = pathlib.Path(".")
AUDIT = ROOT / "data" / "audit"
DIMS = ROOT / "data" / "silver" / "dimensions"
BK = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None

before_fp = json.loads((AUDIT / "silver_fingerprint_before_cacm.json").read_text())
after_fp = json.loads((AUDIT / "silver_fingerprint_after_cacm.json").read_text())

print("=== 1. FINGERPRINT SELURUH TABEL SILVER (sebelum -> sesudah) ===")
changed, same = [], []
for rel, b in before_fp["tables"].items():
    a = after_fp["tables"].get(rel)
    if a is None:
        changed.append((rel, "HILANG"))
        continue
    if a["content_sha256"] == b["content_sha256"] and a["rows"] == b["rows"]:
        same.append(rel)
    else:
        changed.append((rel, f"{b['rows']}->{a['rows']} baris, hash {b['content_sha256'][:12]}->{a['content_sha256'][:12]}"))
for rel, note in changed:
    print(f"  BERUBAH  {rel}: {note}")
print(f"  TIDAK BERUBAH: {len(same)} tabel")

print("\n=== 2. CHECKSUM FILE FACT TABLE (parquet + delta log) ===")
before_files = json.loads((AUDIT / "fact_table_checksums_before_cacm.json").read_text())
root = ROOT / "data" / "silver"
after_files = {}
for p in sorted(root.rglob("*")):
    if not p.is_file():
        continue
    rel = str(p.relative_to(root))
    if rel.startswith("dimensions/"):
        continue
    after_files[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
added = sorted(set(after_files) - set(before_files))
removed = sorted(set(before_files) - set(after_files))
modified = sorted(k for k in set(before_files) & set(after_files) if before_files[k] != after_files[k])
print(f"  file fact sebelum={len(before_files)} sesudah={len(after_files)}")
print(f"  ditambah={added} dihapus={removed} berubah_isi={modified}")
print(f"  VERDICT: {'IDENTIK' if not (added or removed or modified) else 'ADA PERUBAHAN'}")

print("\n=== 3. DIMENSI ===")
for name in ("dim_province.csv", "dim_regency.csv", "dim_district.csv", "dim_geography.csv",
             "mapping_tapera_geography.csv"):
    p = DIMS / name
    if BK:
        old = BK / name
        same_file = old.exists() and old.read_bytes() == p.read_bytes()
        print(f"  {name:32s} identik_dengan_backup={same_file}")
    else:
        print(f"  {name:32s} baris={len(pd.read_csv(p, dtype=str))}")

print("\n=== 4. RINGKASAN PERUBAHAN DIM_DISTRICT ===")
if BK:
    b = pd.read_csv(BK / "dim_district.csv", dtype=str)
    a = pd.read_csv(DIMS / "dim_district.csv", dtype=str)
    k = ["district_name", "regency_name_tapera", "province_name_tapera"]
    m = b.merge(a, on=k, how="outer", suffixes=("_b", "_a"), indicator=True)
    print(f"  baris sebelum/sesudah: {len(b)}/{len(a)}  merge={dict(m['_merge'].value_counts())}")
    print(f"  parent_code berubah   : {(m.regency_code_b.fillna('~') != m.regency_code_a.fillna('~')).sum()}")
    print(f"  NULL -> terpetakan    : {((m.regency_code_b.isna()) & (m.regency_code_a.notna())).sum()}")
    print(f"  terpetakan -> NULL    : {((m.regency_code_b.notna()) & (m.regency_code_a.isna())).sum()}")
    print(f"  province_code NULL    : {m.province_code_b.isna().sum()} -> {m.province_code_a.isna().sum()}")
