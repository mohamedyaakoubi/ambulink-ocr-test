"""Re-run the extractor on the OCR lines a run saved, score it, and list every field that changed.

    python -m eval.replay runs/<run> [runs/<run> ...] [--show]

Every prediction keeps the raw OCR lines (`ocr_lines`), so a change to the extractor can be measured on
every engine's dev run in seconds, without running OCR again. Fields that become right and fields that
become wrong are both listed: a fix is kept only if it breaks nothing (the method of experiment E10).
Runs without OCR lines (Gemini reads the fields itself) are skipped.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ambulink_ocr.engines.base import Line, OcrPage
from ambulink_ocr.extract import extract, to_json

from .score import FIELDS, score_row

ROOT = Path(__file__).resolve().parents[1]


def replay_prediction(pred: dict) -> dict:
    """The prediction with `result` and `details` recomputed from its saved OCR lines."""
    lines = [Line(x["text"], x["conf"], tuple(x["box"]), x.get("alt", "")) for x in pred["ocr_lines"]]
    page = OcrPage(lines, pred.get("engine", ""), pred["lang_detected"])
    return {**pred, **to_json(extract(page))}


def replay_run(run: Path, labels: dict) -> tuple[dict, list]:
    """(totals before/after per field, list of changes (id, field, before, after, value))."""
    old = {json.loads(l)["id"]: json.loads(l) for l in open(run / "scores.jsonl", encoding="utf-8")}
    totals = {f: [0, 0] for f in (*FIELDS, "all_three")}
    changes = []
    for line in open(run / "predictions.jsonl", encoding="utf-8"):
        pred = json.loads(line)
        if not pred.get("ocr_lines") or pred.get("error"):
            continue
        new_pred = replay_prediction(pred)
        new = score_row(new_pred, labels[pred["id"]])
        for f in FIELDS:
            before, after = old[pred["id"]][f]["correct"], new[f]["correct"]
            totals[f][0] += before
            totals[f][1] += after
            if before != after:
                changes.append((pred["id"], f, before, after, new_pred["result"].get(f)))
        totals["all_three"][0] += all(old[pred["id"]][f]["correct"] for f in FIELDS)
        totals["all_three"][1] += all(new[f]["correct"] for f in FIELDS)
    return totals, changes


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--labels", default="data/labels.jsonl")
    ap.add_argument("--show", action="store_true", help="print every changed field")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    labels = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / args.labels, encoding="utf-8")}
    for run in map(Path, args.runs):
        if not (run / "predictions.jsonl").exists():
            continue
        totals, changes = replay_run(run, labels)
        gained = sum(1 for c in changes if c[3])
        lost = len(changes) - gained
        print(f"{run.name}: " + ", ".join(f"{f} {a}->{b}" for f, (a, b) in totals.items())
              + f" | fields gained {gained}, lost {lost}")
        if args.show:
            for sid, f, before, after, value in changes:
                print(f"   {'+' if after else '-'} {sid:16} {f:17} {value!r}")


if __name__ == "__main__":
    main()
