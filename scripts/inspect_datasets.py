"""Tahap 3 - Inspection.

Opens every raw file, reports its real structure (sheets, rows, columns, dtypes,
periods, geography) and saves CSV previews (first 20 / last 20 / 10 random rows)
under data/preview/<institution>/. Raw files are read-only here.

Run: python3 scripts/inspect_datasets.py
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

from _pipeline_lib import (  # noqa: E402
    AUDIT,
    INSTITUTION_DIRS,
    PREVIEW,
    build_preview,
    dataset_id,
    detect_roles,
    ensure_dirs,
    institution_of,
    log,
    now_utc,
    pdf_text,
    profile_frame,
    raw_files,
    write_csv,
    write_json,
)

INSPECT_DIR = AUDIT / "per_dataset"


# --------------------------------------------------------------------------- helpers
def save_preview(df, out_path: Path, sheet_label: str = "") -> None:
    if df is None or len(df) == 0:
        return
    prev = build_preview(df)
    prev.to_csv(out_path, index=False)
    write_csv(
        out_path.with_name(out_path.stem + "_manifest.csv"),
        [
            {
                "dataset_preview_file": out_path.name,
                "sheet_or_section": sheet_label,
                "rows_in_source": len(df),
                "rows_in_preview": len(prev),
                "preview_parts": "first_20 | last_20 | random_10",
                "generated_at_utc": now_utc(),
            }
        ],
    )


def read_csv_any(path: Path):
    """CSV from Indonesian portals: UTF-8 BOM, comma or semicolon delimiter."""
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            df = pd.read_csv(path, encoding=enc, sep=None, engine="python")
            if df.shape[1] > 1:
                return df
        except Exception:  # noqa: BLE001
            continue
    return pd.read_csv(path, encoding="utf-8", sep=";", engine="python")


def inspect_csv(path: Path, inst: str) -> dict:
    df = read_csv_any(path)
    prof = profile_frame(df)
    save_preview(df, PREVIEW / INSTITUTION_DIRS[inst] / f"{dataset_id(path)}_preview.csv", "csv")
    return {
        "file": path.name,
        "format": "CSV",
        "sheets": [
            {
                "sheet": "(csv)",
                "rows_with_data": prof["rows"],
                "cols_with_data": prof["cols"],
                "columns": prof["columns"],
                "roles": detect_roles([c["column"] for c in prof["columns"]]),
                "full_row_duplicates": prof["full_row_duplicates"],
            }
        ],
        "n_sheets": 1,
        "rows": prof["rows"],
        "cols": prof["cols"],
        "columns": prof["columns"],
        "full_row_duplicates": prof["full_row_duplicates"],
        "roles": detect_roles([c["column"] for c in prof["columns"]]),
    }


def inspect_xlsx(path: Path, inst: str) -> dict:
    import openpyxl

    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    sheets = []
    outdir = PREVIEW / INSTITUTION_DIRS[inst]
    for name in wb.sheetnames:
        grid = pd.read_excel(path, sheet_name=name, header=None)
        df = grid.dropna(how="all").dropna(axis=1, how="all")
        df.columns = [f"col_{i+1}" for i in range(df.shape[1])]
        prof = profile_frame(df)
        sheets.append(
            {
                "sheet": name,
                "grid_rows": int(grid.shape[0]),
                "grid_cols": int(grid.shape[1]),
                "rows_with_data": int(df.shape[0]),
                "cols_with_data": int(df.shape[1]),
                "columns": prof["columns"],
                "roles": detect_roles([c["column"] for c in prof["columns"]]),
                "full_row_duplicates": prof["full_row_duplicates"],
            }
        )
        safe = "".join(ch if ch.isalnum() else "_" for ch in name)
        save_preview(df, outdir / f"{dataset_id(path)}__{safe}_preview.csv", name)

    extra = {}
    if "SHPR" in path.name or "shpr" in path.name.lower():
        extra = shpr_long_tables(path, inst)
    return {
        "file": path.name,
        "format": "XLSX",
        "sheets": sheets,
        "n_sheets": len(sheets),
        "derived_long_tables": extra,
    }


def shpr_long_tables(path: Path, inst: str) -> dict:
    """Convert the SHPR wide workbook to tidy long tables (index + growth)."""
    import audit_shpr

    try:
        report, idx, gro = audit_shpr.audit(path)
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}
    outdir = PREVIEW / INSTITUTION_DIRS[inst]
    tag = audit_shpr.vintage_tag(path.name)
    idx_out = outdir / f"shpr_index_{tag}_long.csv"
    gro_out = outdir / f"shpr_growth_{tag}_long.csv"
    idx.to_csv(idx_out, index=False)
    gro.to_csv(gro_out, index=False)
    save_preview(idx, idx_out, "TABEL 1+TABEL 2 (long)")
    save_preview(gro, gro_out, "TABEL 3 (long)")
    write_json(INSPECT_DIR / f"shpr_audit_{tag}.json", report)
    return {
        "index_long": {
            "file": str(idx_out.relative_to(PREVIEW.parent.parent)),
            "rows": int(idx.shape[0]),
            "cols": int(idx.shape[1]),
            "columns": [c for c in idx.columns],
        },
        "growth_long": {
            "file": str(gro_out.relative_to(PREVIEW.parent.parent)),
            "rows": int(gro.shape[0]),
            "cols": int(gro.shape[1]),
            "columns": [c for c in gro.columns],
        },
    }


def inspect_pdf(path: Path, inst: str) -> dict:
    txt, pages = pdf_text(path)
    lines = [ln.rstrip() for ln in txt.splitlines()]
    nonempty = [ln for ln in lines if ln.strip()]
    outdir = PREVIEW / INSTITUTION_DIRS[inst]
    rows = []
    for i, ln in enumerate(nonempty[:60]):
        rows.append({"part": "head", "line_no": i, "text": ln})
    for i, ln in enumerate(nonempty[-60:]):
        rows.append({"part": "tail", "line_no": len(nonempty) - 60 + i, "text": ln})
    prev = outdir / f"{dataset_id(path)}_preview.csv"
    write_csv(prev, rows)
    (outdir / f"{dataset_id(path)}_extracted_text.txt").write_text(txt, encoding="utf-8")
    table_hits = [ln for ln in nonempty if "Tabel" in ln or "TABLE" in ln][:20]
    return {
        "file": path.name,
        "format": "PDF",
        "pages": pages,
        "text_lines": len(nonempty),
        "table_headers_detected": table_hits,
        "preview": str(prev.relative_to(PREVIEW.parent.parent)),
        "note": "PDF tidak diparse menjadi tabel numerik otomatis; isi tabel diekstrak manual",
    }


def inspect_zip(path: Path, inst: str) -> dict:
    with zipfile.ZipFile(path) as zf:
        members = [{"name": i.filename, "bytes": i.file_size, "mtime": str(i.date_time)} for i in zf.infolist()]
    return {"file": path.name, "format": "ZIP", "members": members}


def inspect_json(path: Path, inst: str) -> dict:
    """BPS Statistics Table payload -> decoded long table (data/processed/bps_tables)."""
    decoded = Path("data/processed/bps_tables") / f"{path.stem}.csv"
    if not decoded.exists():
        return {"file": path.name, "format": "JSON", "sheets": [], "n_sheets": 0,
                "note": "payload BPS Statistics Table (belum di-decode)"}
    df = read_csv_any(decoded)
    prof = profile_frame(df)
    save_preview(df, PREVIEW / INSTITUTION_DIRS[inst] / f"{dataset_id(path)}_decoded_preview.csv",
                 "BPS statistics table (decoded)")
    return {
        "file": path.name,
        "format": "JSON (BPS Statistics Table payload)",
        "sheets": [
            {
                "sheet": "decoded",
                "rows_with_data": prof["rows"],
                "cols_with_data": prof["cols"],
                "columns": prof["columns"],
                "roles": detect_roles([c["column"] for c in prof["columns"]]),
                "full_row_duplicates": prof["full_row_duplicates"],
            }
        ],
        "n_sheets": 1,
        "rows": prof["rows"],
        "cols": prof["cols"],
        "note": f"long table hasil decode: {decoded}",
    }


def inspect_other(path: Path, inst: str) -> dict:
    return {"file": path.name, "format": path.suffix.lstrip(".").upper(), "note": "tidak ada parser khusus"}


def main() -> None:
    ensure_dirs()
    INSPECT_DIR.mkdir(parents=True, exist_ok=True)
    summary = []
    for path in raw_files():
        inst = institution_of(path)
        did = dataset_id(path)
        log(f"inspecting {path.relative_to(PREVIEW.parent.parent)}")
        try:
            if path.suffix.lower() == ".csv":
                info = inspect_csv(path, inst)
            elif path.suffix.lower() == ".xlsx":
                csv_twin = [q for q in path.parent.glob("*.csv") if q.stem[:7] == path.stem[:7]]
                if csv_twin:
                    info = {
                        "file": path.name,
                        "format": "XLSX",
                        "sheets": [],
                        "n_sheets": None,
                        "note": f"isi identik dengan {csv_twin[0].name} (CSV); XLSX tidak dianalisis ulang",
                    }
                else:
                    info = inspect_xlsx(path, inst)
            elif path.suffix.lower() == ".pdf":
                info = inspect_pdf(path, inst)
            elif path.suffix.lower() == ".json":
                info = inspect_json(path, inst)
            elif path.suffix.lower() == ".zip":
                info = inspect_zip(path, inst)
            else:
                info = inspect_other(path, inst)
            info["status"] = "OK"
        except Exception as exc:  # noqa: BLE001
            info = {"file": path.name, "status": "ERROR", "error": f"{type(exc).__name__}: {exc}"}
        info["dataset_id"] = did
        info["institution"] = inst
        info["bytes"] = path.stat().st_size
        info["inspected_at_utc"] = now_utc()
        write_json(INSPECT_DIR / f"inspection_{did}.json", info)
        summary.append({"dataset_id": did, "institution": inst, "file": path.name,
                        "status": info["status"], "rows": info.get("rows"),
                        "cols": info.get("cols"), "sheets": info.get("n_sheets"),
                        "pages": info.get("pages")})
    write_csv(INSPECT_DIR / "inspection_summary.csv", summary)
    log(f"done: {len(summary)} files inspected")


if __name__ == "__main__":
    main()
