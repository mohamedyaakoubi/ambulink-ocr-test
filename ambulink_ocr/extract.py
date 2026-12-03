"""Find the company name, the matricule fiscal and the address in OCR lines.

Works on any engine's output (`OcrPage`: lines with text, confidence and a box). Three steps:

1. Labels. Each line is checked against a list of field labels in French and Arabic ("Raison sociale",
   "المعرف الجبائي", ...), first exactly (after light normalisation), then approximately, because OCR
   damages labels too ("Forrhe juridique", "الرقم الجباني"). Labels of other fields (phone, RNE, capital,
   ...) are found as well: they mark where a value stops.
2. Values. A value is, in this order: the rest of the label's own line ("Matricule fiscal : 123..."),
   the lines on the same row on the reading side (tables), or the lines just below the label in its
   column (cards). An address continues on the following lines of the same column until another label.
3. Checks and fallbacks. The matricule is read by its format (ambulink_ocr.matricule) from the value,
   from the second reading of each line (`alt`), and if needed from any line of the page. A name with
   no label is looked for as a line that ends with a legal form (SARL, SA, ش.ذ.م.م, ...).

Every field gets a confidence (the engine's confidence of the lines used, lowered when a fallback was
needed) and `needs_review`, which is what a review screen would show to a person.

The label list is general knowledge of such documents, not a copy of the generator's list: it holds
labels the generator never prints, and the held-out test set measures what it misses.
"""

from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import asdict, dataclass

from . import matricule as mf
from .engines.base import Line, OcrPage
from .text_norm import clean

FIELDS = ("company_name", "matricule_fiscal", "address")

LABELS: dict[str, list[str]] = {
    "company_name": ["raison sociale", "dénomination sociale", "dénomination", "nom de l'entreprise",
                     "nom commercial", "nom de la société", "الاسم الاجتماعي", "التسمية الاجتماعية",
                     "اسم المؤسسة", "اسم الشركة", "التسمية"],
    "matricule_fiscal": ["matricule fiscal", "identifiant fiscal", "numéro fiscal", "m.f.", "mf",
                         "المعرف الجبائي", "الرقم الجبائي", "المطابقة الجبائية", "المعرف الضريبي"],
    "address": ["adresse du siège", "adresse du siège social", "siège social", "adresse", "siège",
                "عنوان المقر الاجتماعي", "المقر الاجتماعي", "العنوان", "عنوان المقر", "المقر"],
    # Other fields: never extracted, but their labels end a value.
    "_other": ["forme juridique", "activité principale", "activité", "identifiant unique", "n° rne", "rne",
               "registre de commerce", "capital social", "capital", "date de création", "date de constitution",
               "téléphone", "tél.", "tel", "fax", "e-mail", "courriel", "email", "site web", "gérant",
               "représentant légal", "effectif", "nombre d'employés", "fait à", "cachet et signature",
               "الشكل القانوني", "النشاط الرئيسي", "النشاط", "المعرف الوحيد", "رقم السجل الوطني", "السجل التجاري",
               "رأس المال", "تاريخ التأسيس", "تاريخ الإحداث", "الهاتف", "الفاكس", "البريد الإلكتروني",
               "الموقع الإلكتروني", "المسير", "الممثل القانوني", "عدد الأعوان", "عدد العاملين", "حرر ب",
               "الختم والإمضاء"],
}
LEGAL_FORMS = re.compile(r"\b(SARL|SUARL|SA|SNC|SAS)\b\.?$|ش\.?\s?ذ\.?\s?م\.?\s?م\.?$|ش\.?\s?خ\.?\s?ا\.?$|ش\.?\s?ش\.?\s?و")
REVIEW_BELOW = 0.80  # confidence under which a person checks the field. A starting value, not calibrated:
#                       PaddleOCR-VL gives no confidence per line (its engine sets 0.9), so with it the flag
#                       comes from the format checks and empty fields; calibration is in docs/backlog.md.

