"""Map source region names (BP Tapera, BPS backlog, BI SHPR cities) to official codes.

Matching strategy - no fuzzy matching is ever forced:
  1. exact          : nama sumber identik dengan nama resmi BPS
  2. normalized     : identik setelah normalisasi (huruf besar, prefiks KAB/KOTA, titik)
  3. compact        : identik setelah spasi/tilde dihapus (Gunungkidul <-> Gunung Kidul)
  4. manual         : override terverifikasi satu per satu terhadap daftar resmi BPS
  5. ambiguous      : lebih dari satu kandidat -> dibiarkan unresolved
  6. unmatched      : tidak ada kandidat

Output
  data/silver/dimensions/mapping_tapera_geography.csv
  data/audit/unmatched_geography.csv

Run: python3 scripts/map_tapera_geography.py
"""

from __future__ import annotations

import glob
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd

from _silver_lib import (
    AUDIT,
    PROCESSED,
    RAW,
    SILVER,
    log,
    write_dataframe_pandas,
)

DIMS = SILVER / "dimensions"

PREFIXES = (
    "PEMERINTAH PROVINSI ", "DAERAH KHUSUS JAKARTA ", "DAERAH ISTIMEWA ",
    "DAERAH KHUSUS ", "KABUPATEN ", "KAB. ", "KAB ", "KOTA ADM ", "KOTA ",
)


def normalize(name: str) -> str:
    s = str(name).upper().strip()
    for prefix in PREFIXES:
        if s.startswith(prefix):
            s = s[len(prefix):]
            break
    s = s.replace(".", " ").replace("-", " ").replace(",", " ")
    return " ".join(s.split())


def compact(name: str) -> str:
    return normalize(name).replace(" ", "")


def strict_variants(name: str) -> set[str]:
    """Keys that keep the name exactly as written (prefix NOT removed)."""
    raw = " ".join(str(name).upper().strip().split())
    return {raw, raw.replace(".", ""), raw.replace(".", " ")}


def loose_variants(name: str) -> set[str]:
    """Keys with the administrative prefix removed (for ambiguity detection)."""
    norm = normalize(name)
    return {norm, compact(name)}


# --- manual overrides: each entry verified against the official BPS 514 list ---
MANUAL = {
    ("province", "KEPULAUAN BANGKA BELITUNG"): "KEP. BANGKA BELITUNG",
    # "KEPULAUAN RIAU" -> "KEP. RIAU" (kode 21). Sebelumnya diarahkan ke
    # "Riau" (kode 14), jadi 461 baris projects Kepulauan Riau tercatat
    # punya province_code Riau. CACM yang dipakai sekarang sudah benar
    # (scripts/test_geography_cacm.py: "KEPULAUAN RIAU" -> 21).
    ("province", "KEPULAUAN RIAU"): "KEP. RIAU",
    ("province", "DAERAH ISTIMEWA YOGYAKARTA"): "DI Yogyakarta",
    ("regency", "KAB PANGKAJENE KEPULAUAN"): "Pangkajene dan Kepulauan",
    ("regency", "KAB MUKO MUKO"): "Mukomuko",
    ("regency", "KAB GUNUNGKIDUL"): "Gunungkidul",
    ("regency", "KAB BATANGHARI"): "Batanghari",
    # 6302: master v1 BPS menulis label "Kota Baru", snapshot 2026-11-05 menulis
    # "Kotabaru" (kabupaten, tanpa prefiks 'Kota '). Target manual memakai label
    # master - kode yang dihasilkan tetap 6302, tidak ada kode baru.
    ("regency", "KAB KOTABARU"): "Kota Baru",
    ("regency", "KAB LABUHANBATU"): "Labuhanbatu",
    ("regency", "KAB LABUHANBATU SELATAN"): "Labuhanbatu Selatan",
    ("regency", "KAB LABUHANBATU UTARA"): "Labuhanbatu Utara",
    ("regency", "KAB PASANGKAYU"): "Pasangkayu",
    ("regency", "KAB TOBA"): "Toba Samosir",
    ("regency", "TOBA"): "Toba Samosir",
    ("regency", "KAB TULANG BAWANG"): "Tulang Bawang",
    ("regency", "KAB BANYUASIN"): "Banyuasin",
    ("regency", "KAB KEPULAUAN TANIMBAR"): "Kepulauan Tanimbar",
    ("regency", "KOTA BANJARBARU"): "Banjarbaru",
    ("regency", "KOTA BAU BAU"): "Baubau",
    ("regency", "KOTA LUBUK LINGGAU"): "Lubuklinggau",
    ("regency", "KOTA PALANGKARAYA"): "Palangkaraya",
    ("regency", "KOTA PARE PARE"): "Parepare",
    ("regency", "KOTA PEMATANGSIANTAR"): "Pematangsiantar",
    ("regency", "KOTA SAWAHLUNTO"): "Sawahlunto",
    ("regency", "KOTA ADM JAKARTA BARAT"): "Jakarta Barat",
    ("regency", "KOTA ADM JAKARTA PUSAT"): "Jakarta Pusat",
    ("regency", "KOTA ADM JAKARTA SELATAN"): "Jakarta Selatan",
    ("regency", "KOTA ADM JAKARTA TIMUR"): "Jakarta Timur",
    ("regency", "KOTA ADM JAKARTA UTARA"): "Jakarta Utara",
    # BPS Statistik Perumahan 2026 - nama terpotong kolom PDF
    ("regency", "KAB PENUKAL ABAB"): "Penukal Abab Lematang Ilir",
    ("regency", "PENUKAL ABAB"): "Penukal Abab Lematang Ilir",
    ("regency", "KAB MAHAKAM HULU"): "Mahakam Ulu",
    ("regency", "MAHAKAM HULU"): "Mahakam Ulu",
    ("regency", "KAB SIAU TAGULANDANG"): "Siau Tagulandang Biaro",
    ("regency", "SIAU TAGULANDANG"): "Siau Tagulandang Biaro",
    ("regency", "KAB KARANG ASEM"): "Karangasem",
    ("regency", "KAB KOTA BARU"): "Kota Baru",
    ("regency", "KAB PANGKAJENE DAN"): "Pangkajene dan Kepulauan",
}


