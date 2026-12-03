"""Background designs that real company papers carry and that make OCR harder.

Each sheet draws some of them, at random:
- logo:      a small mark with the company initials in the header corner
- pattern:   a pale security pattern behind the whole page
- watermark: a large faint diagonal word (SPÉCIMEN / نموذج)
- stamp:     a round company stamp in blue, violet or red ink, slightly rotated; sometimes it is pushed
             up so it overlaps the last fields, as stamps do on real papers
- signature: a pen scribble next to the stamp

The decor never changes the answers; the dataset records which designs each sheet has, so the scores
can be split by them.
"""

from __future__ import annotations

import html
import random

STAMP_INKS = ["#1d3fa8", "#4b2a8f", "#b0202a", "#0d5c9e"]
WATERMARK = {"fr": "SPÉCIMEN", "ar": "نموذج"}
STAMP_WORDS = {"fr": ("CACHET", "Cachet et signature"), "ar": ("ختم", "الختم والإمضاء")}


def choose(rng: random.Random) -> dict:
    picks = {
        "logo": rng.random() < 0.6,
        "pattern": rng.random() < 0.35,
        "watermark": rng.random() < 0.35,
        "stamp": rng.random() < 0.6,
        "signature": rng.random() < 0.5,
    }
    picks["stamp_overlaps_text"] = picks["stamp"] and rng.random() < 0.35
    return picks


def css(accent: str, rng: random.Random, picks: dict) -> str:
    rules = [".sheet { position:relative; overflow:hidden; }",
             ".decor { position:absolute; pointer-events:none; }",
             ".signzone { margin-top:34px; height:150px; position:relative; font-size:.8em; color:#444; }"]
    if picks["pattern"]:
        tint = rng.choice(["rgba(30,90,160,.07)", "rgba(40,130,90,.07)", "rgba(150,60,40,.06)"])
        angle = rng.choice([30, 45, 60, 120])
        rules.append(f".sheet {{ background-image: repeating-linear-gradient({angle}deg, {tint} 0 2px, transparent 2px 9px),"
                     f" radial-gradient(circle at 50% 40%, {tint}, transparent 60%); }}")
    return "\n  ".join(rules)


def _mark(name: str, rtl: bool) -> str:
    """French: two initials ("Société Ambulances Ennour" -> "AE"). Arabic initials mean nothing, so
    an Arabic logo shows the root word without its article ("شركة الأنس ..." -> "أنس")."""
    words = name.split()
    if rtl:
        root = words[1] if len(words) > 1 else words[0]
        return root[2:] if root.startswith("ال") and len(root) > 3 else root
    words = [w for w in words if w[:1].isalpha() and len(w) > 2]
    return "".join(w[0] for w in words[1:3]).upper() or name[:2]


def logo(name: str, accent: str, rtl: bool) -> str:
    side = "left" if rtl else "right"
    return (f'<svg class="decor" style="top:40px;{side}:52px" width="64" height="64" viewBox="0 0 64 64">'
            f'<rect x="3" y="3" width="58" height="58" rx="14" fill="none" stroke="{accent}" stroke-width="4"/>'
            f'<text x="32" y="41" text-anchor="middle" font-size="{18 if rtl else 24}" font-family="Arial" '
            f'font-weight="bold" fill="{accent}">{html.escape(_mark(name, rtl))}</text></svg>')


def watermark(lang: str, rng: random.Random) -> str:
    opacity = rng.uniform(0.07, 0.14)
    return (f'<div class="decor" style="top:38%;left:-5%;width:110%;text-align:center;font-size:120px;'
            f'font-weight:bold;color:#000;opacity:{opacity:.2f};transform:rotate({rng.uniform(-35, -20):.0f}deg);'
            f'font-family:Arial">{WATERMARK[lang]}</div>')


def stamp(name: str, city: str, lang: str, rng: random.Random, overlap: bool) -> str:
    ink = rng.choice(STAMP_INKS)
    size = rng.randint(150, 185)
    rot = rng.uniform(-25, 25)
    left = rng.randint(380, 520) if lang == "fr" else rng.randint(80, 220)
    top = -rng.randint(70, 120) if overlap else rng.randint(-10, 10)
    word, _ = STAMP_WORDS[lang]
    pid = f"p{rng.randrange(10**6)}"
    text = html.escape(name)
    # Letter spacing breaks the joined letters of Arabic, and then Chromium draws nothing on the path.
    spacing = "" if lang == "ar" else ' letter-spacing="1"'
    return (f'<svg class="decor" style="left:{left}px;top:{top}px;opacity:{rng.uniform(0.6, 0.85):.2f};'
            f'transform:rotate({rot:.0f}deg)" width="{size}" height="{size}" viewBox="0 0 200 200">'
            f'<defs><path id="{pid}" d="M100,100 m-72,0 a72,72 0 1,1 144,0 a72,72 0 1,1 -144,0"/></defs>'
            f'<circle cx="100" cy="100" r="95" fill="none" stroke="{ink}" stroke-width="5"/>'
            f'<circle cx="100" cy="100" r="58" fill="none" stroke="{ink}" stroke-width="2.5"/>'
            f'<text font-size="16" font-family="Arial" font-weight="bold" fill="{ink}"{spacing}>'
            f'<textPath href="#{pid}" startOffset="25%" text-anchor="middle">{text}</textPath></text>'
            f'<text x="100" y="96" text-anchor="middle" font-size="22" font-family="Arial" font-weight="bold" fill="{ink}">{word}</text>'
            f'<text x="100" y="122" text-anchor="middle" font-size="17" font-family="Arial" fill="{ink}">{html.escape(city)}</text>'
            f'</svg>')


def signature(lang: str, rng: random.Random) -> str:
    x = rng.randint(120, 300) if lang == "fr" else rng.randint(420, 560)
    pts = [(10, 60)]
    for i in range(1, 7):
        pts.append((10 + i * 30 + rng.randint(-8, 8), rng.randint(15, 85)))
    d = f"M{pts[0][0]},{pts[0][1]} " + " ".join(
        f"Q{a[0] + 12},{a[1] - 30} {b[0]},{b[1]}" for a, b in zip(pts, pts[1:]))
    return (f'<svg class="decor" style="left:{x}px;top:20px" width="230" height="110" viewBox="0 0 230 110">'
            f'<path d="{d}" fill="none" stroke="#1b2a6b" stroke-width="2.6" stroke-linecap="round"/></svg>')


def sign_zone(rec, rng: random.Random, picks: dict, accent: str) -> tuple[str, str]:
    """Return (HTML placed after the fields, HTML placed over the whole sheet)."""
    _, caption = STAMP_WORDS[rec.lang]
    city = rec.address_line2.split(" ", 1)[1] if rec.lang == "fr" else rec.address_line2.rsplit(" ", 1)[0]
    inner = []
    if picks["signature"]:
        inner.append(signature(rec.lang, rng))
    if picks["stamp"]:
        inner.append(stamp(rec.name, city, rec.lang, rng, picks["stamp_overlaps_text"]))
    zone = f'<div class="signzone">{html.escape(caption)}{"".join(inner)}</div>' if inner else ""
    over = []
    if picks["logo"]:
        over.append(logo(rec.name, accent, rec.lang == "ar"))
    if picks["watermark"]:
        over.append(watermark(rec.lang, rng))
    return zone, "".join(over)
