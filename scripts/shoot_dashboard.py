"""Screenshot halaman dashboard untuk deck presentasi tim.

Dashboard adalah SPA berbasis tab (bukan router), jadi screenshot dilakukan
dengan klik tombol nav, bukan navigasi URL.

Jalankan:  python3 scripts/shoot_dashboard.py
Butuh: 3 layanan hidup (Gold API :8090, Prediction API :8081, Vite :5173)
Output: docs/penyajian_tim/shots/dashboard-<tab>.png
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "penyajian_tim" / "shots"
BASE = "http://127.0.0.1:5173"

# (slug, label nav yang diklik, tunggu ms setelah klik)
TABS = [
    ("overview", "Ringkasan Publik", 2500),
    ("market", "Harga & Tren Regional", 2500),
    ("policy", "Kebijakan & Hunian", 2500),
    ("supply", "Supply Tapera", 2500),
    ("predict", "Prediksi Harga", 3500),
]


def main() -> int:
    from playwright.sync_api import sync_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--force-color-profile=srgb"])
        page = browser.new_page(viewport={"width": 1600, "height": 900},
                                device_scale_factor=1.5)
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
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
