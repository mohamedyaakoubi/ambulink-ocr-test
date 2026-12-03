"""What every OCR engine returns, so the extractor does not depend on the engine."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Line:
    text: str
    conf: float                       # 0..1, the engine's own confidence for this line
    box: tuple[int, int, int, int]    # x0, y0, x1, y1 in pixels of the image given to the engine
    alt: str = ""                     # a second reading of the same line (Arabic pages: Latin model)

    @property
    def x0(self) -> int: return self.box[0]
    @property
    def y0(self) -> int: return self.box[1]
    @property
    def x1(self) -> int: return self.box[2]
    @property
    def y1(self) -> int: return self.box[3]
    @property
    def height(self) -> int: return max(1, self.y1 - self.y0)
    @property
    def cy(self) -> float: return (self.y0 + self.y1) / 2


@dataclass
class OcrPage:
    lines: list[Line]
    engine: str
    lang: str
    seconds: float = 0.0
    notes: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(l.text for l in self.lines)


class OcrEngine(Protocol):
    name: str

    def available(self) -> tuple[bool, str]:
        """(True, version) if the engine can run here, else (False, the reason)."""

    def read(self, image, lang: str) -> OcrPage:
        """Read a BGR image (numpy array). `lang` is "fr" or "ar"."""


def paddle_device() -> str:
    """"cpu" (default) or "gpu" / "gpu:0", from AMBULINK_DEVICE: the GPU build of PaddlePaddle can run both."""
    return os.environ.get("AMBULINK_DEVICE", "cpu")


class UnavailableEngine(RuntimeError):
    pass
