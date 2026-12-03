"""E00 (2026-12-03 02:45): can the installed Tesseract read a clean Arabic sheet with a matricule?

Renders experiments/e00_smoke_sheet_ar.html with Edge, then reads it with `ara` and with `ara+eng`.
Run from the repo root:  python experiments/e00_smoke_tesseract_arabic.py
Result is recorded in docs/experiments.md, entry E00.
"""
import os
import sys
from pathlib import Path

import pytesseract
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
if os.name == "nt":
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
os.environ["TESSDATA_PREFIX"] = str(HERE.parent / "models" / "tessdata_std")

png = HERE / "out_e00.png"
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge")
    page = b.new_page(viewport={"width": 980, "height": 420})
    page.goto((HERE / "e00_smoke_sheet_ar.html").as_uri())
    page.screenshot(path=str(png))
    b.close()
sys.stdout.reconfigure(encoding="utf-8")
for lang in ("ara", "ara+eng"):
    print(f"--- {lang}")
    print(pytesseract.image_to_string(str(png), lang=lang))
