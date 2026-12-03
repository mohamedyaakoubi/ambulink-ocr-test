"""E01 (2026-12-03 ~03:05): which Tesseract settings read an Arabic sheet best?

Reads samples/fiche_ar.png with page segmentation modes 3, 4, 6, 11, three image variants (grey, Otsu
black-and-white, 1.5x enlarged) and two model sets (std, best), and checks three facts: is the company
name there, is the matricule there, is the street number 166 there.
Then E01b: removes table borders and re-reads each line alone (mode 7) with `ara` and with `eng`.

Images: generated at commit a514b43 with `python -m generator.build --companies 3` (seed 2026). Later
commits changed the sheets, so to get the same image check out a514b43 first.
Run from the repo root:  python experiments/e01_tesseract_arabic_modes.py
"""
import os
import sys

import cv2
import numpy as np
import pytesseract

if os.name == "nt":
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
sys.stdout.reconfigure(encoding="utf-8")
img = cv2.imread("samples/fiche_ar.png")
g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
variants = {
    "gray": g,
    "otsu": cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
    "up1.5": cv2.resize(g, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC),
}
print("E01: models psm variant -> name / matricule / 166 found")
for models in ("std", "best"):
    os.environ["TESSDATA_PREFIX"] = f"models/tessdata_{models}"
    for psm in (3, 4, 6, 11):
        for vn, v in variants.items():
            t = pytesseract.image_to_string(v, lang="ara+eng", config=f"--psm {psm}")
            print(models, psm, vn, "قرقنة" in t, ("0686589" in t and "V" in t and "M" in t), "166" in t)

print("\nE01b: borders removed, each line read alone (psm 7): ara | eng")
os.environ["TESSDATA_PREFIX"] = "models/tessdata_std"
b = variants["otsu"]
inv = 255 - b
h = cv2.morphologyEx(inv, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (60, 1)))
v = cv2.morphologyEx(inv, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 60)))
nolines = cv2.bitwise_or(b, cv2.dilate(h | v, np.ones((3, 3), np.uint8)))
d = pytesseract.image_to_data(g, lang="ara", config="--psm 11", output_type=pytesseract.Output.DICT)
seen = set()
for i in range(len(d["text"])):
    key = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
    if not d["text"][i].strip() or key in seen:
        continue
    seen.add(key)
    idx = [j for j in range(len(d["text"])) if (d["block_num"][j], d["par_num"][j], d["line_num"][j]) == key and d["text"][j].strip()]
    x0 = min(d["left"][j] for j in idx); y0 = min(d["top"][j] for j in idx)
    x1 = max(d["left"][j] + d["width"][j] for j in idx); y1 = max(d["top"][j] + d["height"][j] for j in idx)
    crop = g[max(0, y0 - 10):y1 + 10, max(0, x0 - 30):x1 + 30]
    a = pytesseract.image_to_string(crop, lang="ara", config="--psm 7").strip()
    e = pytesseract.image_to_string(crop, lang="eng", config="--psm 7").strip()
    print(f"{a:45} | {e}")
