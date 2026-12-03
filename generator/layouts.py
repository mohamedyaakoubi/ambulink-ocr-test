"""HTML for one fictitious company sheet, in three layouts, French or Arabic.

Labels, fonts, sizes, colours and field order vary from sheet to sheet, so that the extractor cannot
rely on one position or one wording. Distractor fields (phone, RNE number, capital, date) sit next to
the three target fields.

On Arabic sheets the matricule is shown in two ways on purpose: isolated as left-to-right text (it
displays 1234567/K/A/M/000), or typed straight into the Arabic line, where the bidirectional text
rule displays it as K/A/M/000/1234567, as a word processor would.
"""

from __future__ import annotations

import html
import random
import re

from . import decor
from .fake_data import Record

LABELS = {
    "fr": {
        "title": ["FICHE D'IDENTIFICATION DE L'ENTREPRISE", "FICHE ENTREPRISE", "FICHE SIGNALÉTIQUE"],
        "name": ["Raison sociale", "Dénomination sociale", "Nom de l'entreprise"],
        "matricule": ["Matricule fiscal", "Identifiant fiscal", "M.F."],
        "address": ["Adresse du siège", "Siège social", "Adresse"],
        "form": ["Forme juridique"],
        "activity": ["Activité principale", "Activité"],
        "rne": ["Identifiant unique (RNE)", "N° RNE"],
        "capital": ["Capital social"],
        "created": ["Date de création", "Date de constitution"],
        "phone": ["Téléphone", "Tél."],
        "footer": "Document fictif établi pour un test technique. Aucune valeur juridique.",
    },
    "ar": {
        "title": ["بطاقة تعريف المؤسسة", "بطاقة إرشادات المؤسسة", "بطاقة معلومات الشركة"],
        "name": ["الاسم الاجتماعي", "التسمية الاجتماعية", "اسم المؤسسة"],
        "matricule": ["المعرف الجبائي", "الرقم الجبائي", "المطابقة الجبائية"],
        "address": ["عنوان المقر الاجتماعي", "المقر الاجتماعي", "العنوان"],
        "form": ["الشكل القانوني"],
        "activity": ["النشاط الرئيسي", "النشاط"],
        "rne": ["المعرف الوحيد (RNE)", "رقم السجل الوطني للمؤسسات"],
        "capital": ["رأس المال"],
        "created": ["تاريخ التأسيس", "تاريخ الإحداث"],
        "phone": ["الهاتف"],
        "footer": "وثيقة وهمية أعدت لاختبار تقني. لا قيمة قانونية لها.",
    },
}

FONTS = {
    "fr": [("Arial", 17), ("Times New Roman", 18), ("Calibri", 18), ("Segoe UI", 16), ("Cambria", 17), ("Verdana", 15)],
    "ar": [("Arial", 18), ("Tahoma", 17), ("Dubai", 18), ("Segoe UI", 18), ("Times New Roman", 20), ("Arabic Typesetting", 26)],
}
ACCENTS = ["#1f3b63", "#7a1f1f", "#1f5c3a", "#333333", "#4b2a6b", "#0b5563"]
LAYOUTS = ("table", "lines", "card")


def _esc(s: str) -> str:
    return html.escape(s, quote=False)


_NUMBER_GROUP = re.compile(r"[+]?\d[\d ./]*\d|\d")


def _value(s: str, lang: str) -> str:
    """Escape a value. On Arabic sheets each number group is isolated as left-to-right text, so
    "10 000" does not display as "000 10" (the bidirectional rule flips space-separated digit groups)."""
    s = _esc(s)
    if lang != "ar":
        return s
    return _NUMBER_GROUP.sub(lambda m: f'<bdi dir="ltr">{m.group(0)}</bdi>', s)


