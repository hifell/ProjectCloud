"""Render tiap slide deck tim jadi PNG 2560x1440.

Pemakaian:  python3 scripts/render_deck_tim_png.py
Output:     docs/penyajian_tim/slides/slide-NN-<slug>.png

Playwright + Chromium headless. Chart.js dimuat dari CDN; kalau tak terjangkau,
script tetap lanjut (chart kosong) dan mencetak peringatan.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
DECK = ROOT / "docs/penyajian_tim/deck.html"
OUT = ROOT / "docs/penyajian_tim/slides"

SLUGS = {
    "s1": "judul",
    "s2": "masalah-rq",
    "s3": "peran-anggota",
    "s4": "arsitektur",
    "s5": "alur-12-tahap",
    "s6": "sumber-data",
    "s7": "silver",
    "s8": "gold",
    "s9": "validasi-idempotensi",
    "s10": "azure-cloud",
    "s11": "handoff-api",
    "s12": "dashboard-live",
    "s13": "insight-kuadran",
    "s14": "ml-model",
    "s15": "demo-prediksi",
    "s16": "ringkasan",
}


def main() -> int:
    from playwright.sync_api import sync_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("slide-*.png"):
        old.unlink()

    written = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--force-color-profile=srgb"])
        page = browser.new_page(viewport={"width": 1400, "height": 900},
                                device_scale_factor=2)
        page.goto(DECK.as_uri(), wait_until="networkidle")
        page.wait_for_timeout(2500)

        for sid, slug in SLUGS.items():
            el = page.query_selector(f"#{sid}")
            if el is None:
                print(f"[SKIP] {sid} tidak ada di deck", file=sys.stderr)
                continue
            over = page.evaluate(
                """(sid) => {
                    const s = document.querySelector('#'+sid);
                    const pad = s.querySelector('.pad');
                    const foot = s.querySelector('.footer');
                    const pr = pad.getBoundingClientRect();
                    const fr = foot.getBoundingClientRect();
                    let maxBottom = pr.top;
                    for (const c of pad.querySelectorAll('*')) {
                        const r = c.getBoundingClientRect();
                        if (r.height > 0 && r.bottom > maxBottom) maxBottom = r.bottom;
                    }
                    return {contentBottom: Math.round(maxBottom),
                            footerTop: Math.round(fr.top),
                            overflowPx: Math.round(maxBottom - fr.top)};
                }""",
                sid,
            )
            if over["overflowPx"] > 2:
                print(f"[WARN] {sid} konten menabrak footer "
                      f"(+{over['overflowPx']}px, contentBottom={over['contentBottom']}, "
                      f"footerTop={over['footerTop']})", file=sys.stderr)
            m = re.fullmatch(r"(\d+)(b?)", sid[1:])
            label = f"{int(m.group(1)):02d}{m.group(2)}"
            path = OUT / f"slide-{label}-{slug}.png"
            # scroll ke elemen supaya Chart.js (responsive) selesai resize-nya
            # sebelum capture — tanpa ini canvas bisa kosong di hasil PNG.
            el.scroll_into_view_if_needed()
            page.wait_for_timeout(700)
            el.screenshot(path=str(path))
            written.append(path)
            print(f"[OK] {path.relative_to(ROOT)}")
        browser.close()

    manifest = {
        "generated_by": "scripts/render_deck_tim_png.py",
        "source_deck": str(DECK.relative_to(ROOT)),
        "viewport": "1280x720 @2x (2560x1440 px)",
        "slides": [{"file": p.name, "bytes": p.stat().st_size} for p in written],
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"\nTotal {len(written)} slide dirender.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
