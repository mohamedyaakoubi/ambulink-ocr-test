"""HTML for one fictitious company sheet, in French or Arabic, in three designs.

The designs follow patterns seen in public examples (decision record 0007):
- "form":       an administrative sheet. Header box (logo | title | Ref, Version, Date, Page), numbered
                dark section bars, dense four-column label/value grids, checkboxes for the legal form,
                "Fait à ..., le ...", stamp and signature.
- "modern":     a template-tool fact sheet. A coloured side band with the logo and the contacts (the
                address is printed light on dark there), a large title, rounded info cards, accent shapes.
- "letterhead": a company letter. Header band with logo and name, "label ........ value" lines with
                dotted leaders, and a footer band that repeats address, phone and matricule.

Labels, fonts, colours and some field orders vary from sheet to sheet. Every sheet says it is fictitious.

Arabic display: every number group is isolated as left-to-right text, so "10 000" does not show as
"000 10". The matricule is the one exception on purpose: on half of the Arabic sheets it is typed
straight into the Arabic line and displays in moved order, as in a word processor (decision record 0002).
"""

from __future__ import annotations

import html
import random
import re

from . import decor
from .fake_data import Record

LABELS = {
    "fr": {
        "title": ["FICHE SIGNALÉTIQUE DE L'ENTREPRISE", "FICHE D'IDENTIFICATION DE L'ENTREPRISE", "FICHE ENTREPRISE"],
        "name": ["Raison sociale", "Dénomination sociale", "Nom de l'entreprise"],
        "matricule": ["Matricule fiscal", "Identifiant fiscal", "M.F."],
        "address": ["Adresse du siège", "Siège social", "Adresse"],
        "form": ["Forme juridique"],
        "activity": ["Activité principale", "Activité"],
        "rne": ["Identifiant unique (RNE)", "N° RNE"],
        "capital": ["Capital social"],
        "created": ["Date de création", "Date de constitution"],
        "phone": ["Téléphone", "Tél."],
        "fax": ["Fax"],
        "email": ["E-mail", "Courriel"],
        "website": ["Site web"],
        "manager": ["Gérant", "Représentant légal"],
        "employees": ["Effectif", "Nombre d'employés"],
    },
    "ar": {
        "title": ["بطاقة إرشادات المؤسسة", "بطاقة تعريف المؤسسة", "بطاقة معلومات الشركة"],
        "name": ["الاسم الاجتماعي", "التسمية الاجتماعية", "اسم المؤسسة"],
        "matricule": ["المعرف الجبائي", "الرقم الجبائي", "المطابقة الجبائية"],
        "address": ["عنوان المقر الاجتماعي", "المقر الاجتماعي", "العنوان"],
        "form": ["الشكل القانوني"],
        "activity": ["النشاط الرئيسي", "النشاط"],
        "rne": ["المعرف الوحيد (RNE)", "رقم السجل الوطني للمؤسسات"],
        "capital": ["رأس المال"],
        "created": ["تاريخ التأسيس", "تاريخ الإحداث"],
        "phone": ["الهاتف"],
        "fax": ["الفاكس"],
        "email": ["البريد الإلكتروني"],
        "website": ["الموقع الإلكتروني"],
        "manager": ["المسير", "الممثل القانوني"],
        "employees": ["عدد الأعوان", "عدد العاملين"],
    },
}
TEXT = {
    "fr": {
        "sections": ["IDENTIFICATION DE L'ENTREPRISE", "COORDONNÉES", "INFORMATIONS JURIDIQUES ET FISCALES",
                     "ACTIVITÉ ET DIRECTION"],
        "ref": "Réf.", "version": "Version", "date": "Date", "page": "Page 1/1",
        "made": "Fait à {city}, le {date}", "internal": "Document interne",
        "footer": "Document fictif établi pour un test technique. Aucune valeur juridique.",
        "contact": "CONTACT", "key": "INFORMATIONS CLÉS", "letter_title": "FICHE DE RENSEIGNEMENTS",
        "forms": ["SA", "SARL", "SUARL"],
    },
    "ar": {
        "sections": ["هوية المؤسسة", "وسائل الاتصال", "المعطيات القانونية والجبائية", "النشاط والتسيير"],
        "ref": "المرجع", "version": "النسخة", "date": "التاريخ", "page": "صفحة 1/1",
        "made": "حرر ب{city} في {date}", "internal": "وثيقة داخلية",
        "footer": "وثيقة وهمية أعدت لاختبار تقني. لا قيمة قانونية لها.",
        "contact": "الاتصال", "key": "معطيات أساسية", "letter_title": "بطاقة إرشادات",
        "forms": ["ش.خ.ا", "ش.ذ.م.م", "ش.ش.و.ذ.م.م"],
    },
}

