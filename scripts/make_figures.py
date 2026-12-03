"""Draw the README figures from committed files only: the two requested sheets and their JSON results,
the generated data, the real photos and the run folders.

    python scripts/make_figures.py

Writes to docs/img/:
- hero.jpg: the two requested sheets. Above each, what the pipeline returned, field by field, right or
  wrong against samples/truth.json, with the wrong words marked; on each sheet, where each field sits. The values come from
  PaddleOCR-VL-1.8 (samples/*.result.json), but its table cells carry estimated boxes (equal columns).
  So each box is drawn from the exact line boxes of PaddleOCR's text detector
  (samples/*.paddleocr.json): the lines beside the field's label, on the reading side, up to the next
  label, over the rows the value took in PaddleOCR-VL-1.8's output; the matricule by its format;
- conditions.jpg: one French and one Arabic company, clean, scanned and photographed (generated), and
  a real phone photo of the same sheet on a screen;
- results-light.png, results-dark.png: sheets with all three fields right on the held-out test set,
  per engine and language;
- errors-light.png, errors-dark.png: where the wrong fields come from (eval.error_split), test set.

Charts use one categorical palette checked for colour-blind separation (worst adjacent pair: OKLab
delta E 12.6 in light, 12.8 in dark) and print every value, so no colour has to be read alone. Each
comes in a light and a dark version on a solid background of its own: GitHub picks the version by the
browser's colour scheme, which can differ from GitHub's own theme (seen 2026-12-03: the light chart on
a dark page), so a transparent chart could end up with dark text on a dark page.
"""

from __future__ import annotations

import base64
import html
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ambulink_ocr.engines.base import Line  # noqa: E402
from ambulink_ocr.extract import LABELS, merge_words  # noqa: E402
from ambulink_ocr.matricule import canonical_or_none  # noqa: E402
from ambulink_ocr.text_norm import compare_key  # noqa: E402
from eval.error_split import split_run  # noqa: E402
from eval.score import FIELDS, field_correct  # noqa: E402
from generator.render import renderer  # noqa: E402

OUT = ROOT / "docs" / "img"
THEMES = {  # bg: GitHub's light subtle canvas and dark canvas
    "light": {"bg": "#f6f8fa", "text": "#1f2328", "muted": "#59636e", "grid": "#d1d9e0",
              "s1": "#257de0", "s2": "#f47230", "s3": "#00b894"},
    "dark": {"bg": "#0d1117", "text": "#e6edf3", "muted": "#9198a1", "grid": "#3d444d",
             "s1": "#338ced", "s2": "#e76624", "s3": "#00a888"},
}
TEST_RUNS = [
    ("PaddleOCR-VL-1.8", "runs/20261203-112821_paddle-vl-1.8_test"),
    ("Routed: PaddleOCR for French, VL-1.8 for Arabic", "runs/20261203-111056_routed_test"),
    ("PaddleOCR", "runs/20261203-122746_paddle_test"),
    ("OCRia-nano-1", "runs/20261203-114904_ocria_test"),
    ("Tesseract, line mode", "runs/20261203-115726_tesseract-lines_test"),
    ("Tesseract, page mode", "runs/20261203-115227_tesseract-page_test"),
]
REFERENCE_RUN = ("Gemini 3.8 Flash, cloud reference", "runs/20261203-131403_gemini_test")
SPLIT_RUNS = [("PaddleOCR", "runs/20261203-122746_paddle_test"),
              ("PaddleOCR-VL-1.8", "runs/20261203-112821_paddle-vl-1.8_test")]
FONT = "'Segoe UI', 'Noto Sans', Arial, sans-serif"
CROP_HEIGHT = 1800  # px of the 2246-px sample sheets kept in the hero: everything above the footer


def data_uri(path: Path) -> str:
    mime = "image/png" if path.suffix == ".png" else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def ink_on(hex_colour: str) -> str:
    """Dark or white text on a coloured block, whichever has the higher WCAG contrast."""
    def lum(h: str) -> float:
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    bg = lum(hex_colour)
    dark, white = (bg + 0.05) / (lum("#1f2328") + 0.05), 1.05 / (bg + 0.05)
    return "#1f2328" if dark >= white else "#ffffff"


def page(body: str, css: str) -> str:
    return (f"<html><head><meta charset='utf-8'><style>html,body{{margin:0;background:transparent;}}"
            f"#fig{{font-family:{FONT};display:inline-block;}}{css}</style></head><body>{body}</body></html>")


# ---------- hero: the two requested sheets with the boxes of their fields ----------

