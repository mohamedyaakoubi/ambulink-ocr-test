"""Where each wrong field went wrong: in the OCR reading, or in the extraction after it.

    python -m eval.error_split runs/<run> [runs/<run> ...] [--labels data/labels.jsonl]

For every field the run got wrong, the raw OCR lines kept in its predictions are searched for the true
value, compared with the same normalisation as the scores (text_norm.compare_key):

- extractor: the true value is in the lines word for word: the engine read it, the extractor took
  something else;
- assembly: every word of the true value was read, but not as one run (split across lines, in another
  order, other text in between): still a reading that was good enough, lost while putting it together;
- reader: some words of the true value are not in the lines, or are misread.

For the matricule, a line (or two neighbouring lines joined) that parses to the true matricule counts
as extractor; anything else is reader.

Only "reader" errors can be fixed by a better or fine-tuned OCR model; "extractor" and "assembly" errors
need a better extractor. So the reader share is the most that fine-tuning the OCR model could gain.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from ambulink_ocr.matricule import canonical_or_none
from ambulink_ocr.text_norm import compare_key

from .score import FIELDS

ROOT = Path(__file__).resolve().parents[1]
KINDS = ("right", "extractor", "assembly", "reader")


def _texts(lines: list[dict]) -> list[str]:
    out = []
    for line in lines:
        out.append(line.get("text", ""))
        if line.get("alt"):
            out.append(line["alt"])  # Arabic pages: the second reading with the Latin model
    return out


def classify(field: str, truth: str, correct: bool, lines: list[dict]) -> str:
    if correct:
        return "right"
    texts = _texts(lines)
    if field == "matricule_fiscal":
        candidates = texts + [a + " " + b for a, b in zip(texts, texts[1:])]
        return "extractor" if any(canonical_or_none(t) == truth for t in candidates) else "reader"
    want = compare_key(truth)
    read = " ".join(compare_key(t) for t in texts)
    if f" {want} " in f" {read} ":
        return "extractor"
    read_words = Counter(read.split())
    if not Counter(want.split()) - read_words:
        return "assembly"
    return "reader"


def split_run(run: Path, labels: dict) -> dict:
    """{(lang, field): Counter(kind)} for one run."""
    scores = {json.loads(l)["id"]: json.loads(l) for l in open(run / "scores.jsonl", encoding="utf-8")}
    table: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for line in open(run / "predictions.jsonl", encoding="utf-8"):
        pred = json.loads(line)
        label = labels[pred["id"]]
        for f in FIELDS:
            kind = classify(f, label["truth"][f], scores[pred["id"]][f]["correct"], pred.get("ocr_lines") or [])
            table[(label["lang"], f)][kind] += 1
    return table


def to_markdown(name: str, table: dict) -> str:
    rows = [f"### {name}", "",
            "| Language | Field | Right | Extractor | Assembly | Reader | Reader share of errors |",
            "|---|---|---|---|---|---|---|"]
    for lang in ("fr", "ar"):
        for f in FIELDS:
            c = table.get((lang, f), Counter())
            errors = c["extractor"] + c["assembly"] + c["reader"]
            share = f"{c['reader'] / errors:.0%}" if errors else "-"
            rows.append(f"| {lang} | {f} | {c['right']} | {c['extractor']} | {c['assembly']} | {c['reader']} | {share} |")
    return "\n".join(rows) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--labels", default="data/labels.jsonl")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    labels = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / args.labels, encoding="utf-8")}
    for run in args.runs:
        run = Path(run)
        engine = json.load(open(run / "manifest.json", encoding="utf-8"))["engine"]
        print(to_markdown(f"{engine} ({run.as_posix().rstrip('/')})", split_run(run, labels)))


if __name__ == "__main__":
    main()
