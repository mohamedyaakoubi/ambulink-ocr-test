"""PaddleOCR 3.7 (PaddlePaddle 3.2, CPU).

Models, as PaddleOCR 3.7 picks them (read in paddleocr/_pipelines/ocr.py, `_get_ocr_model_names`):
- French: PP-OCRv6_medium_det + PP-OCRv6_medium_rec (PP-OCRv6 covers French in one Latin model);
- Arabic: PP-OCRv5_server_det + arabic_PP-OCRv5_mobile_rec (PP-OCRv6 has no Arabic model; the Arabic
  model also knows Latin letters and digits, which the matricule needs).
"paddle-fast" swaps in the smaller official models (PP-OCRv6_small det/rec for French,
PP-OCRv5_mobile_det for Arabic), measured separately.

Pages go in at their own size (no text-height scaling): PaddleOCR resizes internally, and enlarged
pages only made it slower.
"""

from __future__ import annotations

import os
import time

from .base import Line, OcrPage


def _device() -> str:
    """"cpu" (default) or "gpu" / "gpu:0", from AMBULINK_DEVICE: the GPU build of PaddlePaddle can run both."""
    return os.environ.get("AMBULINK_DEVICE", "cpu")

MODELS = {
    "paddle": {"fr": ("PP-OCRv6_medium_det", "PP-OCRv6_medium_rec"),
               "ar": ("PP-OCRv5_server_det", "arabic_PP-OCRv5_mobile_rec")},
    "paddle-fast": {"fr": ("PP-OCRv6_small_det", "PP-OCRv6_small_rec"),
                    "ar": ("PP-OCRv5_mobile_det", "arabic_PP-OCRv5_mobile_rec")},
}


class PaddleEngine:
    scale_text = False

    def __init__(self, variant: str = "paddle"):
        self.name = variant
        self.models = MODELS[variant]
        self._ocr: dict[str, object] = {}
        os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")

    def available(self) -> tuple[bool, str]:
        try:
            from importlib import metadata
            for dist in ("paddlepaddle-gpu", "paddlepaddle"):  # the GPU build has another package name
                try:
                    paddle_version = f"{dist} {metadata.version(dist)}"
                    break
                except metadata.PackageNotFoundError:
                    continue
            else:
                return False, "PaddlePaddle not installed"
            return True, (f"paddleocr {metadata.version('paddleocr')}, {paddle_version}, "
                          f"models {self.models}, device {_device()}")
        except Exception as e:
            return False, f"paddleocr not installed: {e}"

    def _get(self, lang: str):
        if lang not in self._ocr:
            from paddleocr import PaddleOCR
            det, rec = self.models[lang]
            self._ocr[lang] = PaddleOCR(text_detection_model_name=det, text_recognition_model_name=rec,
                                        use_doc_orientation_classify=False, use_doc_unwarping=False,
                                        use_textline_orientation=False, device=_device())
        return self._ocr[lang]

    def read(self, image, lang: str) -> OcrPage:
        t0 = time.perf_counter()
        res = self._get(lang).predict(image)[0]
        lines = []
        for text, score, box in zip(res["rec_texts"], res["rec_scores"], res["rec_boxes"]):
            if text.strip():
                lines.append(Line(text, float(score), tuple(int(v) for v in box)))
        lines.sort(key=lambda l: (l.y0, l.x0))
        return OcrPage(lines, self.name, lang, time.perf_counter() - t0)