_HARAKAT = re.compile("[ً-ْٰ]")
_SOFT = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})
_LEAD = re.compile(r"^[\s:：.\-–_|…·•]+")
_TRAIL = re.compile(r"[\s:：\-–_|…·•]+$")


@dataclass
class Field:
    value: str | None
    confidence: float
    needs_review: bool
    source: str          # "label", "label+alt", "pattern", "fallback" or "none"
    format_valid: bool | None = None
    raw_value: str | None = None  # before any rewriting (legal form); scored separately


def _soft(text: str) -> str:
    """Normalisation that keeps one character for one character, so positions can be mapped back."""
    return _HARAKAT.sub("", clean(text)).translate(_SOFT).casefold()


def _label_regex(label: str) -> re.Pattern:
    words = re.findall(r"\w+", _soft(label))
    return re.compile(r"^[\W\d_]{0,4}" + r"[\W_]{0,3}".join(map(re.escape, words)) + r"(?!\w)")


_COMPILED = [(field, lab, _label_regex(lab)) for field, labs in LABELS.items() for lab in labs]
_COMPILED.sort(key=lambda x: -len(x[1]))  # longest first: "adresse du siège" before "adresse"


@dataclass
class _Hit:
    field: str
    line: Line
    rest: str       # text after the label on the same line
    exact: bool


def _match_label(line: Line) -> _Hit | None:
    """The label at the start of a line, exact or approximate, and the text after it.

    An approximate match on a longer label beats an exact match on a shorter one: OCR turned
    "التسمية الاجتماعية" into "التسمية الجتماعية", which starts with the short label "التسمية" exactly,
    and the damaged second word must not become the company name. Approximate matches compare whole
    words, so the rest of the line starts at a word boundary."""
    text = _HARAKAT.sub("", clean(line.text))
    soft = text.translate(_SOFT).casefold()
    exact = None
    for field, lab, rx in _COMPILED:
        m = rx.match(soft)
        if m:
            exact = (field, lab, m.end())
            break  # _COMPILED is sorted longest first
    words = re.findall(r"\S+", text)
    soft_words = re.findall(r"\S+", soft)
    best = None
    for field, lab, _rx in _COMPILED:
        key_words = _soft(lab).split()
        key = " ".join(key_words)
        if len(key) < 5 or len(soft_words) < len(key_words):
            continue  # short labels ("mf", "tel") only match exactly
        head = " ".join(soft_words[:len(key_words)])
        ratio = difflib.SequenceMatcher(None, head, key).ratio()
        if ratio >= 0.82 and (best is None or (len(key), ratio) > (len(best[1]), best[3])):
            best = (field, key, len(key_words), ratio)
    if best and (exact is None or len(best[1]) > len(_soft(exact[1])) + 2):
        return _Hit(best[0], line, _strip(" ".join(words[best[2]:])), False)
    if exact:
        return _Hit(exact[0], line, _strip(text[exact[2]:]), True)
    return None


def _strip(s: str) -> str:
    s = _TRAIL.sub("", _LEAD.sub("", s)).strip()
    # Icons printed beside a value (phone, pin, globe) come back as symbols: "☎ 99, Rue ...", "⦿ 74 نهج ...",
    # even as circled digits ("⓪"). A value never starts with one, so they are dropped (E13).
    while s and (unicodedata.category(s[0]) in ("So", "Sm", "Sk") or
                 (unicodedata.category(s[0]) == "No" and not s[0].isascii())):
        s = _LEAD.sub("", s[1:]).strip()
    return s


def _v_overlap(a: Line, b: Line) -> float:
    inter = min(a.y1, b.y1) - max(a.y0, b.y0)
    return inter / min(a.height, b.height) if inter > 0 else 0.0


def _h_overlap(a: Line, b: Line) -> bool:
    return min(a.x1, b.x1) - max(a.x0, b.x0) > 0