FONTS = {
    "fr": [("Arial", 14), ("Calibri", 15), ("Segoe UI", 14), ("Cambria", 15), ("Verdana", 13), ("Times New Roman", 15)],
    "ar": [("Arial", 15), ("Tahoma", 14), ("Dubai", 15), ("Segoe UI", 15), ("Times New Roman", 17), ("Arabic Typesetting", 22)],
}
PALETTES = [  # (dark accent, light tint)
    ("#1f3b63", "#e8eef6"), ("#7a1f1f", "#f6eaea"), ("#1f5c3a", "#e8f3ec"), ("#0b5563", "#e4f2f4"),
    ("#4b2a6b", "#efe8f5"), ("#8a5a00", "#f8f0e0"), ("#263238", "#eceff1"),
]
LAYOUTS = ("form", "modern", "letterhead")

ICONS = {  # 16x16 outline icons, drawn here (no external icon set)
    "phone": '<path d="M4 2h3l1 4-2 1a9 9 0 0 0 3 3l1-2 4 1v3a2 2 0 0 1-2 2A12 12 0 0 1 2 4a2 2 0 0 1 2-2z"/>',
    "mail": '<rect x="1.5" y="3.5" width="13" height="9" rx="1"/><path d="M2 4l6 5 6-5"/>',
    "web": '<circle cx="8" cy="8" r="6.5"/><path d="M1.5 8h13M8 1.5c2.5 2.5 2.5 10.5 0 13M8 1.5c-2.5 2.5-2.5 10.5 0 13"/>',
    "pin": '<path d="M8 15s5-5 5-9a5 5 0 0 0-10 0c0 4 5 9 5 9z"/><circle cx="8" cy="6" r="1.8"/>',
    "fax": '<rect x="3" y="1.5" width="10" height="5"/><rect x="1.5" y="6.5" width="13" height="7" rx="1"/><path d="M4 10h8"/>',
}

_NUMBER_GROUP = re.compile(r"[+]?\d[\d ./]*\d|\d")


def _esc(s: str) -> str:
    return html.escape(s, quote=False)


def _ltr(s: str) -> str:
    return f'<bdi dir="ltr">{_esc(s)}</bdi>'


def _value(s: str, lang: str) -> str:
    """Escape a value; on Arabic sheets isolate each number group as left-to-right text."""
    s = _esc(s)
    if lang != "ar":
        return s
    return _NUMBER_GROUP.sub(lambda m: f'<bdi dir="ltr">{m.group(0)}</bdi>', s)


def _icon(name: str, colour: str) -> str:
    return (f'<svg width="15" height="15" viewBox="0 0 16 16" fill="none" stroke="{colour}" stroke-width="1.3" '
            f'stroke-linejoin="round" stroke-linecap="round" style="vertical-align:-2px;flex:none">{ICONS[name]}</svg>')


class _Sheet:
    """All values of one sheet, already escaped and isolated, with the labels picked for it."""

    def __init__(self, rec: Record, rng: random.Random, ltr_matricule: bool):
        self.rec, self.lang, self.rtl = rec, rec.lang, rec.lang == "ar"
        self.lab = {k: rng.choice(v) for k, v in LABELS[rec.lang].items()}
        self.t = TEXT[rec.lang]
        v = lambda s: _value(s, rec.lang)  # noqa: E731
        self.name = v(rec.name)
        self.matricule = _ltr(rec.matricule_shown) if (self.rtl and ltr_matricule) else _esc(rec.matricule_shown)
        self.line1, self.line2 = v(rec.address_line1), v(rec.address_line2)
        self.address_one_line = self.line1 + ("، " if self.rtl else ", ") + self.line2
        self.phone, self.fax = _ltr(rec.phone), _ltr(rec.fax)
        self.email, self.website, self.rne = _ltr(rec.email), _ltr(rec.website), _ltr(rec.rne)
        self.capital, self.created, self.issued = v(rec.capital), v(rec.created), v(rec.issued)
        self.activity, self.manager, self.employees = v(rec.activity), v(rec.manager), v(rec.employees)
        self.legal_form, self.ref = v(rec.legal_form), _ltr(rec.ref)
        self.city = v(rec.city)

    def made(self) -> str:
        return self.t["made"].format(city=self.city, date=self.issued)

    def checkboxes(self) -> str:
        boxes = []
        for f in self.t["forms"]:
            mark = "&#9746;" if f == self.rec.legal_form else "&#9744;"
            boxes.append(f'<span class="cb">{mark} {_esc(f)}</span>')
        return " ".join(boxes)


