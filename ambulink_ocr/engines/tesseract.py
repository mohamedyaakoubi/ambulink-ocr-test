"""Tesseract 5 through pytesseract, in two modes.

- "page": Tesseract finds the text itself (page segmentation mode 11, sparse text). Baseline.
- "lines": our own line finder (ambulink_ocr.preprocess) cuts the page into lines with the table borders
  removed, and Tesseract reads each line alone (mode 7, one line).

Why "lines" exists, from our first tests on Arabic sheets:
- `ara` alone has no Latin letters, so it destroys the matricule (1234567/K/A/M/000 -> 4///1/1/000/1234567);
- `ara+eng` keeps the letters but turns Arabic words into English nonsense ("الصحية" -> "ays al");
- in page mode Tesseract missed whole lines (the company name) and dropped leading digits ("166" -> "6").
So on Arabic pages each line is read twice: with `ara` (kept as the text) and with `eng` (kept as `alt`,
which the matricule reader also tries). French pages use `fra`.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import numpy as np
import pytesseract

from .. import preprocess
from .base import Line, OcrPage

ROOT = Path(__file__).resolve().parents[2]
PAGE_LANGS = {"fr": "fra", "ar": "ara+eng"}


def configure_tesseract() -> None:
    """Tell pytesseract where the Tesseract program is: $TESSERACT_CMD, else the Windows default path,
    else whatever is on PATH. Used by the engine and by language detection."""
    cmd = os.environ.get("TESSERACT_CMD")
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
    elif os.name == "nt" and Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe").exists():
        pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


class TesseractEngine:
    def __init__(self, models: str = "std", mode: str = "lines", stacked: bool = False):
        self.models = models
        self.mode = mode
        # stacked: all line cuts in one image, one Tesseract call. About 8x faster but much less
        # accurate in experiment E02, so it is an option, not the default.
        self.stacked = stacked
        self.name = f"tesseract-{mode}" + ("" if models == "std" else f"-{models}") + ("-stacked" if stacked else "")
        configure_tesseract()
        self.tessdata = ROOT / "models" / f"tessdata_{models}"

    def available(self) -> tuple[bool, str]:
        try:
            version = str(pytesseract.get_tesseract_version())
        except Exception as e:  # binary missing
            return False, f"tesseract not found: {e}"
        needed = {"fra", "ara", "eng"}
        have = {p.stem for p in self.tessdata.glob("*.traineddata")}
        if not needed <= have:
            return False, f"missing models in {self.tessdata}: {sorted(needed - have)} (run scripts/get_models.py)"
        return True, f"tesseract {version}, {self.models} models"

    def _run(self, image, lang: str, psm: int) -> dict:
        # An environment variable, not --tessdata-dir: pytesseract splits the option on the space in
        # a path such as "PFE Tests" and Tesseract then finds no model.
        os.environ["TESSDATA_PREFIX"] = str(self.tessdata)
        return pytesseract.image_to_data(image, lang=lang, config=f"--psm {psm}",
                                         output_type=pytesseract.Output.DICT)

    def read(self, image, lang: str) -> OcrPage:
        t0 = time.perf_counter()
        if self.mode == "page":
            lines = _group_words(self._run(image, PAGE_LANGS[lang], 11))
        else:
            lines = self._read_lines(image, lang)
        return OcrPage(lines, self.name, lang, time.perf_counter() - t0)

    def _read_lines(self, image, lang: str) -> list[Line]:
        boxes, clean = preprocess.find_lines(image)
        h, w = clean.shape
        crops = []
        for (x0, y0, x1, y1) in boxes:
            pad_y, pad_x = max(4, (y1 - y0) // 4), max(6, (y1 - y0) // 2)
            crops.append(clean[max(0, y0 - pad_y):min(h, y1 + pad_y), max(0, x0 - pad_x):min(w, x1 + pad_x)])
        main_lang = "fra" if lang == "fr" else "ara"
        if self.stacked:
            mains = self._read_stacked(crops, main_lang, rtl=(lang == "ar"))
            alts = self._read_stacked(crops, "eng", rtl=True) if lang == "ar" else [("", 0.0)] * len(crops)
        else:
            mains = [_join(self._run(c, main_lang, 7)) for c in crops]
            alts = [_join(self._run(c, "eng", 7)) if lang == "ar" else ("", 0.0) for c in crops]
        return [Line(m[0], m[1], box, a[0]) for box, m, a in zip(boxes, mains, alts) if m[0] or a[0]]

    def _read_stacked(self, crops: list, lang: str, rtl: bool) -> list[tuple[str, float]]:
        """Paste every line cut on its own row of one white image, read it once (mode 4, one column),
        and give each word back to the row its centre falls in."""
        if not crops:
            return []
        gap = max(12, int(np.median([c.shape[0] for c in crops]) * 0.8))
        width = max(c.shape[1] for c in crops) + 2 * gap
        height = sum(c.shape[0] for c in crops) + gap * (len(crops) + 1)
        canvas = np.full((height, width), 255, np.uint8)
        bands, y = [], gap
        for c in crops:
            x = width - gap - c.shape[1] if rtl else gap
            canvas[y:y + c.shape[0], x:x + c.shape[1]] = c
            bands.append((y, y + c.shape[0]))
            y += c.shape[0] + gap
        d = self._run(canvas, lang, 4)
        words: list[list[tuple[int, str, float]]] = [[] for _ in crops]
        for i, word in enumerate(d["text"]):
            if not word.strip() or float(d["conf"][i]) < 0:
                continue
            cy = d["top"][i] + d["height"][i] / 2
            for k, (b0, b1) in enumerate(bands):
                if b0 - gap / 2 <= cy < b1 + gap / 2:
                    words[k].append((d["left"][i], word, float(d["conf"][i])))
                    break
        out = []
        for ws in words:
            if not ws:
                out.append(("", 0.0))
                continue
            # Tesseract lists words in reading order; keep that order (right to left on Arabic rows).
            out.append((" ".join(w for _, w, _ in ws), sum(c for _, _, c in ws) / len(ws) / 100))
        return out


def _join(d: dict) -> tuple[str, float]:
    idx = [i for i, wd in enumerate(d["text"]) if wd.strip() and float(d["conf"][i]) >= 0]
    if not idx:
        return "", 0.0
    text = " ".join(d["text"][i] for i in idx)
    return text, sum(float(d["conf"][i]) for i in idx) / len(idx) / 100


def _group_words(d: dict) -> list[Line]:
    """Tesseract gives words; join words that share block, paragraph and line numbers."""
    groups: dict[tuple, list[int]] = {}
    for i, word in enumerate(d["text"]):
        if not word.strip() or float(d["conf"][i]) < 0:
            continue
        key = (d["page_num"][i], d["block_num"][i], d["par_num"][i], d["line_num"][i])
        groups.setdefault(key, []).append(i)
    lines = []
    for idx in groups.values():
        text = " ".join(d["text"][i] for i in idx)  # Tesseract lists words in reading order
        x0 = min(d["left"][i] for i in idx)
        y0 = min(d["top"][i] for i in idx)
        x1 = max(d["left"][i] + d["width"][i] for i in idx)
        y1 = max(d["top"][i] + d["height"][i] for i in idx)
        conf = sum(float(d["conf"][i]) for i in idx) / len(idx) / 100
        lines.append(Line(text, conf, (x0, y0, x1, y1)))
    lines.sort(key=lambda l: (l.y0, l.x0))
    return lines


def detect_script(image) -> str | None:
    """'ar' or 'fr' from Tesseract's script detection (OSD), or None if it cannot tell."""
    configure_tesseract()
    os.environ["TESSDATA_PREFIX"] = str(ROOT / "models" / "tessdata_std")
    try:
        osd = pytesseract.image_to_osd(image, config="--psm 0")
    except pytesseract.TesseractError:
        return None
    for row in osd.splitlines():
        if row.startswith("Script:"):
            script = row.split(":", 1)[1].strip()
            return "ar" if script == "Arabic" else "fr" if script == "Latin" else None
    return None


def script_by_letters(image) -> str | None:
    """Fallback when script detection gives no answer (often on photos): read a reduced copy once with
    Arabic and French models together and count letters. 'ar' if at least 30% of the letters are Arabic."""
    import cv2
    configure_tesseract()
    os.environ["TESSDATA_PREFIX"] = str(ROOT / "models" / "tessdata_std")
    h, w = image.shape[:2]
    scale = min(1.0, 1600 / max(h, w))
    small = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1 else image
    try:
        text = pytesseract.image_to_string(small, lang="ara+fra", config="--psm 11")
    except pytesseract.TesseractError:
        return None
    arabic = sum("؀" <= c <= "ۿ" for c in text)
    latin = sum(c.isalpha() and c.isascii() for c in text)
    if arabic + latin < 20:
        return None
    return "ar" if arabic / (arabic + latin) >= 0.3 else "fr"