def load_source_names() -> tuple[list[tuple[str, str, str]], set[str]]:
    """(source_dataset, level, name) from every regional source.

    Second return value holds TRUNCATED source labels: a label that occurs several
    times inside one backlog table with different numbers, so one label cannot
    stand for one region (the PDF text extraction dropped the distinguishing
    suffix, e.g. 'Kab. Ogan Komering Ulu' stands for 3 different regencies).
    Such labels must not be mapped to one official code.
    """
    out: list[tuple[str, str, str]] = []
    truncated: set[str] = set()

    sup1 = glob.glob(str(RAW / "bp_tapera" / "sup-001*.csv"))[0]
    df = pd.read_csv(sup1, encoding="utf-8-sig", sep=",", engine="c", usecols=[0, 1, 3])
    df.columns = ["prov", "kab", "kec"]
    for v in df["prov"].astype(str).str.strip().unique():
        out.append(("tapera_sup001", "province", v))
    for v in df["kab"].astype(str).str.strip().unique():
        out.append(("tapera_sup001", "regency", v))

    for code, level in (("sup-002", "province"), ("sup-003", "regency")):
        files = glob.glob(str(RAW / "bp_tapera" / f"{code}*.csv"))
        if files:
            d = pd.read_csv(files[0], encoding="utf-8-sig", sep=",", engine="c", usecols=[0])
            for v in d.iloc[:, 0].astype(str).str.strip().unique():
                out.append((f"tapera_{code.replace('-', '_')}", level, v))

    for fname, level in (
        ("sp2026_backlog_provinsi.csv", "province"),
        ("sp2026_backlog_kabkota.csv", "regency"),
    ):
        p = PROCESSED / fname
        if p.exists():
            d = pd.read_csv(p)
            cleaned = (
                d["wilayah"].astype(str).str.strip()
                .str.replace(r"\s+NA\s+NA$", "", regex=True).str.strip()
            )
            for v in cleaned.unique():
                out.append(("bps_statistik_perumah_2026", level, v))
            # truncated label detection, per backlog type (the same label may
            # legitimately appear once in backlog_1 and once in backlog_2)
            tmp = d.assign(_name=cleaned)
            for (btype, name), g in tmp.groupby(["backlog", "_name"]):
                vals = g[["persentase_2025", "persentase_2026",
                          "jumlah_rt_ribu_2025", "jumlah_rt_ribu_2026"]].drop_duplicates()
                if len(g) > 1 and len(vals) > 1:
                    truncated.add(name)

    for vintage in ("2025Q3", "2026Q3"):
        for kind in ("index", "growth"):
            p = PROCESSED / f"shpr_{kind}_{vintage}.csv"
            if not p.exists():
                continue
            d = pd.read_csv(p)
            # TABEL 1 (national) carries its own label; TABEL 2/3 are cities
            if "level" in d.columns:
                pairs = {
                    (a, lv if lv in {"national", "city"} else "city")
                    for a, lv in zip(d["area"].astype(str), d["level"].astype(str))
                }
            else:
                pairs = {(a, "city") for a in d["area"].astype(str)}
            for c, lv in sorted(pairs):
                out.append((f"bi_shpr_{vintage.lower()}", lv, c))
    return out, truncated