def render_html(rec: Record, rng: random.Random, layout: str | None = None) -> tuple[str, dict]:
    """Return the HTML page and a description of the choices made (kept in the dataset)."""
    layout = layout or rng.choice(LAYOUTS)
    font, size = rng.choice(FONTS[rec.lang])
    dark, tint = rng.choice(PALETTES)
    ltr_matricule = rng.random() < 0.5
    s = _Sheet(rec, rng, ltr_matricule)
    picks = decor.choose(rng)
    zone, overlay = decor.sign_zone(rec, rng, picks)
    body = {"form": _form, "modern": _modern, "letterhead": _letterhead}[layout](s, rng, dark, tint, zone)
    side = "right" if s.rtl else "left"
    page = f"""<!DOCTYPE html>
<html lang="{rec.lang}" dir="{'rtl' if s.rtl else 'ltr'}"><head><meta charset="utf-8"><style>
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:#fff; }}
  .sheet {{ width:794px; height:1123px; position:relative; overflow:hidden; background:#fff;
           font-family:'{font}', sans-serif; font-size:{size}px; color:#1b1b1b; line-height:1.35; }}
  .decor {{ position:absolute; pointer-events:none; }}
  .cb {{ margin-inline-end:14px; white-space:nowrap; }}
  .muted {{ color:#666; }}
  {_CSS[layout].format(dark=dark, tint=tint, side=side)}
  {decor.css(rng, picks)}
</style></head><body><div class="sheet" id="sheet">
{body}
{overlay}
</div></body></html>"""
    meta = {"layout": layout, "font": font, "font_px": size, "palette": dark,
            "matricule_ltr_isolated": ltr_matricule if s.rtl else None, "decor": picks}
    return page, meta


