"""
build_assets.py
===============
Collects the repo's showcase images into assets/ so they render in the README
on GitHub. Run this AFTER the pipeline (eda.py + build_dashboard_data.py) so the
images reflect your current data.

  1. Copies outputs/*.png  ->  assets/charts/
  2. Captures the three dashboard tabs -> assets/dashboard/  (needs Playwright;
     if it's not installed the script prints manual instructions and skips).

Run:  python scripts/build_assets.py

Optional (for the automatic dashboard screenshots):
  pip install playwright
  playwright install chromium
"""

from __future__ import annotations
import glob
import os
import shutil
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
DASH = ROOT / "dashboard" / "index.html"
CHARTS_DIR = ROOT / "assets" / "charts"
DASH_DIR = ROOT / "assets" / "dashboard"


def copy_charts():
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    pngs = sorted(glob.glob(str(OUTPUTS / "*.png")))
    if not pngs:
        print("! No charts found in outputs/. Run `python src/eda.py` first.")
        return
    for p in pngs:
        shutil.copy(p, CHARTS_DIR / os.path.basename(p))
    print(f"✓ Copied {len(pngs)} charts -> assets/charts/")


def capture_dashboard():
    DASH_DIR.mkdir(parents=True, exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("\n! Playwright not installed — skipping automatic dashboard screenshots.")
        print("  Option 1 (automatic):  pip install playwright && playwright install chromium")
        print("                         then re-run this script.")
        print("  Option 2 (manual):     open dashboard/index.html, screenshot each of the")
        print("                         three tabs, and save them as:")
        print("                           assets/dashboard/01_overview.png")
        print("                           assets/dashboard/02_airports.png")
        print("                           assets/dashboard/03_causes.png")
        return

    tabs = [("Executive Overview", "01_overview.png"),
            ("Airport & Route", "02_airports.png"),
            ("Delay Root-Cause", "03_causes.png")]
    url = DASH.as_uri()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 1400},
                                device_scale_factor=2)
        page.goto(url)
        page.wait_for_timeout(700)
        for label, fname in tabs:
            page.click(f"text={label}")
            page.wait_for_timeout(500)
            page.screenshot(path=str(DASH_DIR / fname), full_page=True)
            print(f"✓ Captured {fname}")
        browser.close()


if __name__ == "__main__":
    print("Building README assets...")
    copy_charts()
    capture_dashboard()
    print("\nDone. Commit the assets/ folder so the images show on GitHub.")
