"""Builder tabel Gold (Silver v3 -> Gold, Parquet lokal).

Aturan umum:
  * Silver hanya dibaca (read-only). Tidak ada satu pun write ke data/silver.
  * Semua output ke data/gold/parquet/<tabel>.parquet.
  * Surrogate key deterministik (sha256 atas grain) -> build ulang byte identik.
  * Nilai Silver diteruskan apa adanya; tidak ada imputasi, tidak ada nol
    pengganti nilai hilang.
  * Kolom `decision_status` mencatat keputusan kontrak yang mendasari tiap
    tabel. D1, D1-f, D2, D3, D3-g, dan D4 sudah disetujui manusia
    (2026-12-07) dan nilainya `approved_contract_*`.

Nama fungsi build_* mengembalikan pandas DataFrame siap tulis.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _gold_lib import (  # noqa: E402
    AUDIT_GOLD,
    RAW,
    ROOT,
    SILVER,
    norm_name,
    source_row_key,
    surrogate_key,
)

MASTER_VINTAGE = "2026-04-30"
PAYLOAD_VINTAGE = "2026-11-05"
DATASET_AS_OF = "2026-11"

# Teks cakupan backlog (D2). Kalimat ini WAJIB ada persis di coverage_note.
COVERAGE_SENTENCE = (
    "21 baris wilayah sumber menghasilkan 36 baris fact dengan kedua kolom NULL, "
    "atau 72 sel kosong."
)

BACKLOG_TYPE_LABEL = {
    "backlog_1": "Backlog 1 - tinggal di rumah bukan milik sendiri",
    "backlog_2": "Backlog 2 - pemilik rumah tidak layak huni",
}

# D1-e: 26 entri Papua, kode payload BPS 2026-11-05 vs kode master v1.
# Nama identik, kode berbeda -> perubahan kode BUKAN pemetaan.
PAPUA_GANTI_KODE = [
    ("Sorong", "9107", "9202"),
    ("Sorong Selatan", "9106", "9203"),
    ("Kota Sorong", "9171", "9271"),
    ("Raja Ampat", "9108", "9201"),
    ("Tambrauw", "9109", "9205"),
    ("Maybrat", "9110", "9204"),
    ("Merauke", "9401", "9501"),
    ("Jayawijaya", "9402", "9702"),
    ("Nabire", "9404", "9604"),
    ("Paniai", "9410", "9605"),
    ("Puncak Jaya", "9411", "9608"),
    ("Mimika", "9412", "9601"),
    ("Boven Digoel", "9413", "9502"),
    ("Mappi", "9414", "9503"),
    ("Asmat", "9415", "9504"),
    ("Yahukimo", "9416", "9707"),
    ("Pegunungan Bintang", "9417", "9708"),
    ("Tolikara", "9418", "9704"),
    ("Nduga", "9429", "9701"),
    ("Lanny Jaya", "9430", "9703"),
    ("Mamberamo Tengah", "9431", "9705"),
    ("Yalimo", "9432", "9706"),
    ("Puncak", "9433", "9607"),
    ("Dogiyai", "9434", "9602"),
    ("Intan Jaya", "9435", "9606"),
    ("Deiyai", "9436", "9603"),
]

# 3 perubahan label pemendekan (kode sama, label beda).
LABEL_PEMENDEKAN = [
    ("3101", "Kep. Seribu", "Kepulauan Seribu"),
    ("6302", "Kotabaru", "Kota Baru"),
    ("7371", "Kota Makasar", "Kota Makassar"),
]

# 3 baris kandidat/metadata D1 (ganti nama tanpa kode terpisah).
SUCCESSOR_CANDIDATES = [
    ("Pasangkayu", "Mamuju Utara", "7605"),
    ("Kepulauan Tanimbar", "Maluku Tenggara Barat", "8101"),
    ("Toba", "Toba Samosir", "1206"),
]


# --------------------------------------------------------------------------
# PEMBACAAN SILVER
# --------------------------------------------------------------------------
SILVER_TABLES = {
    "fact_price_index": "bank_indonesia/fact_price_index",
    "fact_price_growth": "bank_indonesia/fact_price_growth",
    "fact_housing_backlog": "bps/fact_housing_backlog",
    "fact_housing_condition": "bps/fact_housing_condition",
    "fact_socioeconomic": "bps/fact_socioeconomic",
    "fact_supply_event": "bp_tapera/fact_supply_event",
    "fact_supply_project_latest": "bp_tapera/fact_supply_project_latest",
    "dim_geography": "dimensions/dim_geography",
    "dim_province": "dimensions/dim_province",
    "dim_regency": "dimensions/dim_regency",
    "dim_district": "dimensions/dim_district",
    "dim_period": "dimensions/dim_period",
    "dim_property_type": "dimensions/dim_property_type",
}


def read_silver(spark) -> dict[str, pd.DataFrame]:
    """Baca tabel Silver yang dibutuhkan (read-only) ke pandas.

    `fact_supply_event` (274.825 baris x 32 kolom) hanya dibaca kolom
    `bulan` - supaya jejak memori build Gold tetap kecil.
    """
    from _silver_lib import SILVER

    out: dict[str, pd.DataFrame] = {}
    for key, rel in SILVER_TABLES.items():
        df = spark.read.format("delta").load(str(SILVER / rel))
        if key == "fact_supply_event":
            df = df.select("bulan")
        out[key] = df.toPandas()
    return out


def payload_labels() -> dict[str, str]:
    """Label wilayah dari payload BPS 2026-11-05 (kode -> label)."""
    from _geography_cacm import load_payload_labels

    return load_payload_labels(
        RAW / "bps" / "statistics_tables" / "pengeluaran_per_kapita_disesuaikan_metode_baru.json"
    )


# --------------------------------------------------------------------------
# DIMENSI
# --------------------------------------------------------------------------
def build_dim_geo(silver: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """dim_geo dari Silver dim_geography + dim_province + dim_regency.

    D1-f (disetujui manusia 2026-12-07): primary key memakai surrogate
    deterministik dengan grain terbukti unik:
      * berkode  -> (geography_level, geography_code)
      * tanpa kode -> (geography_level, parent_code, geography_name mentah)
    Kolom `key_basis` mencatat dasar key tiap baris. Baris tanpa kode memakai
    nama mentah, bukan `geography_name_key` ternormalisasi, karena yang
    terakhir menghasilkan 91 grup duplikat pada 2.682 baris district.
    """
    geo = silver["dim_geography"].copy()
    prov = silver["dim_province"].copy()
    reg = silver["dim_regency"].copy()

    prov_map = dict(zip(prov["province_code"], prov["province_name"]))
    reg_map = dict(zip(reg["regency_code"], reg["regency_name"]))
    reg_prov = dict(zip(reg["regency_code"], reg["province_code"]))

    df = pd.DataFrame()
    df["geography_level"] = geo["geography_level"].astype("string")
    df["geography_code"] = geo["geography_code"].astype("string")
    df["geography_name"] = geo["geography_name"].astype("string")
    df["parent_geography_code"] = geo["parent_code"].astype("string")
    df["parent_geography_name"] = geo["parent_name"].astype("string")
    df["valid_from"] = geo["valid_from"].astype("string")
    df["valid_to"] = geo["valid_to"].astype("string")
    df["source"] = geo["source"].astype("string")
    df["reference_year"] = geo["reference_year"].astype("Int64")
    df["validation_status"] = geo["validation_status"].astype("string")

    df["geography_name_norm"] = df["geography_name"].map(
        lambda v: None if pd.isna(v) else norm_name(v)
    )
    df["geography_name_key"] = df["geography_name_norm"]

    # province_code / province_name per level
    prov_code = []
    prov_name = []
    for lvl, code, parent in zip(
        df["geography_level"], df["geography_code"], df["parent_geography_code"]
    ):
        if lvl == "province":
            prov_code.append(code)
            prov_name.append(prov_map.get(code))
        elif lvl == "regency":
            pc = reg_prov.get(code)
            prov_code.append(pc)
            prov_name.append(prov_map.get(pc) if pc else None)
        elif lvl == "district":
            pc = reg_prov.get(parent) if pd.notna(parent) else None
            prov_code.append(pc)
            prov_name.append(prov_map.get(pc) if pc else None)
        else:  # national
            prov_code.append(None)
            prov_name.append(None)
    df["province_code"] = pd.Series(prov_code, index=df.index).astype("string")
    df["province_name"] = pd.Series(prov_name, index=df.index).astype("string")

    df["master_vintage"] = df["geography_level"].map(
        lambda lvl: None if lvl == "district" else MASTER_VINTAGE
    ).astype("string")

    df["is_official_code"] = df["validation_status"].eq("verified")
    df["join_eligible"] = df["is_official_code"] & df["geography_level"].isin(
        ["national", "province", "regency"]
    )
    df["is_unmapped_renamed"] = df["validation_status"].eq("unmatched_code")

    # key basis per baris
    key_basis = []
    for lvl, code, parent, pname, name in zip(
        df["geography_level"],
        df["geography_code"],
        df["parent_geography_code"],
        df["parent_geography_name"],
        df["geography_name"],
    ):
        if pd.notna(code):
            key_basis.append("level+geography_code")
        elif pd.notna(parent):
            key_basis.append("level+parent_geography_code+geography_name")
        else:
            key_basis.append("level+parent_geography_name+geography_name")
    df["key_basis"] = key_basis

    parts = []
    for lvl, code, parent, pname, name, kb in zip(
        df["geography_level"],
        df["geography_code"],
        df["parent_geography_code"],
        df["parent_geography_name"],
        df["geography_name"],
        df["key_basis"],
    ):
        if kb == "level+geography_code":
            parts.append((lvl, code))
        elif kb == "level+parent_geography_code+geography_name":
            parts.append((lvl, parent, name))
        else:
            parts.append((lvl, pname, name))
    df["geo_key"] = [surrogate_key("geo", *p) for p in parts]

    df["decision_status"] = "approved_contract_D1f"
    df["regency_name_master"] = df["geography_code"].map(reg_map)

    cols = [
        "geo_key", "geography_level", "geography_code", "geography_name",
        "geography_name_norm", "geography_name_key", "parent_geography_code",
        "parent_geography_name", "province_code", "province_name", "valid_from",
        "valid_to", "master_vintage", "source", "reference_year",
        "validation_status", "is_official_code", "join_eligible",
        "is_unmapped_renamed", "key_basis", "decision_status",
    ]
    return df[cols]


def build_dim_wilayah_successor(silver: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Tabel metadata suksesor wilayah (D1 + D1-e). Tidak membuat kode baru."""
    reg = silver["dim_regency"]
    reg_map = dict(zip(reg["regency_code"], reg["regency_name"]))
    reg_prov = dict(zip(reg["regency_code"], reg["province_code"]))
    pay = payload_labels()

    rows = []
    for nama_baru, nama_lama, kode in SUCCESSOR_CANDIDATES:
        if nama_baru == "Toba":
            jenis = "ganti_nama_metadata_saja"
            confidence = "tinggi"
            status = "metadata_only_no_join_impact"
            dampak = (
                "Nol: label 'Toba' tidak pernah muncul di sumber nilai; PDF memakai "
                "'Kab. Toba Samosir' dan 'Kab. Samosir' yang keduanya sudah terpetakan."
            )
        else:
            jenis = "ganti_nama_gabungan_tanpa_kode_terpisah"
            confidence = "rendah"
            status = "unmapped_vintage_2026_renamed"
            dampak = (
                "Tidak boleh dipakai sebagai kunci join; baris terkait tetap "
                "geography_status='unmapped_vintage_2026_renamed'."
            )
        rows.append({
            "nama_baru": nama_baru,
            "nama_lama": nama_lama,
            "kode_lama": kode,
            "bukti_sumber": (
                f"BPS Statistics Table {PAYLOAD_VINTAGE} label "
                f"(vervar[{kode}].label = \"{pay.get(kode, nama_lama)}\")"
            ),
            "cakupan_tidak_terdefinisi": True,
            "status_terpetakan": status,
            "master_vintage": MASTER_VINTAGE,
            "jenis_perubahan": jenis,
            "confidence": confidence,
            "join_eligible": False,
            "dampak_join": dampak,
            "source": "D1 (docs/gold_human_decision_review.md §1.2)",
        })

    for nama, kode_payload, kode_master in PAPUA_GANTI_KODE:
        rows.append({
            "nama_baru": nama,
            "nama_lama": nama,
            "kode_lama": kode_master,
            "bukti_sumber": (
                f"BPS Statistics Table {PAYLOAD_VINTAGE} label (kode payload {kode_payload}) "
                f"vs master v1 (kode {kode_master}); nama identik, kode berbeda"
            ),
            "cakupan_tidak_terdefinisi": True,
            "status_terpetakan": "not_mapped_code_change_only",
            "master_vintage": MASTER_VINTAGE,
            "jenis_perubahan": "ganti_kode",
            "confidence": "sedang",
            "join_eligible": False,
            "dampak_join": (
                "Nihil saat ini: Silver konsisten memakai kode master v1 dan kode baru "
                "tidak punya baris data. Perubahan kode tidak otomatis berarti pemetaan."
            ),
            "source": "D1-e (docs/gold_human_decision_review.md §1.3)",
        })

    for kode, nama_baru, nama_lama in LABEL_PEMENDEKAN:
        rows.append({
            "nama_baru": nama_baru,
            "nama_lama": nama_lama,
            "kode_lama": kode,
            "bukti_sumber": (
                f"BPS Statistics Table {PAYLOAD_VINTAGE} label "
                f"(vervar[{kode}].label = \"{pay.get(kode, nama_baru)}\")"
            ),
            "cakupan_tidak_terdefinisi": False,
            "status_terpetakan": "mapped_same_code",
            "master_vintage": MASTER_VINTAGE,
            "jenis_perubahan": "label_pemendekan",
            "confidence": "tinggi",
            "join_eligible": False,
            "dampak_join": "Tidak ada celah data; kode wilayah tidak berubah.",
            "source": "D1 (docs/gold_decision_freeze.md)",
        })

    df = pd.DataFrame(rows)
    df["nama_lama_canonical"] = df["kode_lama"].map(reg_map)
    df["provinsi_kode_lama"] = df["kode_lama"].map(reg_prov)
    df["successor_key"] = [
        surrogate_key("succ", a, b) for a, b in zip(df["nama_baru"], df["nama_lama"])
    ]
    df["decision_status"] = "approved_contract_D1"
    cols = [
        "successor_key", "nama_baru", "nama_lama", "kode_lama",
        "nama_lama_canonical", "provinsi_kode_lama", "bukti_sumber",
        "cakupan_tidak_terdefinisi", "status_terpetakan", "master_vintage",
        "jenis_perubahan", "confidence", "join_eligible", "dampak_join",
        "source", "decision_status",
    ]
    return df[cols]


