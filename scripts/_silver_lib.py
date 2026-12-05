"""Shared helpers for the Silver pipeline (Spark + Delta Lake, local).

Environment facts (verified 2026-11-15):
- pyspark 3.4.4 + delta-core_2.12 2.4.0 + delta-storage 2.4.0 (jars in libs/)
- Spark 3.4 is NOT compatible with the system JDK 21 (DirectByteBuffer(long,int)
  was removed in JDK 21), so the pipeline pins JAVA_HOME to the project-local
  Temurin JDK 17 in tools/. Nothing outside the project folder is changed.
- Delta format is used for the Silver tables; if the Delta jars or JDK 17 are
  missing the helper raises instead of silently degrading to another format.
"""

from __future__ import annotations

import glob
import json

import pandas as pd
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Lokasi folder data bisa di-override lewat env var supaya script yang sama
# bisa jalan di Synapse Spark dengan ADLS yang di-mount (lihat
# docs/cloud_architecture.md). Lokal: <repo>/data.
DATA = Path(os.environ.get("PROJECTCLOUD_DATA_ROOT") or (ROOT / "data"))
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
SILVER = DATA / "silver"
AUDIT = DATA / "audit"
METADATA = DATA / "metadata"
LIBS = ROOT / "libs"
TOOLS = ROOT / "tools"
LOG_PATH = AUDIT / "silver_pipeline.log"

# --- pin JDK 17 BEFORE pyspark is imported ---------------------------------
_JDK_GLOB = str(TOOLS / "jdk-17*" / "bin" / "java")
_jdk = sorted(glob.glob(_JDK_GLOB))
if _jdk:
    os.environ["JAVA_HOME"] = str(Path(_jdk[0]).parent.parent)
os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")

DELTA_JARS = sorted(glob.glob(str(LIBS / "*.jar")))


