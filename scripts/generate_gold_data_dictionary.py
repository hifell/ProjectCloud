"""Generate docs/gold_final_data_dictionary.md dari Parquet Gold.

Jalankan: python3 scripts/generate_gold_data_dictionary.py
Sumber kebenaran = file Parquet hasil build, bukan dokumen manual.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _gold_lib import PARQUET, ROOT  # noqa: E402

OUT = ROOT / "docs" / "gold_final_data_dictionary.md"

META = {
    "dim_period": {
        "purpose": "Dimensi periode terunified: triwulan (BI), bulan (Tapera), tahunan (BPS).",
        "grain": "satu baris per (period_type, period_key)",
        "pk": "period_key_id (surrogate deterministik) + (period_type, period_key)",
        "period": "2018Q1 .. 2026Q3 (quarter), 2020-06 .. 2026-11 (month), 2019/2023/2025/2026 (annual)",
        "notes": "period_index dihitung ulang mulai 1 per period_type (Silver mulai 8073).",
    },
    "dim_geo": {
        "purpose": "Dimensi geografi konform: level, kode, status validasi, kelayakan join.",
        "grain": "satu baris per wilayah (kode bila ada; tanpa kode memakai parent+raw name)",
        "pk": "geo_key (surrogate deterministik) - disetujui manusia (D1-f, 2026-12-07)",
        "period": "master wilayah 2026-04-30; kecamatan dari BP Tapera SUP-001",
        "notes": "NULL pada geography_code = 'tidak ada kode resmi', bukan bug. "
                 "join_eligible hanya untuk national/province/regency.",
    },
    "dim_wilayah_successor": {
        "purpose": "Metadata perubahan nama wilayah. TABEL METADATA, bukan tabel join.",
        "grain": "satu baris per (nama_baru, nama_lama)",
        "pk": "successor_key (surrogate deterministik) + (nama_baru, nama_lama)",
        "period": "bukti BPS snapshot 2026-11-05 vs master v1 (2026-04-30)",
        "notes": "Semua baris join_eligible=false. Tidak pernah dipakai sebagai kunci join.",
    },
    "gold_price_index": {
        "purpose": "Indeks harga properti primer BI (IHPR Primer) per area, tipe bangunan, triwulan, vintage.",
        "grain": "(area, building_type, period, vintage)",
        "pk": "price_index_key + (area, building_type, period, vintage)",
        "period": "2018Q1 .. 2026Q3; vintage 2025Q3 dan 2026Q3",
        "notes": "index_value adalah INDEKS (base_year 2018), bukan rupiah. "
                 "Tidak boleh diagregasi lintas area (sum/avg antar-kota dilarang).",
    },
    "gold_price_growth": {
        "purpose": "Pertumbuhan indeks SHPR (qoq & yoy) dengan penanda anomali sumber.",
        "grain": "(area, building_type, period, vintage, growth_type)",
        "pk": "price_growth_key + (area, building_type, period, vintage, growth_type)",
        "period": "sama dengan gold_price_index",
        "notes": "growth_value_pct = persen. 16 baris anomali (anomaly_flag) "
                 "is_forecasting_eligible=false. Nilai sumber tidak diubah.",
    },
    "gold_housing_backlog": {
        "purpose": "Backlog perumahan (Backlog 1 & 2) per wilayah dan tahun observasi.",
        "grain": "(geography_level, geography_name, geography_name_occurrence, backlog_type, observation_year)",
        "pk": "backlog_key + grain",
        "period": "2025, 2026 (tahunan)",
        "notes": "backlog_1 dan backlog_2 TIDAK boleh dijumlahkan. "
                 "36 baris bernilai NULL (nilai sumber hilang) - NULL bukan 0. "
                 "unit: persen dan ribu rumah tangga.",
    },
    "gold_housing_condition": {
        "purpose": "Indikator kondisi perumahan per wilayah, indikator, dan tahun.",
        "grain": "(geography_level, geography_name, indicator_code, observation_year)",
        "pk": "condition_key + grain",
        "period": "2019 (3 baris settlement_type), 2025",
        "notes": "value = persen, tidak additive. 3 baris settlement_type bukan wilayah "
                 "(geography_code NULL, join_eligible=false).",
    },
    "gold_socioeconomic": {
        "purpose": "Konteks daya beli dan status kepemilikan per wilayah dan tahun.",
        "grain": "(geography_level, geography_name, indicator_code, indicator_subcategory, observation_year)",
        "pk": "socioeconomic_key + grain",
        "period": "2026 (pengeluaran per kapita), 2023 (proporsi milik/sewa)",
        "notes": "Dua panel berbeda tahun; jangan digabung. Unit berbeda antar indikator "
                 "(ribu rupiah/orang/tahun vs persen) - wajib cek unit saat membandingkan.",
    },
    "gold_supply_project_latest": {
        "purpose": "Status TERAKHIR YANG TERCATAT per proyek Tapera (bukan stok).",
        "grain": "(perumahan, pengembang, tipe_rumah, kecamatan)",
        "pk": "supply_project_latest_key + grain",
        "period": "state_as_of 2020-06 .. 2026-11 (78 bulan)",
        "notes": "TIDAK boleh dijumlahkan menjadi stok/portofolio belum terjual. "
                 "metric_basis=latest_recorded_state_not_stock, is_stock_snapshot=false. "
                 "age_months/is_stale mengukur kedalaman data (ambang 12 bulan, PROPOSED).",
    },
    "gold_geography_exceptions": {
        "purpose": "Karantina seluruh baris Gold yang gagal dipetakan atau punya karakter khusus.",
        "grain": "satu baris per (source_table, exception_type, wilayah/label)",
        "pk": "tanpa PK (tabel audit); kunci alami = source_table + exception_type + raw_region_name",
        "period": "sesuai sumber",
        "notes": "affected_row_count = jumlah baris terdampak per kelompok. "
                 "Tabel QA/audit, bukan untuk dashboard.",
    },
}

KEY_HINTS = {
    "price_index_key", "price_growth_key", "backlog_key", "condition_key",
    "socioeconomic_key", "supply_project_latest_key", "geo_key", "successor_key",
    "period_key_id",
}


def describe(df: pd.DataFrame) -> str:
    rows = []
    for col in df.columns:
        s = df[col]
        nulls = int(s.isna().sum())
        if pd.api.types.is_bool_dtype(s):
            dtype = "boolean"
            sample = str(sorted(set(s.dropna().astype(str))))[:60]
        elif pd.api.types.is_integer_dtype(s):
            dtype = "bigint"
            sample = str(sorted(set(s.dropna().tolist()))[:4])
        elif pd.api.types.is_float_dtype(s):
            dtype = "double"
            sample = ", ".join(f"{v:.6g}" for v in s.dropna().unique()[:3])
        else:
            dtype = "string"
            vals = [str(v) for v in s.dropna().unique()[:3]]
            sample = " | ".join(vals)[:80]
        role = ""
        if col in KEY_HINTS:
            role = "PK (surrogate)"
        elif col in ("source_row_key", "state_source_row_id"):
            role = "kunci jejak audit"
        elif col in ("source_table", "source_file", "source_dataset", "source_institution",
                     "source_publication", "retrieved_at_utc", "source_institution"):
            role = "provenance"
        elif col in ("metric_class", "metric_basis", "is_stock_snapshot", "decision_status"):
            role = "metadata semantik"
        rows.append(
            f"| `{col}` | {dtype} | {nulls} | {nulls / max(len(df), 1) * 100:.1f}% | "
            f"{role} | {sample} |"
        )
    return "\n".join(rows)


def main() -> None:
    parts = [
        "# Kamus Data Gold (final)",
        "",
        "Dibuat otomatis oleh `scripts/generate_gold_data_dictionary.py` dari file Parquet Gold.",
        "Sumber kebenaran = `data/gold/parquet/*.parquet`.",
        "",
        "## Konvensi umum",
        "",
        "- Semua tabel Gold berada di `data/gold/parquet/<nama_tabel>.parquet` (Parquet, snappy).",
        "- Setiap fact membawa `source_table`, `source_file`, `source_dataset`, "
        "`source_institution`, `retrieved_at_utc`, `metric_class`, `metric_basis`, "
        "`is_stock_snapshot`.",
        "- Kolom `*_pct` = persen, `*_thousand` = ribu unit, `value`/`index_value` "
        "sesuai definisi tabel.",
        "- `NULL` pada kolom geografi berarti **tidak ada kode resmi** - bukan data hilang "
        "akibat error pipeline.",
        "- `decision_status` mencatat status keputusan kontrak tiap tabel; seluruh tabel "
        "berstatus `approved_contract_*` setelah D1, D1-f, D2, D3/D3-g, dan D4 disetujui "
        "manusia (2026-12-07).",
        "- Kunci surrogate dibuat deterministik (sha256 atas grain) sehingga build ulang "
        "menghasilkan file byte identik.",
        "",
    ]
    for name in sorted(META):
        path = PARQUET / f"{name}.parquet"
        if not path.exists():
            continue
        df = pd.read_parquet(path)
        meta = META[name]
        parts += [
            f"## `{name}`",
            "",
            f"- **Tujuan**: {meta['purpose']}",
            f"- **Grain**: {meta['grain']}",
            f"- **Primary key**: {meta['pk']}",
            f"- **Jumlah baris**: {len(df):,}".replace(",", "."),
            f"- **Periode**: {meta['period']}",
            f"- **Catatan**: {meta['notes']}",
            f"- **Lokasi**: `data/gold/parquet/{name}.parquet`",
            "",
            "| Kolom | Tipe | NULL | % NULL | Peran | Contoh nilai |",
            "|---|---|---|---|---|---|",
            describe(df),
            "",
        ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(parts), encoding="utf-8")
    print(f"tulis {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
