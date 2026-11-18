"""Ekstrak tabel backlog dari publikasi BPS "Statistik Perumahan 2026".

Sumber : data/raw/bps/bps_statistik_perumah_2026.pdf (read-only; tidak pernah ditulis)
Keluaran: data/processed/sp2026_backlog_provinsi.csv   (Tabel 2.1 & 2.3)
          data/processed/sp2026_backlog_kabkota.csv     (Tabel 2.2 & 2.4)
          data/processed/sp2026_backlog_quarantine.csv  (baris tidak dapat dipastikan)

Aturan ekstraksi v2 (2026-11-18) - menggantikan parsing "angka saja" yang menggeser kolom:

  * Setiap sel diidentifikasi POSISI, bukan urutan token. Posisi kolom diambil dari
    baris header "(1) (2) (3) (4) (5)" yang berulang di setiap halaman tabel. Dengan
    ini sel kosong / "NA" / "-" / "..." tetap menempati kolomnya sendiri.
  * Notasi sumber BPS (Statistik Perumahan 2026, halaman 26 "notasi"):
        angka  -> nilai
        "NA"   -> Not Applicable / data tidak dapat ditampilkan (missing, BUKAN 0)
        "–"    -> nol mutlak ATAU tidak ada data estimasi (ambigu di sumber;
                  tetap missing, BUKAN 0)
        "~0"   -> data/nilai sangat kecil/mendekati nol (bukan missing; nilai 0
                  dengan status 'approx_zero_source' sehingga tetap bisa dibedakan
                  dari nol eksak)
        "…"    -> data tidak tersedia (missing, BUKAN 0)
        (sel kosong) -> missing (status 'missing_source_empty')
  * Missing TIDAK PERNAH diubah menjadi 0. Setiap sel menyimpan statusnya di kolom
    `value_status_*`.
  * Baris yang tidak dapat dipastikan (jumlah sel != 4, sel di luar kolom, nama tidak
    terbaca) masuk KARANTINA dengan alasannya, tidak dipaksakan menjadi nilai.
  * Baris dapat ditelusuri ke sumber: `source_page`, `source_line`, `source_text`.

Kolom nilai (urutan tetap, sesuai header PDF):
    (2) Persentase 2025 | (3) Persentase 2026 | (4) Jumlah RT (ribu) 2025 | (5) Jumlah RT (ribu) 2026

Run: python3 scripts/extract_sp2026_backlog.py
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pandas as pd

PDF = Path("data/raw/bps/bps_statistik_perumah_2026.pdf")
OUT_DIR = Path("data/processed")

TABLES = {
    "Tabel 2.1": ("backlog_1", "provinsi", "Backlog 1 Menurut Provinsi"),
    "Tabel 2.2": ("backlog_1", "kabkota", "Backlog 1 Menurut Kabupaten/Kota"),
    "Tabel 2.3": ("backlog_2", "provinsi", "Backlog 2 Menurut Provinsi"),
    "Tabel 2.4": ("backlog_2", "kabkota", "Backlog 2 Menurut Kabupaten/Kota"),
}

VALUE_COLS = [
    "persentase_2025",
    "persentase_2026",
    "jumlah_rt_ribu_2025",
    "jumlah_rt_ribu_2026",
]
STATUS_COLS = [f"value_status_{c}" for c in VALUE_COLS]

NUM_RE = re.compile(r"\d{1,3}(?:\.\d{3})*,\d{1,2}")
TOKEN_RE = re.compile(r"\S+")
MARKER_RE = re.compile(r"\(1\).*\(2\).*\(3\).*\(4\).*\(5\)")
TABLE_START_RE = re.compile(r"^(Tabel|Gambar|Lampiran)\s+\d")

# Fragmen watermark BPS ("bps.go.id") yang disisipkan di antara sel. Hanya dicocokkan
# sebagai token utuh, jadi tidak merusak nama wilayah (mis. "Una-Una").
WATERMARK_TOKENS = {"id", "go", "ps", "b.w", ".b", "w", "s:", "tp", "ht", "//w", "//"}

# Notasi sumber -> status sel
STATUS_FOR_TOKEN = {
    "NA": "missing_source_na",
    "…": "missing_source_ellipsis",  # ...
    "–": "missing_source_dash",       # -
    "—": "missing_source_dash",       # --
    "-": "missing_source_dash",
    "~0": "approx_zero_source",        # nilai sangat kecil/mendekati nol
}

FURNITURE_RE = re.compile(
    r"^(?:"
    r"Perkembangan Statistik Perumahan di Indonesia.*|"
    r"Statistik Perumahan 2026|"
    r"\d+|"
    r"Lanjutan Tabel.*|"
    r"Tabel 2\.\d.*|"
    r".*\(ribu rumah tangga\).*|"
    r"Persentase.*|"
    r"Kabupaten/Kota|"
    r"Provinsi|"
    r"2025\s+2026.*|"
    r"\(1\).*\(5\).*|"
    r"Sumber:.*|"
    r"Catatan:.*"
    r")$"
)


def to_float(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


def load_lines() -> list[dict]:
    """Baca PDF jadi daftar baris: teks + nomor halaman + nomor baris global."""
    proc = subprocess.run(
        ["pdftotext", "-layout", str(PDF), "-"], capture_output=True, text=True, timeout=600
    )
    if proc.returncode != 0:
        raise SystemExit(f"pdftotext gagal: {proc.stderr[-300:]}")
    out: list[dict] = []
    n = 1
    for page_no, page in enumerate(proc.stdout.split("\f"), start=1):
        for text in page.split("\n"):
            out.append({"text": text, "page": page_no, "line": n})
            n += 1
    return out


def find_table(lines: list[dict], table_no: str, subtitle: str) -> tuple[int, int]:
    """Rentang [start, end) baris untuk sebuah tabel."""
    start = None
    for i, ln in enumerate(lines):
        if ln["line"] > 700 and ln["text"].strip() == table_no:
            window = " ".join(x["text"] for x in lines[i : i + 4])
            if subtitle in window:
                start = i
                break
    if start is None:
        raise SystemExit(f"tabel {table_no} tidak ditemukan di PDF")
    end = len(lines)
    for j in range(start + 1, len(lines)):
        s = lines[j]["text"].strip()
        if TABLE_START_RE.match(s) and not s.startswith("Lanjutan"):
            end = j
            break
    return start, end


def page_markers(lines: list[dict], start: int, end: int) -> dict[int, list[int]]:
    """Posisi marker (1)..(5) per halaman."""
    markers: dict[int, list[int]] = {}
    for ln in lines[start:end]:
        m = MARKER_RE.search(ln["text"])
        if m:
            pos = [mm.start() for mm in re.finditer(r"\(\d\)", ln["text"])]
            if len(pos) == 5:
                markers[ln["page"]] = pos
    return markers


def classify(token: str) -> tuple[str, str]:
    """(jenis, status) untuk satu token whitespace."""
    if token in WATERMARK_TOKENS:
        return "watermark", ""
    if NUM_RE.fullmatch(token):
        return "number", "value"
    if token in STATUS_FOR_TOKEN:
        return "missing", STATUS_FOR_TOKEN[token]
    return "text", ""


def parse_table(
    lines: list[dict], table_no: str, level: str, subtitle: str
) -> tuple[list[dict], list[dict]]:
    """Kembalikan (baris_data, baris_karantina)."""
    start, end = find_table(lines, table_no, subtitle)
    markers = page_markers(lines, start, end)
    if not markers:
        raise SystemExit(f"tabel {table_no}: baris header kolom tidak ditemukan")
    fallback = next(iter(markers.values()))

    rows: list[dict] = []
    quarantine: list[dict] = []
    pending: dict | None = None

    def close_pending(reason: str = "") -> None:
        nonlocal pending
        if pending is None:
            return
        if len(pending["cells"]) == 4:
            rows.append(build_row(pending))
        else:
            quarantine.append(
                {
                    "tabel": table_no,
                    "level": level,
                    "wilayah_raw": pending["name"],
                    "reason": reason or f"incomplete_row: {len(pending['cells'])} dari 4 sel",
                    "source_page": pending["page"],
                    "source_line": pending["line"],
                    "source_text": pending["raw"],
                }
            )
        pending = None

    def build_row(p: dict) -> dict:
        cells = p["cells"]
        out = {
            "wilayah": p["name"],
            "source_page": p["page"],
            "source_line": p["line"],
            "source_text": p["raw"],
            "extraction_status": "ok",
            "extraction_note": "",
        }
        for col, cell in zip(VALUE_COLS, cells):
            if cell["status"] == "value":
                out[col] = cell["value"]
            elif cell["status"] == "approx_zero_source":
                out[col] = 0.0
            else:
                out[col] = float("nan")
            out[f"value_status_{col}"] = cell["status"]
        return out

    for ln in lines[start:end]:
        text = ln["text"]
        stripped = text.strip()
        if not stripped:
            continue
        if FURNITURE_RE.match(stripped):
            continue

        page_cols = markers.get(ln["page"], fallback)
        centers = [p + 1 for p in page_cols[1:5]]  # kolom nilai (2)..(5)

        parts = [(m.group(0), m.start(), m.end()) for m in TOKEN_RE.finditer(text)]
        name_tokens: list[str] = []
        value_tokens: list[tuple[str, int, int, str]] = []
        for tok, s0, e0 in parts:
            kind, status = classify(tok)
            if kind == "watermark":
                continue
            if kind == "text":
                name_tokens.append(tok)
            else:
                value_tokens.append((tok, s0, e0, status))

        if not value_tokens:
            # baris tanpa nilai: header kelompok provinsi ("Aceh", "Kep. Riau") atau sampah.
            continue

        assigned: dict[int, tuple[str, int, int, str]] = {}
        broken = False
        for tok, s0, e0, status in value_tokens:
            center = (s0 + e0) // 2
            dist, idx = min((abs(center - c), i) for i, c in enumerate(centers))
            if dist > 5:
                close_pending("value_outside_columns")
                quarantine.append(
                    {
                        "tabel": table_no,
                        "level": level,
                        "wilayah_raw": " ".join(name_tokens),
                        "reason": f"value_outside_columns: {tok} di kolom tak dikenal",
                        "source_page": ln["page"],
                        "source_line": ln["line"],
                        "source_text": stripped,
                    }
                )
                pending = None
                broken = True
                break
            if idx in assigned:
                close_pending("duplicate_column_value")
                quarantine.append(
                    {
                        "tabel": table_no,
                        "level": level,
                        "wilayah_raw": " ".join(name_tokens),
                        "reason": "duplicate_column_value",
                        "source_page": ln["page"],
                        "source_line": ln["line"],
                        "source_text": stripped,
                    }
                )
                pending = None
                broken = True
                break
            assigned[idx] = (tok, s0, e0, status)
        if broken:
            continue

        if name_tokens:
            close_pending()
            name = re.sub(r"\s+", " ", " ".join(name_tokens)).strip(" .,-")
            if not name:
                quarantine.append(
                    {
                        "tabel": table_no,
                        "level": level,
                        "wilayah_raw": "",
                        "reason": "empty_name",
                        "source_page": ln["page"],
                        "source_line": ln["line"],
                        "source_text": stripped,
                    }
                )
                continue
            pending = {
                "name": name,
                "page": ln["page"],
                "line": ln["line"],
                "raw": stripped,
                "cells": [],
                "col": [],
            }
        elif pending is None:
            quarantine.append(
                {
                    "tabel": table_no,
                    "level": level,
                    "wilayah_raw": "",
                    "reason": "orphan_value_line",
                    "source_page": ln["page"],
                    "source_line": ln["line"],
                    "source_text": stripped,
                }
            )
            continue

        for idx in sorted(assigned):
            tok, s0, e0, status = assigned[idx]
            if idx in pending["col"]:
                continue
            pending["col"].append(idx)
            pending["cells"].append(
                {
                    "value": to_float(tok) if status == "value" else float("nan"),
                    "status": status,
                    "col": idx,
                }
            )
        pending["cells"].sort(key=lambda c: c["col"])
        if len(pending["cells"]) == 4:
            close_pending()

    close_pending()
    return rows, quarantine


def main() -> None:
    if not PDF.exists():
        raise SystemExit(f"PDF tidak ada: {PDF}")
    lines = load_lines()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    prov, kab, quar = [], [], []
    for table_no, (backlog, level, subtitle) in TABLES.items():
        rows, q = parse_table(lines, table_no, level, subtitle)
        df = pd.DataFrame(rows)
        df.insert(0, "backlog", backlog)
        df.insert(0, "level", level)
        df.insert(0, "tabel", table_no)
        for c in VALUE_COLS:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        print(f"{table_no} ({backlog}, {level}): {len(df)} baris, {len(q)} karantina")
        (prov if level == "provinsi" else kab).append(df)
        for row in q:
            row["backlog"] = backlog
            quar.append(row)

    if prov:
        pd.concat(prov, ignore_index=True).to_csv(
            OUT_DIR / "sp2026_backlog_provinsi.csv", index=False
        )
    if kab:
        pd.concat(kab, ignore_index=True).to_csv(
            OUT_DIR / "sp2026_backlog_kabkota.csv", index=False
        )
    pd.DataFrame(
        quar,
        columns=[
            "tabel", "level", "backlog", "wilayah_raw", "reason",
            "source_page", "source_line", "source_text",
        ],
    ).to_csv(OUT_DIR / "sp2026_backlog_quarantine.csv", index=False)

    k = pd.concat(kab, ignore_index=True) if kab else pd.DataFrame()
    if not k.empty:
        print("\nringkasan kab/kota:")
        print(k.groupby("backlog").size().to_string())
        miss = (k[STATUS_COLS] != "value").any(axis=1)
        print(f"baris dengan >=1 sel missing: {int(miss.sum())}")
        cols = ["wilayah", "backlog"] + VALUE_COLS + STATUS_COLS
        print(k.loc[miss, cols].head(14).to_string(index=False))


if __name__ == "__main__":
    main()