def union(boxes: list[list[int]]) -> list[int]:
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def field_box(pred: dict, field: str) -> list[int] | None:
    """The box of the lines the field's value came from: the longest line contained in the value, plus
    the lines of the same column just below it (an address on two lines)."""
    value = pred["details"][field].get("raw_value") or ""
    if not value:
        return None
    if field == "matricule_fiscal":
        hits = [l for l in pred["ocr_lines"] if canonical_or_none(l["text"]) == pred["result"][field]]
    else:
        want = compare_key(value)
        hits = [l for l in pred["ocr_lines"] if len(compare_key(l["text"])) > 3 and compare_key(l["text"]) in want]
    if not hits:
        return None
    first = max(hits, key=lambda l: len(l["text"]))["box"]
    near = [l["box"] for l in hits if min(l["box"][2], first[2]) > max(l["box"][0], first[0])
            and abs(l["box"][1] - first[1]) <= 1.2 * (first[3] - first[1])]
    return union(near)


LABEL_KEYS = {f: sorted({compare_key(l) for l in labs}, key=len, reverse=True) for f, labs in LABELS.items()}


def label_field(text: str) -> str | None:
    """The field whose label this line is (or "_other"), None when the line is not a label."""
    k = compare_key(text)
    for field, keys in LABEL_KEYS.items():
        if any(k == lab or k.startswith(lab + " ") for lab in keys):
            return field
    return None


def located_box(field: str, value_rows: list[int], detected: list[dict], rtl: bool) -> list[int]:
    """Exact box of a field's value from the detector's lines: beside its label on the reading side,
    up to the next label of that row, within the rows the value took (value_rows: y0, y1)."""
    y0, y1 = value_rows[1], value_rows[3]
    centre = lambda b: (b[1] + b[3]) / 2  # noqa: E731
    labels = [l["box"] for l in detected if label_field(l["text"]) == field
              and y0 - (y1 - y0) <= centre(l["box"]) <= y1 + (y1 - y0)]
    if not labels:
        return value_rows
    lab = min(labels, key=lambda b: abs(centre(b) - (y0 + y1) / 2))
    pad = 0.25 * (lab[3] - lab[1])
    lo, hi = min(y0, lab[1]) - pad, max(y1, lab[3]) + pad
    same_row = [l["box"] for l in detected if label_field(l["text"]) and l["box"] != lab
                and min(l["box"][3], lab[3]) - max(l["box"][1], lab[1]) > 0.5 * (lab[3] - lab[1])]
    if rtl:
        stop = max((b[2] for b in same_row if b[2] <= lab[0]), default=-1)
        side = lambda b: b[2] <= lab[0] + 10 and b[0] >= stop  # noqa: E731
    else:
        stop = min((b[0] for b in same_row if b[0] >= lab[2]), default=10**6)
        side = lambda b: b[0] >= lab[2] - 10 and b[2] <= stop  # noqa: E731
    found = [l["box"] for l in detected if not label_field(l["text"]) and lo <= centre(l["box"]) <= hi and side(l["box"])]
    return union(found) if found else value_rows


def detected_lines(path: Path, rtl: bool) -> list[dict]:
    """The detector's lines, with word boxes of one line joined as the extractor joins them: PaddleOCR
    returns an Arabic label such as "اسم المؤسسة" as two boxes."""
    lines = [Line(l["text"], l["conf"], tuple(l["box"]), l.get("alt", ""))
             for l in json.loads(path.read_text(encoding="utf-8"))["ocr_lines"]]
    return [{"text": l.text, "box": list(l.box)} for l in merge_words(lines, rtl)]


def matricule_box(value: str, detected: list[dict]) -> list[int] | None:
    hits = [l["box"] for l in detected if canonical_or_none(l["text"]) == value]
    return hits[0] if hits else None


def wrong_words(value: str, truth: str) -> tuple[list[str], str]:
    """The words of a wrong value that are not in the truth, and a plain note on what happened."""
    want = [compare_key(w) for w in truth.split() if compare_key(w)]
    extra = [w for w in value.split() if compare_key(w) and compare_key(w) not in want]
    for w in extra:
        for a, b in zip(truth.split(), truth.split()[1:]):
            if compare_key(w) == compare_key(a) + compare_key(b):
                return extra, f"two words joined: {compare_key(a)} + {compare_key(b)}"
    return extra, "not what the sheet says"


