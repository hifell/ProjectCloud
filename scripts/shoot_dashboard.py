"""Screenshot halaman dashboard untuk deck presentasi tim.

Dashboard adalah SPA berbasis tab (bukan router), jadi screenshot dilakukan
dengan klik tombol nav, bukan navigasi URL.

Jalankan:  python3 scripts/shoot_dashboard.py --base https://func-ihmi.azurewebsites.net
Default menembak Function App live; tanpa --base memakai Vite lokal
(:5173, butuh Gold API :8090, Prediction API :8081, dan Vite jalan).
Output: docs/penyajian_tim/shots/dashboard-<tab>.png
"""
import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "penyajian_tim" / "shots"
BASE = "http://127.0.0.1:5173"

# (slug, label nav yang diklik, tunggu ms setelah klik)
# Label nav mengikuti varian frontend yang dipakai: "frontend-public" (yang
# dilayani Function App) memakai label di bawah, "frontend" (versi dev) punya
# label berbeda, jadi set TABS sesuai sumber yang ditembak.
TABS = [
    ("overview", "Ringkasan", 2500),
    ("market", "Harga & Perkiraan", 2500),
    ("policy", "Kondisi Daerah", 2500),
    ("supply", "Cari Perumahan", 2500),
]

# Widget prediksi tidak punya tab sendiri di frontend publik; ia ada di tab
# "Harga & Perkiraan". Screenshot diambil dari elemen widget itu.
PREDICT_ANCHOR = "Cek Harga" 


def main() -> int:
    from playwright.sync_api import sync_playwright

    global BASE
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", default=BASE)
    BASE = ap.parse_args().base

    OUT.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--force-color-profile=srgb"])
        page = browser.new_page(viewport={"width": 1600, "height": 900},
                                device_scale_factor=1.5)
        page.on("console", lambda m: errors.append(f"{m.type}: {m.text}")
                if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(3000)
        for slug, label, wait in TABS:
            btn = page.get_by_role("button", name=label)
            if btn.count() == 0:
                btn = page.get_by_text(label, exact=True)
            btn.first.click()
            page.wait_for_timeout(wait)
            target = OUT / f"dashboard-{slug}.png"
            page.screenshot(path=str(target), full_page=False)
            print(f"[OK] {target.name}")
        # widget prediksi (di dalam tab Harga & Perkiraan)
        page.get_by_role("button", name="Harga & Perkiraan").first.click()
        page.wait_for_timeout(3000)
        anchor = page.get_by_text(PREDICT_ANCHOR, exact=False).first
        anchor.scroll_into_view_if_needed()
        page.wait_for_timeout(2500)
        # screenshot viewport (bukan elemen) supaya proporsinya cocok dengan
        # frame 16:9 di slide deck
        anchor.scroll_into_view_if_needed()
        page.evaluate("window.scrollBy(0, -70)")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT / "dashboard-predict.png"))
        print("[OK] dashboard-predict.png")
        browser.close()
    if errors:
        print("\nperingatan konsol:")
        for e in errors[:15]:
            print("  -", e)
    else:
        print("\nTidak ada error konsol.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