def _value_lines(hit: _Hit, lines: list[Line], label_lines: list[Line], rtl: bool, field: str) -> list[Line]:
    """Lines that hold the value of `hit`: same row on the reading side, else just below in its column.
    An address goes on for up to three lines; a company name for up to two, and only onto a line of the
    same font size (a big name that wraps, like "... El Wafa" / "SUARL")."""
    L = hit.line
    labels = {id(l) for l in label_lines}
    row_labels = _row_labels(lines, label_lines, rtl)
    same_row = [l for l in lines if id(l) not in labels and l is not L and _v_overlap(l, L) >= 0.5
                and ((l.x1 <= L.x0 + 0.3 * L.height) if rtl else (l.x0 >= L.x1 - 0.3 * L.height))
                and not _under_other_label(l, L, label_lines, row_labels)]
    same_row.sort(key=lambda l: -l.x1 if rtl else l.x0)
    picked = same_row[:1]
    if not picked:
        # The window follows the bigger of the two fonts: a big name sits further below its small label.
        below = [l for l in lines if l is not L and l.y0 >= L.y1 - 0.3 * L.height
                 and l.y0 <= L.y1 + 2.2 * max(L.height, l.height) and _h_overlap(l, L)]
        below.sort(key=lambda l: l.y0)
        if below and id(below[0]) not in labels:
            picked = below[:1]
    max_lines = {"address": 3, "company_name": 2}.get(field, 1)
    if max_lines > 1 and picked:  # the value goes on below its first line, in the same column
        cur = picked[0]
        while True:
            nxt = [l for l in lines if l.y0 > cur.y0 + 0.5 * cur.height and l.y0 <= cur.y1 + 1.2 * cur.height
                   and _h_overlap(l, cur)]
            nxt.sort(key=lambda l: l.y0)
            if not nxt or id(nxt[0]) in labels or len(picked) >= max_lines:
                break
            if field == "company_name" and not 0.75 <= nxt[0].height / cur.height <= 1.33:
                break  # a name only wraps onto a line of the same font size
            if field == "company_name" and LEGAL_FORMS.search(clean(cur.text)):
                break  # a name ends with its legal form; the line below is something else (a section title)
            if _NOT_ADDRESS.search(clean(nxt[0].text)):
                break  # a phone, e-mail or web address listed after the address (contact blocks)
            if any(lab is not L and _owns(lab, nxt[0], rtl) for lab in label_lines):
                break  # that line is the value of another label's row
            cur = nxt[0]
            picked.append(cur)
    return picked


def _owns(lab: Line, cand: Line, rtl: bool) -> bool:
    """`lab` is the label of `cand` on a table row: same row, and on the side where reading starts
    (right in Arabic, left in French). A label on the other side belongs to another column."""
    if _v_overlap(lab, cand) < 0.5:
        return False
    return lab.x0 >= cand.x1 - 0.3 * cand.height if rtl else lab.x1 <= cand.x0 + 0.3 * cand.height


def _under_other_label(cand: Line, own: Line, label_lines: list[Line], row_labels: set[int] = frozenset()) -> bool:
    """True when `cand` sits just under another label in the same column: it is that label's value
    (cards), even if it is level with `own` (a side band next to the cards). A label whose value is on
    its own row (`row_labels`, ids) owns nothing below it: PaddleOCR-VL gives table cells boxes as wide as
    their column, so a row label's box reaches over the value column of the next row (E13)."""
    return any(lab is not own and id(lab) not in row_labels and _h_overlap(lab, cand)
               and 0 <= cand.y0 - lab.y1 <= 1.5 * lab.height for lab in label_lines)


def _row_labels(lines: list[Line], label_lines: list[Line], rtl: bool) -> set[int]:
    """Ids of the labels that have a non-label line on their own row, on the reading side."""
    labels = {id(l) for l in label_lines}
    return {id(lab) for lab in label_lines
            if any(id(l) not in labels and _owns(lab, l, rtl) for l in lines)}


