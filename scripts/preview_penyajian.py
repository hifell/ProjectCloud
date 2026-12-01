"""Preview responsif untuk penyajian.html (Artifact) — desktop + phone width.

Pemakaian:  python3 scripts/preview_penyajian.py
Output:     /tmp/penyajian_preview/*.png
"""
import pathlib

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "docs/penyajian_anggota_1/penyajian.html"
OUT = pathlib.Path("/tmp/penyajian_preview")

VIEWS = [
    ("desktop", 1280, 900, 1),
    ("phone", 400, 860, 2),
]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--force-color-profile=srgb"])
        for name, w, h, dsf in VIEWS:
            page = browser.new_page(viewport={"width": w, "height": h},
                                    device_scale_factor=dsf)
            page.goto(SRC.as_uri(), wait_until="networkidle")
            page.wait_for_timeout(1500)
            # deteksi overflow horizontal
            ov = page.evaluate(
                """() => ({
                    scrollW: document.documentElement.scrollWidth,
                    clientW: document.documentElement.clientWidth,
                    wide: [...document.querySelectorAll('*')]
                        .filter(e => e.getBoundingClientRect().right >
                                    document.documentElement.clientWidth + 2)
                        .slice(0,6).map(e => e.tagName + '.' + (e.className||'') +
                                    ' right=' + Math.round(e.getBoundingClientRect().right))
                })""")
            if ov["scrollW"] > ov["clientW"] + 2:
                print(f"[WARN] {name} scroll horizontal: {ov['scrollW']} > {ov['clientW']}")
                for w in ov["wide"]:
                    print(f"        {w}")
            else:
                print(f"[OK] {name} tanpa overflow horizontal ({ov['clientW']}px)")
            page.screenshot(path=str(OUT / f"{name}_top.png"))
            page.evaluate("window.scrollTo(0, document.body.scrollHeight*0.32)")
            page.wait_for_timeout(400)
            page.screenshot(path=str(OUT / f"{name}_mid.png"))
            page.close()
        browser.close()
    print(f"\nPreview di {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
