"""One engine per language: PaddleOCR for French pages, PaddleOCR-VL-1.8 for Arabic pages.

The pipeline detects the page language before OCR (pipeline.detect_language) and passes it to `read`.
On the dev set PaddleOCR was right on 53 of 72 French sheets against 44 for PaddleOCR-VL-1.8, and on
0 of 72 Arabic sheets against 19 (experiment E13), so each page goes to the engine that reads its
language best. Both engines keep their own settings; this class only chooses between them.
"""

from __future__ import annotations

from .base import OcrPage
from .paddle import PaddleEngine
from .paddle_vl import PaddleVLEngine

ROUTES = {"fr": "paddle", "ar": "paddle-vl-1.8"}


class RoutedEngine:
    name = "routed"
    scale_text = False  # neither engine wants text-height scaling

    def __init__(self):
        self.engines = {"fr": PaddleEngine("paddle"), "ar": PaddleVLEngine("paddle-vl-1.8")}

    def available(self) -> tuple[bool, str]:
        parts, ok_all = [], True
        for lang, engine in self.engines.items():
            ok, info = engine.available()
            ok_all &= ok
            parts.append(f"{lang}: {ROUTES[lang]} ({info})")
        return ok_all, "; ".join(parts)

    def read(self, image, lang: str) -> OcrPage:
        page = self.engines["ar" if lang == "ar" else "fr"].read(image, lang)
        page.notes.append(f"routed to {ROUTES['ar' if lang == 'ar' else 'fr']}")
        return page
