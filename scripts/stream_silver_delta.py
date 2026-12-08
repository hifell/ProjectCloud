"""Job streaming Silver: Delta MERGE + OPTIMIZE + time travel.

Pekerjaan yang dijaga job ini:
  * membaca file baru yang mendarat di folder `landing` sebagai stream
    (Spark Structured Streaming, `readStream` + `maxFilesPerTrigger`);
  * setiap micro-batch di-upsert ke tabel Delta target dengan
    `DeltaTable.merge` (bukan overwrite) sehingga berkas lama tidak hilang
    dan baris yang sama tidak terduplikasi;
  * quality check per batch (kunci NULL, baris duplikat, jumlah baris) -
    batch yang gagal ambang dicatat ke audit lalu batch di-skip;
  * checkpoint disimpan di luar tabel target supaya job bisa di-resume;
  * setelah stream selesai: `OPTIMIZE ... ZORDER` lalu baca versi lama
    (`VERSION AS OF`) untuk membuktikan time travel.

Kenapa MERGE dan bukan overwrite: overwrite menulis ulang seluruh tabel
dalam satu versi baru, jadi baris lama tidak bisa di-upsert per kunci.
MERGE menambah satu versi baru saja: baris dengan kunci yang sama
diperbarui, baris baru disisipkan, dan versi sebelumnya tetap bisa dibaca
ulang. Itu yang dipakai job ini untuk menambahkan file baru tanpa
menghapus periode lama.

Kegagalan yang sudah ditangani di sini:
  * `pandas` boleh punya kolom datetime tz-aware; Spark Structured Streaming
    butuh kolom event-time naive UTC, jadi konversi dilakukan eksplisit;
  * Spark `readStream` pada sumber file butuh skema tetap - skema dideklarasi
    di modul ini, bukan ditebak dari file;
  * Delta tidak punya `DeltaTable` untuk path yang belum pernah ditulis,
    jadi tabel dibuat dulu (empty) kalau target belum ada.

Env (opsional, default = lokal):
  PROJECTCLOUD_STREAM_SOURCE     folder sumber file CSV
  PROJECTCLOUD_STREAM_TARGET     path tabel Delta target
  PROJECTCLOUD_STREAM_CHECKPOINT folder checkpoint
  PROJECTCLOUD_STREAM_AUDIT      file JSON hasil audit
  PROJECTCLOUD_STREAM_MODE       availableNow (default) | continuous
  PROJECTCLOUD_STREAM_MAX_FILES  maxFilesPerTrigger (default 1)
  PROJECTCLOUD_STREAM_VINTAGE    label vintage untuk baris baru (default "live")
  PROJECTCLOUD_STREAM_WINDOW_START  awal window ADF (ISO-8601, opsional)
  PROJECTCLOUD_STREAM_WINDOW_END    akhir window ADF (ISO-8601, opsional)
  PROJECTCLOUD_STREAM_WINDOW_LOG    tabel Delta log window (opsional)

Run: python3 scripts/stream_silver_delta.py
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from _silver_lib import log  # noqa: E402

SOURCE_COLUMNS = [
    "level",
    "area",
    "area_label_variant",
    "area_label_source",
    "area_label_source_en",
    "building_type",
    "period",
    "index_2018_100",
]

# Kunci baris = kunci bisnis, bukan kunci file. Baris dengan periode dan
# area yang sama di snapshot berbeda dianggap KOREKSI, bukan data baru -
# makanya upsert (MERGE), bukan append. `vintage` sengaja TIDAK jadi kunci:
# kalau ikut jadi kunci, tiap snapshot baru akan menambah baris baru dan
# tabel tumbuh duplikat, sehingga tidak ada lagi sifat upsert.
MERGE_KEYS = ["period", "area", "building_type"]


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_window_bound(raw: str | None):
    """Parse `windowStart`/`windowEnd` dari ADF jadi datetime UTC.

    Format ADF: ISO-8601 (`2026-12-08T02:00:00Z`). Nilai kosong atau
    `1970-01-01T00:00:00Z` berarti "tidak ada batas" - ADF mengirim default
    itu kalau pipeline dijalankan manual tanpa parameter window.

    String tanpa offset (`2026-12-08T02:00:00`) dibaca sebagai UTC.
    TumblingWindowTrigger mengirim waktu dalam timeZone trigger-nya, jadi
    tanpa offset itu ambigu - dan satu-satunya timeZone yang dipakai
    trigger proyek ini adalah UTC.
    """
    if not raw:
        return None
    text = str(raw).strip()
    if not text or text.startswith("1970-01-01"):
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def sibling_path(target: str, suffix: str) -> str:
    """Path Delta di samping target.

    `Path()` merusak URI `abfss://` (collapse `//` jadi `/`), jadi
    digabung sebagai string biasa.
    """
    base, sep, name = target.rpartition("/")
    if not sep:
        return target + suffix
    return f"{base}/{name}{suffix}"


def list_source_mtimes(spark, source: str) -> dict[str, int]:
    """Waktu modifikasi tiap file di folder sumber (epoch ms).

    Dipakai sebagai sinyal *processing-time*: file yang mendarat
    melewati batas window ADF harus menunggu window berikutnya, bukan
    langsung di-merge di window yang lebih awal.
    """
    if "://" in source:
        jvm = spark._jvm
        fs = jvm.org.apache.hadoop.fs.FileSystem.get(
            jvm.java.net.URI(source), spark._jsc.hadoopConfiguration()
        )
        path = jvm.org.apache.hadoop.fs.Path(source)
        out = {}
        for status in fs.listStatus(path):
            name = status.getPath().getName()
            # ADLS kadang menyertakan query string pada nama path.
            name = name.split("?", 1)[0]
            out[name] = int(status.getModificationTime())
        return out

    folder = Path(source)
    if not folder.is_dir():
        return {}
    return {
        f.name: int(f.stat().st_mtime * 1000)
        for f in folder.iterdir()
        if f.is_file()
    }


def declare_ledger_schema(spark):
    """Skema ledger file: satu baris per file sumber yang pernah dilihat.

    Ledger ini yang menjamin *exactly-once* tingkat file: file yang
    sudah berstatus `ingested` tidak boleh di-merge lagi di window
    berikutnya, dan file berstatus `deferred` (mendarat melewati batas
    window) akan di-drain di window berikutnya.
    """
    from pyspark.sql.types import LongType, StringType, StructField, StructType

    return StructType(
        [
            StructField("file_name", StringType(), True),
            StructField("source_path", StringType(), True),
            StructField("window_id", StringType(), True),
            StructField("status", StringType(), True),
            StructField("arrival_class", StringType(), True),
            StructField("source_mtime_ms", LongType(), True),
            StructField("source_mtime_utc", StringType(), True),
            StructField("rows_ingested", LongType(), True),
            StructField("ingested_at_utc", StringType(), True),
        ]
    )


def declare_window_log_schema(spark):
    """Skema log window: satu baris per eksekusi pipeline."""
    from pyspark.sql.types import LongType, StringType, StructField, StructType

    return StructType(
        [
            StructField("window_id", StringType(), True),
            StructField("window_start", StringType(), True),
            StructField("window_end", StringType(), True),
            StructField("status", StringType(), True),
            StructField("started_at_utc", StringType(), True),
            StructField("finished_at_utc", StringType(), True),
            StructField("batches", LongType(), True),
            StructField("files_ingested", LongType(), True),
            StructField("files_deferred", LongType(), True),
            StructField("files_late", LongType(), True),
            StructField("rows_merged", LongType(), True),
            StructField("rows_total_after", LongType(), True),
            StructField("error", StringType(), True),
        ]
    )


def declare_deferred_schema(spark):
    """Skema tabel tertunda: baris dari file yang belum masuk window.

    File yang mendarat SETELAH `windowEnd` tidak boleh langsung di-merge:
    kalau begitu, file itu akan hilang dari stream (checkpoint sudah
    menandainya diproses) padahal periodenya belum SHOULD masuk. Baris
    seperti itu disimpan di sini, lalu di-drain di window berikutnya
    ketika waktunya sudah tepat. Isinya tetap data - tidak ada baris
    yang dibuang.
    """
    from pyspark.sql.types import LongType, StringType, StructField, StructType

    base = declare_target_schema(spark).fields
    return StructType(
        list(base)
        + [
            StructField("source_mtime_ms", LongType(), True),
            StructField("deferred_at_utc", StringType(), True),
        ]
    )


def ensure_delta_table(spark, path: str, schema):
    """Buat tabel Delta kosong kalau belum ada."""
    from delta.tables import DeltaTable

    if DeltaTable.isDeltaTable(spark, path):
        return
    empty = spark.createDataFrame([], schema=schema)
    empty.write.format("delta").mode("overwrite").save(path)
    log(f"tabel Delta dibuat: {path}")


def append_deferred(spark, path: str, rows_df):
    """Tambah baris baru ke tabel tertunda.

    Pakai mode append, bukan tulis-ulang: kalau tabel ditulis ulang lewat
    `mode("overwrite")` sementara sumbernya dibaca dari path yang sama,
    Spark bisa membaca file yang sedang dihapus dan baris lama hilang.
    Append Delta bersifat atomik dan tidak menyentuh file lama.
    """
    if rows_df.isEmpty():
        return
    rows_df.write.format("delta").mode("append").save(path)


def delete_deferred(spark, path: str, file_names: list[str]):
    """Hapus baris tertunda milik file yang sudah di-drain."""
    from delta.tables import DeltaTable
    from pyspark.sql import functions as F

    if not file_names:
        return
    DeltaTable.forPath(spark, path).delete(F.col("source_file").isin(file_names))


def upsert_ledger(spark, path: str, rows: list[dict]):
    """Upsert baris ledger file (kunci: file_name)."""
    from delta.tables import DeltaTable

    if not rows:
        return
    df = spark.createDataFrame(rows, schema=declare_ledger_schema(spark))
    target = DeltaTable.forPath(spark, path)
    (
        target.alias("t")
        .merge(df.alias("s"), "t.file_name = s.file_name")
        .whenMatchedUpdateAll()
        .whenNotMatchedInsertAll()
        .execute()
    )


def read_ledger(spark, path: str) -> dict[str, dict]:
    """Ledger file sebagai dict {file_name: baris}."""
    from delta.tables import DeltaTable

    if not DeltaTable.isDeltaTable(spark, path):
        return {}
    out = {}
    for row in spark.read.format("delta").load(path).collect():
        out[row["file_name"]] = row.asDict()
    return out


def window_class(mtime_ms: int | None, window_start, window_end) -> str:
    """Kelas kedatangan file terhadap window ADF.

    `in_window` - mendarat di dalam [windowStart, windowEnd).
    `late`     - mendarat sebelum windowStart (terlambat, tapi masih
                  diproses - data tidak boleh hilang).
    `future`   - mendarat pada/sesudah windowEnd. Ditunda ke window
                  berikutnya supaya semantik window tidak dilanggar.
    `unknown`  - waktu modifikasi tidak terbaca; diproses sebagai
                  `in_window` supaya tidak ada data yang menganggur.
    """
    if window_start is None or window_end is None:
        return "unbounded"
    if mtime_ms is None:
        return "unknown"
    if mtime_ms < window_start.timestamp() * 1000:
        return "late"
    if mtime_ms >= window_end.timestamp() * 1000:
        return "future"
    return "in_window"


def resolve_paths() -> dict[str, str]:
    data_root = Path(os.environ.get("PROJECTCLOUD_DATA_ROOT") or (ROOT / "data"))
    target = os.environ.get("PROJECTCLOUD_STREAM_TARGET") or str(
        data_root / "silver" / "stream" / "fact_price_index_delta"
    )
    return {
        "source": os.environ.get("PROJECTCLOUD_STREAM_SOURCE")
        or str(data_root / "landing"),
        "target": target,
        "checkpoint": os.environ.get("PROJECTCLOUD_STREAM_CHECKPOINT")
        or str(data_root / "audit" / "stream_checkpoint"),
        "audit": os.environ.get("PROJECTCLOUD_STREAM_AUDIT")
        or str(data_root / "audit" / "stream_delta_audit.json"),
        "mode": os.environ.get("PROJECTCLOUD_STREAM_MODE") or "availableNow",
        "max_files": os.environ.get("PROJECTCLOUD_STREAM_MAX_FILES") or "1",
        "vintage": os.environ.get("PROJECTCLOUD_STREAM_VINTAGE") or "live",
        "ledger": os.environ.get("PROJECTCLOUD_STREAM_LEDGER")
        or sibling_path(target, "_file_ledger"),
        "window_log": os.environ.get("PROJECTCLOUD_STREAM_WINDOW_LOG")
        or sibling_path(target, "_window_log"),
        "deferred": os.environ.get("PROJECTCLOUD_STREAM_DEFERRED")
        or sibling_path(target, "_deferred"),
    }


def event_time_expr():
    """Ekspresi Spark native untuk kolom `event_time` dari `period`.

    BUKAN `F.udf(lambda ...)`: UDF Python di-pickle cloudpickle by-reference
    ke modul `stream_silver_delta`, dan modul itu tidak ada di executor
    Synapse. Hasilnya `ModuleNotFoundError: No module named
    'stream_silver_delta'` saat batch pertama diproses.

    Ekspresi native dieksekusi di JVM, jadi tidak ada kode Python yang perlu
    dikirim ke executor. Format period: `YYYYQ1`..`YYYYQ4`.
    """
    from pyspark.sql import functions as F

    period = F.col("period")
    valid = period.rlike(r"^\d{4}Q[1-4]$")
    # regexp_extract mengembalikan string kosong (bukan null) saat tidak
    # cocok; kosongkan supaya concat tidak menghasilkan tanggal setengah
    # jadi yang gagal diparse.
    year = F.when(
        F.regexp_extract(period, r"^(\d{4})", 1) == "", F.lit(None)
    ).otherwise(F.regexp_extract(period, r"^(\d{4})", 1))
    quarter = F.when(
        F.regexp_extract(period, r"Q([1-4])$", 1) == "", F.lit(None)
    ).otherwise(F.regexp_extract(period, r"Q([1-4])$", 1).cast("int"))
    month = (quarter - 1) * 3 + 1
    ts = F.to_timestamp(
        F.concat(
            year,
            F.lit("-"),
            F.lpad(month.cast("string"), 2, "0"),
            F.lit("-01 00:00:00"),
        ),
        "yyyy-MM-dd HH:mm:ss",
    )
    return F.when(valid, ts)


def build_spark():
    from _silver_lib import spark_session

    return spark_session("stream-silver-delta")


def declare_schema(spark):
    """Skema file sumber (CSV di folder landing)."""
    from pyspark.sql.types import (
        DoubleType,
        StringType,
        StructField,
        StructType,
    )

    return StructType(
        [
            StructField("level", StringType(), True),
            StructField("area", StringType(), True),
            StructField("area_label_variant", StringType(), True),
            StructField("area_label_source", StringType(), True),
            StructField("area_label_source_en", StringType(), True),
            StructField("building_type", StringType(), True),
            StructField("period", StringType(), True),
            StructField("index_2018_100", DoubleType(), True),
        ]
    )


def declare_target_schema(spark):
    """Skema tabel Delta target - superset dari skema sumber.

    Tabel target harus punya kolom turunan (vintage, event_time, ...) dari
    awal; kalau tidak, Delta MERGE tidak bisa resolve kunci.
    """
    from pyspark.sql.types import (
        DoubleType,
        StringType,
        StructField,
        StructType,
        TimestampType,
    )

    return StructType(
        [
            StructField("level", StringType(), True),
            StructField("area", StringType(), True),
            StructField("area_label_variant", StringType(), True),
            StructField("area_label_source", StringType(), True),
            StructField("area_label_source_en", StringType(), True),
            StructField("building_type", StringType(), True),
            StructField("period", StringType(), True),
            StructField("index_2018_100", DoubleType(), True),
            StructField("index_value", DoubleType(), True),
            StructField("vintage", StringType(), True),
            StructField("source_file", StringType(), True),
            StructField("source_institution", StringType(), True),
            StructField("source_dataset", StringType(), True),
            StructField("base_year", StringType(), True),
            StructField("index_type", StringType(), True),
            StructField("market_segment", StringType(), True),
            StructField("retrieved_at_utc", StringType(), True),
            StructField("event_time", TimestampType(), True),
        ]
    )


def ensure_target(spark, target_path: str):
    """Buat tabel Delta kosong kalau belum ada, lalu kembalikan DeltaTable."""
    from delta.tables import DeltaTable

    if DeltaTable.isDeltaTable(spark, target_path):
        return DeltaTable.forPath(spark, target_path)

    empty = spark.createDataFrame([], schema=declare_target_schema(spark))
    empty.write.format("delta").mode("overwrite").save(target_path)
    log(f"tabel Delta dibuat: {target_path}")
    return DeltaTable.forPath(spark, target_path)


def normalise(batch_df, default_vintage: str):
    """Samakan kolom batch dengan skema tabel target + isi kolom turunan.

    `source_file` dan `vintage` diambil PER BARIS dari `input_file_name()`,
    bukan dari satu file pilihan. Satu batch bisa memuat beberapa file
    (file baru mendarat saat batch diproses), dan gate window bekerja
    per file - jadi label harus ikut per baris.

    `vintage` = label snapshot yang memuat baris itu. Dari nama file
    sumber, mis. `shpr_index_2026Q3.csv` -> `2026Q3`. Dengan begitu
    snapshot berbeda = baris berbeda, dan MERGE pada kunci bisnis
    menjadi upsert yang benar (snapshot baru mengoreksi snapshot lama
    pada periode yang sama).

    Kalau nama file tidak terbaca (mis. sumber bukan file), turunkan ke
    `default_vintage` supaya baris tetap punya provenance.
    """
    from pyspark.sql import functions as F

    df = batch_df.withColumn("__src_path", F.input_file_name())
    src_name = F.regexp_extract(F.col("__src_path"), r"([^/\\\\]+)$", 1)
    src_name = F.when(src_name == "", F.col("__src_path")).otherwise(src_name)
    # Di ADLS, `input_file_name()` memuat query string (?version=...&flength=...).
    # Query itu harus dibuang: nama file jadi kunci ledger dan kunci lookup
    # waktu modifikasi, jadi harus sama persis dengan nama di listing ADLS.
    src_name = F.regexp_extract(src_name, r"^([^?]+)", 1)
    src_name = F.when(src_name == "", F.col("__src_path")).otherwise(src_name)
    vintage_from_name = F.regexp_extract(src_name, r"^shpr_index_(.+)\.csv$", 1)
    vintage_col = F.when(vintage_from_name == "", F.lit(default_vintage)).otherwise(
        vintage_from_name
    )

    df = (
        df.withColumn("index_value", F.col("index_2018_100"))
        .withColumn("vintage", vintage_col)
        .withColumn("source_file", src_name)
        .withColumn("source_institution", F.lit("Bank Indonesia"))
        .withColumn("source_dataset", F.lit("BI SHPR"))
        .withColumn("base_year", F.lit("2018"))
        .withColumn("index_type", F.lit("IHPR Primer"))
        .withColumn("market_segment", F.lit("primer"))
        .withColumn("retrieved_at_utc", F.lit(now_utc()))
    )
    # event_time dihitung dengan ekspresi Spark native, bukan UDF Python:
    # UDF di-pickle by-reference ke modul ini dan gagal di executor
    # Synapse dengan ModuleNotFoundError. Kolom ini dipakai untuk semantik
    # event-time (lateness check) dan untuk ZORDER.
    df = df.withColumn("event_time", event_time_expr())
    # Kolom kerja `__src_path` tidak ada di skema target - MERGE akan
    # gagal resolve kalau ikut terbawa.
    return df.drop("__src_path")


def quality_check(df):
    """Cek kunci NULL dan duplikat. Kembalikan (ok, laporan)."""
    from pyspark.sql import functions as F

    total = df.count()
    null_keys = df.filter(
        F.col("period").isNull()
        | F.col("area").isNull()
        | F.col("building_type").isNull()
    ).count()
    duplicated = (
        df.groupBy(*MERGE_KEYS).count().filter(F.col("count") > 1).count()
    )
    report = {
        "rows": total,
        "null_key_rows": null_keys,
        "duplicate_key_groups": duplicated,
    }
    ok = null_keys == 0 and duplicated == 0 and total > 0
    report["ok"] = ok
    return ok, report


def merge_batch(spark, target, df, target_path: str):
    """Upsert batch ke tabel Delta target.

    `target_path` diteruskan apa adanya (bukan dibungkus `Path`): untuk URI
    `abfss://`/`hdfs://`, `Path()` mengcollapse `//` jadi `/` dan path-nya
    rusak - tabel Delta tidak akan pernah ditemukan. Test lokal lolos karena
    path-nya lokal, jadi bug ini hanya muncul di Azure.

    `update_guard` memastikan snapshot lama tidak menimpa snapshot baru:
    file bisa diproses urut tidak (urutan file di ADLS tidak dijamin), jadi
    tanpa guard, `2025Q3` yang diproses setelah `2026Q3` akan menimpa nilai
    yang lebih baru dengan nilai lama.
    """
    from _silver_lib import merge_table

    merge_table(
        spark,
        df,
        target_path,
        MERGE_KEYS,
        update_guard="s.vintage >= t.vintage",
    )


def read_version(spark, target_path: str, version: int):
    from pyspark.sql import functions as F

    return (
        spark.read.format("delta")
        .option("versionAsOf", version)
        .load(target_path)
        .select(F.count("*").alias("rows"))
        .collect()[0]["rows"]
    )


def history(spark, target_path: str) -> list[dict]:
    rows = spark.sql(f"DESCRIBE HISTORY delta.`{target_path}`").collect()
    out = []
    for r in rows:
        out.append(
            {
                "version": r["version"],
                "timestamp": str(r["timestamp"]),
                "operation": r["operation"],
                "operationParameters": r["operationParameters"],
            }
        )
    return out


def write_audit(spark, audit_path: str, audit: dict) -> None:
    """Tulis audit JSON ke path lokal atau URI ADLS.

    `Path("abfss://...")` collapse `//` jadi `/` dan jadi rusak, jadi URI
    ditulis lewat Spark (yang sudah punya konfigurasi Hadoop ADLS).
    """
    payload = json.dumps(audit, indent=2, default=str)
    if "://" in audit_path:
        df = spark.createDataFrame([(payload,)], "body string")
        df.coalesce(1).write.mode("overwrite").text(audit_path)
    else:
        out = Path(audit_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload, encoding="utf-8")
    log(f"audit ditulis: {audit_path}")


def main() -> int:
    cfg = resolve_paths()
    window_start = parse_window_bound(
        os.environ.get("PROJECTCLOUD_STREAM_WINDOW_START")
    )
    window_end = parse_window_bound(os.environ.get("PROJECTCLOUD_STREAM_WINDOW_END"))
    window_id = (
        f"{window_start.strftime('%Y%m%dT%H%M%SZ')}"
        if window_start
        else "no-window"
    )
    log(
        f"=== stream_silver_delta source={cfg['source']} target={cfg['target']} "
        f"mode={cfg['mode']} window={window_id}"
    )

    from delta.tables import DeltaTable
    from pyspark.sql import functions as F

    spark = build_spark()
    audit: dict = {
        "started_at_utc": now_utc(),
        "source": cfg["source"],
        "target": cfg["target"],
        "mode": cfg["mode"],
        "max_files_per_trigger": int(cfg["max_files"]),
        "window_id": window_id,
        "window_start": str(window_start) if window_start else None,
        "window_end": str(window_end) if window_end else None,
        "batches": [],
    }
    counts = {
        "files_ingested": 0,
        "files_deferred": 0,
        "files_late": 0,
        "files_skipped_duplicate": 0,
        "rows_merged": 0,
        "rows_deferred_drained": 0,
    }

    try:
        target = ensure_target(spark, cfg["target"])
        ensure_delta_table(spark, cfg["ledger"], declare_ledger_schema(spark))
        ensure_delta_table(spark, cfg["window_log"], declare_window_log_schema(spark))
        ensure_delta_table(spark, cfg["deferred"], declare_deferred_schema(spark))

        ledger = read_ledger(spark, cfg["ledger"])
        log(f"ledger: {len(ledger)} file tercatat")

        schema = declare_schema(spark)
        source = (
            spark.readStream.format("csv")
            .schema(schema)
            .option("header", "true")
            .option("maxFilesPerTrigger", int(cfg["max_files"]))
            .load(cfg["source"])
        )
        # Watermark event-time tidak bisa dipasang langsung di atas CSV,
        # karena `withWatermark` hanya sah pada kolom bertipe timestamp dan
        # harus dipanggil SEBELUM agregasi. Karena sumbernya file per-vintage
        # (bukan event tak berurut), event-time dihitung per batch lalu
        # ditolak kalau lebih tua dari ambang lateness (lihat process_batch).
        source = source

        batch_id = {"n": 0}
        # Semantik event-time: `frontier` = periode tertinggi yang sudah
        # masuk tabel. Sumber data di sini adalah snapshot historis
        # berkuarter (file SHPR per vintage berisi seluruh seri sejak 2019),
        # jadi file baru bukan "data telat" - frontier TIDAK boleh dihitung
        # dari batch yang sedang diproses, kalau tidak seluruh sejarah awal
        # akan terbuang. Frontier diambil dari tabel target yang sudah ada.
        # Data yang benar-benar telat (periode lebih tua dari frontier
        # dikurangi lateness) dibuang dan dilaporkan.
        # Ambang lateness. Default lebar (3650 hari) karena sumbernya
        # snapshot historis per-vintage: file baru berisi seri penuh sejak
        # 2019, jadi periode lama di file itu BUKAN data telat - itu data
        # historis yang memang harus ikut ter-upsert. Ambang sempit dipakai
        # hanya saat sumber benar-benar berupa event satu per satu.
        lateness_days = int(os.environ.get("PROJECTCLOUD_STREAM_LATENESS_DAYS") or 3650)
        frontier = {
            "value": None,
        }

        def init_frontier():
            from pyspark.sql import functions as F

            rows = (
                spark.read.format("delta")
                .load(cfg["target"])
                .agg(F.max("event_time").alias("m"))
                .collect()[0]["m"]
            )
            frontier["value"] = rows
            log(f"frontier event-time awal: {rows} (lateness {lateness_days} hari)")

        init_frontier()

        def apply_watermark(df):
            from pyspark.sql import functions as F

            if frontier["value"] is None:
                # Tabel masih kosong - tidak ada frontier, semua baris diterima.
                return df, None
            cutoff = frontier["value"] - F.expr(f"INTERVAL {lateness_days} DAYS")
            kept = df.filter(
                F.col("event_time").isNull() | (F.col("event_time") >= cutoff)
            )
            dropped = df.count() - kept.count()
            if dropped:
                log(
                    f"watermark event-time: {dropped} baris lebih tua dari "
                    f"frontier-{lateness_days} hari dibuang"
                )
            return kept, frontier["value"]

        def drain_deferred():
            """Masukan baris dari file `future` yang sekarang waktunya tiba.

            Baris tertunda berasal dari file yang mendarat melewati
            `windowEnd` run sebelumnya. Di run berikutnya (window sudah
            bergeser ke depan), file itu jadi layak diproses, jadi
            barisnya di-merge ke tabel target lalu dibuang dari tabel
            tertunda. Tidak ada data yang hilang di antara window.
            """
            deferred = spark.read.format("delta").load(cfg["deferred"])
            if deferred.isEmpty():
                return 0
            # Tanpa window, semua file yang tertunda layak diproses.
            if window_end is None:
                ready = deferred
                pending = deferred
            else:
                # File tertunda boleh diproses kalau waktu kedatangannya
                # sudah berada DI DALAM window yang sedang berjalan.
                # Kalau hanya dibandingkan dengan `windowEnd`, file yang
                # mendarat jauh di masa depan tidak akan pernah siap.
                threshold = window_end.timestamp() * 1000
                ready = deferred.filter(
                    F.col("source_mtime_ms").isNull()
                    | (F.col("source_mtime_ms") < threshold)
                )
                pending = deferred.filter(
                    F.col("source_mtime_ms").isNotNull()
                    & (F.col("source_mtime_ms") >= threshold)
                )
            if ready.isEmpty():
                log(f"deferred: {pending.count()} baris menunggu window berikutnya")
                return 0

            # Data harus di-MATERIALISASI dulu: `ready` membaca tabel
            # tertunda secara lazy, dan tabel itu sendiri nanti diubah
            # (baris yang di-drain dihapus). Kalau `collect()` dilakukan
            # setelah penghapusan, hasilnya kosong.
            ready_rows = ready.cache()
            drained = ready_rows.count()
            drained_files = [
                r["source_file"] for r in ready_rows.select("source_file").distinct().collect()
            ]

            ok, report = quality_check(ready_rows)
            if not ok:
                ready_rows.unpersist()
                log(f"deferred DITOLAK (quality check): {report}", "ERROR")
                return 0

            merge_batch(
                spark,
                target,
                ready_rows.drop("source_mtime_ms", "deferred_at_utc"),
                cfg["target"],
            )
            counts["rows_deferred_drained"] += drained

            # File yang barisnya baru di-drain harus masuk ledger, kalau
            # tidak file itu akan dianggap belum pernah diproses dan
            # bisa ter-ingest dua kali di window berikutnya.
            mtimes = list_source_mtimes(spark, cfg["source"])
            ledger_rows = []
            for name in drained_files:
                ledger_rows.append(
                    {
                        "file_name": name,
                        "source_path": name,
                        "window_id": window_id,
                        "status": "ingested",
                        "arrival_class": "deferred_drain",
                        "source_mtime_ms": (
                            int(mtimes[name]) if name in mtimes else None
                        ),
                        "source_mtime_utc": (
                            datetime.fromtimestamp(
                                mtimes[name] / 1000, tz=timezone.utc
                            ).isoformat(timespec="seconds")
                            if name in mtimes
                            else None
                        ),
                        "rows_ingested": int(drained),
                        "ingested_at_utc": now_utc(),
                    }
                )
            upsert_ledger(spark, cfg["ledger"], ledger_rows)
            ready_rows.unpersist()

            # Baris yang sudah di-drain dihapus dari tabel tertunda.
            # Baris yang ditolak quality check tetap disimpan supaya
            # bisa diperiksa, tidak hilang diam-diam.
            delete_deferred(spark, cfg["deferred"], drained_files)
            log(f"deferred: {drained} baris dari {len(drained_files)} file di-drain ke target")
            return drained

        counts["rows_deferred_drained"] = drain_deferred()

        def process_batch(batch_df, batch_id_value: int):
            if batch_df.isEmpty():
                return
            df = normalise(batch_df, cfg["vintage"])
            df, watermark = apply_watermark(df)
            report: dict = {
                "batch_id": batch_id_value,
                "event_time_watermark": str(watermark),
                "skipped": False,
            }

            mtimes = list_source_mtimes(spark, cfg["source"])

            # Exactly-once tingkat file: file yang sudah pernah di-ingest
            # dengan isi yang sama (nama + waktu modifikasi sama) tidak
            # boleh diproses lagi, walau checkpoint hilang atau job
            # dijalankan ulang untuk window yang sama. File dengan nama
            # sama tapi waktu modifikasi berbeda berarti di-upload ulang
            # dengan isi baru - itu diproses lagi.
            # Cek ini HARUS lebih dulu dari gate window: kalau tidak,
            # file yang sudah ter-ingest akan ditunda lagi (dan
            # ter-defer dua kali).
            duplicates = []
            for row in df.select("source_file").distinct().collect():
                name = row["source_file"]
                prior = ledger.get(name)
                if not prior or prior.get("status") != "ingested":
                    continue
                prior_mtime = prior.get("source_mtime_ms")
                current_mtime = mtimes.get(name)
                if prior_mtime is None or current_mtime is None:
                    duplicates.append(name)
                elif int(prior_mtime) == int(current_mtime):
                    duplicates.append(name)
            if duplicates:
                counts["files_skipped_duplicate"] += len(duplicates)
                report["skipped_duplicate_files"] = duplicates
                df = df.filter(~F.col("source_file").isin(duplicates))
                if df.isEmpty():
                    log(f"batch {batch_id_value}: {len(duplicates)} file duplikat, dilewati")
                    audit["batches"].append(report)
                    return

            # Gate window per file: file yang mendarat melewati windowEnd
            # ditunda, bukan di-merge. Kalau tidak, file itu hilang dari
            # stream (checkpoint menandainya diproses) padahal belum
            # waktunya. Satu batch bisa memuat beberapa file, jadi
            # pemisahan dilakukan PER BARIS, bukan per batch.
            file_classes: dict[str, str] = {}
            for row in df.select("source_file").distinct().collect():
                name = row["source_file"]
                cls = window_class(mtimes.get(name), window_start, window_end)
                file_classes[name] = cls

            future_files = [n for n, c in file_classes.items() if c == "future"]
            late_files = [n for n, c in file_classes.items() if c == "late"]
            unknown_files = [n for n, c in file_classes.items() if c == "unknown"]

            if future_files:
                # mtime per file, bukan satu nilai untuk semua baris:
                # dua file bisa mendarat pada detik yang berbeda.
                pairs: list = []
                for name in future_files:
                    pairs.append(F.lit(name))
                    pairs.append(F.lit(int(mtimes.get(name) or 0)))
                mtime_map = F.create_map(*pairs)
                deferred_rows = df.filter(F.col("source_file").isin(future_files))
                deferred_rows = deferred_rows.withColumn(
                    "source_mtime_ms",
                    F.element_at(mtime_map, F.col("source_file")),
                ).withColumn("deferred_at_utc", F.lit(now_utc()))
                deferred_rows = deferred_rows.select(
                    [f.name for f in declare_deferred_schema(spark).fields]
                )
                append_deferred(spark, cfg["deferred"], deferred_rows)
                counts["files_deferred"] += len(future_files)
                report["deferred_files"] = future_files
                log(f"batch {batch_id_value}: {len(future_files)} file ditunda ke window berikutnya")
                df = df.filter(~F.col("source_file").isin(future_files))
                file_classes = {
                    n: c for n, c in file_classes.items() if n not in future_files
                }
                if df.isEmpty():
                    report["merged"] = False
                    audit["batches"].append(report)
                    return

            counts["files_late"] += len(late_files)
            report["late_files"] = late_files
            report["unknown_mtime_files"] = unknown_files

            # Quality check dijalankan pada baris yang AKAN di-merge,
            # setelah file duplikat dan file tertunda dikeluarkan.
            ok, qc = quality_check(df)
            report.update(qc)
            report["skipped"] = not ok
            if not ok:
                log(f"batch {batch_id_value} DITOLAK (quality check): {report}", "ERROR")
                audit["batches"].append(report)
                return

            merge_batch(spark, target, df, cfg["target"])
            report["merged"] = True
            counts["rows_merged"] += report["rows"]
            counts["files_ingested"] += len(file_classes)

            ledger_rows = []
            for name, cls in file_classes.items():
                ledger_rows.append(
                    {
                        "file_name": name,
                        "source_path": name,
                        "window_id": window_id,
                        "status": "ingested",
                        "arrival_class": cls,
                        "source_mtime_ms": (
                            int(mtimes[name]) if name in mtimes else None
                        ),
                        "source_mtime_utc": (
                            datetime.fromtimestamp(
                                mtimes[name] / 1000, tz=timezone.utc
                            ).isoformat(timespec="seconds")
                            if name in mtimes
                            else None
                        ),
                        "rows_ingested": int(report["rows"]),
                        "ingested_at_utc": now_utc(),
                    }
                )
            upsert_ledger(spark, cfg["ledger"], ledger_rows)

            # Frontier maju ke periode tertinggi yang sudah masuk tabel,
            # supaya batch berikutnya tahu mana yang terlalu telat.
            max_event = (
                spark.read.format("delta")
                .load(cfg["target"])
                .agg(F.max("event_time").alias("m"))
                .collect()[0]["m"]
            )
            if max_event is not None and (
                frontier["value"] is None or max_event > frontier["value"]
            ):
                frontier["value"] = max_event
            log(f"batch {batch_id_value} di-merge: {report}")
            audit["batches"].append(report)

        def foreach_batch(batch_df, batch_id_value):
            nonlocal target
            process_batch(batch_df, batch_id_value)
            target = DeltaTable.forPath(spark, cfg["target"])

        writer = (
            source.writeStream
            .foreachBatch(foreach_batch)
            .option("checkpointLocation", cfg["checkpoint"])
        )
        if cfg["mode"] == "availableNow":
            writer = writer.trigger(availableNow=True)
        else:
            writer = (
                writer.trigger(processingTime="5 minutes")
                .option("maxFilesPerTrigger", int(cfg["max_files"]))
            )

        query = writer.start()
        query.awaitTermination()
        log("stream selesai")

        # OPTIMIZE + ZORDER: kompaksi file kecil dan urutan kolom supaya
        # query berikutnya tidak perlu menyapu semua file.
        spark.sql(f"OPTIMIZE delta.`{cfg['target']}` ZORDER BY (building_type, period)")
        log("OPTIMIZE ZORDER selesai")

        versions = history(spark, cfg["target"])
        audit["delta_history"] = versions
        audit["row_count_after"] = (
            spark.read.format("delta").load(cfg["target"]).count()
        )
        if len(versions) >= 2:
            audit["time_travel"] = {
                "version_before_last": versions[-2]["version"],
                "rows_at_version_before_last": read_version(
                    spark, cfg["target"], versions[-2]["version"]
                ),
                "rows_at_latest": audit["row_count_after"],
            }
        audit["optimized"] = True
        audit["counts"] = counts
        audit["ledger_files"] = len(read_ledger(spark, cfg["ledger"]))
        audit["deferred_rows_pending"] = (
            spark.read.format("delta").load(cfg["deferred"]).count()
        )
        audit["finished_at_utc"] = now_utc()
        rejected = [b for b in audit["batches"] if b.get("skipped")]
        # Status jujur: kalau ada batch yang ditolak quality check, run
        # ini tidak bisa disebut "OK" - data di batch itu tidak masuk
        # tabel dan harus ditelusuri.
        audit["status"] = "OK" if not rejected else "PARTIAL"
        audit["batches_rejected"] = len(rejected)

        # Log window + deteksi gap. Gap = ada window ADF yang terlewat
        # (tidak ada baris log di antara dua window berturut-turut),
        # artinya ada periode yang tidak diproses dan harus diselidiki.
        window_log_rows = spark.read.format("delta").load(cfg["window_log"])
        previous = (
            window_log_rows.filter(F.col("window_start").isNotNull())
            .orderBy(F.col("window_start").desc())
            .limit(1)
            .collect()
        )
        gaps: list[dict] = []
        if previous and window_start is not None:
            prev_end = previous[0]["window_end"]
            if prev_end:
                prev_dt = parse_window_bound(prev_end)
                if prev_dt and prev_dt != window_start:
                    gaps.append(
                        {
                            "previous_window_end": prev_end,
                            "current_window_start": window_start.isoformat(),
                        }
                    )
        audit["window_gaps"] = gaps
        if gaps:
            log(f"PERINGATAN: gap window terdeteksi: {gaps}", "ERROR")

        log_row = {
            "window_id": window_id,
            "window_start": (
                window_start.strftime("%Y-%m-%dT%H:%M:%S+00:00")
                if window_start
                else None
            ),
            "window_end": (
                window_end.strftime("%Y-%m-%dT%H:%M:%S+00:00")
                if window_end
                else None
            ),
            "status": audit["status"],
            "started_at_utc": audit["started_at_utc"],
            "finished_at_utc": audit["finished_at_utc"],
            "batches": len(audit["batches"]),
            "files_ingested": counts["files_ingested"],
            "files_deferred": counts["files_deferred"],
            "files_late": counts["files_late"],
            "rows_merged": counts["rows_merged"],
            "rows_total_after": audit["row_count_after"],
            "error": None,
        }
        spark.createDataFrame(
            [log_row], schema=declare_window_log_schema(spark)
        ).write.format("delta").mode("append").save(cfg["window_log"])
        log(f"window log ditulis: {cfg['window_log']}")
    except Exception as exc:  # noqa: BLE001
        audit["status"] = "FAILED"
        audit["error"] = str(exc)
        audit["finished_at_utc"] = now_utc()
        audit["counts"] = counts
        log(f"stream GAGAL: {exc}", "ERROR")
        try:
            spark.createDataFrame(
                [
                    {
                        "window_id": window_id,
                        "window_start": (
                            window_start.strftime("%Y-%m-%dT%H:%M:%S+00:00")
                            if window_start
                            else None
                        ),
                        "window_end": (
                            window_end.strftime("%Y-%m-%dT%H:%M:%S+00:00")
                            if window_end
                            else None
                        ),
                        "status": "FAILED",
                        "started_at_utc": audit["started_at_utc"],
                        "finished_at_utc": audit["finished_at_utc"],
                        "batches": len(audit["batches"]),
                        "files_ingested": counts["files_ingested"],
                        "files_deferred": counts["files_deferred"],
                        "files_late": counts["files_late"],
                        "rows_merged": counts["rows_merged"],
                        "rows_total_after": None,
                        "error": str(exc),
                    }
                ],
                schema=declare_window_log_schema(spark),
            ).write.format("delta").mode("append").save(cfg["window_log"])
        except Exception as log_exc:  # noqa: BLE001
            log(f"gagal menulis window log: {log_exc}", "ERROR")
        raise
    finally:
        write_audit(spark, cfg["audit"], audit)
        # Di Synapse, session Spark milik platform - memakai `spark.stop()`
        # akan mematikan session notebook, sehingga sel bukti berikutnya
        # (riwayat versi Delta, time travel) tidak bisa jalan. Session
        # lokal di-stop supaya prosesnya benar-benar keluar.
        if os.environ.get("PROJECTCLOUD_SPARK_MODE") != "synapse":
            spark.stop()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