_CSS = {
    "form": """
  .pad {{ padding:40px 46px 0; }}
  table {{ width:100%; border-collapse:collapse; }}
  .head td {{ border:1.5px solid {dark}; padding:8px 10px; vertical-align:middle; }}
  .head .ttl {{ text-align:center; font-weight:bold; font-size:1.25em; color:{dark}; }}
  .head .meta {{ width:24%; font-size:.82em; line-height:1.55; }}
  .head .lg {{ width:16%; text-align:center; }}
  .bar {{ margin-top:16px; background:{dark}; color:#fff; font-weight:bold; padding:6px 10px; font-size:.92em;
          letter-spacing:.03em; }}
  .grid td {{ border:1px solid #9aa3ad; padding:6px 8px; vertical-align:top; }}
  .grid td.k {{ background:{tint}; font-weight:bold; width:19%; font-size:.9em; }}
  .made {{ margin-top:18px; }}
  .signzone {{ height:150px; position:relative; margin-top:6px; font-size:.85em; color:#444; }}
  .foot {{ position:absolute; bottom:26px; left:46px; right:46px; border-top:1px solid #bbb; padding-top:6px;
           font-size:.72em; color:#666; display:flex; justify-content:space-between; }}""",
    "modern": """
  .band {{ position:absolute; top:0; bottom:0; {side}:0; width:250px; background:{dark}; color:#fff;
           padding:44px 26px; }}
  .band .lgw {{ width:84px; height:84px; border-radius:50%; background:#fff; display:flex; align-items:center;
                justify-content:center; margin-bottom:18px; }}
  .band .short {{ font-size:1.15em; font-weight:bold; line-height:1.25; margin-bottom:30px; }}
  .band .h {{ font-size:.78em; letter-spacing:.12em; opacity:.85; margin:20px 0 10px;
              border-bottom:1px solid rgba(255,255,255,.35); padding-bottom:5px; }}
  .band .sub {{ color:#dfe6ee; font-size:.75em; margin-bottom:6px; }}
  .band .c {{ margin:0 0 12px; font-size:.92em; display:flex; gap:8px; }}
  .main {{ position:absolute; top:0; bottom:0; {side}:250px; width:544px; padding:48px 40px 0; }}
  .kicker {{ color:{dark}; font-weight:bold; letter-spacing:.14em; font-size:.85em; }}
  .big {{ font-size:1.75em; font-weight:bold; line-height:1.2; margin:8px 0 6px; }}
  .rule {{ width:70px; height:5px; background:{dark}; border-radius:3px; margin:10px 0 22px; }}
  .cards {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
  .card {{ background:{tint}; border-radius:12px; padding:10px 13px; }}
  .card .k {{ font-size:.72em; text-transform:uppercase; letter-spacing:.06em; color:#555; }}
  .card .v {{ font-weight:bold; margin-top:3px; }}
  .card.wide {{ grid-column:1 / span 2; }}
  .blob {{ position:absolute; border-radius:50%; background:{tint}; }}
  .signzone {{ height:150px; position:relative; margin-top:18px; font-size:.85em; color:#444; }}
  .foot {{ position:absolute; bottom:24px; {side}:290px; font-size:.7em; color:#777; }}""",
    "letterhead": """
  .top {{ display:flex; align-items:center; gap:16px; padding:34px 50px 14px; border-bottom:4px solid {dark}; }}
  .top .nm {{ font-size:1.3em; font-weight:bold; color:{dark}; }}
  .top .tag {{ font-size:.85em; color:#666; }}
  .doc {{ padding:26px 50px 0; }}
  .doc h2 {{ text-align:center; font-size:1.2em; letter-spacing:.06em; margin:4px 0 4px; }}
  .doc .ref {{ text-align:center; font-size:.82em; color:#666; margin-bottom:20px; }}
  .row {{ display:flex; align-items:baseline; margin:0 0 11px; }}
  .row .k {{ font-weight:bold; white-space:nowrap; }}
  .row .dots {{ flex:1; border-bottom:1.5px dotted #888; margin:0 8px; transform:translateY(-4px); min-width:30px; }}
  .row .v {{ max-width:62%; }}
  .made {{ margin-top:16px; }}
  .signzone {{ height:150px; position:relative; margin-top:6px; font-size:.85em; color:#444; }}
  .bottom {{ position:absolute; bottom:0; left:0; right:0; background:{dark}; color:#fff; padding:10px 50px 14px;
             font-size:.76em; line-height:1.6; }}""",
}


def _form(s: _Sheet, rng: random.Random, dark: str, tint: str, zone: str) -> str:
    L, t = s.lab, s.t

    def wide(k, v):
        return f'<tr><td class="k">{k}</td><td colspan="3">{v}</td></tr>'

    def pair(a, b):
        return f'<tr><td class="k">{a[0]}</td><td>{a[1]}</td><td class="k">{b[0]}</td><td>{b[1]}</td></tr>'

    legal = [pair((L["matricule"], s.matricule), (L["rne"], s.rne)),
             pair((L["capital"], s.capital), (L["created"], s.created))]
    rng.shuffle(legal)
    title = _esc(rng.choice(LABELS[s.lang]["title"]))
    head = (f'<table class="head"><tr><td class="lg">{decor.logo(s.rec.name, dark, s.rtl, 58)}</td>'
            f'<td class="ttl">{title}<div class="muted" style="font-size:.6em;font-weight:normal;margin-top:4px">'
            f'{t["internal"]}</div></td>'
            f'<td class="meta">{t["ref"]} : {s.ref}<br>{t["version"]} : <bdi dir="ltr">1.{rng.randint(0, 4)}</bdi>'
            f'<br>{t["date"]} : {s.issued}<br>{t["page"]}</td></tr></table>')
    sec = t["sections"]
    return f"""<div class="pad">{head}
<div class="bar">1. {sec[0]}</div>
<table class="grid">{wide(L["name"], s.name)}{wide(L["form"], s.checkboxes())}</table>
<div class="bar">2. {sec[1]}</div>
<table class="grid">{wide(L["address"], s.line1 + "<br>" + s.line2)}
{pair((L["phone"], s.phone), (L["fax"], s.fax))}{pair((L["email"], s.email), (L["website"], s.website))}</table>
<div class="bar">3. {sec[2]}</div>
<table class="grid">{"".join(legal)}</table>
<div class="bar">4. {sec[3]}</div>
<table class="grid">{wide(L["activity"], s.activity)}{pair((L["manager"], s.manager), (L["employees"], s.employees))}</table>
<div class="made">{s.made()}</div>
{zone}
</div>
<div class="foot"><span>{_esc(t["footer"])}</span><span>{t["page"]}</span></div>"""