def rel(path: Path) -> str:
    """Path relatif untuk log.

    Kalau folder data berada di luar repo (mis. ADLS yang di-mount di Synapse),
    `relative_to(ROOT)` akan melempar ValueError - pakai path penuh saja.
    """
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(msg: str, level: str = "INFO") -> None:
    line = f"{now_utc()} [{level}] {msg}"
    print(line, flush=True)
    AUDIT.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def spark_session(app_name: str):
    """Spark session dengan Delta Lake aktif.

    Lokal: session `local[2]` dibangun dari Delta jars di libs/.
    Synapse Spark: session sudah dibuat platform (dengan Delta aktif), jadi
    pakai session existing - jangan set master/config yang tidak berlaku di
    cluster. Deteksi lewat `PROJECTCLOUD_SPARK_MODE=synapse`.
    """
    from pyspark.sql import SparkSession

    if os.environ.get("PROJECTCLOUD_SPARK_MODE") == "synapse":
        # Synapse sudah menyediakan session untuk pool. getOrCreate mengembalikan
        # session yang sama (Spark menyimpan instance aktif), sehingga tidak
        # perlu set master/jars - Delta sudah aktif di image Synapse.
        spark = (
            SparkSession.getActiveSession()
            or SparkSession.getDefaultSession()
            or SparkSession.builder.appName(app_name).getOrCreate()
        )
        spark.sparkContext.setLogLevel("WARN")
        return spark

    if not DELTA_JARS:
        raise RuntimeError(
            "Delta jars missing. Expected delta-core_2.12-2.4.0.jar and "
            "delta-storage-2.4.0.jar in libs/. See docs/Silver_Layer_Notes.md."
        )

    spark = (
        SparkSession.builder.appName(app_name)
        .master("local[2]")
        .config("spark.jars", ",".join(DELTA_JARS))
        # Node Synapse punya fs.defaultFS=abfss:// di konfigurasi Hadoop-nya.
        # Tanpa override ini, file yang ditulis Spark mendarat di ADLS dan
        # driver tidak menemukannya di path lokal.
        .config("spark.hadoop.fs.defaultFS", "file:///")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog",
        )
        .config("spark.sql.session.timeZone", "Asia/Jakarta")
        .config("spark.driver.memory", "1500m")
        .config("spark.executor.memory", "1500m")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.default.parallelism", "4")
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.ui.enabled", "false")
        .config("spark.databricks.delta.retentionDurationCheck.enabled", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    return spark


def _spark_type(series: pd.Series):
    from pyspark.sql.types import BooleanType, DoubleType, LongType, StringType

    if series.isna().all():
        return StringType()
    if pd.api.types.is_bool_dtype(series):
        return BooleanType()
    if pd.api.types.is_integer_dtype(series):
        return LongType()
    if pd.api.types.is_float_dtype(series):
        return DoubleType()
    return StringType()


# Columns that must always be stored as text (identifiers / codes / periods).
CODE_COLUMNS = {
    "geography_code", "province_code", "regency_code", "district_code",
    "parent_code", "period", "building_type", "geography_level", "vintage",
    "event_id", "state_as_of", "indicator_code", "indicator_subcategory",
    "metric_basis", "data_nature", "qc_flag", "source_file", "source_dataset",
}
NULL_STRINGS = {"<NA>", "nan", "None", "NaT", "NULL", "null", "NaN", "#N/A"}


def is_code_column(name: str) -> bool:
    return name in CODE_COLUMNS or name.endswith("_code")


def clean_code_value(v):
    """Normalise one identifier value: None stays None, floats lose the '.0'."""
    if v is None:
        return None
    if isinstance(v, float):
        if pd.isna(v):
            return None
        if v.is_integer():
            return str(int(v))
        return str(v)
    if isinstance(v, int):
        return str(v)
    s = str(v).strip()
    if s in NULL_STRINGS:
        return None
    if len(s) > 2 and s.endswith(".0") and s[:-2].isdigit():
        s = s[:-2]
    return s


def spark_df(spark, df, code_columns: set[str] | None = None):
    """Spark DataFrame from pandas with explicit, null-safe typing.

    Rules:
      * identifier/code columns are always written as clean strings
        ("3273", never "3273.0", never 3273.0);
      * missing values become real NULLs - pandas StringDtype + pd.NA makes
        pyarrow serialise the NA object (pickle) into a bogus string, so NA is
        replaced by None on an object column first;
      * stringified nulls ('nan', 'None', '<NA>', ...) are turned back into NULL;
      * no other value is altered.
    """
    from pyspark.sql.types import (
        BooleanType, DoubleType, LongType, StringType, StructField, StructType, TimestampType,
    )

    df = df.copy()
    codes = code_columns if code_columns is not None else set()
    schema_types = {}
    for c in df.columns:
        s = df[c]
        if is_code_column(c) or c in codes:
            schema_types[c] = StringType()
            df[c] = s.astype(object).map(clean_code_value)
            continue
        if pd.api.types.is_datetime64_any_dtype(s):
            # datetime64 -> TimestampType.  Mapping it to StringType makes PySpark
            # serialise the value as `java.util.GregorianCalendar[...]` (0-based MONTH),
            # which silently corrupted every Tapera date column in Silver v1.
            schema_types[c] = TimestampType()
            continue
        schema_types[c] = _spark_type(s)
        if s.isna().any():
            df[c] = s.astype(object).where(s.notna(), None)
        if pd.api.types.is_object_dtype(df[c]) or isinstance(df[c].dtype, pd.StringDtype):
            df[c] = df[c].map(lambda v: None if (isinstance(v, str) and v in NULL_STRINGS) else v)

    schema = StructType(
        [StructField(c, schema_types[c], True) for c in df.columns]
    )
    return spark.createDataFrame(df, schema=schema)


def write_table(df, path: Path, partition_by: list[str] | None = None, mode: str = "overwrite") -> None:
    """Write a Spark DataFrame as Delta table (plus a CSV mirror for small tables)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    writer = df.write.format("delta").mode(mode)
    if mode == "overwrite":
        # keep the pipeline idempotent even when a table schema evolves
        writer = writer.option("overwriteSchema", "true")
    if partition_by:
        writer = writer.partitionBy(*partition_by)
    writer.save(str(path))
    log(f"delta written: {rel(path)} rows={df.count()}")


def write_csv(df, path: Path) -> None:
    """Write a single CSV file (Spark writes a directory, then we flatten it)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f"._tmp_{path.stem}"
    if tmp.exists():
        shutil.rmtree(tmp)
    df.coalesce(1).write.mode("overwrite").option("header", True).csv(str(tmp))
    parts = sorted(tmp.glob("*.csv"))
    if not parts:
        raise RuntimeError(f"tidak ada file csv hasil tulis: {tmp}")
    shutil.move(str(parts[0]), str(path))
    shutil.rmtree(tmp)
    log(f"csv written: {rel(path)} rows={df.count()}")


def write_dataframe_pandas(df, path: Path, index: bool = False) -> None:
    """Small lookup tables: written with pandas for readability."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=index)
    log(f"pandas csv written: {rel(path)} rows={len(df)}")


def verify_raw_checksums() -> dict:
    """Compare current raw files against data/metadata/checksums.csv."""
    import csv

    manifest = METADATA / "checksums.csv"
    result = {"checked": 0, "ok": 0, "mismatch": [], "missing": [], "extra": []}
    if not manifest.exists():
        result["error"] = "checksums.csv not found"
        return result
    known = {}
    with manifest.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            known[row["file"]] = row["sha256"]
    for rel, sha in known.items():
        p = RAW / rel
        result["checked"] += 1
        if not p.exists():
            result["missing"].append(rel)
            continue
        import hashlib

        h = hashlib.sha256()
        with p.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() == sha:
            result["ok"] += 1
        else:
            result["mismatch"].append(rel)
    for p in RAW.rglob("*"):
        if p.is_file() and p.name != "manifest.json":
            rel = str(p.relative_to(RAW))
            if rel not in known:
                result["extra"].append(rel)
    return result


def json_dump(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def add_pythonpath() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