def district_rows() -> list[tuple[str, str, str, str]]:
    sup1 = glob.glob(str(RAW / "bp_tapera" / "sup-001*.csv"))[0]
    df = pd.read_csv(sup1, encoding="utf-8-sig", sep=",", engine="c", usecols=[0, 1, 3])
    df.columns = ["prov", "kab", "kec"]
    df = df.apply(lambda c: c.astype(str).str.strip()).drop_duplicates()
    return [(r.kec, r.kab, r.prov, "tapera_sup001") for r in df.itertuples()]


class Official:
    """Lookup over the official BPS geography lists.

    The BPS list labels kota entries with a "Kota " prefix and kabupaten entries
    without one, so a source prefix ("KAB ", "KOTA ") can disambiguate names
    such as Bandung (3204 kabupaten / 3273 kota).  Ambiguity is never forced.
    """

    def __init__(self, prov: pd.DataFrame, reg: pd.DataFrame):
        self.prov = prov
        self.reg = reg
        self.prov_strict: dict[str, list[str]] = {}
        self.prov_loose: dict[str, list[str]] = {}
        self.reg_strict: dict[str, list[str]] = {}
        self.reg_loose: dict[str, list[str]] = {}
        self.prov_entries: list[tuple[str, str]] = []
        self.reg_entries: list[tuple[str, str]] = []
        for r in prov.itertuples():
            self.prov_entries.append((r.province_code, str(r.province_name)))
            for k in strict_variants(r.province_name):
                self.prov_strict.setdefault(k, []).append(r.province_code)
            for k in loose_variants(r.province_name):
                self.prov_loose.setdefault(k, []).append(r.province_code)
        for r in reg.itertuples():
            self.reg_entries.append((r.regency_code, str(r.regency_name)))
            for k in strict_variants(r.regency_name):
                self.reg_strict.setdefault(k, []).append(r.regency_code)
            for k in loose_variants(r.regency_name):
                self.reg_loose.setdefault(k, []).append(r.regency_code)

    @staticmethod
    def _narrow(codes: list[str], entries: list[tuple[str, str]], source: str, prefer_kota: bool):
        """Use the administrative prefix of the source name to narrow candidates."""
        name_by_code = dict(entries)
        upper = source.upper().strip()
        if upper.startswith(("KAB ", "KAB. ", "KABUPATEN ")):
            picked = [c for c in codes if not name_by_code.get(c, "").upper().startswith("KOTA ")]
            return picked
        if upper.startswith(("KOTA ", "KOTA ADM ", "KOTA.")):
            picked = [c for c in codes if name_by_code.get(c, "").upper().startswith("KOTA ")]
            return picked
        if prefer_kota:
            picked = [c for c in codes if name_by_code.get(c, "").upper().startswith("KOTA ")]
            if picked:
                return picked
        return codes

    def prefix_candidates(self, name: str) -> list[str]:
        """Official regency codes whose name EXTENDS the given name.

        Used for truncated source labels: 'Kab. Ogan Komering Ulu' covers
        'Ogan Komering Ulu' / 'Ogan Komering Ulu Selatan' / 'Ogan Komering Ulu Timur'.
        The exact name is a candidate too - the PDF label dropped the distinguishing
        suffix, so the plain name is one of the regions it stands for.
        """
        key = compact(name)
        out = []
        for code, official_name in self.reg_entries:
            c = compact(official_name)
            if c.startswith(key):
                out.append(code)
        return sorted(out)

    def find(self, strict, loose, entries, name: str, prefer_kota: bool = False):
        """Return (codes, method)."""
        loose_keys = loose_variants(name)
        hits: set[str] = set()
        for lk in loose_keys:
            hits.update(loose.get(lk, []))
        hits = sorted(hits)
        if len(hits) > 1:
            narrowed = self._narrow(hits, entries, name, prefer_kota)
            if len(narrowed) == 1:
                return narrowed, "prefix_disambiguated"
            return sorted(hits), "ambiguous"
        if len(hits) == 1:
            for k in strict_variants(name):
                if k in strict:
                    return hits, "exact"
            return hits, "normalized_prefix"
        comp = compact(name)
        chits = sorted({c for k, codes in loose.items() if k.replace(" ", "") == comp for c in codes})
        if len(chits) == 1:
            return chits, "compact"
        if len(chits) > 1:
            narrowed = self._narrow(chits, entries, name, prefer_kota)
            if len(narrowed) == 1:
                return narrowed, "prefix_disambiguated"
            return chits, "ambiguous"
        for k in strict_variants(name):
            if k in strict:
                return sorted(set(strict[k])), "exact"
        return [], "unmatched"