def build_dim_period(silver: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """dim_period terunified: quarter (BI) + month (Tapera) + annual (BPS)."""
    q = silver["dim_period"].copy()
    rows = []
    for r in q.itertuples():
        rows.append({
            "period_type": "quarter",
            "period_key": r.period,
            "year": int(r.year),
            "quarter": int(r.quarter),
            "quarter_label": r.quarter_label,
            "month": None,
            "period_label": f"Q{int(r.quarter)} {int(r.year)}",
            "is_period_end": bool(r.is_quarter_end),
            "source_institution": r.source_institution,
        })

    months = sorted(silver["fact_supply_event"]["bulan"].dropna().astype(str).unique())
    for m in months:
        y, mm = int(m[:4]), int(m[5:7])
        rows.append({
            "period_type": "month",
            "period_key": m,
            "year": y,
            "quarter": None,
            "quarter_label": None,
            "month": mm,
            "period_label": f"{m}",
            "is_period_end": mm == 12,
            "source_institution": "BP Tapera",
        })

    years = set()
    for key in ("fact_housing_backlog", "fact_housing_condition", "fact_socioeconomic"):
        years |= set(int(v) for v in silver[key]["observation_year"].dropna().unique())
    for y in sorted(years):
        rows.append({
            "period_type": "annual",
            "period_key": str(y),
            "year": y,
            "quarter": None,
            "quarter_label": None,
            "month": None,
            "period_label": str(y),
            "is_period_end": True,
            "source_institution": "BPS",
        })

    df = pd.DataFrame(rows)
    # period_index dihitung ulang mulai 1 per period_type (Silver mulai 8073).
    df = df.sort_values(["period_type", "year", "quarter", "month"], kind="mergesort")
    df["period_index"] = df.groupby("period_type").cumcount() + 1
    df["period_key_id"] = [
        surrogate_key("per", t, k) for t, k in zip(df["period_type"], df["period_key"])
    ]
    df["quarter"] = df["quarter"].astype("Int64")
    df["month"] = df["month"].astype("Int64")
    df["year"] = df["year"].astype("Int64")
    df["decision_status"] = "approved_contract_D1"
    cols = [
        "period_key_id", "period_type", "period_key", "year", "quarter",
        "quarter_label", "month", "period_label", "period_index",
        "is_period_end", "source_institution", "decision_status",
    ]
    return df[cols]


# --------------------------------------------------------------------------
# FACT
# --------------------------------------------------------------------------
def _geo_flags(geo: pd.DataFrame) -> dict[str, tuple[bool, bool]]:
    """Kode terverifikasi -> (is_official_code, join_eligible)."""
    out = {}
    for r in geo.itertuples():
        if r.geography_code is not None and pd.notna(r.geography_code):
            out[r.geography_code] = (bool(r.is_official_code), bool(r.join_eligible))
    return out


def _series_type(level, geography_level, geography_match_status) -> str:
    """series_type: national | city | multi_city_aggregate.

    Aturan: level Silver 'national' -> national; geography_level 'regency' ->
    city (seri per kota); sisanya (GABUNGAN 18 KOTA, JABODEBEK-BANTEN) ->
    multi_city_aggregate karena mencakup lebih dari satu wilayah.
    """
    if level == "national" or geography_level == "national":
        return "national"
    if geography_level == "regency":
        return "city"
    return "multi_city_aggregate"


def build_price_index(silver, geo) -> pd.DataFrame:
    src = silver["fact_price_index"].copy()
    flags = _geo_flags(geo)
    ptype = silver["dim_property_type"]
    label_map = dict(zip(ptype["building_type"], ptype["building_type_label"]))
    per = silver["dim_period"]
    per_map = dict(zip(per["period"], zip(per["year"], per["quarter"])))

    df = pd.DataFrame()
    df["area"] = src["area"].astype("string")
    df["area_label_variant"] = src["area_label_variant"].astype("string")
    df["area_label_source"] = src["area_label_source"].astype("string")
    df["series_type"] = [
        _series_type(l, g, s)
        for l, g, s in zip(src["level"], src["geography_level"], src["geography_match_status"])
    ]
    df["geography_level"] = src["geography_level"].astype("string")
    df["geography_code"] = src["geography_code"].astype("string")
    df["geography_name"] = src["matched_official_name"].astype("string")
    df["geography_match_status"] = src["geography_match_status"].astype("string")
    df["building_type"] = src["building_type"].astype("string")
    df["building_type_label"] = df["building_type"].map(label_map)
    df["period"] = src["period"].astype("string")
    df["vintage"] = src["vintage"].astype("string")
    df["index_value"] = src["index_value"].astype("float64")
    df["base_year"] = src["base_year"].astype("Int64")
    df["index_type"] = src["index_type"].astype("string")
    df["market_segment"] = src["market_segment"].astype("string")
    df["index_constructor"] = "Bank Indonesia"
    df["qc_flag"] = src["qc_flag"].astype("string")
    df["qc_note"] = src["qc_note"].astype("string")

    yq = df["period"].map(per_map)
    df["year"] = yq.map(lambda t: t[0] if t else None).astype("Int64")
    df["quarter"] = yq.map(lambda t: t[1] if t else None).astype("Int64")

    df["source_table"] = "bank_indonesia/fact_price_index"
    df["source_file"] = src["source_file"].astype("string")
    df["source_institution"] = src["source_institution"].astype("string")
    df["source_dataset"] = src["source_dataset"].astype("string")
    df["retrieved_at_utc"] = src["retrieved_at_utc"].astype("string")
    df["metric_class"] = "index_level"
    df["metric_basis"] = "index_value_base_year_2018"
    df["is_stock_snapshot"] = False
    df["decision_status"] = "approved_contract_A"

    codes = df["geography_code"]
    df["is_official_code"] = codes.map(lambda c: flags.get(c, (False, False))[0]).fillna(False)
    df["join_eligible"] = codes.map(lambda c: flags.get(c, (False, False))[1]).fillna(False)

    df["source_row_key"] = [
        source_row_key(a, b, p, v)
        for a, b, p, v in zip(df["area"], df["building_type"], df["period"], df["vintage"])
    ]
    df["price_index_key"] = [
        surrogate_key("pi", a, b, p, v)
        for a, b, p, v in zip(df["area"], df["building_type"], df["period"], df["vintage"])
    ]
    cols = [
        "price_index_key", "source_row_key", "area", "area_label_variant",
        "area_label_source", "series_type", "geography_level", "geography_code",
        "geography_name", "geography_match_status", "is_official_code",
        "join_eligible", "building_type", "building_type_label", "period",
        "year", "quarter", "vintage", "index_value", "base_year", "index_type",
        "market_segment", "index_constructor", "qc_flag", "qc_note",
        "source_table", "source_file", "source_institution", "source_dataset",
        "retrieved_at_utc", "metric_class", "metric_basis", "is_stock_snapshot",
        "decision_status",
    ]
    return df[cols]


def _recompute_growth(index: pd.DataFrame) -> pd.DataFrame:
    """Rekomputasi pertumbuhan dari fact_price_index (aturan D4, algoritma).

    qoq: basis triwulan sebelumnya (Q1 -> Q4 tahun sebelumnya).
    yoy: basis triwulan sama tahun sebelumnya.
    Basis dicari lewat (tahun, kuartal) eksplisit, bukan posisi baris, supaya
    celah periode tidak menggeser basis.
    """
    idx = index[["area", "building_type", "vintage", "period", "index_value"]].copy()
    idx["year"] = idx["period"].str.slice(0, 4).astype(int)
    idx["quarter"] = idx["period"].str.slice(5).astype(int)
    keys = ["area", "building_type", "vintage", "year", "quarter"]

    out = []
    for growth_type in ("qoq", "yoy"):
        base = idx[keys + ["period", "index_value"]].copy()
        if growth_type == "qoq":
            base["prev_quarter"] = base["quarter"] - 1
            base["prev_year"] = base["year"] + (base["quarter"] == 1).astype(int)
        else:
            base["prev_quarter"] = base["quarter"]
            base["prev_year"] = base["year"] - 1
        prev = idx[keys + ["index_value"]].rename(
            columns={"year": "prev_year", "quarter": "prev_quarter",
                     "index_value": "index_base"}
        )
        merged = base.merge(prev, on=keys[:3] + ["prev_year", "prev_quarter"], how="left")
        merged["growth_recomputed_pct"] = (merged["index_value"] / merged["index_base"] - 1) * 100
        part = merged[["area", "building_type", "vintage", "period", "growth_recomputed_pct"]].copy()
        part["growth_type"] = growth_type
        out.append(part)
    return pd.concat(out, ignore_index=True)


def build_price_growth(silver, geo) -> pd.DataFrame:
    src = silver["fact_price_growth"].copy()
    flags = _geo_flags(geo)
    ptype = silver["dim_property_type"]
    label_map = dict(zip(ptype["building_type"], ptype["building_type_label"]))
    per = silver["dim_period"]
    per_map = dict(zip(per["period"], zip(per["year"], per["quarter"])))

    df = pd.DataFrame()
    df["area"] = src["area"].astype("string")
    df["area_label_variant"] = src["area_label_variant"].astype("string")
    df["area_label_source"] = src["area_label_source"].astype("string")
    df["series_type"] = [
        _series_type(None, g, s)
        for g, s in zip(src["geography_level"], src["geography_match_status"])
    ]
    df["geography_level"] = src["geography_level"].astype("string")
    df["geography_code"] = src["geography_code"].astype("string")
    df["geography_name"] = src["matched_official_name"].astype("string")
    df["geography_match_status"] = src["geography_match_status"].astype("string")
    df["building_type"] = src["building_type"].astype("string")
    df["building_type_label"] = df["building_type"].map(label_map)
    df["period"] = src["period"].astype("string")
    df["vintage"] = src["vintage"].astype("string")
    df["growth_type"] = src["growth_type"].astype("string")
    df["growth_value_pct"] = src["growth_value_pct"].astype("float64")
    df["base_year"] = src["base_year"].astype("Int64")
    df["index_constructor"] = "Bank Indonesia"

    yq = df["period"].map(per_map)
    df["year"] = yq.map(lambda t: t[0] if t else None).astype("Int64")
    df["quarter"] = yq.map(lambda t: t[1] if t else None).astype("Int64")

    df["source_table"] = "bank_indonesia/fact_price_growth"
    df["source_file"] = src["source_file"].astype("string")
    df["source_institution"] = src["source_institution"].astype("string")
    df["source_dataset"] = src["source_dataset"].astype("string")
    df["metric_class"] = "growth_rate"
    df["metric_basis"] = "published_growth_pct_vs_recomputed_index"
    df["is_stock_snapshot"] = False

    # retrieved_at_utc tidak ada di Silver fact_price_growth. Diturunkan dari
    # fact_price_index pada source_file yang sama (publikasi BI yang sama),
    # bukan dikarang.
    idx = silver["fact_price_index"]
    rt = dict(zip(idx["source_file"], idx["retrieved_at_utc"]))
    df["retrieved_at_utc"] = df["source_file"].map(rt).astype("string")
    df["retrieved_at_utc_source"] = "derived_from_fact_price_index_same_source_file"

    # --- D4: deteksi anomali rebase (algoritma, bukan hardcode) ------------
    recomputed = _recompute_growth(silver["fact_price_index"])
    merged = df.merge(
        recomputed,
        on=["area", "building_type", "vintage", "period", "growth_type"],
        how="left",
    )
    merged["delta_pp"] = merged["growth_value_pct"] - merged["growth_recomputed_pct"]
    ANOMALY_THRESHOLD_PP = 0.05
    is_anom = merged["delta_pp"].abs() >= ANOMALY_THRESHOLD_PP
    merged["anomaly_flag"] = is_anom.map(
        {True: "anomaly_rebase_2002_2018", False: "none"}
    )
    merged["anomaly_detail"] = merged.apply(
        lambda r: (
            None
            if r["anomaly_flag"] == "none"
            else (
                f"published_growth_pct={r['growth_value_pct']:.6g} vs "
                f"recomputed_growth_pct={r['growth_recomputed_pct']:.6g}; "
                f"delta={r['delta_pp']:.6g} pp (ambang {ANOMALY_THRESHOLD_PP} pp)"
            )
        ),
        axis=1,
    )
    merged["anomaly_severity"] = merged["anomaly_flag"].map(
        {"none": "none", "anomaly_rebase_2002_2018": "material"}
    )
    merged["is_forecasting_eligible"] = ~is_anom
    merged["is_excluded_aggregate_fragment"] = False
    merged["growth_recomputed_pct"] = merged["growth_recomputed_pct"].astype("float64")
    merged["delta_pp"] = merged["delta_pp"].astype("float64")

    # qoq_available: apakah key (area, building_type, period, vintage) punya
    # baris pertumbuhan qoq (ketersediaan seri qoq untuk perbandingan).
    qoq_keys = set(
        zip(
            df.loc[df["growth_type"] == "qoq", "area"],
            df.loc[df["growth_type"] == "qoq", "building_type"],
            df.loc[df["growth_type"] == "qoq", "period"],
            df.loc[df["growth_type"] == "qoq", "vintage"],
        )
    )
    merged["qoq_available"] = [
        k in qoq_keys
        for k in zip(merged["area"], merged["building_type"], merged["period"], merged["vintage"])
    ]

    # qc_flag Silver diteruskan apa adanya; pada 16 baris anomali diganti
    # dengan flag anomali (kontrak B).
    merged["qc_flag"] = src.reset_index(drop=True)["qc_flag"].astype("string")
    merged.loc[is_anom.values, "qc_flag"] = "anomaly_rebase_2002_2018"
    merged["qc_note"] = src.reset_index(drop=True)["qc_note"].astype("string")
    merged["decision_status"] = "approved_contract_D4"

    codes = merged["geography_code"]
    merged["is_official_code"] = codes.map(lambda c: flags.get(c, (False, False))[0]).fillna(False)
    merged["join_eligible"] = codes.map(lambda c: flags.get(c, (False, False))[1]).fillna(False)

    merged["source_row_key"] = [
        source_row_key(a, b, p, v, g)
        for a, b, p, v, g in zip(
            merged["area"], merged["building_type"], merged["period"],
            merged["vintage"], merged["growth_type"],
        )
    ]
    merged["price_growth_key"] = [
        surrogate_key("pg", a, b, p, v, g)
        for a, b, p, v, g in zip(
            merged["area"], merged["building_type"], merged["period"],
            merged["vintage"], merged["growth_type"],
        )
    ]
    cols = [
        "price_growth_key", "source_row_key", "area", "area_label_variant",
        "area_label_source", "series_type", "geography_level", "geography_code",
        "geography_name", "geography_match_status", "is_official_code",
        "join_eligible", "building_type", "building_type_label", "period",
        "year", "quarter", "vintage", "growth_type", "growth_value_pct",
        "base_year", "index_constructor", "anomaly_flag", "anomaly_detail",
        "anomaly_severity", "is_forecasting_eligible",
        "is_excluded_aggregate_fragment", "qoq_available", "growth_recomputed_pct",
        "delta_pp", "qc_flag", "qc_note", "source_table", "source_file",
        "source_institution", "source_dataset", "retrieved_at_utc",
        "retrieved_at_utc_source", "metric_class", "metric_basis",
        "is_stock_snapshot", "decision_status",
    ]
    return merged[cols]


def build_backlog(silver, geo) -> pd.DataFrame:
    src = silver["fact_housing_backlog"].copy()
    flags = _geo_flags(geo)
    df = pd.DataFrame()
    df["geography_level"] = src["geography_level"].astype("string")
    df["geography_code"] = src["geography_code"].astype("string")
    df["geography_name"] = src["geography_name"].astype("string")
    df["geography_name_source"] = src["geography_name_source"].astype("string")
    df["geography_name_occurrence"] = src["geography_name_occurrence"].astype("Int64")
    df["geography_name_canonical"] = src["matched_official_name"].astype("string")
    df["geography_match_status"] = src["geography_match_status"].astype("string")
    df["candidate_codes"] = src["candidate_codes"].astype("string")
    df["qc_flag"] = src["qc_flag"].astype("string")
    df["backlog_type"] = src["backlog_type"].astype("string")
    df["backlog_type_label"] = df["backlog_type"].map(BACKLOG_TYPE_LABEL)
    df["observation_year"] = src["observation_year"].astype("Int64")
    df["observation_period_type"] = "annual"
    df["frequency"] = src["frequency"].astype("string")
    df["backlog_pct"] = src["value_pct"].astype("float64")
    df["backlog_households_thousand"] = src["households_thousand"].astype("float64")
    df["value_pct_status"] = src["value_pct_status"].astype("string")
    df["households_thousand_status"] = src["households_thousand_status"].astype("string")
    df["unit_pct"] = src["unit_pct"].astype("string")
    df["unit_households"] = src["unit_households"].astype("string")
    df["indicator_definition"] = src["indicator_definition"].astype("string")
    df["extraction_status"] = src["extraction_status"].astype("string")
    df["source_page"] = src["source_page"].astype("Int64")
    df["source_line"] = src["source_line"].astype("Int64")
    df["source_text"] = src["source_text"].astype("string")
    df["source_table"] = src["source_table"].astype("string")
    df["source_file"] = src["source_file"].astype("string")
    df["source_institution"] = src["source_institution"].astype("string")
    df["source_publication"] = src["source_publication"].astype("string")
    df["retrieved_at_utc"] = src["retrieved_at_utc"].astype("string")
    df["metric_class"] = "housing_backlog_share"
    df["metric_basis"] = "backlog_1_and_backlog_2_not_additive"
    df["is_stock_snapshot"] = False

    status_map = {
        "matched": "mapped_official_code",
        "ambiguous_truncated_name": "unmapped_truncated_source_label",
        "unmatched": "unmapped_vintage_2026_renamed",
    }
    df["geography_status"] = df["geography_match_status"].map(status_map)
    df["name_match_method"] = df["geography_match_status"].map(
        {"matched": "official_code"}
    ).fillna("unmatched")
    df["is_source_value_missing"] = (
        df["value_pct_status"].str.startswith("missing", na=False)
        | df["households_thousand_status"].str.startswith("missing", na=False)
    )
    df["is_national_aggregate"] = df["geography_level"].eq("national")
    df["coverage_denominator"] = df["geography_level"].map(
        {"regency": 514, "province": 39, "national": 39}
    ).astype("Int64")
    df["coverage_note"] = (
        COVERAGE_SENTENCE
        + " Cakupan penyebut: 514 kabupaten/kota untuk level regency, "
        "39 baris provinsi/Indonesia untuk level province dan national."
    )

    codes = df["geography_code"]
    df["is_official_code"] = codes.map(lambda c: flags.get(c, (False, False))[0]).fillna(False)
    df["join_eligible"] = codes.map(lambda c: flags.get(c, (False, False))[1]).fillna(False)
    df["decision_status"] = "approved_contract_D2"

    df["source_row_key"] = [
        source_row_key(l, n, o, b, y)
        for l, n, o, b, y in zip(
            df["geography_level"], df["geography_name"], df["geography_name_occurrence"],
            df["backlog_type"], df["observation_year"],
        )
    ]
    df["backlog_key"] = [
        surrogate_key("hb", l, n, o, b, y)
        for l, n, o, b, y in zip(
            df["geography_level"], df["geography_name"], df["geography_name_occurrence"],
            df["backlog_type"], df["observation_year"],
        )
    ]
    cols = [
        "backlog_key", "source_row_key", "geography_level", "geography_code",
        "geography_name", "geography_name_source", "geography_name_occurrence",
        "geography_name_canonical", "geography_match_status", "geography_status",
        "candidate_codes", "name_match_method", "is_official_code", "join_eligible",
        "backlog_type", "backlog_type_label", "observation_year",
        "observation_period_type", "frequency", "backlog_pct",
        "backlog_households_thousand", "value_pct_status",
        "households_thousand_status", "is_source_value_missing", "unit_pct",
        "unit_households", "indicator_definition", "coverage_denominator",
        "coverage_note", "is_national_aggregate", "qc_flag", "extraction_status",
        "source_page", "source_line", "source_text", "source_table", "source_file",
        "source_institution", "source_publication", "retrieved_at_utc",
        "metric_class", "metric_basis", "is_stock_snapshot", "decision_status",
    ]
    return df[cols]


def build_condition(silver, geo) -> pd.DataFrame:
    src = silver["fact_housing_condition"].copy()
    flags = _geo_flags(geo)
    df = pd.DataFrame()
    df["geography_level"] = src["geography_level"].astype("string")
    df["geography_code"] = src["geography_code"].astype("string")
    df["geography_name"] = src["geography_name"].astype("string")
    df["geography_name_canonical"] = src["matched_official_name"].astype("string")
    df["geography_match_status"] = src["geography_match_status"].astype("string")
    df["indicator_code"] = src["indicator_code"].astype("string")
    df["indicator_subcategory"] = src["indicator_subcategory"].astype("string")
    df["indicator_definition"] = src["indicator_definition"].astype("string")
    df["settlement_type"] = src["indicator_subcategory"].where(
        src["geography_level"].eq("settlement_type"), other=None
    ).astype("string")
    df["observation_year"] = src["observation_year"].astype("Int64")
    df["observation_period_type"] = "annual"
    df["is_outlier_year"] = src["observation_year"].eq(2019)
    df["frequency"] = src["frequency"].astype("string")
    df["value"] = src["value"].astype("float64")
    df["unit"] = src["unit"].astype("string")
    df["is_national_aggregate"] = df["geography_level"].eq("national")
    df["source_table"] = src["source_table"].astype("string")
    df["source_file"] = "BPS Statistics Table"
    df["source_publication"] = src["source_publication"].astype("string")
    df["source_institution"] = src["source_institution"].astype("string")
    df["retrieved_at_utc"] = src["retrieved_at_utc"].astype("string")
    df["metric_class"] = "housing_condition_indicator"
    df["metric_basis"] = "bps_survey_observation"
    df["is_stock_snapshot"] = False
    df["name_match_method"] = df["geography_match_status"].map(
        {"matched": "official_code"}
    ).fillna("unmatched")

    codes = df["geography_code"]
    df["is_official_code"] = codes.map(lambda c: flags.get(c, (False, False))[0]).fillna(False)
    df["join_eligible"] = codes.map(lambda c: flags.get(c, (False, False))[1]).fillna(False)
    df["decision_status"] = "approved_contract_D"

    df["source_row_key"] = [
        source_row_key(l, n, i, y)
        for l, n, i, y in zip(
            df["geography_level"], df["geography_name"], df["indicator_code"],
            df["observation_year"],
        )
    ]
    df["condition_key"] = [
        surrogate_key("hc", l, n, i, y)
        for l, n, i, y in zip(
            df["geography_level"], df["geography_name"], df["indicator_code"],
            df["observation_year"],
        )
    ]
    cols = [
        "condition_key", "source_row_key", "geography_level", "geography_code",
        "geography_name", "geography_name_canonical", "geography_match_status",
        "is_official_code", "join_eligible", "name_match_method", "indicator_code",
        "indicator_subcategory", "indicator_definition", "settlement_type",
        "observation_year", "observation_period_type", "is_outlier_year",
        "frequency", "value", "unit", "is_national_aggregate", "source_table",
        "source_file", "source_publication", "source_institution",
        "retrieved_at_utc", "metric_class", "metric_basis", "is_stock_snapshot",
        "decision_status",
    ]
    return df[cols]


def build_socioeconomic(silver, geo) -> pd.DataFrame:
    src = silver["fact_socioeconomic"].copy()
    flags = _geo_flags(geo)
    df = pd.DataFrame()
    df["geography_level"] = src["geography_level"].astype("string")
    df["geography_code"] = src["geography_code"].astype("string")
    df["geography_name"] = src["geography_name"].astype("string")
    df["geography_name_canonical"] = src["matched_official_name"].astype("string")
    df["geography_match_status"] = src["geography_match_status"].astype("string")
    df["entity_type"] = src["geography_level"].astype("string")
    df["entity_type_source"] = "silver_geography_level"
    df["indicator_code"] = src["indicator_code"].astype("string")
    df["indicator_subcategory"] = src["indicator_subcategory"].astype("string")
    df["subcategory_source"] = src["subcategory_source"].astype("string")
    df["indicator_definition"] = src["indicator_definition"].astype("string")
    df["panel_id"] = src["indicator_code"].map(
        {
            "pengeluaran_per_kapita": "per_capita_expenditure",
            "proporsi_milik_dan_sewa": "ownership_share",
        }
    ).astype("string")
    df["observation_year"] = src["observation_year"].astype("Int64")
    df["observation_period_type"] = "annual"
    df["frequency"] = src["frequency"].astype("string")
    df["value"] = src["value"].astype("float64")
    df["unit"] = src["unit"].astype("string")
    df["is_national_aggregate"] = df["geography_level"].eq("national")
    df["source_geography_key"] = src["source_geography_key"].astype("string")
    df["source_table"] = src["source_table"].astype("string")
    df["source_file"] = "BPS Statistics Table"
    df["source_publication"] = src["source_publication"].astype("string")
    df["source_institution"] = src["source_institution"].astype("string")
    df["retrieved_at_utc"] = src["retrieved_at_utc"].astype("string")
    df["metric_class"] = "socioeconomic_indicator"
    df["metric_basis"] = "bps_panel_observation"
    df["is_stock_snapshot"] = False
    df["name_match_method"] = df["geography_match_status"].map(
        {"matched": "official_code"}
    ).fillna("unmatched")

    codes = df["geography_code"]
    df["is_official_code"] = codes.map(lambda c: flags.get(c, (False, False))[0]).fillna(False)
    df["join_eligible"] = codes.map(lambda c: flags.get(c, (False, False))[1]).fillna(False)
    df["decision_status"] = "approved_contract_E"

    df["source_row_key"] = [
        source_row_key(l, n, i, s, y)
        for l, n, i, s, y in zip(
            df["geography_level"], df["geography_name"], df["indicator_code"],
            df["indicator_subcategory"], df["observation_year"],
        )
    ]
    df["socioeconomic_key"] = [
        surrogate_key("so", l, n, i, s, y)
        for l, n, i, s, y in zip(
            df["geography_level"], df["geography_name"], df["indicator_code"],
            df["indicator_subcategory"], df["observation_year"],
        )
    ]
    cols = [
        "socioeconomic_key", "source_row_key", "geography_level", "geography_code",
        "geography_name", "geography_name_canonical", "geography_match_status",
        "is_official_code", "join_eligible", "name_match_method", "entity_type",
        "entity_type_source", "indicator_code", "indicator_subcategory",
        "subcategory_source", "indicator_definition", "panel_id", "observation_year",
        "observation_period_type", "frequency", "value", "unit",
        "is_national_aggregate", "source_geography_key", "source_table",
        "source_file", "source_publication", "source_institution",
        "retrieved_at_utc", "metric_class", "metric_basis", "is_stock_snapshot",
        "decision_status",
    ]
    return df[cols]


SUPPLY_COLUMNS = [
    "Subsidi-Kavling", "Subsidi-Pembangunan", "Subsidi-Dibooking", "Subsidi-Ready",
    "Subsidi-Terjual", "Komersil", "Komersil-Pembangunan", "Komersil-Dibooking",
    "Komersil-Tersedia", "Komersil-Terjual",
]
SUPPLY_GOLD_NAMES = [
    "subsidi_kavling", "subsidi_pembangunan", "subsidi_dibooking", "subsidi_ready",
    "subsidi_terjual", "komersil", "komersil_pembangunan", "komersil_dibooking",
    "komersil_tersedia", "komersil_terjual",
]


REGISTRY_PATH = SILVER / "validation" / "mapping_tapera_geography.csv"
REGENCY_MATCH_METHODS = ("manual_verified", "exact")


def load_validated_regency_mapping() -> tuple[dict, dict]:
    """Registry CACM tervalidasi -> (label kabupaten -> kode, label kecamatan -> kode induk).

    Hanya entri `validation_status='matched'` dengan confidence 1.0 dan
    `match_method` manual_verified/exact yang dipakai. Kode yang berbeda antar
    source_dataset untuk label yang sama dibuang (ambigu).
    """
    if not REGISTRY_PATH.exists():
        return {}, {}
    reg = pd.read_csv(REGISTRY_PATH, dtype=str).fillna("")
    conf = pd.to_numeric(reg["match_confidence"], errors="coerce").fillna(0.0)

    regency = reg[
        (reg["source_level"] == "regency")
        & (reg["validation_status"] == "matched")
        & (reg["match_method"].isin(REGENCY_MATCH_METHODS))
        & (conf >= 1.0)
        & (reg["geography_code"] != "")
        & (reg["matched_official_name"] != "")
    ]
    regency_map: dict[str, str] = {}
    for name, grp in regency.groupby("tapera_region_name"):
        codes = set(grp["geography_code"])
        if len(codes) == 1:
            regency_map[name] = codes.pop()

    district = reg[reg["source_level"] == "district"]
    district_map: dict[str, str] = {}
    for name, grp in district.groupby("tapera_region_name"):
        parents = set(grp["parent_regency_code"]) - {""}
        if len(parents) == 1:
            district_map[name] = parents.pop()
    return regency_map, district_map


def apply_validated_regency_mapping(df: pd.DataFrame, geo: pd.DataFrame) -> pd.DataFrame:
    """Isi regency_code yang NULL dari registry CACM tervalidasi (layer Gold).

    Silver `fact_supply_project_latest` dibangun sebelum registry CACM punya
    entri manual_verified, sehingga baris KAB KOTABARU (24 baris) tertinggal
    tanpa kode. Perbaikan dilakukan di Gold tanpa mengubah Silver.

    Syarat isi (semua harus terpenuhi):
      1. regency_code NULL di Silver;
      2. label kabupaten ada di registry dengan status matched, confidence 1.0,
         match_method manual_verified/exact, dan kode konsisten antar dataset;
      3. bila kecamatan punya entri registry, kode induknya harus sama;
      4. kode hasil ada di dim_geo sebagai regency dengan is_official_code.
    """
    regency_map, district_map = load_validated_regency_mapping()
    if not regency_map:
        df["regency_code_source"] = "silver_fact"
        return df

    official = set(
        geo.loc[
            (geo["geography_level"] == "regency") & (geo["is_official_code"].astype(bool)),
            "geography_code",
        ].dropna()
    )
    candidate = df["kabupaten"].map(regency_map)
    parent = df["kecamatan"].map(district_map)
    eligible = (
        df["regency_code"].isna()
        & candidate.notna()
        & candidate.isin(official)
        & ((parent.isna()) | (parent == candidate))
    )
    df = df.copy()
    df["regency_code"] = df["regency_code"].astype("string")
    df.loc[eligible, "regency_code"] = candidate[eligible]
    df["regency_code_source"] = "silver_fact"
    df.loc[eligible, "regency_code_source"] = "gold_validated_mapping"
    df.loc[eligible, "geography_mapping_status"] = "matched"
    df["geography_mapping_status"] = df["geography_mapping_status"].astype("string")
    return df


def build_supply_project_latest(silver, geo) -> pd.DataFrame:
    src = silver["fact_supply_project_latest"].copy()
    flags = _geo_flags(geo)
    df = pd.DataFrame()
    df["perumahan"] = src["perumahan"].astype("string")
    df["pengembang"] = src["pengembang"].astype("string")
    df["asosiasi"] = src["asosiasi"].astype("string")
    df["provinsi"] = src["provinsi"].astype("string")
    df["province_code"] = src["province_code"].astype("string")
    df["kabupaten"] = src["kabupaten"].astype("string")
    df["regency_code"] = src["regency_code"].astype("string")
    # province_code diambil ulang dari dim_geo (BPS: wilayah -> provinsi),
    # bukan dari Silver. Silver memetakan label Tapera "KEPULAUAN RIAU" ke
    # "Riau" (14), sehingga 461 baris projects Kepulauan Riau tercatat punya
    # province_code Riau. dim_geo memakai pemetaan BPS resmi (21).
    geo_prov = (
        geo[geo["geography_level"].isin(["province", "regency", "district"])
            & geo["geography_code"].notna()]
        .drop_duplicates("geography_code")
        .set_index("geography_code")["province_code"]
    )
    authoritative = df["regency_code"].map(geo_prov)
    df["province_code"] = authoritative.where(authoritative.notna(), df["province_code"])
    df["kecamatan"] = src["kecamatan"].astype("string")
    df["geography_mapping_status"] = src["geography_mapping_status"].astype("string")
    df["tipe_rumah"] = src["tipe_rumah"].astype("string")
    df["state_as_of"] = src["state_as_of"].astype("string")
    df["state_as_of_month"] = src["state_as_of"].astype("string")
    df["state_year"] = df["state_as_of"].str.slice(0, 4).astype("Int64")
    df["total_units_recorded"] = src["total_units_recorded"].astype("float64")
    for src_col, dst_col in zip(SUPPLY_COLUMNS, SUPPLY_GOLD_NAMES):
        df[dst_col] = src[src_col].astype("float64")
    df["data_nature"] = src["data_nature"].astype("string")
    df["metric_class"] = src["metric_class"].astype("string")
    df["metric_class_note"] = src["metric_class_note"].astype("string")
    # D3-g (disetujui manusia 2026-12-07): kosakata Gold eksplisit "bukan stok".
    df["metric_basis"] = "latest_recorded_state_not_stock"
    df["is_stock_snapshot"] = False
    df["note"] = src["note"].astype("string")
    df["source_table"] = "bp_tapera/fact_supply_project_latest"
    df["source_file"] = src["source_file"].astype("string")
    df["source_dataset"] = src["source_dataset"].astype("string")
    df["retrieved_at_utc"] = src["retrieved_at_utc"].astype("string")
    df["state_source_row_id"] = src["event_id"].astype("string")

    # age_months terhadap acuan dataset 2026-11
    ay, am = int(DATASET_AS_OF[:4]), int(DATASET_AS_OF[5:7])
    df["age_months"] = [
        (ay - int(s[:4])) * 12 + (am - int(s[5:7]))
        if pd.notna(s) else None
        for s in df["state_as_of"]
    ]
    df["age_months"] = df["age_months"].astype("Int64")
    df["is_stale"] = df["age_months"] > 12

    # duplikasi nama proyek (Silver hanya menandai 4 baris)
    size = df.groupby("perumahan")["perumahan"].transform("size")
    df["duplicate_group_size"] = size.astype("Int64")
    df["is_duplicate_grain"] = src["duplicate_grain_flag"].fillna(False).astype(bool) | (size > 1)
    df["decision_status"] = "approved_contract_D3_D3g"

    df = apply_validated_regency_mapping(df, geo)
    codes = df["regency_code"]
    df["is_official_code"] = codes.map(lambda c: flags.get(c, (False, False))[0]).fillna(False)
    df["join_eligible"] = codes.map(lambda c: flags.get(c, (False, False))[1]).fillna(False)

    df["source_row_key"] = df["state_source_row_id"]
    df["supply_project_latest_key"] = [
        surrogate_key("spl", p, d, t, k)
        for p, d, t, k in zip(
            df["perumahan"], df["pengembang"], df["tipe_rumah"], df["kecamatan"]
        )
    ]
    cols = (
        ["supply_project_latest_key", "source_row_key", "state_source_row_id",
         "perumahan", "pengembang", "asosiasi", "provinsi", "province_code",
         "kabupaten", "regency_code", "regency_code_source", "kecamatan",
         "geography_mapping_status", "is_official_code", "join_eligible",
         "tipe_rumah", "state_as_of",
         "state_as_of_month", "state_year", "age_months", "is_stale"]
        + SUPPLY_GOLD_NAMES
        + ["total_units_recorded", "is_duplicate_grain", "duplicate_group_size",
           "data_nature", "metric_class", "metric_class_note", "metric_basis",
           "is_stock_snapshot", "note", "source_table", "source_file",
           "source_dataset", "retrieved_at_utc", "decision_status"]
    )
    return df[cols]


def build_geography_exceptions(gold: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Karantina: semua baris Gold yang gagal dipetakan atau karakter khusus."""
    from _gold_lib import now_utc

    rows = []

    def add(source_table, source_row_key_, source_file, exc_type, reason,
            raw_name, raw_code, vintage, count):
        rows.append({
            "source_table": source_table,
            "source_row_key": source_row_key_,
            "source_file": source_file,
            "exception_type": exc_type,
            "exception_reason": reason,
            "raw_region_name": raw_name,
            "raw_geography_code": raw_code,
            "source_vintage": vintage,
            "affected_row_count": count,
            "exception_detected_at_utc": now_utc(),
        })

    bl = gold["gold_housing_backlog"]
    for status, exc in (
        ("unmapped_vintage_2026_renamed", "unmapped_vintage_2026_renamed"),
        ("unmapped_truncated_source_label", "unmapped_truncated_source_label"),
    ):
        part = bl[bl["geography_status"] == status]
        for (name, codes), grp in part.groupby(["geography_name", "candidate_codes"], dropna=False):
            add(
                "gold_housing_backlog",
                grp.iloc[0]["source_row_key"],
                grp.iloc[0]["source_file"],
                exc,
                (
                    "Label sumber tidak punya kode wilayah resmi yang dapat dibuktikan; "
                    "nilai tetap NULL, tidak dipaksakan ke satu kode."
                ),
                name,
                codes,
                str(grp.iloc[0]["observation_year"]),
                int(len(grp)),
            )

    hc = gold["gold_housing_condition"]
    part = hc[hc["geography_level"] == "settlement_type"]
    if len(part):
        add(
            "gold_housing_condition",
            part.iloc[0]["source_row_key"],
            part.iloc[0]["source_file"],
            "settlement_type_not_mappable",
            "Baris per tipe permukiman, bukan wilayah administratif.",
            "; ".join(sorted(part["settlement_type"].astype(str).unique())),
            None,
            str(part.iloc[0]["observation_year"]),
            int(len(part)),
        )

    for tname in ("gold_price_index", "gold_price_growth"):
        t = gold[tname]
        for status, exc in (
            ("ambiguous_multi_region", "ambiguous_multi_region"),
            ("non_geographic_aggregate", "aggregate_label_fragment"),
        ):
            part = t[t["geography_match_status"] == status]
            for area, grp in part.groupby("area"):
                add(
                    tname,
                    grp.iloc[0]["source_row_key"],
                    grp.iloc[0]["source_file"],
                    exc,
                    (
                        "Seri lintas wilayah: label area mencakup lebih dari satu wilayah "
                        "dan tidak dipetakan ke satu kode wilayah."
                    ),
                    area,
                    None,
                    "; ".join(sorted(grp["vintage"].astype(str).unique())),
                    int(len(grp)),
                )

    pl = gold["gold_supply_project_latest"]
    part = pl[pl["regency_code"].isna()]
    for (kab, prov), grp in part.groupby(["kabupaten", "provinsi"], dropna=False):
        add(
            "gold_supply_project_latest",
            grp.iloc[0]["source_row_key"],
            grp.iloc[0]["source_file"],
            "unmatched_geography",
            "Baris Tapera tanpa kode kabupaten resmi; tidak dipaksa.",
            kab,
            None,
            "; ".join(sorted(grp["state_as_of"].astype(str).unique())),
            int(len(grp)),
        )

    pg = gold["gold_price_growth"]
    part = pg[pg["anomaly_flag"] != "none"]
    for (area, period), grp in part.groupby(["area", "period"], dropna=False):
        add(
            "gold_price_growth",
            grp.iloc[0]["source_row_key"],
            grp.iloc[0]["source_file"],
            "known_source_anomaly",
            "Anomali rebase sumber: selisih pertumbuhan terhadap rekomputasi indeks "
            ">= 0,05 poin persen; nilai sumber tidak diubah.",
            area,
            grp.iloc[0]["geography_code"],
            "; ".join(sorted(grp["vintage"].astype(str).unique())),
            int(len(grp)),
        )

    df = pd.DataFrame(rows)
    if len(df):
        df = df.sort_values(
            ["source_table", "exception_type", "raw_region_name"], kind="mergesort"
        ).reset_index(drop=True)
    return df