def _fields(rec: Record, rng: random.Random, ltr_matricule: bool) -> tuple[list[tuple[str, str]], str]:
    lab = {k: rng.choice(v) for k, v in LABELS[rec.lang].items() if isinstance(v, list)}
    v = lambda s: _value(s, rec.lang)  # noqa: E731
    if rec.lang == "ar" and ltr_matricule:
        mat = f'<bdi dir="ltr">{_esc(rec.matricule_shown)}</bdi>'
    else:
        mat = _esc(rec.matricule_shown)  # Arabic: displays in moved order, as typed in a word processor
    addr = f"{v(rec.address_line1)}<br>{v(rec.address_line2)}"
    phone = f'<bdi dir="ltr">{_esc(rec.phone)}</bdi>'
    targets = [(lab["matricule"], mat), (lab["address"], addr)]
    others = [
        (lab["form"], v(rec.name.split()[-1])),
        (lab["activity"], v(rec.activity)),
        (lab["rne"], f'<bdi dir="ltr">{_esc(rec.rne)}</bdi>'),
        (lab["capital"], v(rec.capital)),
        (lab["created"], v(rec.created)),
        (lab["phone"], phone),
    ]
    rest = targets + others
    rng.shuffle(rest)
    return [(lab["name"], v(rec.name))] + rest, lab["title"]


def render_html(rec: Record, rng: random.Random, layout: str | None = None) -> tuple[str, dict]:
    """Return the HTML page and a description of the choices made (kept in the dataset)."""
    layout = layout or rng.choice(LAYOUTS)
    font, size = rng.choice(FONTS[rec.lang])
    accent = rng.choice(ACCENTS)
    ltr_matricule = rng.random() < 0.5
    fields, title = _fields(rec, rng, ltr_matricule)
    rtl = rec.lang == "ar"
    body = {"table": _table, "lines": _lines, "card": _card}[layout](fields, accent, rec.lang)
    picks = decor.choose(rng)
    decor_css = decor.css(accent, rng, picks)
    zone, overlay = decor.sign_zone(rec, rng, picks, accent)
    page = f"""<!DOCTYPE html>
<html lang="{rec.lang}" dir="{'rtl' if rtl else 'ltr'}"><head><meta charset="utf-8"><style>
  body {{ margin:0; background:#fff; }}
  .sheet {{ width:794px; min-height:1000px; box-sizing:border-box; padding:56px 60px;
           font-family:'{font}', sans-serif; font-size:{size}px; color:#111; background:#fff; }}
  h1 {{ font-size:1.35em; text-align:center; color:{accent}; letter-spacing:.02em; margin:0 0 6px; }}
  .sub {{ text-align:center; font-size:.8em; color:#555; margin-bottom:30px; }}
  table {{ width:100%; border-collapse:collapse; }}
  td {{ border:1px solid #666; padding:10px 12px; vertical-align:top; }}
  td.k {{ width:36%; background:#f2f2f2; font-weight:bold; }}
  .line {{ margin:0 0 18px; line-height:1.5; }} .line b {{ color:{accent}; }}
  .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:22px 34px; }}
  .cell .k {{ font-size:.72em; text-transform:uppercase; color:#666; letter-spacing:.04em; }}
  .cell .v {{ border-bottom:1px solid #bbb; padding:4px 0 6px; }}
  .wide {{ grid-column:1 / span 2; }}
  .footer {{ margin-top:40px; font-size:.7em; color:#777; text-align:center; border-top:1px solid #ccc; padding-top:8px; }}
  {decor_css}
</style></head><body><div class="sheet" id="sheet">
{overlay}
<h1>{_esc(title)}</h1><div class="sub"><bdi dir="ltr">N° {rng.randint(100, 999)}/{rng.choice(['2025', '2026'])}</bdi></div>
{body}
{zone}
<div class="footer">{_esc(LABELS[rec.lang]['footer'])}</div>
</div></body></html>"""
    return page, {"layout": layout, "font": font, "font_px": size,
                  "matricule_ltr_isolated": ltr_matricule if rtl else None, "decor": picks}


def _table(fields, accent, lang) -> str:
    rows = "\n".join(f'<tr><td class="k">{k}</td><td>{v}</td></tr>' for k, v in fields)
    return f"<table>{rows}</table>"


def _lines(fields, accent, lang) -> str:
    comma = "، " if lang == "ar" else ", "
    return "\n".join(f'<p class="line"><b>{k} :</b> {v.replace("<br>", comma)}</p>' for k, v in fields)


def _card(fields, accent, lang) -> str:
    cells = []
    for i, (k, v) in enumerate(fields):
        wide = " wide" if i == 0 or "<br>" in v else ""
        cells.append(f'<div class="cell{wide}"><div class="k">{k}</div><div class="v">{v}</div></div>')
    return f'<div class="grid">{"".join(cells)}</div>'