def match_one(name: str, level: str, official: Official, truncated: set[str] | None = None) -> dict:
    upper = str(name).upper().strip()
    if upper in {"INDONESIA", "NASIONAL"}:
        return {"matched_official_name": "Indonesia (agregat nasional)", "geography_code": "99",
                "geography_level": "national", "match_method": "exact",
                "match_confidence": 1.0, "validation_status": "matched"}
    if upper == "GABUNGAN 18 KOTA":
        # Agregat 18 kota: entitas NON-geografis. Silver v1 memetakannya ke kode
        # nasional '99' sehingga 'Indonesia' berisi agregat 18 kota.
        return {"matched_official_name": "GABUNGAN 18 KOTA (agregat 18 kota - bukan wilayah)",
                "geography_code": None, "geography_level": "aggregate_group",
                "match_method": "aggregate_group", "match_confidence": 0.0,
                "validation_status": "non_geographic_aggregate"}
    if truncated and name in truncated:
        # Nama sumber terpotong: satu label berdiri untuk beberapa wilayah berbeda.
        candidates = official.prefix_candidates(name)
        return {"matched_official_name": None, "geography_code": None,
                "geography_level": "regency", "match_method": "ambiguous_truncated_source_name",
                "match_confidence": 0.0, "validation_status": "ambiguous_truncated_name",
                "candidate_codes": ",".join(candidates)}
    if upper == "JABODEBEK-BANTEN":
        return {"matched_official_name": None, "geography_code": None, "geography_level": "city",
                "match_method": "ambiguous", "match_confidence": 0.0,
                "validation_status": "ambiguous_multi_region"}

    manual_forms = {upper, upper.replace(".", ""), normalize(name), compact(name)}
    if level in {"province", "city"}:
        manual = next((MANUAL[("province", k)] for k in manual_forms if ("province", k) in MANUAL), None)
        if manual:
            codes, _ = official.find(official.prov_strict, official.prov_loose, official.prov_entries, manual)
            if len(codes) == 1:
                official_name = official.prov[official.prov["province_code"] == codes[0]].iloc[0]["province_name"]
                return {"matched_official_name": official_name, "geography_code": codes[0],
                        "geography_level": "province", "match_method": "manual_verified",
                        "match_confidence": 1.0, "validation_status": "matched"}
        codes, method = official.find(official.prov_strict, official.prov_loose, official.prov_entries, name)
        if len(codes) == 1:
            official_name = official.prov[official.prov["province_code"] == codes[0]].iloc[0]["province_name"]
            return {"matched_official_name": official_name, "geography_code": codes[0],
                    "geography_level": "province", "match_method": method,
                    "match_confidence": 1.0 if method == "exact" else 0.95,
                    "validation_status": "matched"}
        if len(codes) > 1:
            return {"matched_official_name": None, "geography_code": None,
                    "geography_level": "province", "match_method": "ambiguous",
                    "match_confidence": 0.0, "validation_status": "ambiguous"}
    else:
        manual = next((MANUAL[("regency", k)] for k in manual_forms if ("regency", k) in MANUAL), None)
        if manual:
            codes, _ = official.find(official.reg_strict, official.reg_loose, official.reg_entries, manual)
            if len(codes) == 1:
                official_name = official.reg[official.reg["regency_code"] == codes[0]].iloc[0]["regency_name"]
                return {"matched_official_name": official_name, "geography_code": codes[0],
                        "geography_level": "regency", "match_method": "manual_verified",
                        "match_confidence": 1.0, "validation_status": "matched"}
        codes, method = official.find(official.reg_strict, official.reg_loose, official.reg_entries, name)
        if len(codes) == 1:
            official_name = official.reg[official.reg["regency_code"] == codes[0]].iloc[0]["regency_name"]
            return {"matched_official_name": official_name, "geography_code": codes[0],
                    "geography_level": "regency", "match_method": method,
                    "match_confidence": 1.0 if method == "exact" else 0.95,
                    "validation_status": "matched"}
        if len(codes) > 1:
            return {"matched_official_name": None, "geography_code": None,
                    "geography_level": "regency", "match_method": "ambiguous",
                    "match_confidence": 0.0, "validation_status": "ambiguous"}

    # city level (BI SHPR): try regency, then province
    codes, method = official.find(official.reg_strict, official.reg_loose, official.reg_entries, name, prefer_kota=True)
    if len(codes) == 1:
        official_name = official.reg[official.reg["regency_code"] == codes[0]].iloc[0]["regency_name"]
        return {"matched_official_name": official_name, "geography_code": codes[0],
                "geography_level": "regency", "match_method": f"city_to_regency_{method}",
                "match_confidence": 0.9, "validation_status": "matched"}
    codes, method = official.find(official.prov_strict, official.prov_loose, official.prov_entries, name)
    if len(codes) == 1:
        official_name = official.prov[official.prov["province_code"] == codes[0]].iloc[0]["province_name"]
        return {"matched_official_name": official_name, "geography_code": codes[0],
                "geography_level": "province", "match_method": f"city_to_province_{method}",
                "match_confidence": 0.9, "validation_status": "matched"}
    return {"matched_official_name": None, "geography_code": None, "geography_level": level,
            "match_method": "unmatched", "match_confidence": 0.0, "validation_status": "unmatched"}


