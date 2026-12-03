"""What a council of engines gives: per field, a value only when at least two engines agree.

    python -m eval.council RUN_DIR [RUN_DIR ...]

For every field it reports: each engine alone; the council (a value agreed by >= 2 engines, compared
with the comparison key; otherwise no value and the field goes to review); how often the agreed values
are right; the errors that still pass silently; and the "oracle" (at least one engine right), which is
the ceiling any way of choosing between these engines can reach.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from ambulink_ocr.text_norm import compare_key

from .score import FIELDS, field_correct

ROOT = Path(__file__).resolve().parents[1]


def key(field: str, value: str | None) -> str | None:
    if not value:
        return None
    return value.strip().upper() if field == "matricule_fiscal" else compare_key(value)


def main(run_dirs: list[str]) -> None:
    labels = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / "data" / "labels.jsonl", encoding="utf-8")}
    runs = {}
    for d in run_dirs:
        preds = {json.loads(l)["id"]: json.loads(l) for l in open(Path(d) / "predictions.jsonl", encoding="utf-8")}
        runs[Path(d).name.split("_", 1)[1]] = preds
    ids = sorted(set.intersection(*(set(p) for p in runs.values())))
    print(f"{len(ids)} images, engines: {', '.join(runs)}")
    for lang in ("all", "fr", "ar"):
        sel = [i for i in ids if lang == "all" or labels[i]["lang"] == lang]
        print(f"\n== {lang} ({len(sel)} images)")
        for f in FIELDS:
            alone = {e: sum(field_correct(f, runs[e][i]["result"][f], labels[i]["truth"][f]) for i in sel) for e in runs}
            agreed = right = oracle = 0
            for i in sel:
                truth = labels[i]["truth"][f]
                values = {e: runs[e][i]["result"][f] for e in runs}
                counts = Counter(key(f, v) for v in values.values() if key(f, v))
                top, n = counts.most_common(1)[0] if counts else (None, 0)
                if n >= 2:
                    agreed += 1
                    value = next(v for v in values.values() if key(f, v) == top)
                    right += field_correct(f, value, truth)
                oracle += any(field_correct(f, v, truth) for v in values.values())
            total = len(sel)
            alone_txt = ", ".join(f"{e} {c}/{total}" for e, c in alone.items())
            print(f"  {f}: alone [{alone_txt}] | council gives a value on {agreed}/{total}, right {right}/{agreed}"
                  f" | silent errors {agreed - right} | sent to review {total - agreed} | oracle {oracle}/{total}")


if __name__ == "__main__":
    main(sys.argv[1:])