# Tunisian legal forms, from the Code des sociétés commerciales (law 2000-93), names verbatim from the
# section titles of the official Arabic text published by the CMF (read 2026-12-03):
# https://cmf.tn/sites/default/files/pdfs/reglementation/textes-reference/Code%20des%20soci%C3%A9t%C3%A9s%20commerciales%20arabe.pdf
OFFICIAL_FORMS = [  # (French abbreviation, official Arabic name)
    ("SNC", "شركة المفاوضة"),
    ("SCS", "شركة المقارضة البسيطة"),
    ("SP", "شركة المحاصة"),
    ("SARL", "الشركة ذات المسؤولية المحدودة"),
    ("SUARL", "شركة الشخص الواحد ذات المسؤولية المحدودة"),
    ("SA", "الشركة خفية الإسم"),
    ("SCA", "شركة المقارضة بالأسهم"),
]


def _initials(name: str) -> str:
    """Arabic abbreviation of an official name: first letter of each word, article ال dropped
    ("شركة ذات مسؤولية محدودة" -> "شذمم"). The code defines no abbreviations; this is how they are formed."""
    letters = []
    for w in name.split():
        w = w[2:] if w.startswith("ال") and len(w) > 3 else w
        letters.append(w[0].translate(_SOFT))
    return "".join(letters)


def _build_spelling() -> dict[str, str]:
    forms_by_letters: dict[str, set[str]] = {}
    spelling: dict[str, str] = {}
    for fr, ar in OFFICIAL_FORMS:
        for key, written in ((fr.upper(), fr), (_initials(ar), ".".join(_initials(ar)))):
            forms_by_letters.setdefault(key, set()).add(fr)
            spelling[key] = written
    # Two forms with the same initials (SCS and SCA both give شمب) are ambiguous: never rewritten.
    return {k: spelling[k] for k, forms in forms_by_letters.items() if len(forms) == 1}


LEGAL_FORM_SPELLING = _build_spelling()


def normalise_legal_form(name: str) -> str:
    """Rewrite a damaged legal-form abbreviation at the end of a company name to its standard spelling,
    when the letters of the last one to four tokens are exactly those of one official form and every
    token is short (an abbreviation, not a word). Otherwise the name is returned unchanged.

    OCR keeps the letters of these abbreviations but loses dots and spacing ("ش.ذ.م.م" -> "ش ذمم").
    Scores are reported with and without this step (decision record 0008)."""
    tokens = name.split()
    for k in (4, 3, 2, 1):
        if len(tokens) <= k:
            continue
        tail = tokens[-k:]
        letters = re.sub(r"[\W_\d]", "", "".join(tail)).translate(_SOFT)
        if not letters or any(len(re.sub(r"[\W_\d]", "", tok)) > 5 for tok in tail):
            continue
        form = LEGAL_FORM_SPELLING.get(letters) or LEGAL_FORM_SPELLING.get(letters.upper())
        if form:
            return " ".join(tokens[:-k] + [form])
    return name


def _conf(lines: list[Line]) -> float:
    return sum(l.conf for l in lines) / len(lines) if lines else 0.0


def merge_words(lines: list[Line], rtl: bool) -> list[Line]:
    """Join boxes that are words of one line: same row and a gap under 0.6 x the text height.
    Some engines (PaddleOCR on Arabic) return "الشكل" and "القانوني" as two boxes; a label split like that
    would not be found. Table cells and dotted leaders leave wider gaps, so a label is not glued to
    its value. The gap and the word order come from the positions, not from which box came first: a word
    a few pixels higher than its neighbour comes first in top-to-bottom order. Such an out-of-order pair is
    joined only when both are words of 3 or more characters, so an icon or logo read as one or two letters
    ("O", "SM") is not glued to the value beside it (E16)."""
    order = sorted(lines, key=lambda l: (l.y0, -l.x1 if rtl else l.x0))
    merged: list[Line] = []
    for l in order:
        for i, m in enumerate(merged):
            in_order = (m.x1 >= l.x1) if rtl else (m.x0 <= l.x0)
            first, second = (m, l) if in_order else (l, m)
            if not in_order and min(len(m.text.strip()), len(l.text.strip())) < 3:
                continue
            gap = (first.x0 - second.x1) if rtl else (second.x0 - first.x1)
            if _v_overlap(l, m) >= 0.6 and -0.3 * l.height <= gap <= 0.6 * min(l.height, m.height):
                merged[i] = Line(f"{first.text} {second.text}", min(m.conf, l.conf),
                                 (min(m.x0, l.x0), min(m.y0, l.y0), max(m.x1, l.x1), max(m.y1, l.y1)),
                                 f"{first.alt} {second.alt}".strip())
                break
        else:
            merged.append(l)
    return merged


