"""Parse BPS "Statistics Table" JSON payloads into tidy tables.

The BPS statistics-table pages ship their data as a JavaScript object with a
`datacontent` map whose keys encode the dimension codes (wilayah / var / year /
...). This script pulls that payload from the page (for the wilayah labels, which
the saved JSON files omit) and decodes it into one row per observation.

Outputs: data/processed/bps_tables/<slug>.csv
         data/preview/bps/bps_tables/<slug>_preview.csv

Run: python3 scripts/parse_bps_statistics_tables.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

from _pipeline_lib import UA, ensure_dirs, log  # noqa: E402

RAW_DIR = Path("data/raw/bps/statistics_tables")
OUT_DIR = Path("data/processed/bps_tables")
PREVIEW_DIR = Path("data/preview/bps/bps_tables")



# Some saved JSONs carry a short (base64 id only) statistics-table URL that no
# longer resolves; these canonical slugs were confirmed against the BPS pages.
URL_OVERRIDES = {
    "hunian_layak_per_kabupaten_kota_persen":
        "https://www.bps.go.id/id/statistics-table/2/MjY5OSMy/11-1-1-a-persentase-rumah-tangga-yang-memiliki-akses-terhadap-hunian-yang-layak-menurut-kabupaten-kota-persen.html",
    "hunian_layak_per_provinsi_persen":
        "https://www.bps.go.id/id/statistics-table/2/MTI0MSMy/11-1-1-a-persentase-rumah-tangga-yang-memiliki-akses-terhadap-hunian-yang-layak-menurut-provinsi-persen.html",
    "ihpp_indeks_harga_properti_perumah_2019_100_jenis_properti":
        "https://www.bps.go.id/id/statistics-table/2/MjU0NyMy/indeks-harga-properti-perumahan-ihpp-maret-2019-100-menurut-jenis-properti.html",
    "ihpp_pertumbuhan_yoy_2019_100_jenis_properti":
        "https://www.bps.go.id/id/statistics-table/2/MjU0OSMy/pertumbuhan-indeks-harga-properti-perumahan-ihpp-tahun-ke-tahun-maret-2019-100-menurut-jenis-properti-persen.html",
}

def fetch(url: str, timeout: int = 90) -> str:
    proc = subprocess.run(
        ["curl", "-sS", "--http1.1", "-L", "-A", UA, "--max-time", str(timeout), url],
        capture_output=True, text=True, timeout=timeout + 20,
    )
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or "").strip()[-200:])
    return proc.stdout



def extract_payload(html: str) -> dict | None:
    """The statistics-table page embeds the table payload as ONE escaped JSON
    string ({\"datacontent\":{...},\"vervar\":[...]}). Other scripts on the
    page also contain `{\"` sequences, so pick the candidate closest before the
    `datacontent` marker that parses and carries the expected keys."""
    marker = html.find("datacontent")
    if marker == -1:
        return None
    starts = [i for i in range(len(html)) if html.startswith('{\\"', i) and i < marker]
    for start in starts:
        depth = 0
        end = None
        for i in range(start, len(html)):
            c = html[i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        if not end:
            continue
        frag = html[start:end].encode().decode("unicode_escape")
        try:
            obj = json.loads(frag)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and "datacontent" in obj:
            return obj
    return None


def extract_js_field(html: str, key: str) -> str | None:
    """Pull a field out of the embedded JS object (values are JSON fragments)."""
    m = re.search(r'\\"' + re.escape(key) + r'\\":', html)
    if not m:
        return None
    i = m.end()
    if html[i] in "{\"":
        open_ch, close_ch = "{", "}"
        if html[i] == '"':
            j = html.find('"', i + 1)
            return html[i + 1 : j].encode().decode("unicode_escape")
        depth = 0
        in_str = False
        esc = False
        for k in range(i, len(html)):
            c = html[k]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
                continue
            if c == '"':
                in_str = True
            elif c == open_ch:
                depth += 1
            elif c == close_ch:
                depth -= 1
                if depth == 0:
                    frag = html[i : k + 1]
                    return frag.encode().decode("unicode_escape")
    elif html[i] == "[":
        depth = 0
        in_str = False
        esc = False
        for k in range(i, len(html)):
            c = html[k]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
                continue
            if c == '"':
                in_str = True
            elif c == "[":
                depth += 1
            elif c == "]":
                depth -= 1
                if depth == 0:
                    frag = html[i : k + 1]
                    return frag.encode().decode("unicode_escape")
    return None


def load_pairs(frag: str | None) -> dict:
    if not frag:
        return {}
    try:
        items = json.loads(frag)
    except json.JSONDecodeError:
        return {}
    return {str(it["val"]): it["label"] for it in items if isinstance(it, dict) and "val" in it}


def decode(datacontent: dict, geo_pool: dict, cat_pool: dict, tahun: dict,
           province_map: dict | None = None) -> pd.DataFrame:
    """Decode BPS datacontent keys into wilayah / jenis / tahun columns.

    BPS encodes dimensions in the key: [wilayah][jenis][konstanta tabel]
    [tahun][...]. A geographic dimension shows up as `varvervar`, or as a
    `vervar` holding >20 codes; a short `vervar` is a category dimension.
    """
    province_map = province_map or {}
    geo_codes = sorted(geo_pool, key=len, reverse=True)
    cat_codes = sorted(cat_pool, key=len, reverse=True)
    prov_codes = sorted(province_map, key=len, reverse=True)

    rows = []
    for key, value in datacontent.items():
        rest = key
        w = ""
        for gc in geo_codes:
            if rest.startswith(gc):
                w = geo_pool[gc]
                rest = rest[len(gc):]
                break
        if not w:
            for pc in prov_codes:
                if rest.startswith(pc):
                    w = province_map[pc]
                    rest = rest[len(pc):]
                    break
        c = ""
        for cc in cat_codes:
            if rest.startswith(cc):
                c = cat_pool[cc]
                rest = rest[len(cc):]
                break
        th = ""
        for tc, tl in sorted(tahun.items(), key=lambda x: -len(x[0])):
            if tc and tc in rest:
                th = tl
                break
        if not th:
            m = re.search(r"(20\d{2})", key)
            if m:
                th = m.group(1)
        rows.append(
            {
                "kode_wilayah": w,
                "wilayah": w,
                "jenis": c,
                "tahun": th,
                "nilai": value,
                "kode_mentah": key,
            }
        )
    df = pd.DataFrame(rows)
    if "nilai" in df:
        df["nilai"] = pd.to_numeric(df["nilai"], errors="coerce")
    return df


def main() -> None:
    ensure_dirs()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(RAW_DIR.glob("*.json"))
    if not files:
        log(f"tidak ada JSON di {RAW_DIR}")
        return

    payloads = {}
    for jf in files:
        saved = json.loads(jf.read_text(encoding="utf-8"))
        url = URL_OVERRIDES.get(jf.stem) or saved.get("source_url")
        html = ""
        if url:
            try:
                html = fetch(url)
            except Exception as exc:  # noqa: BLE001
                log(f"{jf.name}: gagal ambil halaman ({exc})")
        payload = {
            "geo": {}, "cat": {}, "tahun": {}, "datacontent": {},
            "title": saved.get("title", jf.stem),
            "source_url": url,
            "last_update": saved.get("last_update"),
            "note": saved.get("note"),
        }
        if html:
            full = extract_payload(html)
            if full:
                vv = {str(i["val"]): i["label"] for i in full.get("vervar", []) if isinstance(i, dict)}
                vvv = {str(i["val"]): i["label"] for i in full.get("varvervar", []) if isinstance(i, dict)}
                payload["tahun"] = {str(i["val"]): i["label"] for i in full.get("tahun", []) if isinstance(i, dict)}
                payload["datacontent"] = full.get("datacontent", {})
                if vvv:
                    payload["geo"] = vvv
                elif len(vv) > 20:
                    payload["geo"] = vv
                else:
                    payload["cat"] = vv
        if not payload["datacontent"]:
            payload["datacontent"] = saved.get("datacontent", {})
        if not payload["tahun"]:
            payload["tahun"] = {str(v["val"]): v["label"] for v in saved.get("tahun", [])}
        if not payload["cat"] and saved.get("vervar") and len(saved["vervar"]) <= 20:
            payload["cat"] = {str(v["val"]): v["label"] for v in saved["vervar"]}
        payloads[jf.stem] = payload

    # global BPS wilayah code maps, learned from every payload that exposes labels
    kabkota_map: dict[str, str] = {}
    prov_map: dict[str, str] = {}
    for pl in payloads.values():
        for code, label in pl["geo"].items():
            if len(code) == 4:
                kabkota_map.setdefault(code, label)
            elif len(code) == 2:
                prov_map.setdefault(code, label)
    log(f"peta wilayah: {len(kabkota_map)} kab/kota, {len(prov_map)} provinsi")

    for slug, pl in payloads.items():
        geo = dict(pl["geo"])
        for code, label in kabkota_map.items():
            geo.setdefault(code, label)
        for code, label in prov_map.items():
            geo.setdefault(code, label)
        df = decode(pl["datacontent"], geo, pl["cat"], pl["tahun"], prov_map)
        out = OUT_DIR / f"{slug}.csv"
        df.to_csv(out, index=False)
        preview = (
            pd.concat([df.head(20), df.tail(20), df.sample(min(10, len(df)), random_state=42)])
            if len(df)
            else df
        )
        preview.to_csv(PREVIEW_DIR / f"{slug}_preview.csv", index=False)
        meta = {
            "title": pl["title"], "source_url": pl["source_url"],
            "last_update": pl["last_update"], "note": pl["note"],
            "rows": int(len(df)), "wilayah_unique": int(df["wilayah"].nunique()),
            "years": sorted(df["tahun"].unique().tolist()),
        }
        (OUT_DIR / f"{slug}_meta.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        log(f"{slug}: {len(df)} baris | wilayah {df['wilayah'].nunique()} | "
            f"tahun {meta['years']} | jenis {df['jenis'].nunique()}")


if __name__ == "__main__":
    main()
