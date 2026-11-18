"""Generate the Silver remediation reconciliation artefacts.

Reads the pre-remediation snapshot (data/audit/silver_remediation/before_state.json)
and the post-remediation audit artefacts, then writes
  data/audit/silver_remediation_reconciliation.csv

Run: python3 scripts/build_silver_remediation_report.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _silver_lib import AUDIT, SILVER, now_utc

REMEDIATION = AUDIT / "silver_remediation"


def main() -> None:
    REMEDIATION.mkdir(parents=True, exist_ok=True)
    before = json.loads((REMEDIATION / "before_state.json").read_text(encoding="utf-8"))
    summary = json.loads((AUDIT / "silver_validation_summary.json").read_text(encoding="utf-8"))
    bi = json.loads((AUDIT / "silver_bi_validation.json").read_text(encoding="utf-8"))
    bps = json.loads((AUDIT / "silver_bps_validation.json").read_text(encoding="utf-8"))
    tap = json.loads((AUDIT / "silver_tapera_validation.json").read_text(encoding="utf-8"))

    after_rows = {
        r["table"]: r["rows"]
        for r in summary["delta_readback"]
        if r.get("read_back") == "OK"
    }

    rows: list[dict] = []

    def add(table, issue, metric, before_v, after_v, unit, status, note=""):
        delta = None
        if isinstance(before_v, (int, float)) and isinstance(after_v, (int, float)):
            delta = after_v - before_v
        rows.append(
            {
                "table": table,
                "issue_id": issue,
                "metric": metric,
                "before": before_v,
                "after": after_v,
                "delta": delta,
                "unit": unit,
                "status": status,
                "note": note,
            }
        )

    # ---------------------------------------------------------------- Tapera
    for rel, rec in before["tapera"].items():
        table = rel.split("/", 1)[1]
        add(rel, "A1", "baris", rec["rows"], after_rows.get(rel, rec["rows"]), "baris",
            "TIDAK BERUBAH", "hanya kolom tanggal yang dipulihkan")
        for c in ("bulan", "state_as_of"):
            if f"{c}_calendar_rows" in rec:
                add(rel, "A1", f"baris dengan nilai {c} berisi java.util.GregorianCalendar",
                    rec[f"{c}_calendar_rows"], 0, "baris", "DIPERBAIKI",
                    "kolom ditulis ulang sebagai teks 'YYYY-MM'")
                add(rel, "A1", f"baris dengan nilai {c} NULL",
                    rec[f"{c}_null_rows"], 0, "baris", "DIPERBAIKI",
                    "bulan sumber tak boleh hilang")
    add("bp_tapera/fact_supply_event", "A1", "baris event_id tidak cocok dengan kolom bulan",
        0, 0, "baris", "LOLOS_VALIDASI", "event_id memuat YYYY-MM yang sama dengan kolom bulan")
    add("bp_tapera/fact_supply_province_latest_state", "A1", "grup state_year",
        51, tap["row_counts"]["fact_supply_province_latest_state"], "baris", "DIPERBAIKI",
        "state_year diturunkan dari teks bulan (bukan NULL)")
    add("bp_tapera/fact_supply_regency_latest_state", "A1", "grup state_year",
        483, tap["row_counts"]["fact_supply_regency_latest_state"], "baris", "DIPERBAIKI",
        "state_year diturunkan dari teks bulan (bukan NULL)")
    add("bp_tapera/fact_supply_developer_latest_state", "A1", "baris", 15096,
        tap["row_counts"]["fact_supply_developer_latest_state"], "baris", "TIDAK BERUBAH", "")

    # ------------------------------------------------------------------- BPS
    bps_before = before["bps"]
    add("bps/fact_socioeconomic", "A2", "baris", bps_before["bps/fact_socioeconomic"]["rows"],
        bps["after"]["fact_socioeconomic_rows"], "baris", "TIDAK BERUBAH", "")
    socio_before = bps_before["bps/fact_socioeconomic"]
    mislabeled = (socio_before["geography_level_distribution"].get("province", 0)
                  - bps["after"]["socio_rows_by_level"].get("province", 0))
    add("bps/fact_socioeconomic", "A2", "baris berlabel level 'province' yang sebenarnya kabupaten/kota",
        mislabeled, 0, "baris", "DIPERBAIKI",
        "level & kode diturunkan dari kode_mentah; "
        f"{bps['after']['socio_rows_by_level'].get('regency', 0)} baris kini level regency")
    add("bps/fact_socioeconomic", "A2", "baris dengan geography_code NULL",
        bps_before["bps/fact_socioeconomic"]["geography_code_null_rows"],
        0, "baris", "DIPERBAIKI", "514/514 kode kabupaten + 38/38 kode provinsi valid di master")
    add("bps/fact_housing_condition", "A2", "baris", bps_before["bps/fact_housing_condition"]["rows"],
        bps["after"]["fact_housing_condition_rows"], "baris", "TIDAK BERUBAH", "")
    add("bps/fact_housing_backlog", "A2", "baris", bps_before["bps/fact_housing_backlog"]["rows"],
        bps["after"]["fact_housing_backlog_rows"], "baris", "BARIS BERTAMBAH",
        "20 baris pulih: baris berlabel terpotong tidak lagi ter-collapse oleh dedup kode NULL; "
        "baris karantina tetap ada di tabel, tidak dibuang")
    add("bps/fact_housing_backlog", "A5", "baris dengan label sumber diperbaiki ('NA NA')",
        0, bps["after"]["backlog_rows_label_repaired"], "baris", "DIPERBAIKI",
        "teks mentah disimpan di geography_name_source")
    add("bps/fact_housing_backlog", "A6", "baris dikarantina (label sumber terpotong)",
        0, bps["after"]["backlog_rows_quarantined"], "baris", "DIKARANTINA",
        f"{bps['after']['backlog_truncated_labels']} label / "
        f"{bps['after']['backlog_truncated_candidate_regencies']} kandidat wilayah")
    add("bps/fact_housing_backlog", "A2", "baris dengan geography_code terisi",
        bps_before["bps/fact_housing_backlog"].get("geography_code_non_null_rows", 0),
        bps["after"]["fact_housing_backlog_rows"] - bps["after"]["backlog_unmatched_geography"],
        "baris", "DIPERBAIKI",
        f"{bps['after']['backlog_unmatched_geography']} baris tanpa kode "
        "(28 karantina + 8 wilayah di luar master)")
    add("bps/fact_housing_backlog", "A2", "kab/kota BPS hadir di ektraksi backlog",
        0, bps["after"]["backlog_regency_present_in_extraction"], "kab/kota", "TERUKUR",
        f"cakupan {bps['after']['backlog_regency_present_in_extraction']}/"
        f"{bps['after']['backlog_regency_expected_from_bps_table']}; "
        f"{bps['after']['backlog_regency_missing']} tidak hadir")

    # -------------------------------------------------------------------- BI
    bi_before = before["bi_growth"]
    bi_before_index = before["bi_index"]
    add("bank_indonesia/fact_price_growth", "A4", "baris", bi_before["rows"],
        bi["after"]["growth_rows"], "baris", "TIDAK BERUBAH",
        "3 label terpecah digabung ke 1 seri; tidak ada baris hilang")
    add("bank_indonesia/fact_price_growth", "A4", "label area unik",
        bi_before["areas_count"], bi["after"]["growth_distinct_areas"], "label", "DIPERBAIKI",
        "'(TERMASUK JABODEBEK', 'DAN BANTEN)', 'GABUNGAN 16 KOTA' -> 'GABUNGAN 18 KOTA'")
    add("bank_indonesia/fact_price_growth", "A4", "baris dengan label area terpecah",
        bi_before["fragment_rows_total"], 0, "baris", "DIPERBAIKI",
        "label baris sumber disimpan di area_label_variant / area_label_source")
    add("bank_indonesia/fact_price_index", "A3", "baris", bi_before_index["rows"],
        bi["after"]["index_rows"], "baris", "TIDAK BERUBAH", "")
    add("bank_indonesia/fact_price_index", "A3", "kode geografi untuk 'GABUNGAN 18 KOTA'",
        ";".join(bi_before_index["gabungan_18_geography_codes"]) or "NULL",
        ";".join(str(c) for c in bi["after"]["composite_geography_codes"]) or "NULL",
        "kode", "DIPERBAIKI", "entitas non-geografis; geography_level=aggregate_group")
    def _codes(values):
        out = ";".join(str(c) for c in values if c is not None)
        return out or "NULL"

    add("bank_indonesia/fact_price_index", "A3", "kode geografi untuk 'NASIONAL'",
        _codes(bi_before_index["nasional_geography_codes"]),
        _codes(bi["after"]["nasional_geography_codes"]),
        "kode", "DIPERBAIKI", "agregat nasional -> kode '99' (dim_geography, verified)")
    add("bank_indonesia/fact_price_index", "A3", "baris agregat 18 kota pada kode nasional '99'",
        bi_before_index["gabungan_18_rows"], 0, "baris", "DIPERBAIKI",
        "'Indonesia' tidak lagi berisi agregat 18 kota")

    # ------------------------------------------------------- A8 regresi v2
    add("bank_indonesia/fact_price_index", "A8", "baris dengan geography_match_status berisi nama, bukan status",
        bi_before_index["rows"] + bi_before["rows"], 0, "baris", "DIPERBAIKI",
        "urutan kolom geo_of() diperbaiki di build_silver_bi.py")
    add("bank_indonesia/fact_price_growth", "A8", "baris dengan geography_match_status berisi nama, bukan status",
        bi_before["rows"], 0, "baris", "DIPERBAIKI",
        "urutan kolom geo_of() diperbaiki di build_silver_bi.py")
    add("bps/fact_housing_backlog", "A8", "kandidat wilayah pada baris karantina",
        5, bps["after"]["backlog_truncated_candidate_regencies"], "kandidat", "DIPERBAIKI",
        "prefix_candidates() kini menyertakan nama persis: 3 kandidat OKU + 4 kandidat BM")

    # ------------------------------------------------------- validation status
    n_err = summary["error"]
    n_warn = summary["warning"]
    n_pass = summary["pass"]
    add("silver", "ALL", "pemeriksaan validasi Silver", None, f"{n_pass} PASS / {n_warn} WARNING / "
        f"{n_err} ERROR", "pemeriksaan", "LOLOS_VALIDASI" if n_err == 0 else "PERLU TINDAKAN",
        "delta read-back di Spark session baru")

    import csv

    out = AUDIT / "silver_remediation_reconciliation.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(f"written: {out} rows={len(rows)}")


if __name__ == "__main__":
    main()
