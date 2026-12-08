"""Render deck 9 poin RPS jadi PNG 2560x1440 + cek overflow tiap slide.

    python3 scripts/render_deck_rps_png.py

Output: docs/penyajian_tim/slides_rps/slide-NN-poinN-<slug>.png
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
DECK = ROOT / "docs/penyajian_tim/deck_rps_9.html"
OUT = ROOT / "docs/penyajian_tim/slides_rps"

SLUGS = {
    "p1": "poin1-arsitektur",
    "p2": "poin2-ingestion-storage",
    "p3": "poin3-query-delta",
    "p4": "poin4-streaming",
    "p5": "poin5-machine-learning",
    "p6": "poin6-visualisasi",
    "p7": "poin7-keamanan",
    "p8": "poin8-observabilitas-biaya",
    "p9": "poin9-dokumentasi",
}


def main() -> int:
    from playwright.sync_api import sync_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("slide-*.png"):
        old.unlink()

    written = []
    overflow = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--force-color-profile=srgb"])
        page = browser.new_page(viewport={"width": 1400, "height": 900},
                                device_scale_factor=2)
        page.goto(DECK.as_uri(), wait_until="networkidle")
        page.wait_for_timeout(1200)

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
                overflow.append((sid, over["overflowPx"]))
                print(f"[WARN] {sid} konten menabrak footer "
                      f"(+{over['overflowPx']}px, contentBottom={over['contentBottom']}, "
                      f"footerTop={over['footerTop']})", file=sys.stderr)
            m = re.fullmatch(r"p(\d+)", sid)
            label = f"{int(m.group(1)):02d}"
            path = OUT / f"slide-{label}-{slug}.png"
            el.scroll_into_view_if_needed()
            page.wait_for_timeout(400)
            el.screenshot(path=str(path))
            written.append(path)
            print(f"[OK] {path.relative_to(ROOT)}")
        browser.close()

    manifest = {
        "generated_by": "scripts/render_deck_rps_png.py",
        "source_deck": str(DECK.relative_to(ROOT)),
        "viewport": "1280x720 @2x (2560x1440 px)",
        "slides": [{"file": p.name, "bytes": p.stat().st_size} for p in written],
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"\nTotal {len(written)} slide dirender.")
    if overflow:
        print(f"PERINGATAN: {len(overflow)} slide overflow: "
              + ", ".join(f"{s}(+{p}px)" for s, p in overflow))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
