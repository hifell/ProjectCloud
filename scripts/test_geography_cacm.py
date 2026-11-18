"""Regression test remediasi geografi Silver (CACM - Code-Anchored Candidate Matching).

Dua mode:
  --unit    : uji algoritma murni (tanpa Spark) - dipakai SEBELUM rebuild.
  --silver  : uji tabel Silver yang sudah di-rebuild (Delta read-back).

Uji unit menutupi: parsing tipe KAB/KOTA, token normal, penanganan konflik tipe
(Kotabaru 6302), label gabungan payload, penolakan kandidat ambigu, penolakan
konflik provinsi, dan konstanta emas hasil pemetaan sumber.

Jalankan: python3 scripts/test_geography_cacm.py --unit
          python3 scripts/test_geography_cacm.py --silver
Keluar dengan kode != 0 bila ada test yang gagal.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

from _geography_cacm import (  # noqa: E402
    STATUS_AMBIGUOUS,
    STATUS_CONFLICT,
    STATUS_MATCHED,
    STATUS_UNRESOLVED,
    TYPE_KAB,
    TYPE_KOTA,
    ProvinceRegistry,
    Registry,
    alias_type,
    load_payload_labels,
    match_regency,
    parse_name,
    tokenize,
)
from _silver_lib import AUDIT, PROCESSED, RAW, SILVER, now_utc  # noqa: E402

RESULTS: list[dict] = []

GOLDEN_MAPPING = {
    "KAB BANDUNG": "3204",
    "KOTA BANDUNG": "3273",
    "KAB SOLOK": "1303",
    "KOTA BANJAR": "3279",
    "KAB SERANG": "3604",
    "KAB CIREBON": "3209",
    "KAB BOGOR": "3201",
    "KAB KOTABARU": "6302",
    "KOTA ADM JAKARTA SELATAN": "3171",
    "KOTA ADM JAKARTA BARAT": "3174",
    "KAB LABUHANBATU": "1207",
    "KAB PANGKAJENE KEPULAUAN": "7309",
    "KAB KABUPATEN": None,
}

GOLDEN_UNRESOLVED = {"KAB TOBA", "KAB PASANGKAYU", "KAB KEPULAUAN TANIMBAR"}


def check(name: str, ok: bool, detail: str, nilai=None) -> bool:
    RESULTS.append({"test": name, "status": "PASS" if ok else "FAIL", "detail": detail, "nilai": nilai})
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    return ok


def load_master_codes() -> dict[str, str]:
    df = pd.read_csv(PROCESSED / "bps_tables" / "hunian_layak_per_kabupaten_kota_persen.csv")
    out = {}
    for row in df.itertuples():
        code = str(row.kode_mentah)
        if len(code) >= 4:
            out[code[:4]] = str(row.wilayah).strip()
    return out


def load_master_provinces() -> dict[str, str]:
    df = pd.read_csv(PROCESSED / "bps_tables" / "hunian_layak_per_provinsi_persen.csv")
    out = {}
    for row in df.itertuples():
        code = str(row.kode_mentah)
        if len(code) >= 2 and code[:2] != "99":
            out[code[:2]] = str(row.wilayah).strip()
    return out


def load_source_districts() -> pd.DataFrame:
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


def run_unit() -> None:
    print("== uji unit CACM ==")
    check("parse_kab_type", parse_name("KAB BANDUNG") == (TYPE_KAB, "BANDUNG"),
          f"parse_name('KAB BANDUNG') = {parse_name('KAB BANDUNG')}")
    check("parse_kota_type", parse_name("KOTA BANDUNG") == (TYPE_KOTA, "BANDUNG"),
          f"parse_name('KOTA BANDUNG') = {parse_name('KOTA BANDUNG')}")
    check("parse_kota_adm_type", parse_name("KOTA ADM JAKARTA SELATAN") == (TYPE_KOTA, "JAKARTA SELATAN"),
          f"parse_name('KOTA ADM JAKARTA SELATAN') = {parse_name('KOTA ADM JAKARTA SELATAN')}")
    check("parse_no_prefix", parse_name("Bandung") == (None, "BANDUNG"),
          f"parse_name('Bandung') = {parse_name('Bandung')}")
    check("token_kepulauan_normalised", tokenize("KEPULAUAN RIAU") == ("KEP", "RIAU"),
          f"tokenize('KEPULAUAN RIAU') = {tokenize('KEPULAUAN RIAU')}")
    check("token_legal_dropped", tokenize("DAERAH ISTIMEWA YOGYAKARTA") == ("YOGYAKARTA",),
          f"tokenize('DAERAH ISTIMEWA YOGYAKARTA') = {tokenize('DAERAH ISTIMEWA YOGYAKARTA')}")
    check("alias_type_kota", alias_type("Kota Bandung") == TYPE_KOTA,
          f"alias_type('Kota Bandung') = {alias_type('Kota Bandung')}")
    check("alias_type_kabupaten", alias_type("Bandung") == TYPE_KAB,
          f"alias_type('Bandung') = {alias_type('Bandung')}")

    master = load_master_codes()
    provs = load_master_provinces()
    payload = load_payload_labels(
        RAW / "bps" / "statistics_tables" / "pengeluaran_per_kapita_disesuaikan_metode_baru.json"
    )
    registry = Registry(master, payload)
    preg = ProvinceRegistry(provs, payload)

    check("registry_size", len(registry.master) == 514,
          f"kode di registry = {len(registry.master)} (master v1)")
    check("payload_outside_registry_excluded", len(payload) - len(registry.payload) == 65,
          f"kode payload di luar registry = {len(payload) - len(registry.payload)} "
          f"(38 xx00 + 26 Papua baru + 9999)")

    conflicts = registry.type_conflicts
    check("type_conflict_recorded", len(conflicts) == 1 and conflicts[0]["code"] == "6302",
          f"konflik tipe master/payload = {[(c['code'], c['master_label'], c['payload_label']) for c in conflicts]}")
    check("kotabaru_master_alias_dropped",
          all(a.origin != "master_v1" for a in registry.aliases["6302"]),
          f"alias 6302 = {[(a.label, a.tipe, a.origin) for a in registry.aliases['6302']]}")
    check("pending_combined_names",
          set(registry.pending_names.values()) == {"Toba", "Pasangkayu", "Kepulauan Tanimbar"},
          f"nama gabungan tanpa kode = {registry.pending_names}")

    # ---- resolusi provinsi
    prov_cases = {
        "DAERAH ISTIMEWA YOGYAKARTA": "34",
        "KEPULAUAN BANGKA BELITUNG": "19",
        "KEPULAUAN RIAU": "21",
        "JAWA BARAT": "32",
    }
    for label, expected in prov_cases.items():
        code, method, _ = preg.resolve(label)
        check(f"province_resolve_{label[:18].replace(' ', '_')}", code == expected,
              f"{label} -> {code} ({method})")

    # ---- kandidat ambigu ditolak
    amb = Registry({"3204": "Bandung", "3273": "Kota Bandung"}, {})
    amb_match = match_regency(amb, "BANDUNG", None)
    check("ambiguous_rejected", amb_match.status == STATUS_AMBIGUOUS and amb_match.code is None,
          f"match_regency('BANDUNG') -> {amb_match.status} {amb_match.candidates}")

    # ---- konflik provinsi ditolak
    conf = Registry({"3204": "Bandung"}, {})
    conf_match = match_regency(conf, "KAB BANDUNG", "63")
    check("cross_province_rejected", conf_match.status == STATUS_CONFLICT and conf_match.code is None,
          f"match_regency('KAB BANDUNG', prov=63) -> {conf_match.status} {conf_match.reason}")

    # ---- tipe tidak boleh dilanggar
    type_match = match_regency(registry, "KOTA BANDUNG", "32")
    check("kota_not_mapped_to_kabupaten", type_match.code == "3273",
          f"'KOTA BANDUNG' -> {type_match.code}")
    type_match = match_regency(registry, "KAB BANDUNG", "32")
    check("kabupaten_not_mapped_to_kota", type_match.code == "3204",
          f"'KAB BANDUNG' -> {type_match.code}")

    # ---- mapping dari sumber nyata
    src = load_source_districts()
    pairs = src[["provinsi", "kabupaten"]].drop_duplicates().reset_index(drop=True)
    results = []
    for row in pairs.itertuples():
        pcode, pmethod, _ = preg.resolve(row.provinsi)
        m = match_regency(registry, row.kabupaten, pcode)
        results.append({
            "provinsi": row.provinsi, "kabupaten": row.kabupaten, "province_code": pcode,
            "province_method": pmethod, "code": m.code, "status": m.status,
            "reason": m.reason, "tier": m.tier, "alias": m.alias_label,
            "alias_origin": m.alias_origin, "candidates": ",".join(m.candidates),
        })
    R = pd.DataFrame(results)

    check("source_pairs_457", len(R) == 457, f"pasangan (provinsi, kabupaten) = {len(R)}")
    check("no_ambiguous_accepted", int((R.status == STATUS_AMBIGUOUS).sum()) == 0,
          f"kandidat ambigu = {int((R.status == STATUS_AMBIGUOUS).sum())}")
    check("no_cross_province_accepted", int((R.status == STATUS_CONFLICT).sum()) == 0,
          f"konflik provinsi = {int((R.status == STATUS_CONFLICT).sum())}")
    unresolved = set(R[R.status != STATUS_MATCHED]["kabupaten"])
    check("unresolved_exactly_3_wilayah", unresolved == GOLDEN_UNRESOLVED,
          f"unresolved = {sorted(unresolved)}")
    check("matched_454", int((R.status == STATUS_MATCHED).sum()) == 454,
          f"terpetakan = {int((R.status == STATUS_MATCHED).sum())}")

    for label, expected in GOLDEN_MAPPING.items():
        if expected is None:
            continue
        got = R[R.kabupaten == label]["code"].unique().tolist()
        check(f"golden_{label.replace(' ', '_')}", got == [expected],
              f"{label} -> {got} (harapan {expected})")

    # ---- tier: tidak ada pencocokan longgar tanpa bukti
    tier_counts = R["tier"].value_counts(dropna=False).to_dict()
    check("tier_evidence_documented", set(R.tier.dropna().unique()) <= {1, 2, 3},
          f"distribusi tier = {tier_counts}")

    R.to_csv(AUDIT / "geography_cacm_expected_mapping.csv", index=False)
    print(f"\ntulis {AUDIT / 'geography_cacm_expected_mapping.csv'}")


def run_silver() -> None:
    print("== uji tabel Silver (Delta read-back) ==")
    from _silver_lib import spark_session

    src = load_source_districts()
    pairs = src[["provinsi", "kabupaten"]].drop_duplicates().reset_index(drop=True)
    master = load_master_codes()
    provs = load_master_provinces()
    payload = load_payload_labels(
        RAW / "bps" / "statistics_tables" / "pengeluaran_per_kapita_disesuaikan_metode_baru.json"
    )
    registry = Registry(master, payload)
    preg = ProvinceRegistry(provs, payload)

    expected = {}
    for row in pairs.itertuples():
        pcode, _, _ = preg.resolve(row.provinsi)
        m = match_regency(registry, row.kabupaten, pcode)
        expected[(row.provinsi, row.kabupaten)] = (m.code, pcode, m.status)

    spark = spark_session("test-geography-cacm")
    try:
        dist = spark.read.format("delta").load(str(SILVER / "dimensions" / "dim_district")).toPandas()
        geo = spark.read.format("delta").load(str(SILVER / "dimensions" / "dim_geography")).toPandas()
        reg = spark.read.format("delta").load(str(SILVER / "dimensions" / "dim_regency")).toPandas()
    finally:
        spark.stop()

    check("silver_dim_district_rows", len(dist) == 2682, f"baris dim_district = {len(dist)}")
    check("silver_dim_geography_rows", len(geo) == 3235, f"baris dim_geography = {len(geo)}")

    dist["regency_code"] = dist["regency_code"].astype("string")
    dist["province_code"] = dist["province_code"].astype("string")
    geo["parent_code"] = geo["parent_code"].astype("string")

    nulls = dist[dist["regency_code"].isna()]
    check("silver_null_parent_is_4", len(nulls) == 4, f"baris tanpa regency_code = {len(nulls)}")
    check("silver_null_has_status",
          bool((nulls["validation_status"] == "unmatched_code").all()) if len(nulls) else True,
          f"status baris NULL = {sorted(nulls['validation_status'].unique().tolist())}")

    mapped = dist[dist["regency_code"].notna()]
    cross = mapped[mapped["regency_code"].str[:2] != mapped["province_code"]]
    check("silver_no_cross_province_parent", len(cross) == 0,
          f"baris parent lintas provinsi = {len(cross)}")
    check("silver_province_code_complete", int(dist["province_code"].isna().sum()) == 0,
          f"baris tanpa province_code = {int(dist['province_code'].isna().sum())}")

    # parity dengan hasil algoritma (bukti determinisme + isi)
    mismatch = []
    for row in dist.itertuples():
        exp = expected.get((row.province_name_tapera, row.regency_name_tapera))
        if exp is None:
            mismatch.append((row.district_name, "wilayah tak dikenal"))
            continue
        code, pcode, status = exp
        if (row.regency_code if pd.notna(row.regency_code) else None) != code:
            mismatch.append((row.district_name, f"{row.regency_name_tapera}: {row.regency_code} != {code}"))
        if (row.province_code if pd.notna(row.province_code) else None) != pcode:
            mismatch.append((row.district_name, f"prov {row.province_code} != {pcode}"))
    check("silver_rows_match_algorithm", not mismatch,
          f"baris dim_district berbeda dari hasil CACM = {len(mismatch)} {mismatch[:5]}")

    # konsistensi dim_geography <-> dim_district
    # Kunci join harus (nama district, nama kabupaten): nama district saja tidak
    # unik (mis. "Kuala" ada di beberapa kabupaten), jadi join tanpa parent_name
    # memunculkan baris palsu.
    geo_d = geo[geo["geography_level"] == "district"]
    gjoin = geo_d.merge(
        dist[["district_name", "regency_name_tapera", "regency_code"]],
        left_on=["geography_name", "parent_name"],
        right_on=["district_name", "regency_name_tapera"],
        how="left",
    )
    bad_geo = gjoin[
        (gjoin["parent_code"].fillna("~") != gjoin["regency_code"].fillna("~"))
        & gjoin["district_name"].notna()
    ]
    check("silver_geography_parent_consistent", len(bad_geo) == 0,
          f"baris dim_geographydistrict dengan parent != regency_code = {len(bad_geo)}")

    # composite key
    dup = dist.groupby(["regency_code", "district_name"]).size()
    check("silver_composite_key_unique", int((dup > 1).sum()) == 0,
          f"duplikat (regency_code, district_name) = {int((dup > 1).sum())}")
    geo_koded = geo[geo["geography_code"].notna()]
    dup_geo = geo_koded.groupby(["geography_level", "geography_code"]).size()
    check("silver_geo_code_unique",
          int((dup_geo > 1).sum()) == 0,
          f"duplikat (level, kode) pada dim_geography = {int((dup_geo > 1).sum())}")

    # dim_regency tidak berubah: kode + label resmi
    check("silver_dim_regency_514", len(reg) == 514, f"baris dim_regency = {len(reg)}")
    check("silver_dim_regency_labels_match_master",
          all(reg.set_index("regency_code").loc[c, "regency_name"] == lbl
              for c, lbl in master.items()),
          "label dim_regency identik dengan master v1")

    # unresolved = 4 baris Toba/Pasangkayu/Tanimbar
    unres_names = sorted(nulls["regency_name_tapera"].unique().tolist())
    check("silver_unresolved_names", set(unres_names) == GOLDEN_UNRESOLVED,
          f"nama wilayah tanpa kode = {unres_names}")

    # audit CSV
    audit_path = AUDIT / "geography_mapping_audit.csv"
    check("silver_audit_exists", audit_path.exists(), f"{audit_path} ada")
    if audit_path.exists():
        audit = pd.read_csv(audit_path, dtype=str)
        check("silver_audit_covers_all_rows", len(audit) == 2682,
              f"baris audit = {len(audit)}")
        check("silver_audit_has_reason",
              bool(audit["reason"].notna().all()) and bool((audit["reason"].str.len() > 0).all()),
              "semua baris audit punya reason")
        unmatched = audit[audit["regency_code"].isna()]
        check("silver_audit_unresolved_reasons",
              len(unmatched) == 4 and bool(unmatched["reason"].str.len().gt(0).all()),
              f"baris audit tanpa kode = {len(unmatched)}")

    # mapping CSV
    mapping = pd.read_csv(SILVER / "dimensions" / "mapping_tapera_geography.csv", dtype=str)
    dist_rows = mapping[mapping["source_level"] == "district"]
    unmatched_dist = int((dist_rows["validation_status"] != "name_matched_no_official_code").sum())
    check("silver_mapping_district_unmatched_4", unmatched_dist == 4,
          f"baris district mapping tanpa match = {unmatched_dist}")
    reg_rows = mapping[
        (mapping["source_dataset"] == "tapera_sup001") & (mapping["source_level"] == "regency")
    ]
    kotabaru = reg_rows[reg_rows["tapera_region_name"] == "KAB KOTABARU"]
    check("silver_mapping_kotabaru_6302",
          len(kotabaru) == 1 and kotabaru.iloc[0]["geography_code"] == "6302",
          f"KAB KOTABARU -> {kotabaru.iloc[0]['geography_code'] if len(kotabaru) else None}")
    reg_matched = {r["tapera_region_name"]: r["geography_code"] for _, r in reg_rows.iterrows()
                   if r["validation_status"] == "matched"}
    parity_bad = []
    for _, r in dist_rows.iterrows():
        code = reg_matched.get(r["parent_regency_name"])
        if code and r["parent_regency_code"] and code != r["parent_regency_code"]:
            parity_bad.append((r["tapera_region_name"], r["parent_regency_code"], code))
    check("silver_mapping_dim_fact_parity", not parity_bad,
          f"divergensi dim-path vs fact-path = {len(parity_bad)} {parity_bad[:5]}")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "--unit"
    if mode == "--unit":
        run_unit()
    elif mode == "--silver":
        run_silver()
    else:
        raise SystemExit(f"mode tidak dikenal: {mode}")

    failed = [r for r in RESULTS if r["status"] == "FAIL"]
    report = {
        "generated_at_utc": now_utc(),
        "mode": mode,
        "total": len(RESULTS),
        "passed": len(RESULTS) - len(failed),
        "failed": len(failed),
        "results": RESULTS,
    }
    out = AUDIT / f"geography_cacm_regression_{mode.strip('-')}.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\n{report['passed']}/{report['total']} PASS, {report['failed']} FAIL")
    print(f"tulis {out}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
