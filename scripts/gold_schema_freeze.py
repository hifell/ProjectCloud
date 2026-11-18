"""Inventaris skema Silver v3 untuk desain & rencana Gold (read-only).

Menulis: data/audit/gold_design/silver_schema_freeze.json
        data/audit/gold_design/silver_schema_freeze.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _silver_lib import SILVER, now_utc, spark_session  # noqa: E402

TABLES = [
    "bank_indonesia/fact_price_index",
    "bank_indonesia/fact_price_growth",
    "bps/fact_housing_backlog",
    "bps/fact_housing_condition",
    "bps/fact_socioeconomic",
    "bp_tapera/fact_supply_event",
    "bp_tapera/fact_supply_project_latest",
    "bp_tapera/fact_supply_province_latest_state",
    "bp_tapera/fact_supply_regency_latest_state",
    "bp_tapera/fact_supply_developer_latest_state",
    "bp_tapera/fact_supply_province_monthly_events",
    "bp_tapera/fact_supply_type_monthly_events",
    "dimensions/dim_geography",
    "dimensions/dim_province",
    "dimensions/dim_regency",
    "dimensions/dim_district",
    "dimensions/dim_period",
    "dimensions/dim_property_type",
]

CATEGORICAL = [
    "geography_level", "geography_match_status", "qc_flag", "backlog_type",
    "indicator_code", "indicator_subcategory", "unit", "frequency",
    "building_type", "growth_type", "index_type", "level", "area",
    "metric_class", "metric_basis", "data_nature", "is_stock_snapshot",
    "state_year", "tipe_rumah", "duplicate_grain_flag", "geography_mapping_status",
    "validation_status", "reference_year", "period_type", "source_institution",
    "settlement_type", "project_status", "subsidy_status", "kawasan",
]


def main() -> None:
    out = {"generated_at_utc": now_utc(), "silver_root": str(SILVER), "tables": {}}
    spark = spark_session("gold-schema-freeze")
    try:
        for rel in TABLES:
            df = spark.read.format("delta").load(str(SILVER / rel))
            cols = [
                {"name": f.name, "type": f.dataType.simpleString(),
                 "nullable": f.nullable}
                for f in df.schema.fields
            ]
            pdf = df.toPandas()
            info = {"rows": int(len(pdf)), "columns": cols, "null_counts": {}}
            for c in pdf.columns:
                n_null = int(pdf[c].isna().sum())
                if n_null:
                    info["null_counts"][c] = n_null
            cat = {}
            for c in pdf.columns:
                if c in CATEGORICAL:
                    vals = pdf[c].astype(str).value_counts().head(8)
                    cat[c] = {k: int(v) for k, v in vals.items()}
            info["categorical_top"] = cat
            out["tables"][rel] = info
            print(f"{rel}: {info['rows']} baris, {len(cols)} kolom")
    finally:
        spark.stop()

    dest = Path("data/audit/gold_design")
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "silver_schema_freeze.json").write_text(
        json.dumps(out, indent=2, default=str), encoding="utf-8"
    )

    md = ["# Skema Silver v3 - Inventaris untuk Desain Gold", "",
          f"- Dibuat: {out['generated_at_utc']}", "- Sumber: Delta Silver (read-only)", ""]
    for rel, info in out["tables"].items():
        md += [f"## `{rel}` — {info['rows']} baris, {len(info['columns'])} kolom", "",
               "| Kolom | Tipe | Nullable |", "|---|---|---|"]
        for c in info["columns"]:
            md.append(f"| `{c['name']}` | {c['type']} | {c['nullable']} |")
        if info["null_counts"]:
            md += ["", "Nilai NULL:", ""]
            for k, v in info["null_counts"].items():
                md.append(f"- `{k}`: {v}")
        if info["categorical_top"]:
            md += ["", "Nilai kategori (teratas):", ""]
            for k, v in info["categorical_top"].items():
                md.append(f"- `{k}`: {v}")
        md.append("")
    (dest / "silver_schema_freeze.md").write_text("\n".join(md), encoding="utf-8")
    print("tulis data/audit/gold_design/silver_schema_freeze.{json,md}")


if __name__ == "__main__":
    main()
