"""Build the README's result tables from run folders, so no number is typed by hand.

    python -m eval.report RUN_DIR [RUN_DIR ...] > results.md

For each run: the engine, then per field the share right "N of M" (normalised comparison on the raw
value), the strict exact-text share, the share with the legal-form list, all three right, the review
metrics and the time per image, by language and condition. Every table row links to its run folder.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ENGINE_NOTE = {
    "gemini": "cloud reference, not proposed",
    "paddle-vl": "PaddleOCR-VL 1.6, local, CPU",
    "paddle-vl-1.8": "PaddleOCR-VL-1.8, local GPU through llama.cpp",
    "routed": "PaddleOCR for French, PaddleOCR-VL-1.8 for Arabic",
}


def pct(x: float | None, n: int) -> str:
    if x is None:
        return ""
    return f"{round(x * n)}/{n} ({x:.0%})"


def engine_of(run: Path) -> str:
    m = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    return m["engine"]


def main(runs: list[str]) -> None:
    print("| Engine | Run | Images | Company name | Matricule | Address | All three | Name, strict text "
          "| Name with legal-form list | Wrong but not flagged | Seconds per image |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in map(Path, runs):
        s = json.loads((r / "summary.json").read_text(encoding="utf-8"))["all"]
        n = s["images"]
        e = engine_of(r)
        note = f" ({ENGINE_NOTE[e.split(':')[0]]})" if e.split(":")[0] in ENGINE_NOTE else ""
        print(f"| {e}{note} | [`{r.name}`](runs/{r.name}) | {n} | {pct(s['company_name'], n)} "
              f"| {pct(s['matricule_fiscal'], n)} | {pct(s['address'], n)} | {pct(s['all_three_correct'], n)} "
              f"| {pct(s['company_name_strict'], n)} | {pct(s['company_name_with_forms'], n)} "
              f"| {s['silent_errors']} of {3 * n} fields | {s['seconds_per_image']} |")
    for group in ("lang", "condition"):
        print(f"\n**By {'language' if group == 'lang' else 'condition'}** (all three fields right)\n")
        keys = None
        rows = []
        for r in map(Path, runs):
            g = json.loads((r / "summary.json").read_text(encoding="utf-8"))[group]
            keys = keys or list(g)
            rows.append((engine_of(r), g))
        print("| Engine | " + " | ".join(keys) + " |")
        print("|---|" + "---|" * len(keys))
        for e, g in rows:
            print(f"| {e} | " + " | ".join(pct(g[k]['all_three_correct'], g[k]['images']) for k in keys) + " |")


if __name__ == "__main__":
    main(sys.argv[1:])