def returned_panel(lang: str, pred: dict, truth: dict) -> tuple[str, list[str]]:
    """Header and rows: what the pipeline returned for each field, right or wrong. Also the wrong fields."""
    rows, wrong, right_n = "", [], 0
    for i, f in enumerate(FIELDS, 1):
        raw = pred["details"][f].get("raw_value") if f != "matricule_fiscal" else pred["result"][f]
        ok = field_correct(f, raw, truth[f])
        right_n += ok
        shown = html.escape(pred["result"][f] or "")
        note = ""
        if not ok:
            wrong.append(f)
            extra, note = wrong_words(raw or "", truth[f])
            for w in extra:
                shown = shown.replace(html.escape(w), f"<mark>{html.escape(w)}</mark>")
            note = f"<div class='why'>{html.escape(note)}</div>"
        rtl = " dir='rtl'" if lang == "ar" and f != "matricule_fiscal" else ""
        rows += (f"<tr><td class='f'><i style='border-color:var(--s{i})'></i>{f}</td>"
                 f"<td class='v'><bdi{rtl}>{shown}</bdi>{note}</td>"
                 f"<td class='st {'ok' if ok else 'no'}'>{'right' if ok else 'wrong'}</td></tr>")
    name = {"fr": "French", "ar": "Arabic"}[lang]
    kind = "ok" if right_n == len(FIELDS) else "part"
    head = f"<div class='verdict {kind}'>{name} sheet: {right_n} of {len(FIELDS)} fields right</div>"
    return (f"<div class='panel'>{head}<div class='cap'>What the pipeline returned</div>"
            f"<table>{rows}</table></div>"), wrong


def hero_html() -> str:
    t = THEMES["light"]
    width = 560
    # The verdict and the returned values sit above each sheet, where a reader looks first: the boxes on
    # the sheet show where a field is, not whether it was read right. Tints are GitHub's accent and
    # attention backgrounds; their text passes 11:1 contrast.
    truths = {r["id"]: r["truth"] for r in json.loads((ROOT / "samples/truth.json").read_text(encoding="utf-8"))}
    sheets = []
    for lang in ("fr", "ar"):
        pred = json.loads((ROOT / f"samples/fiche_{lang}.result.json").read_text(encoding="utf-8"))
        detected = detected_lines(ROOT / f"samples/fiche_{lang}.paddleocr.json", rtl=lang == "ar")
        img = ROOT / f"samples/fiche_{lang}.png"
        w0, _ = Image.open(img).size
        h0 = CROP_HEIGHT  # the lower part of both sheets is blank
        k = width / w0
        panel, wrong = returned_panel(lang, pred, truths[f"fiche_{lang}"])
        boxes = []
        for i, f in enumerate(FIELDS, 1):
            b = field_box(pred, f)
            if f == "matricule_fiscal":
                b = matricule_box(pred["result"][f], detected) or b
            elif b:
                b = located_box(f, b, detected, rtl=lang == "ar")
            if b:
                x0, y0, x1, y1 = (round(v * k) for v in b)
                tag = "<span class='flag'>wrong</span>" if f in wrong else ""
                boxes.append(f"<div class='box' style='left:{x0 - 4}px;top:{y0 - 4}px;width:{x1 - x0}px;"
                             f"height:{y1 - y0}px;border-color:var(--s{i})'>{tag}</div>")
        sheets.append(f"<figure style='width:{width}px'>{panel}"
                      f"<div class='sheet' style='width:{width}px;height:{round(h0 * k)}px'>"
                      f"<img src='{data_uri(img)}' width='{width}'>{''.join(boxes)}</div></figure>")
    css = (f"#fig{{background:#f6f8fa;color:{t['text']};padding:22px 26px 18px;"
           f"--s1:{t['s1']};--s2:{t['s2']};--s3:{t['s3']};}}"
           ".row{display:flex;gap:26px;} figure{margin:0;}"
           ".sheet{position:relative;border:1px solid #d0d7de;background:#fff;overflow:hidden;}"
           ".sheet img{display:block;} .box{position:absolute;border:4px solid;box-sizing:content-box;}"
           ".panel{margin-bottom:12px;}"
           ".verdict{display:inline-block;font-size:17px;font-weight:600;padding:7px 13px;border:1px solid;}"
           ".verdict.ok{background:#ddf4ff;color:#0a3069;border-color:#54aeff;}"
           ".verdict.part{background:#fff8c5;color:#4d2d00;border-color:#d4a72c;}"
           f".cap{{font-size:13px;color:{t['muted']};margin:9px 0 4px;}}"
           ".panel table{border-collapse:collapse;width:100%;font-size:14.5px;}"
           ".panel td{padding:5px 8px;border-top:1px solid #d0d7de;vertical-align:top;}"
           ".panel td.f{font-family:Consolas,monospace;font-size:13.5px;white-space:nowrap;width:170px;}"
           ".panel td.f i{display:inline-block;width:14px;height:10px;border:3px solid;margin-right:7px;vertical-align:-2px;}"
           ".panel td.v{font-size:15px;}"
           ".panel td.st{font-weight:600;font-size:13.5px;width:52px;text-align:center;}"
           ".panel td.st.ok{color:#0a3069;} .panel td.st.no{background:#fff8c5;color:#4d2d00;}"
           "mark{background:#ffd8b5;color:#1f2328;padding:0 3px;border-bottom:2px solid #e16f24;}"
           ".why{font-size:13px;color:#4d2d00;margin-top:3px;}"
           ".flag{position:absolute;top:-25px;right:-4px;background:#fff8c5;color:#4d2d00;border:1px solid #d4a72c;"
           "font-size:13px;font-weight:600;padding:1px 7px;}")
    return page(f"<div id='fig'><div class='row'>{''.join(sheets)}</div></div>", css)


