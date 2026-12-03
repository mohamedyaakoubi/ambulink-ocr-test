"""From an image file to the JSON the test asks for.

    python -m ambulink_ocr.pipeline samples/fiche_fr.png --engine tesseract-lines

Steps: read the image, detect its language (Tesseract's script detection), flatten a photographed page,
scale the text, run the OCR engine, extract the three fields. Engines that read fields straight from
the image (Gemini) skip the OCR and extraction steps.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

from . import preprocess
from .engines import get_engine
from .engines.tesseract import detect_script, script_by_letters
from .extract import extract, to_json


def load_image(path: str | Path) -> np.ndarray:
    """cv2.imread cannot open paths with non-ASCII characters on Windows; this can."""
    data = np.fromfile(str(path), dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"not an image: {path}")
    return img


def detect_language(img: np.ndarray) -> tuple[str, bool]:
    """('ar' or 'fr', detected?). Tesseract's script detection first; when it gives no answer (it
    failed on 36 of 144 dev images, mostly photos), count Arabic and Latin letters in one quick reading.
    French only if both give nothing."""
    small = cv2.resize(img, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA) if max(img.shape) > 2400 else img
    lang = detect_script(small) or script_by_letters(img)
    return (lang, True) if lang else ("fr", False)


def run(path: str | Path, engine, lang: str | None = None) -> dict:
    t0 = time.perf_counter()
    img = load_image(path)
    # Flatten first: script detection works far better on a straight page than on a tilted photo.
    flat, flattened = preprocess.flatten_page(img)
    detected = None
    if lang is None:
        lang, ok = detect_language(flat)
        detected = lang if ok else None
    if getattr(engine, "reads_fields", False):
        fields = engine.extract_fields(img, lang)
        notes = []
    else:
        flat, inverted = preprocess.lighten_dark_backgrounds(flat, page_found=flattened)
        if getattr(engine, "scale_text", True):
            scaled, scale = preprocess.normalise_scale(flat)
        else:
            scaled, scale = flat, 1.0
        page = engine.read(scaled, lang)
        fields = extract(page)
        notes = page.notes + [f"flattened={flattened}", f"scale={scale:.2f}", f"inverted_share={inverted:.2f}"]
        ocr_lines = [{"text": l.text, "alt": l.alt, "conf": round(l.conf, 3), "box": list(l.box)} for l in page.lines]
    out = {"image": str(path), "engine": engine.name, "lang": lang, "lang_detected": detected}
    out.update(to_json(fields))
    if not getattr(engine, "reads_fields", False):
        out["ocr_lines"] = ocr_lines  # the intermediate result, kept so every error can be traced
    out["seconds"] = round(time.perf_counter() - t0, 2)
    out["notes"] = notes
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+")
    ap.add_argument("--engine", default="tesseract-lines")
    ap.add_argument("--lang", choices=["fr", "ar"], help="skip language detection")
    args = ap.parse_args()
    engine = get_engine(args.engine)
    sys.stdout.reconfigure(encoding="utf-8")
    for p in args.images:
        print(json.dumps(run(p, engine, args.lang), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
