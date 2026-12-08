"""Buat skrip SQL untuk external table Synapse SQL di atas tabel Gold Parquet.

Skema kolom diambil langsung dari file Parquet lokal (pyarrow), lalu
diterjemahkan ke tipe T-SQL:

  string  -> VARCHAR(8000)      (Synapse serverless punya batas 8000,
                                  bukan 4000 seperti SQL Server)
  int64   -> BIGINT
  double  -> FLOAT
  bool    -> BIT
  date32  -> DATE
  timestamp -> DATETIME2

Lokasi tabel dibuat sebagai `abfss://<container>@<account>.dfs.core.windows.net/...`
supaya serverless SQL pool membacanya langsung dari ADLS Gen2 tanpa perlu
menyalin data.

Usage:
  python3 scripts/build_synapse_sql.py
  python3 scripts/build_synapse_sql.py --tables gold_price_index dim_period
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

ACCOUNT = "stgprojectcloud"
GOLD_CONTAINER = "gold"
GOLD_PREFIX = "parquet"
SQL_DB = "ihmi_sql"
DATA_SOURCE = "ds_projectcloud"
FILE_FORMAT = "ff_parquet"

# Tabel Gold yangquery paling sering dipakai + dimensi pendukung.
DEFAULT_TABLES = [
    "gold_price_index",
    "gold_price_growth",
    "dim_period",
    "dim_geo",
    "gold_supply_project_latest",
    "gold_housing_backlog",
    "gold_housing_condition",
    "gold_socioeconomic",
]

SQL_TYPES = {
    "string": "VARCHAR(8000)",
    "large_string": "VARCHAR(8000)",
    "int8": "TINYINT",
    "int16": "SMALLINT",
    "int32": "INT",
    "int64": "BIGINT",
    "uint8": "TINYINT",
    "uint16": "SMALLINT",
    "uint32": "INT",
    "uint64": "BIGINT",
    "float": "REAL",
    "float32": "REAL",
    "double": "FLOAT",
    "float64": "FLOAT",
    "bool": "BIT",
    "boolean": "BIT",
    "date32[day]": "DATE",
    "date": "DATE",
    "timestamp[us]": "DATETIME2",
    "timestamp[ns]": "DATETIME2",
    "timestamp[ms]": "DATETIME2",
    "timestamp[us, tz=UTC]": "DATETIME2",
    "decimal128(38, 10)": "DECIMAL(38, 10)",
    "null": "VARCHAR(8000)",
}


def sql_type(arrow_type: str) -> str:
    """Terjemahkan tipe pyarrow ke tipe T-SQL."""
    if arrow_type in SQL_TYPES:
        return SQL_TYPES[arrow_type]
    # tipe desimal dengan presisi lain
    if arrow_type.startswith("decimal128"):
        inner = arrow_type[len("decimal128(") : -1]
        return f"DECIMAL({inner})"
    # list / struct tidak dipakai di Gold - fallback aman
    return "VARCHAR(8000)"


def table_sql(name: str, parquet_path: Path) -> str:
    import pyarrow.parquet as pq

    schema = pq.ParquetFile(str(parquet_path)).schema_arrow
    cols = []
    for field in schema:
        cols.append(f"    [{field.name}] {sql_type(str(field.type))} NULL")
    body = ",\n".join(cols)
    # LOCATION relatif terhadap data source. Serverless SQL menolak path
    # absolut - `Provided URL format is incorrect`.
    location = f"{GOLD_PREFIX}/{name}.parquet"
    # `DATA_SOURCE` ditulis tanpa kutip (nilai literal, bukan identifier)
    # dan `FILE_FORMAT` harus menunjuk ke external file format yang sudah
    # dibuat, bukan keyword PARQUET.
    return (
        f"-- external table untuk {name}\n"
        f"DROP EXTERNAL TABLE dbo.{name};\n"
        f"CREATE EXTERNAL TABLE dbo.{name} (\n{body}\n)\n"
        f"WITH (\n"
        f"    LOCATION = '{location}',\n"
        f"    DATA_SOURCE = {DATA_SOURCE},\n"
        f"    FILE_FORMAT = {FILE_FORMAT}\n"
        f");\n"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tables", nargs="*", default=DEFAULT_TABLES)
    ap.add_argument("--out", default=str(ROOT / "sql" / "synapse_external_tables.sql"))
    ap.add_argument("--json-out", default=str(ROOT / "sql" / "synapse_external_tables.json"))
    args = ap.parse_args()

    gold_dir = ROOT / "data" / "gold" / GOLD_PREFIX
    parts = [
        "-- External table Synapse SQL (serverless) di atas tabel Gold Parquet.\n"
        "-- Dibuat oleh scripts/build_synapse_sql.py - jangan diedit manual.\n"
        "-- Dijalankan lewat scripts/synapse_sql_query.py.\n"
        f"USE {SQL_DB};\n"
        "-- Data source dan file format memakai managed identity workspace.\n"
        "-- DROP di depan CREATE tidak memakai `IF EXISTS` - serverless SQL\n"
        "-- tidak mendukung syntax itu (SQL Server 2022+ saja).\n"
        "DROP EXTERNAL FILE FORMAT ff_parquet;\n"
        "CREATE EXTERNAL FILE FORMAT ff_parquet WITH (FORMAT_TYPE = PARQUET);\n"
        "DROP EXTERNAL DATA SOURCE ds_projectcloud;\n"
        "CREATE EXTERNAL DATA SOURCE ds_projectcloud "
        f"WITH (LOCATION = 'abfss://{GOLD_CONTAINER}@{ACCOUNT}.dfs.core.windows.net/');\n"
    ]
    created = []
    for name in args.tables:
        parquet_path = gold_dir / f"{name}.parquet"
        if not parquet_path.exists():
            print(f"  lewati {name} - file parquet tidak ada")
            continue
        parts.append(table_sql(name, parquet_path))
        created.append(name)
        print(f"  dibuat: {name}")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")
    print("ditulis:", out)

    json_out = Path(args.json_out)
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(
        json.dumps(
            {
                "database": SQL_DB,
                "data_source": DATA_SOURCE,
                "file_format": FILE_FORMAT,
                "account": ACCOUNT,
                "container": GOLD_CONTAINER,
                "prefix": GOLD_PREFIX,
                "tables": created,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print("ditulis:", json_out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
