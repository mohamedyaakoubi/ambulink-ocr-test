"""PaddleOCR-VL 1.6 (0.9B document vision-language model, Apache 2.0), read on whole pages.

It reads Arabic far better than the classic engines (experiment E07: exact company name with its legal
form, exact address) but takes minutes per page on a laptop CPU; on a GPU server it takes seconds.
Whole pages only: on crops of single fields it lost the order of Arabic mixed with numbers (E08).

Output: blocks with a label (table, text, header, footer...), a box and content (tables as HTML). They are
turned into the same lines-with-boxes the extractor reads:
- each table cell becomes a line placed in its row and column, so "label beside value" works in both
  reading directions (in an Arabic table the label cell is the rightmost one);
- other blocks are split into lines stacked inside their box.
The model gives no confidence per line; lines get 0.9, so needs_review comes only from the format checks
and empty fields. That is a weakness of this engine, stated in the README.

Setup beyond requirements.txt: `pip install "paddlex[ocr]==3.7.2" sentencepiece==0.2.0` (E07).
"""

from __future__ import annotations

import html
import os
import re
import tempfile
import time
from html.parser import HTMLParser
from pathlib import Path

import cv2

from .base import Line, OcrPage


def _device() -> str:
    """"cpu" (default) or "gpu" / "gpu:0", from AMBULINK_DEVICE: the GPU build of PaddlePaddle can run both."""
    return os.environ.get("AMBULINK_DEVICE", "cpu")

CONF = 0.9


class _TableParser(HTMLParser):
    """Rows of (text, colspan) from the model's HTML tables."""

    def __init__(self):
        super().__init__()
        self.rows: list[list[tuple[str, int]]] = []
        self._cell: list[str] | None = None
        self._span = 1

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.rows.append([])
        elif tag in ("td", "th"):
            self._cell, self._span = [], int(dict(attrs).get("colspan", 1) or 1)
        elif tag == "br" and self._cell is not None:
            self._cell.append("\n")

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            if not self.rows:
                self.rows.append([])
            self.rows[-1].append(("".join(self._cell).strip(), self._span))
            self._cell = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def blocks_to_lines(blocks) -> list[Line]:
    lines: list[Line] = []
    for b in blocks:
        x0, y0, x1, y1 = b.bbox
        content = b.content or ""
        if b.label == "table" or "<table" in content:
            p = _TableParser()
            p.feed(content)
            rows = [r for r in p.rows if r]
            if not rows:
                continue
            row_h = max(1, (y1 - y0) // len(rows))
            for r, cells in enumerate(rows):
                total = sum(span for _, span in cells) or 1
                cx = x0
                for text, span in cells:
                    cw = (x1 - x0) * span // total
                    parts = [t.strip() for t in text.split("\n") if t.strip()]
                    for k, part in enumerate(parts):
                        ph = max(1, row_h // max(1, len(parts)))
                        top = y0 + r * row_h + k * ph
                        # The middle 80% of the column: real cells are apart, and boxes touching each other
                        # would be glued into one line by the extractor's word joining.
                        lines.append(Line(html.unescape(part), CONF,
                                          (cx + cw // 10, top, cx + cw - cw // 10, top + ph - 2)))
                    cx += cw
        else:
            parts = [t.strip() for t in re.split(r"\n+", html.unescape(re.sub(r"<[^>]+>", "\n", content))) if t.strip()]
            if not parts:
                continue
            ph = max(1, (y1 - y0) // len(parts))
            for k, part in enumerate(parts):
                lines.append(Line(part, CONF, (x0, y0 + k * ph, x1, y0 + (k + 1) * ph - 1)))
    lines.sort(key=lambda l: (l.y0, l.x0))
    return lines


class PaddleVLEngine:
    name = "paddle-vl"
    scale_text = False

    def __init__(self):
        os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
        self._vl = None

    def available(self) -> tuple[bool, str]:
        try:
            from importlib import metadata
            from paddleocr import PaddleOCRVL  # noqa: F401
            return True, f"paddleocr {metadata.version('paddleocr')}, PaddleOCR-VL 1.6 on {_device()}"
        except Exception as e:
            return False, f"PaddleOCR-VL unavailable: {e}"

    def _get(self):
        if self._vl is None:
            from paddleocr import PaddleOCRVL
            self._vl = PaddleOCRVL(device=_device(), use_doc_orientation_classify=False, use_doc_unwarping=False)
        return self._vl

    def read(self, image, lang: str) -> OcrPage:
        t0 = time.perf_counter()
        with tempfile.TemporaryDirectory() as tmp:  # the pipeline reads files; the copy is deleted at once
            path = Path(tmp) / "page.png"
            cv2.imwrite(str(path), image)
            res = self._get().predict(str(path))
        lines = blocks_to_lines(res[0].get("parsing_res_list", []))
        return OcrPage(lines, self.name, lang, time.perf_counter() - t0)