# ---------- conditions: what the engines had to read ----------

def conditions_html() -> str:
    t = THEMES["light"]
    cols = ["Clean", "Scanned (simulated)", "Photographed (simulated)", "Real phone photo of a screen"]
    rows = [("French", ["data/images/dev/fr_009_clean.jpg", "data/images/dev/fr_009_scan.jpg",
                        "data/images/dev/fr_009_photo.jpg", "data/real_photos/real_04_fr_009_clean.jpg"]),
            ("Arabic", ["data/images/dev/ar_005_clean.jpg", "data/images/dev/ar_005_scan.jpg",
                        "data/images/dev/ar_005_photo.jpg", "data/real_photos/real_44_ar_005_clean.jpg"])]
    head = "<div></div>" + "".join(f"<div class='h'>{c}</div>" for c in cols)
    cells = "".join(f"<div class='r'>{name}</div>" + "".join(
        f"<div class='c'><img src='{data_uri(ROOT / p)}'></div>" for p in paths) for name, paths in rows)
    css = (f"#fig{{background:#f6f8fa;color:{t['text']};padding:18px 22px 20px;}}"
           ".g{display:grid;grid-template-columns:70px repeat(4,230px);gap:10px 14px;align-items:center;}"
           f".h{{font-size:14px;font-weight:600;}} .r{{font-size:15px;font-weight:600;color:{t['muted']};}}"
           ".c{height:310px;display:flex;align-items:center;justify-content:center;}"
           ".c img{max-height:310px;max-width:230px;border:1px solid #d0d7de;}")
    return page(f"<div id='fig'><div class='g'>{head}{cells}</div></div>", css)


# ---------- charts ----------

def all_three(run: str) -> dict[str, tuple[int, int]]:
    out: dict[str, list[int]] = {}
    for line in open(ROOT / run / "scores.jsonl", encoding="utf-8"):
        s = json.loads(line)
        r = out.setdefault(s["id"][:2], [0, 0])
        r[0] += all(s[f]["correct"] for f in FIELDS)
        r[1] += 1
    return {k: (v[0], v[1]) for k, v in out.items()}


def results_html(theme: str) -> str:
    t = THEMES[theme]
    scale = 420  # px for 48 sheets
    def row(name: str, run: str, ref: bool = False) -> str:
        res = all_three(run)
        bars = ""
        for lang, s in (("fr", "s1"), ("ar", "s2")):
            n, total = res[lang]
            bars += (f"<div class='b'><div class='bar' style='width:{max(2, round(scale * n / total))}px;"
                     f"background:var(--{s})'></div><span class='v'>{n}/{total}</span></div>")
        return f"<div class='row{' ref' if ref else ''}'><div class='n'>{name}</div><div class='bars'>{bars}</div></div>"
    grid = "".join(f"<div class='gl' style='left:{round(scale * x / 48)}px'><span>{x}</span></div>"
                   for x in (0, 12, 24, 36, 48))
    body = (f"<div id='fig'><div class='t'>Held-out test set: sheets with all three fields right</div>"
            f"<div class='lg'><span><i style='background:var(--s1)'></i>French (48 sheets)</span>"
            f"<span><i style='background:var(--s2)'></i>Arabic (48 sheets)</span></div>"
            f"<div class='plot'><div class='grid'>{grid}</div>"
            + "".join(row(n, r) for n, r in TEST_RUNS) + row(*REFERENCE_RUN, ref=True) + "</div></div>")
    css = (f"#fig{{color:{t['text']};background:{t['bg']};padding:14px 18px 30px;--s1:{t['s1']};--s2:{t['s2']};}}"
           ".t{font-size:17px;font-weight:600;margin-bottom:8px;}"
           f".lg{{display:flex;gap:20px;font-size:13.5px;color:{t['muted']};margin:0 0 12px 330px;}}"
           ".lg i{display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px;border-radius:2px;}"
           ".plot{position:relative;} .row{display:flex;align-items:center;margin:0 0 12px;}"
           ".row.ref{margin-top:22px;} .n{width:330px;font-size:14px;padding-right:12px;box-sizing:border-box;}"
           f".row.ref .n{{color:{t['muted']};}}"
           ".bars{display:flex;flex-direction:column;gap:2px;position:relative;z-index:1;}"
           ".b{display:flex;align-items:center;height:14px;} .bar{height:14px;border-radius:0 4px 4px 0;}"
           f".v{{font-size:12.5px;margin-left:6px;color:{t['text']};}}"
           f".grid{{position:absolute;left:330px;top:0;bottom:0;width:{scale}px;}}"
           f".gl{{position:absolute;top:-4px;bottom:-6px;border-left:1px solid {t['grid']};}}"
           f".gl span{{position:absolute;bottom:-20px;left:-8px;width:16px;text-align:center;font-size:12px;color:{t['muted']};}}")
    return page(body, css)