_NOT_ADDRESS = re.compile(r"@|www\.|https?:|^\W*\+?\d[\d\s.\-/]{7,}\W*$")  # e-mail, web address, phone


def _is_noise(l: Line) -> bool:
    """One or two characters read with low confidence: an icon or a speck, not text."""
    return len(l.text.strip()) <= 2 and not l.alt.strip() and l.conf < 0.7


def extract(page: OcrPage) -> dict[str, Field]:
    rtl = page.lang == "ar"
    lines = merge_words([l for l in page.lines if (l.text.strip() or l.alt.strip()) and not _is_noise(l)], rtl)
    comma = "، " if rtl else ", "
    hits = [h for h in (_match_label(l) for l in lines) if h]
    label_lines = [h.line for h in hits]
    out: dict[str, Field] = {}

    for field in FIELDS:
        candidates = []
        for h in (h for h in hits if h.field == field):
            used = [h.line]
            if h.rest and field != "address":
                text, alt = h.rest, ""
            else:
                vl = _value_lines(h, lines, label_lines, rtl, field)
                used += vl
                parts = ([h.rest] if h.rest else []) + [_strip(clean(l.text)) for l in vl]
                text = (comma if field == "address" else " ").join(p for p in parts if p)
                alt = " ".join(clean(l.alt) for l in vl)
            if not text and not alt:
                continue
            factor = 1.0 if h.exact else 0.9
            candidates.append((text, alt, _conf(used[1:] or used) * factor, "label"))
        out[field] = _choose(field, candidates, lines, rtl)
    return out


def _choose(field: str, candidates: list, lines: list[Line], rtl: bool) -> Field:
    if field == "matricule_fiscal":
        for text, alt, conf, src in candidates:
            for reading, tag in ((text, "label"), (alt, "label+alt")):
                m = mf.parse(reading) if reading else None
                if m:
                    return Field(m.canonical(), conf, conf < REVIEW_BELOW, tag, True, raw_value=reading)
        # No usable label: any line of the page whose text has the matricule format.
        for l in sorted(lines, key=lambda l: -l.conf):
            for reading in (l.text, l.alt):
                m = mf.parse(reading) if reading else None
                if m:
                    c = l.conf * 0.85
                    return Field(m.canonical(), c, c < REVIEW_BELOW, "pattern", True, raw_value=reading)
        raw = candidates[0][0] if candidates else None
        return Field(raw or None, 0.0, True, "label" if raw else "none", False, raw_value=raw or None)

    if candidates:
        text, _alt, conf, src = max(candidates, key=lambda c: (bool(c[0]), c[2]))
        if text:
            raw = text
            if field == "company_name":
                text = normalise_legal_form(text)
            return Field(text, conf, conf < REVIEW_BELOW, src, raw_value=raw)

    if field == "company_name":  # no label: a line that ends with a legal form
        named = [l for l in lines if LEGAL_FORMS.search(clean(l.text))]
        if named:
            best = max(named, key=lambda l: (l.height, l.conf))
            c = best.conf * 0.8
            raw = _strip(clean(best.text))
            return Field(normalise_legal_form(raw), c, True, "fallback", raw_value=raw)
    return Field(None, 0.0, True, "none")


def to_json(fields: dict[str, Field]) -> dict:
    """The JSON the test asks for, plus the details a review screen needs."""
    return {
        "result": {k: f.value for k, f in fields.items()},
        "details": {k: asdict(f) for k, f in fields.items()},
    }
