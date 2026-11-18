"""Ekstraksi tabel dari PDF publikasi BPS "Indeks Harga Properti Perumahan 2025".

Sumber : data/raw/bps/bps_ihpp_2025.pdf (tidak diubah)
Keluaran: data/processed/ihpp_area_coverage_2025.csv   (Lampiran 1: cakupan wilayah SHPP + kode BPS)
          data/processed/ihpp_shpp_questionnaire.csv  (Lampiran 2: daftar variabel kuesioner SHPP)

Run: python3 scripts/extract_ihpp_tables.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

PDF_PATH = Path("data/raw/bps/bps_ihpp_2025.pdf")
OUT_DIR = Path("data/processed")

TOKEN = re.compile(r"\[(\d+)\]\s*([^\[]+)")


def extract_text() -> str:
    from _pipeline_lib import pdf_text

    txt, _ = pdf_text(PDF_PATH)
    return txt


def parse_area_coverage(txt: str) -> pd.DataFrame:
    """Lampiran 1: cakupan wilayah SHPP. Kode provinsi 2 digit, kode kab/kota 4 digit."""
    start = txt.rfind("Cakupan Wilayah Survei Harga Properti Perumahan")
    if start == -1:
        raise SystemExit("Lampiran 1 tidak ditemukan")
    block = txt[start:start + 20000]
    rows = []
    for line in block.splitlines():
        if any(k in line for k in ("Halaman", "Province", "Regency", "halaman")):
            continue
        toks = TOKEN.findall(line)
        i = 0
        while i < len(toks):
            code, name = toks[i][0], toks[i][1].strip()
            if len(code) == 2 and i + 3 < len(toks) and len(toks[i + 2][0]) == 4:
                reg_code, reg_name = toks[i + 2][0], toks[i + 3][1].strip()
                rows.append({"kode_provinsi": code, "nama_provinsi": name,
                             "kode_kabkota": reg_code, "nama_kabkota": reg_name})
                i += 4
                continue
            if len(code) == 2 and i + 1 < len(toks) and len(toks[i + 1][0]) == 4:
                reg_code, reg_name = toks[i + 1][0], toks[i + 1][1].strip()
                rows.append({"kode_provinsi": code, "nama_provinsi": name,
                             "kode_kabkota": reg_code, "nama_kabkota": reg_name})
                i += 2
                continue
            i += 1
    df = pd.DataFrame(rows).drop_duplicates()
    return df.sort_values(["kode_provinsi", "kode_kabkota"]).reset_index(drop=True)


def parse_questionnaire(txt: str) -> pd.DataFrame:
    """Lampiran 2: butir kuesioner SHPP per blok (BLOK I, II, ...) termasuk identitas properti."""
    start = txt.rfind("Lampiran 2 Kuesioner Survei Harga Properti Perumahan")
    if start == -1:
        start = txt.rfind("Kuesioner Survei Harga Properti Perumahan")
    block = txt[start:start + 40000] if start != -1 else txt[-20000:]
    rows = []
    blok = ""
    for line in block.splitlines():
        if re.match(r"^\s*BLOK\s+[IVXLC]+\b", line):
            m = re.match(r"^\s*(BLOK\s+[IVXLC]+)\s*\.?\s*(.*)$", line)
            blok = m.group(1) if m else line.strip()
            rows.append({"no": None, "blok": blok, "item": m.group(2).strip() if m else ""})
            continue
        m = re.match(r"^\s*(\d+)\.\s*(.+?)\s*(?:\.{3,}|…{2,})?\s*$", line)
        if not m:
            continue
        name = m.group(2).strip()
        if len(name) < 2:
            continue
        rows.append({"no": int(m.group(1)), "blok": blok, "item": name})
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.drop_duplicates(subset=["no", "item"]).reset_index(drop=True)


def parse_variable_definitions(txt: str) -> pd.DataFrame:
    """Keterangan Variabel: definisi variabel (luas lahan, tenaga kerja, harga, jarak, ...)."""
    start = txt.rfind("Keterangan Variabel")
    if start == -1:
        start = txt.rfind("Variable Description")
    block = txt[start:start + 12000] if start != -1 else txt[-12000:]
    rows = []
    for line in block.splitlines():
        m = re.match(r"^\s*(\d+)\.\s*(.+?)\s*(?:\.{3,}|…{2,}|\s{3,}.*)?$", line)
        if not m:
            continue
        name = m.group(2).strip()
        if len(name) < 3 or name.startswith("("):
            continue
        rows.append({"no": int(m.group(1)), "variabel": name})
    df = pd.DataFrame(rows).drop_duplicates(subset=["no"])
    return df.sort_values("no").reset_index(drop=True)


def main() -> None:
    if not PDF_PATH.exists():
        raise SystemExit(f"PDF tidak ada: {PDF_PATH}")
    txt = extract_text()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    area = parse_area_coverage(txt)
    area.to_csv(OUT_DIR / "ihpp_area_coverage_2025.csv", index=False)
    print(f"area coverage: {len(area)} baris, {area['nama_provinsi'].nunique()} provinsi, "
          f"{area['kode_kabkota'].nunique()} kode kab/kota, {area['nama_kabkota'].nunique()} nama unik")

    q = parse_questionnaire(txt)
    q.to_csv(OUT_DIR / "ihpp_shpp_questionnaire_fields.csv", index=False)
    print(f"kuesioner: {len(q)} butir")

    v = parse_variable_definitions(txt)
    v.to_csv(OUT_DIR / "ihpp_shpp_variable_definitions.csv", index=False)
    print(f"keterangan variabel: {len(v)} variabel")
    if len(q):
        print(q.head(25).to_string(index=False))


if __name__ == "__main__":
    main()
