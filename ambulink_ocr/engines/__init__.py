"""Engine registry. Each engine is imported only when asked for, so a missing optional package
(PaddleOCR, LiteParse, google-genai) only disables that engine."""

from __future__ import annotations

ENGINES = ("tesseract-lines", "tesseract-lines-stacked", "tesseract-page", "tesseract-lines-best", "paddle", "paddle-fast", "paddle-vl", "paddle-vl-1.8", "routed", "ocria", "gemini")


def get_engine(name: str):
    if name.startswith("tesseract"):
        from .tesseract import TesseractEngine
        mode = "page" if "page" in name else "lines"
        models = "best" if "-best" in name else "std"
        return TesseractEngine(models=models, mode=mode, stacked="stacked" in name)
    if name in ("paddle", "paddle-fast"):
        from .paddle import PaddleEngine
        return PaddleEngine(name)
    if name in ("paddle-vl", "paddle-vl-1.8"):
        from .paddle_vl import PaddleVLEngine
        return PaddleVLEngine(name)
    if name == "routed":
        from .routed import RoutedEngine
        return RoutedEngine()
    if name == "ocria":
        from .ocria import OcriaEngine
        return OcriaEngine()
    if name == "gemini":
        from .gemini import GeminiEngine
        return GeminiEngine()
    raise ValueError(f"unknown engine {name!r}; choose from {', '.join(ENGINES)}")
