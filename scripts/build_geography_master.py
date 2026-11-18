"""Build the geographic master (dim_province, dim_regency, dim_district, dim_geography).

Source of official codes (verified, all from official publishers):
  * Province codes (2 digit) and regency/city codes (4 digit) come from the BPS
    Statistics Table payloads stored in data/raw/bps/statistics_tables/ - these are
    the identifiers BPS itself publishes (514 kabupaten/kota, 38 provinsi).
  * District (kecamatan) names come from BP Tapera SUP-001.  Official kecamatan
    codes are NOT obtainable in this environment (kemendagri.go.id and
    kodewilayah.bps.go.id do not resolve here, BPS has no machine readable code
    list), so district rows carry NO invented code: geography_code stays NULL and
    validation_status records the mapping outcome.

Mapping of Tapera region names to official codes uses Code-Anchored Candidate
Matching (scripts/_geography_cacm.py): codes come only from the BPS master v1
registry, the Kabupaten/Kota distinction is part of the match key, ambiguous
candidates and cross-province candidates are rejected instead of being forced,
and every row keeps a machine-readable status plus a reason (details in
data/audit/geography_mapping_audit.csv).

Run: python3 scripts/build_geography_master.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd

from _geography_cacm import (
    ProvinceRegistry,
    Registry,
    load_payload_labels,
    match_regency,
    parse_name,
    tokenize,
)
from _silver_lib import (
    AUDIT,
    PROCESSED,
    RAW,
    SILVER,
    json_dump,
    log,
    now_utc,
    spark_df,
    spark_session,
    write_csv,
    write_dataframe_pandas,
    write_table,
)

DIMS = SILVER / "dimensions"
BPS_TABLES = RAW / "bps" / "statistics_tables"
KABKOTA_TABLE = "hunian_layak_per_kabupaten_kota_persen.json"
PROVINSI_TABLE = "hunian_layak_per_provinsi_persen.json"
PAYLOAD_LABELS = BPS_TABLES / "pengeluaran_per_kapita_disesuaikan_metode_baru.json"

SOURCE_BPS = "BPS Statistics Table (kode wilayah BPS)"
SOURCE_TAPERA = "BP Tapera SUP-001 (nama kecamatan; kode resmi tidak tersedia di lingkungan ini)"
REFERENCE_YEAR_BPS = 2025
REFERENCE_YEAR_TAPERA = 2026
VALID_FROM = f"{REFERENCE_YEAR_BPS}-01-01"


def bps_wilayah(csv_name: str, code_len: int) -> list[tuple[str, str]]:
    """(code, label) pairs decoded from the BPS statistics-table payload.

    The raw payload key encodes the BPS wilayah code first (2 digit for a
    province, 4 digit for a regency/city), the label comes from the BPS
    dimension list.  The decoded long table in data/processed/bps_tables keeps
    both, so no network call is needed here.
    """
    path = PROCESSED / "bps_tables" / csv_name
    df = pd.read_csv(path)
    pairs = []
    for row in df.itertuples():
        code = str(row.kode_mentah)[:code_len]
        pairs.append((code, str(row.wilayah).strip()))
    return pairs


def tapera_districts() -> pd.DataFrame:
    """Distinct (provinsi, kabupaten, kecamatan) from SUP-001 - names only."""
    path = next(RAW.glob("bp_tapera/sup-001*.csv"))
    df = pd.read_csv(path, encoding="utf-8-sig", sep=None, engine="python", usecols=range(7))
    df.columns = [
        "provinsi", "kabupaten", "asosiasi", "kecamatan",
        "pengembang", "perumahan", "tipe_rumah",
    ][: df.shape[1]]
    out = (
        df[["provinsi", "kabupaten", "kecamatan"]]
        .drop_duplicates()
        .sort_values(["provinsi", "kabupaten", "kecamatan"])
        .reset_index(drop=True)
    )
    out["kecamatan"] = out["kecamatan"].astype(str).str.strip()
    return out


def main() -> None:
    log("=== build_geography_master ===")
    checksums = __import__("_silver_lib").verify_raw_checksums()
    log(f"raw checksum verification: checked={checksums['checked']} ok={checksums['ok']} "
        f"mismatch={checksums['mismatch']} missing={checksums['missing']}")

    # ---------------------------------------------------------------- provinces
    prov_pairs = bps_wilayah("hunian_layak_per_provinsi_persen.csv", 2)
    provinces = []
    for code, label in prov_pairs:
        if len(code) != 2 or code == "99":
            continue  # '99' = Indonesia aggregate, not a province
        provinces.append(
            {
                "province_code": code,
                "province_name": label,
                "geography_level": "province",
                "valid_from": VALID_FROM,
                "valid_to": None,
                "source": SOURCE_BPS,
                "reference_year": REFERENCE_YEAR_BPS,
                "validation_status": "verified",
            }
        )
    prov_df = pd.DataFrame(provinces).drop_duplicates("province_code").sort_values("province_code")

    # ------------------------------------------------------------------ regencies
    kab_pairs = bps_wilayah("hunian_layak_per_kabupaten_kota_persen.csv", 4)
    regencies = []
    for code, label in kab_pairs:
        if len(code) != 4:
            continue
        regencies.append(
            {
                "regency_code": code,
                "regency_name": label,
                "province_code": code[:2],
                "geography_level": "regency",
                "valid_from": VALID_FROM,
                "valid_to": None,
                "source": SOURCE_BPS,
                "reference_year": REFERENCE_YEAR_BPS,
                "validation_status": "verified",
            }
        )
    reg_df = pd.DataFrame(regencies).drop_duplicates("regency_code").sort_values("regency_code")

    orphan = sorted(set(reg_df["province_code"]) - set(prov_df["province_code"]))
    log(f"province codes={len(prov_df)} regency codes={len(reg_df)} "
        f"regency->province orphans={orphan}")

    # ------------------------------------------------------------------ districts
    dist_raw = tapera_districts()

    # Code-Anchored Candidate Matching: kode hanya dari registry master v1.
    if not PAYLOAD_LABELS.exists():
        raise RuntimeError(f"payload label BPS tidak ditemukan: {PAYLOAD_LABELS}")
    payload_labels = load_payload_labels(PAYLOAD_LABELS)
    registry = Registry(
        {r.regency_code: r.regency_name for r in reg_df.itertuples()},
        payload_labels,
    )
    prov_registry = ProvinceRegistry(
        {r.province_code: r.province_name for r in prov_df.itertuples()},
        payload_labels,
    )
    log(f"CACM: registry={len(registry.master)} kode, alias payload={len(registry.payload)}, "
        f"konflik tipe={len(registry.type_conflicts)}")

    districts = []
    audit_rows = []
    for row in dist_raw.itertuples():
        prov_code, prov_method, prov_cands = prov_registry.resolve(row.provinsi)
        match = match_regency(registry, row.kabupaten, prov_code)
        districts.append(
            {
                "district_code": None,
                "district_name": row.kecamatan,
                "regency_code": match.code,
                "regency_name_tapera": row.kabupaten,
                "province_code": prov_code,
                "province_name_tapera": row.provinsi,
                "geography_level": "district",
                "valid_from": f"{REFERENCE_YEAR_TAPERA}-01-01",
                "valid_to": None,
                "source": SOURCE_TAPERA,
                "reference_year": REFERENCE_YEAR_TAPERA,
                "validation_status": match.dim_status,
            }
        )
        reg_type, reg_core = parse_name(row.kabupaten)
        audit_rows.append(
            {
                "source_dataset": "tapera_sup001",
                "source_level": "district",
                "district_name": row.kecamatan,
                "province_name_source": row.provinsi,
                "province_code": prov_code,
                "province_match_method": prov_method,
                "province_candidates": ",".join(prov_cands),
                "regency_name_source": row.kabupaten,
                "regency_type": reg_type,
                "regency_core": reg_core,
                "regency_code": match.code,
                "regency_name_official": registry.master.get(match.code) if match.code else None,
                "match_status": match.status,
                "match_tier": match.tier,
                "match_method": match.reason,
                "alias_used": match.alias_label,
                "alias_origin": match.alias_origin,
                "candidate_codes": ",".join(match.candidates),
                "validation_status": match.dim_status,
                "reason": match.reason,
            }
        )
    dist_all = pd.DataFrame(districts)
    audit_all = pd.DataFrame(audit_rows)
    keep = ~dist_all.duplicated(["district_name", "regency_code"])
    dist_df = dist_all.loc[keep].reset_index(drop=True)
    audit_df = audit_all.loc[keep].reset_index(drop=True)
    log(f"district rows={len(dist_df)} with_regency={dist_df['regency_code'].notna().sum()} "
        f"without_regency={dist_df['regency_code'].isna().sum()}")
    log(f"CACM status district: {dist_df['validation_status'].value_counts().to_dict()}")

    # ---------------------------------------------------------------- dim_geography
    geo_rows = [
        {
            "geography_level": "national",
            "geography_code": "99",
            "geography_name": "Indonesia",
            "parent_code": None,
            "parent_name": None,
            "valid_from": f"{REFERENCE_YEAR_BPS}-01-01",
            "valid_to": None,
            "source": SOURCE_BPS,
            "reference_year": REFERENCE_YEAR_BPS,
            "validation_status": "verified",
        }
    ]
    for r in prov_df.itertuples():
        geo_rows.append(
            {
                "geography_level": "province",
                "geography_code": r.province_code,
                "geography_name": r.province_name,
                "parent_code": None,
                "parent_name": None,
                "valid_from": r.valid_from,
                "valid_to": r.valid_to,
                "source": r.source,
                "reference_year": r.reference_year,
                "validation_status": r.validation_status,
            }
        )
    for r in reg_df.itertuples():
        geo_rows.append(
            {
                "geography_level": "regency",
                "geography_code": r.regency_code,
                "geography_name": r.regency_name,
                "parent_code": r.province_code,
                "parent_name": next(
                    (p.province_name for p in prov_df.itertuples() if p.province_code == r.province_code),
                    None,
                ),
                "valid_from": r.valid_from,
                "valid_to": r.valid_to,
                "source": r.source,
                "reference_year": r.reference_year,
                "validation_status": r.validation_status,
            }
        )
    for r in dist_df.itertuples():
        geo_rows.append(
            {
                "geography_level": "district",
                "geography_code": None,
                "geography_name": r.district_name,
                "parent_code": r.regency_code,
                "parent_name": r.regency_name_tapera,
                "valid_from": r.valid_from,
                "valid_to": r.valid_to,
                "source": r.source,
                "reference_year": r.reference_year,
                "validation_status": r.validation_status,
            }
        )
    geo_df = pd.DataFrame(geo_rows)

    # ------------------------------------------------------------------- persist
    spark = spark_session("build-geography-master")
    try:
        write_table(spark_df(spark, prov_df), DIMS / "dim_province")
        write_table(spark_df(spark, reg_df), DIMS / "dim_regency")
        write_table(spark_df(spark, dist_df), DIMS / "dim_district")
        write_table(spark_df(spark, geo_df), DIMS / "dim_geography")
        for name, df in (
            ("dim_province", prov_df), ("dim_regency", reg_df),
            ("dim_district", dist_df), ("dim_geography", geo_df),
        ):
            write_csv(spark_df(spark, df), DIMS / f"{name}.csv")
    finally:
        spark.stop()

    write_dataframe_pandas(audit_df, AUDIT / "geography_mapping_audit.csv")

    json_dump(
        {
            "built_at_utc": now_utc(),
            "sources": {
                "province_and_regency_codes": SOURCE_BPS,
                "district_names": SOURCE_TAPERA,
            },
            "reference_year": {"bps": REFERENCE_YEAR_BPS, "tapera": REFERENCE_YEAR_TAPERA},
            "mapping_algorithm": {
                "name": "CACM (Code-Anchored Candidate Matching)",
                "module": "scripts/_geography_cacm.py",
                "code_registry": "BPS master v1 (514 kabupaten/kota, 38 provinsi)",
                "alias_source": "payload BPS 2026-11-05 (hanya untuk kode yang ada di registry)",
                "rules": [
                    "kode hanya dari registry master v1; tidak ada kode yang ditebak",
                    "tipe KAB/KOTA adalah bagian dari kunci pencocokan",
                    "kandidat ambigu ditolak (tidak ada last-wins)",
                    "kandidat lintas provinsi ditolak",
                    "nama gabungan payload 'X / Y' tidak dipaksa menjadi kode",
                ],
                "registry_codes": len(registry.master),
                "payload_aliases_used": len(registry.payload),
                "payload_codes_excluded_outside_registry": len(payload_labels) - len(registry.payload),
                "type_conflicts": registry.type_conflicts,
                "pending_combined_names": registry.pending_names,
                "district_status_counts": {
                    k: int(v) for k, v in dist_df["validation_status"].value_counts().items()
                },
                "district_match_tier_counts": {
                    str(k): int(v) for k, v in audit_df["match_tier"].value_counts().items()
                },
            },
            "counts": {
                "dim_province": int(len(prov_df)),
                "dim_regency": int(len(reg_df)),
                "dim_district": int(len(dist_df)),
                "dim_geography": int(len(geo_df)),
                "district_with_regency": int(dist_df["regency_code"].notna().sum()),
                "district_without_regency": int(dist_df["regency_code"].isna().sum()),
                "regency_without_province": len(orphan),
            },
            "raw_checksums": checksums,
            "limitations": [
                "Kode kecamatan resmi tidak tersedia di lingkungan ini (host Kemendagri dan "
                "kodewilayah.bps.go.id tidak resolve); dim_district geography_code sengaja NULL.",
                "Nama wilayah BPS mengikuti ejaan BPS; Tapera memakai nama dengan prefiks KAB/KOTA.",
                "Tiga wilayah (Toba, Pasangkayu, Kepulauan Tanimbar) tidak punya kode BPS "
                "terpisah pada snapshot sumber; barisnya tetap NULL dengan alasan tercatat.",
            ],
        },
        AUDIT / "geography_master_build.json",
    )
    log("build_geography_master selesai")


if __name__ == "__main__":
    main()