def errors_html(theme: str) -> str:
    t = THEMES[theme]
    labels = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / "data/labels.jsonl", encoding="utf-8")}
    scale = 360  # px for 48 sheets
    rows_def = [("French name", "fr", "company_name"), ("French address", "fr", "address"),
                ("Arabic name", "ar", "company_name"), ("Arabic address", "ar", "address")]
    parts = [("right", "s1", ""), ("extraction-side", "s2", ": read, then not taken or not put together"),
             ("reading", "s3", ": not in what the model read")]
    panels = ""
    for title, run in SPLIT_RUNS:
        table = split_run(ROOT / run, labels)
        rows = ""
        for name, lang, field in rows_def:
            c = table[(lang, field)]
            counts = [c["right"], c["extractor"] + c["assembly"], c["reader"]]
            segs = ""
            for (part, s, _), n in zip(parts, counts):
                if n == 0:
                    continue
                w = round(scale * n / 48)
                label = str(n) if w >= 8 + 7 * len(str(n)) else ""  # a number that does not fit is in the README table
                segs += (f"<div class='seg' style='width:{w}px;background:var(--{s});"
                         f"color:{ink_on(t[s])}'>{label}</div>")
            rows += f"<div class='row'><div class='n'>{name}</div><div class='bar'>{segs}</div></div>"
        panels += f"<div class='p'><div class='pt'>{title}</div>{rows}</div>"
    legend = "".join(f"<span><i style='background:var(--{s})'></i><b>{p}</b>{d}</span>" for p, s, d in parts)
    body = (f"<div id='fig'><div class='t'>Test set: where each field's result comes from (48 sheets per row)</div>"
            f"<div class='lg'>{legend}</div><div class='ps'>{panels}</div></div>")
    css = (f"#fig{{color:{t['text']};background:{t['bg']};padding:14px 18px 16px;--s1:{t['s1']};--s2:{t['s2']};--s3:{t['s3']};}}"
           ".t{font-size:17px;font-weight:600;margin-bottom:8px;}"
           f".lg{{display:flex;flex-wrap:wrap;gap:6px 22px;font-size:14px;color:{t['text']};margin-bottom:14px;}}"
           ".lg i{display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px;border-radius:2px;}"
           ".ps{display:flex;gap:36px;} .pt{font-size:15px;font-weight:600;margin-bottom:8px;}"
           ".row{display:flex;align-items:center;margin-bottom:8px;} .n{width:118px;font-size:13.5px;}"
           ".bar{display:flex;gap:2px;} .seg{height:24px;border-radius:4px;font-size:12.5px;font-weight:600;"
           "display:flex;align-items:center;justify-content:center;}")
    return page(body, css)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with renderer(scale=2.0, viewport=(1400, 1200)) as render:
        (OUT / "hero.jpg").write_bytes(render(hero_html(), "#fig", type="jpeg", quality=82))
        (OUT / "conditions.jpg").write_bytes(render(conditions_html(), "#fig", type="jpeg", quality=82))
        for theme in THEMES:
            (OUT / f"results-{theme}.png").write_bytes(render(results_html(theme), "#fig"))
            (OUT / f"errors-{theme}.png").write_bytes(render(errors_html(theme), "#fig"))
    for p in sorted(OUT.iterdir()):
        print(f"{p.relative_to(ROOT).as_posix()}: {p.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
