"""OCRia-nano-1 (LlamaIndex) through LiteParse.

OCRia-nano-1: open weights, 8.1M parameters in seven small models (line detector, script router, Latin,
right-to-left, CJK and "world" recognisers, table/layout model), run on the CPU by ONNX Runtime.
Released 23 November 2026: https://www.llamaindex.ai/blog/introducing-ocria-nano-1

Licence: OCRia-nano-1 Model License (modified Open RAIL-M), copy in third_party/OCRia-nano-1-LICENSE.
Evaluation and benchmarking, including publishing the results, are "Research Purposes" and allowed.
Use in a product is restricted above $2M revenue or $2M funding, and for a competing document-parsing
service: to be checked before any production use. LiteParse itself is Apache 2.0.

Setup: `pip install liteparse`, then once `python -c "from liteparse import models; models.pull('ocria-nano')"`.

The backend is set explicitly and OCR failures are fatal, so LiteParse cannot fall back to Tesseract
without saying so.
"""

from __future__ import annotations

import time

import cv2

from .base import Line, OcrPage


class OcriaEngine:
    name = "ocria-nano"

    def __init__(self):
        self._lp = None

    def available(self) -> tuple[bool, str]:
        try:
            from importlib import metadata
            from pathlib import Path
            import os
            version = metadata.version("liteparse")
        except Exception as e:
            return False, f"liteparse not installed: {e}"
        model_dir = Path(os.environ.get("LOCALAPPDATA", "")) / "liteparse" / "models" / "ocria-nano"
        if os.name == "nt" and not (model_dir / "manifest.json").exists():
            return False, "OCRia-nano model not pulled: python -c \"from liteparse import models; models.pull('ocria-nano')\""
        return True, f"liteparse {version}, ocria-nano"

    def _parser(self):
        if self._lp is None:
            from liteparse import LiteParse
            self._lp = LiteParse(ocr_backend="ocria-nano", output_format="json", quiet=True, ocr_failure_fatal=True)
        return self._lp

    def read(self, image, lang: str) -> OcrPage:
        t0 = time.perf_counter()
        ok, png = cv2.imencode(".png", image)
        if not ok:
            raise RuntimeError("PNG encoding failed")
        result = self._parser().parse(png.tobytes())
        lines = []
        for page in result.pages:
            for it in page.text_items:
                if not it.text.strip():
                    continue
                box = (int(it.x), int(it.y), int(it.x + it.width), int(it.y + it.height))
                lines.append(Line(it.text, float(it.confidence if it.confidence is not None else 0.5), box))
        lines.sort(key=lambda l: (l.y0, l.x0))
        return OcrPage(lines, self.name, lang, time.perf_counter() - t0)