def main() -> None:
    log("=== map_tapera_geography ===")
    prov = pd.read_csv(DIMS / "dim_province.csv", dtype={"province_code": "string"})
    reg = pd.read_csv(
        DIMS / "dim_regency.csv", dtype={"regency_code": "string", "province_code": "string"}
    )
    dist_dim = pd.read_csv(DIMS / "dim_district.csv", dtype={"regency_code": "string"})
    official = Official(prov, reg)

    rows = []
    source_names, truncated = load_source_names()
    for source, level, name in source_names:
        if level == "district":
            continue
        res = match_one(name, level, official, truncated)
        rows.append(
            {
                "source_dataset": source,
                "source_level": level,
                "tapera_region_name": name,
                "matched_official_name": res["matched_official_name"],
                "geography_code": res["geography_code"],
                "geography_level": res["geography_level"],
                "match_method": res["match_method"],
                "match_confidence": res["match_confidence"],
                "validation_status": res["validation_status"],
                "candidate_codes": res.get("candidate_codes", ""),
            }
        )
    mapping = pd.DataFrame(rows)

    # districts: matched through their parent regency (official kecamatan code unavailable)
    reg_lookup = {
        r["tapera_region_name"]: r["geography_code"]
        for r in rows
        if r["source_dataset"] == "tapera_sup001" and r["source_level"] == "regency"
        and r["validation_status"] == "matched"
    }
    dist_index = {
        (str(r.district_name).strip(), str(r.regency_code)): r for r in dist_dim.itertuples()
    }
    dist_out = []
    for kec, kab, prov_name, source in district_rows():
        reg_code = reg_lookup.get(kab)
        hit = dist_index.get((kec, reg_code)) if reg_code else None
        matched = hit is not None
        dist_out.append(
            {
                "source_dataset": source,
                "source_level": "district",
                "tapera_region_name": kec,
                "matched_official_name": hit.district_name if matched else None,
                "geography_code": None,  # official kecamatan code unavailable in this environment
                "geography_level": "district",
                "match_method": "exact_within_parent_regency" if matched else "unmatched",
                "match_confidence": 0.9 if matched else 0.0,
                "validation_status": "name_matched_no_official_code" if matched else "unmatched",
                "parent_regency_name": kab,
                "parent_regency_code": reg_code,
                "parent_province_name": prov_name,
            }
        )
    mapping = pd.concat([mapping, pd.DataFrame(dist_out)], ignore_index=True)
    mapping = mapping.drop_duplicates(
        subset=["source_dataset", "source_level", "tapera_region_name"]
    )
    mapping["geography_code"] = mapping["geography_code"].map(
        lambda v: None if pd.isna(v)
        else (str(int(v)) if isinstance(v, (int, float)) and float(v).is_integer() else str(v))
    )
    write_dataframe_pandas(mapping, DIMS / "mapping_tapera_geography.csv")

    unresolved = mapping[mapping["validation_status"] != "matched"]
    write_dataframe_pandas(unresolved, AUDIT / "unmatched_geography.csv")

    summary = mapping.groupby(["source_dataset", "validation_status"]).size().unstack(fill_value=0)
    log("ringkasan mapping per sumber:")
    for src, row in summary.iterrows():
        log(f"  {src}: " + ", ".join(f"{k}={v}" for k, v in row.items()))
    log(f"total baris mapping={len(mapping)} unresolved={len(unresolved)}")
    hard = unresolved[unresolved["validation_status"] == "unmatched"]
    log(f"unmatched (tidak ada kandidat): {len(hard)}")


if __name__ == "__main__":
    main()