def _modern(s: _Sheet, rng: random.Random, dark: str, tint: str, zone: str) -> str:
    L, t = s.lab, s.t
    contacts = [("pin", s.line1 + "<br>" + s.line2), ("phone", s.phone), ("fax", s.fax), ("mail", s.email),
                ("web", s.website)]
    band_items = "".join(f'<div class="c">{_icon(i, "#ffffff")}<div>{v}</div></div>' for i, v in contacts)
    short = _value(s.rec.name.rsplit(" ", 1)[0], s.lang)
    cards = [(L["matricule"], s.matricule), (L["rne"], s.rne), (L["form"], s.legal_form),
             (L["capital"], s.capital), (L["created"], s.created), (L["employees"], s.employees),
             (L["manager"], s.manager)]
    rng.shuffle(cards)
    cells = "".join(f'<div class="card"><div class="k">{k}</div><div class="v">{v}</div></div>' for k, v in cards)
    activity = f'<div class="card wide"><div class="k">{L["activity"]}</div><div class="v">{s.activity}</div></div>'
    far = "left" if s.rtl else "right"
    return f"""<div class="band"><div class="lgw">{decor.logo(s.rec.name, dark, s.rtl, 64)}</div>
<div class="short">{short}</div>
<div class="h">{t["contact"]}</div>
<div class="sub">{L["address"]}</div>
{band_items}</div>
<div class="blob" style="width:220px;height:220px;top:-90px;{far}:-80px"></div>
<div class="main"><div class="kicker">{_esc(rng.choice(LABELS[s.lang]["title"]))}</div>
<div class="muted" style="font-size:.8em;margin-top:6px">{L["name"]}</div>
<div class="big">{s.name}</div><div class="rule"></div>
<div class="kicker" style="margin-bottom:10px">{t["key"]}</div>
<div class="cards">{cells}{activity}</div>
<div style="margin-top:16px">{s.made()}</div>
{zone}</div>
<div class="foot">{_esc(t["footer"])}</div>"""


def _letterhead(s: _Sheet, rng: random.Random, dark: str, tint: str, zone: str) -> str:
    L, t = s.lab, s.t
    rows = [(L["matricule"], s.matricule), (L["address"], s.address_one_line), (L["rne"], s.rne),
            (L["form"], s.legal_form), (L["capital"], s.capital), (L["created"], s.created),
            (L["activity"], s.activity), (L["manager"], s.manager), (L["phone"], s.phone)]
    rng.shuffle(rows)
    rows = [(L["name"], s.name)] + rows
    body = "".join(f'<div class="row"><span class="k">{k}</span><span class="dots"></span>'
                   f'<span class="v">{v}</span></div>' for k, v in rows)
    sep = " &nbsp;|&nbsp; "
    return f"""<div class="top">{decor.logo(s.rec.name, dark, s.rtl, 62)}<div><div class="nm">{s.name}</div>
<div class="tag">{s.activity}</div></div></div>
<div class="doc"><h2>{t["letter_title"]}</h2><div class="ref">{t["ref"]} : {s.ref}</div>
{body}
<div class="made">{s.made()}</div>
{zone}</div>
<div class="bottom">{s.address_one_line}{sep}{L["phone"]} : {s.phone}{sep}{s.email}<br>
{L["matricule"]} : {s.matricule}{sep}{L["rne"]} : {s.rne}<br><span style="opacity:.75">{_esc(t["footer"])}</span></div>"""
