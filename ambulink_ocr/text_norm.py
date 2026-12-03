"""Text cleaning shared by the extractor and the scoring.

Two levels:
- `clean` fixes what OCR adds and a database should never store (direction marks, Arabic-Indic
  digits, tatweel, repeated spaces). The extractor outputs cleaned text.
- `compare_key` is only for scoring: it also drops case, punctuation, Arabic short vowels and the
  usual spelling variants (أ إ آ -> ا, ى -> ي, ة -> ه), so that the score counts reading errors,
  not punctuation choices. French accents are kept: a lost accent is a real error in a database.
"""

from __future__ import annotations

import re
import unicodedata

# Unicode direction marks that OCR engines and right-to-left text leave behind.
_BIDI = dict.fromkeys(map(ord, "‎‏‪‫‬‭‮⁦⁧⁨⁩﻿"))
_ARABIC_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_TATWEEL = "ـ"
_HARAKAT = re.compile("[ً-ْٰ]")
_ARABIC_VARIANTS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})
_PUNCT = re.compile(r"[\s\.,;:،؛\-–—_/\\'’\"«»()\[\]|]+")
_SPACES = re.compile(r"\s+")
_ARABIC_CHAR = re.compile("[؀-ۿ]")


def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = text.translate(_BIDI).translate(_ARABIC_INDIC).replace(_TATWEEL, "")
    return _SPACES.sub(" ", text).strip(" \t:;،")


def compare_key(text: str) -> str:
    text = clean(text).casefold()
    text = _HARAKAT.sub("", text).translate(_ARABIC_VARIANTS)
    return _PUNCT.sub(" ", text).strip()


def is_arabic(text: str, share: float = 0.3) -> bool:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return False
    return sum(bool(_ARABIC_CHAR.match(c)) for c in letters) / len(letters) >= share


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer(predicted: str, truth: str) -> float:
    """Character error rate of `predicted` against `truth`, both compared through `compare_key`."""
    p, t = compare_key(predicted), compare_key(truth)
    if not t:
        return 0.0 if not p else 1.0
    return levenshtein(p, t) / len(t)
