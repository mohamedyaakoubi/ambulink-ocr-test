"""Tunisian matricule fiscal (tax identification number): find it in OCR text and check its format.

Format, written like ``1234567/K/A/M/000``:

    1234567  seven digits
    K        key letter (never I, O or U)
    A        VAT code: A, P, B, D or N
    M        category code: one of M, P, C, N, E. LookupTax lists M (legal entity), P (person),
             N (non-resident); gesty.tn (16 Oct 2026) and clic2up list M, P, C, N, E, with other
             meanings (C commerçant, E établissement secondaire). The official DGI list was not checked.
    000      branch number: 000 for the head office

Sources (read in a browser on 2026-12-03): https://www.lookuptax.com/docs/tax-identification-number/tunisia-tax-id-guide
and https://gesty.tn/blog/matricule-fiscal-tunisie (format, key letter never I, O or U, VAT codes A P B D N).
The formula of the key letter is not public, so only the format can be checked.

What reaches the parser is messy in two known ways, both handled here:
- separators vary or disappear: ``1234567 K A M 000``, ``1234567K/A/M/000``, ``1234567KAM000``;
- inside an Arabic (right-to-left) line the parts move. This happens on the page itself, before any
  OCR: the Unicode bidirectional algorithm, used by browsers and word processors, displays
  ``1234567/K/A/M/000`` typed in an Arabic line as ``K/A/M/000/1234567`` (the leading digits take
  the right-to-left direction of the line). OCR then reads the moved order faithfully. An engine
  that reorders its output may also give a full reversal, ``000/M/A/K/1234567``.

The rule that untangles the order: the three letters always sit next to the 3-digit branch number.
If the letters come before the branch, their order is right; if they come after it, the line was
reversed, so the letters are flipped back.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .text_norm import clean

KEY_LETTERS = "ABCDEFGHJKLMNPQRSTVWXYZ"  # capitals except I, O, U
VAT_CODES = "APBDN"
CATEGORY_CODES = "MPNCE"

# Characters OCR often reads in place of a digit, and in place of a letter.
_TO_DIGIT = str.maketrans({"O": "0", "o": "0", "Q": "0", "D": "0", "I": "1", "l": "1", "|": "1",
                           "Z": "2", "S": "5", "B": "8", "G": "6"})
_TO_LETTER = str.maketrans({"0": "O", "1": "I", "5": "S", "8": "B", "2": "Z", "6": "G"})

_TOKEN = re.compile(r"[A-Za-z0-9|]+")
_COMPACT = re.compile(r"^([0-9OoIl|]{7})([A-Za-z0-9]{0,3})([0-9OoIl|]{3})?$")
_WINDOW = 6  # how many tokens around the 7-digit number can belong to the matricule


@dataclass(frozen=True)
class Matricule:
    number: str
    key: str
    vat: str
    category: str
    branch: str

    def canonical(self) -> str:
        return f"{self.number}/{self.key}/{self.vat}/{self.category}/{self.branch}"

    @property
    def format_ok(self) -> bool:
        return (
            len(self.number) == 7 and self.number.isdigit()
            and self.key in KEY_LETTERS
            and self.vat in VAT_CODES
            and self.category in CATEGORY_CODES
            and len(self.branch) == 3 and self.branch.isdigit()
        )


def _as_digits(tok: str) -> str:
    return tok.translate(_TO_DIGIT)


def _is_number(tok: str, length: int) -> bool:
    """A token of `length` characters that reads as digits, mostly real digits already."""
    real = sum(c.isdigit() for c in tok)
    return len(tok) == length and _as_digits(tok).isdigit() and real >= length - 2


def _split_tokens(text: str) -> list[str]:
    """Alphanumeric runs, with glued forms such as 1234567K or 1234567KAM000 cut into parts."""
    out: list[str] = []
    for tok in _TOKEN.findall(clean(text)):
        m = _COMPACT.match(tok)
        if m and len(tok) > 7:
            out.append(m.group(1))
            out.extend(m.group(2))
            if m.group(3):
                out.append(m.group(3))
        elif len(tok) in (2, 3) and tok.isalpha():
            out.extend(tok)  # KAM -> K, A, M; RD -> R, D (OCR drops some separators)
        else:
            out.append(tok)
    return out


def _letters_next_to_branch(near: list[str]):
    """In the tokens around the number (number removed), yield every (letters, branch) pair: a
    3-digit token with three single characters before it, or after it (then flipped back)."""
    for i, tok in enumerate(near):
        if not _is_number(tok, 3):
            continue
        before = near[max(0, i - 3):i]
        after = near[i + 1:i + 4]
        if len(before) == 3 and all(len(t) == 1 for t in before):
            yield "".join(before), tok
        if len(after) == 3 and all(len(t) == 1 for t in after):
            yield "".join(after)[::-1], tok  # reversed line: flip the letters back


def parse(text: str) -> Matricule | None:
    """Find a matricule in a piece of OCR text, in either reading order. None if none fits."""
    toks = _split_tokens(text)
    for i, tok in enumerate(toks):
        if not _is_number(tok, 7):
            continue
        # Tokens after the number first: that is the order of a correctly displayed matricule.
        near = toks[i + 1:i + 1 + _WINDOW] + toks[max(0, i - _WINDOW):i]
        for letters, branch in _letters_next_to_branch(near):
            letters = letters.upper().translate(_TO_LETTER)
            m = Matricule(_as_digits(tok), letters[0], letters[1], letters[2], _as_digits(branch))
            if m.format_ok:  # the first candidate that passes the format check wins
                return m
    return None


def canonical_or_none(text: str) -> str | None:
    m = parse(text)
    return m.canonical() if m else None
