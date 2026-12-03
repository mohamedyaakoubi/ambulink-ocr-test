"""Run one engine on the dataset, score it, and record how the result was produced.

    python -m eval.run --engine tesseract-lines --split dev
    python -m eval.run --engine paddle --split test --limit 20

Writes runs/<run id>/:
    manifest.json      git commit (and whether the tree had uncommitted changes), the exact command,
                       Python and package versions, Tesseract version, SHA-256 of every model file and
                       of the dataset, the dataset seed, start and end time
    predictions.jsonl  one line per image: the JSON the pipeline returned
    scores.jsonl       one line per image: correct / CER / flagged per field
    summary.json       totals, and the same split by language, condition, layout and designs
    summary.md         the same, as tables

This follows "Ten Simple Rules for Reproducible Computational Research" (Sandve et al., 2013): every
number in the README points to a run folder, and the run folder says how to produce it again.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

from ambulink_ocr.engines import get_engine
from ambulink_ocr.pipeline import run as run_pipeline

from .score import FIELDS, score_row, summarise

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ["numpy", "opencv-contrib-python", "pytesseract", "playwright", "augraphy", "paddlepaddle", "paddlepaddle-gpu",
            "paddleocr", "paddlex", "openai", "liteparse", "google-genai"]
GROUPS = ["lang", "condition", "layout", "decor.stamp_overlaps_text", "decor.watermark", "decor.pattern",
          "matricule_ltr_isolated"]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception as e:  # git missing or not a repository
        return f"unavailable: {e}"


def _versions() -> dict:
    out = {"python": platform.python_version(), "platform": platform.platform()}
    for p in PACKAGES:
        try:
            out[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            out[p] = None
    try:
        import pytesseract
        out["tesseract"] = str(pytesseract.get_tesseract_version())
    except Exception:
        out["tesseract"] = None
    return out


def _manifest(args, labels_path: Path, rows: list[dict]) -> dict:
    images = {r["image"]: _sha256(ROOT / r["image"]) for r in rows}
    dataset_hash = hashlib.sha256(json.dumps(images, sort_keys=True).encode()).hexdigest()
    models = {p.relative_to(ROOT).as_posix(): _sha256(p) for p in sorted((ROOT / "models").rglob("*")) if p.is_file()}
    return {
        "command": " ".join([Path(sys.executable).name, "-m", "eval.run", *sys.argv[1:]]),
        "engine": args.engine, "split": args.split, "limit": args.limit, "where": args.where,
        "git_commit": _git("rev-parse", "HEAD"),
        "git_uncommitted_changes": bool(_git("status", "--porcelain")),
        "device": os.environ.get("AMBULINK_DEVICE", "cpu"),
        "versions": _versions(),
        "models_sha256": models,
        "labels_sha256": _sha256(labels_path),
        "dataset_sha256": dataset_hash,
        "dataset_seed": "see data/build_info.json",
        "images": len(rows),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--engine", required=True)
    ap.add_argument("--split", choices=["dev", "test", "all"], default="dev")
    ap.add_argument("--limit", type=int, help="first N images only (quick checks; not for reported numbers)")
    ap.add_argument("--labels", default="data/labels.jsonl")
    ap.add_argument("--where", action="append", default=[], metavar="KEY=VALUE",
                    help="keep images whose label or meta KEY equals VALUE, e.g. layout=modern (quick checks)")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    labels_path = ROOT / args.labels
    rows = [json.loads(l) for l in open(labels_path, encoding="utf-8")]
    rows = [r for r in rows if args.split == "all" or r["split"] == args.split]
    for cond in args.where:
        key, value = cond.split("=", 1)
        rows = [r for r in rows if str(r.get(key, r["meta"].get(key))) == value]
    if args.limit:
        rows = rows[:args.limit]
    engine = get_engine(args.engine)
    ok, info = engine.available()
    if not ok:
        sys.exit(f"engine {args.engine} unavailable: {info}")

    run_id = (datetime.now().strftime("%Y%m%d-%H%M%S") + f"_{args.engine}_{args.split}"
              + "".join(f"_{c.replace('=', '-')}" for c in args.where) + (f"_n{args.limit}" if args.limit else ""))
    out = ROOT / "runs" / run_id
    out.mkdir(parents=True)
    manifest = _manifest(args, labels_path, rows)
    manifest.update({"run_id": run_id, "engine_info": info, "started": datetime.now(timezone.utc).isoformat()})

    scored = []
    with open(out / "predictions.jsonl", "w", encoding="utf-8") as fp, open(out / "scores.jsonl", "w", encoding="utf-8") as fs:
        for i, label in enumerate(rows, 1):
            try:
                pred = run_pipeline(ROOT / label["image"], engine)
            except Exception as e:  # one bad image must not stop the run; it is scored as all wrong
                pred = {"image": label["image"], "engine": args.engine, "error": repr(e), "lang_detected": None,
                        "result": {f: None for f in FIELDS},
                        "details": {f: {"needs_review": True, "source": "error"} for f in FIELDS}, "seconds": 0}
            pred["id"] = label["id"]
            pred["image"] = label["image"]  # repo-relative: no local folder names in published runs
            sc = score_row(pred, label)
            fp.write(json.dumps(pred, ensure_ascii=False) + "\n")
            fs.write(json.dumps({"id": label["id"], **sc}, ensure_ascii=False) + "\n")
            scored.append((label, pred, sc))
            marks = "".join("+" if sc[f]["correct"] else "-" for f in FIELDS)
            print(f"[{i}/{len(rows)}] {label['id']:22} {marks} {pred.get('seconds', 0):5.1f}s", flush=True)

    summary = {"all": summarise(scored)["all"]}
    for g in GROUPS:
        summary[g] = summarise(scored, by=g)
    manifest["finished"] = datetime.now(timezone.utc).isoformat()
    if hasattr(engine, "usage"):
        manifest["usage"] = engine.usage  # API calls and tokens (cost of the run)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "summary.md").write_text(to_markdown(run_id, summary), encoding="utf-8")
    print(to_markdown(run_id, summary))


def to_markdown(run_id: str, summary: dict) -> str:
    cols = ["images", "company_name", "matricule_fiscal", "address", "all_three_correct",
            "company_name_strict", "address_strict", "company_name_with_forms",
            "caught", "review_load", "silent_errors", "seconds_per_image"]
    lines = [f"# Run {run_id}", ""]
    for group, table in summary.items():
        if group == "all":
            table = {"all": table}
        lines += [f"## By {group}", "", "| " + " | ".join(["group"] + cols) + " |",
                  "|" + "---|" * (len(cols) + 1)]
        for k, v in table.items():
            cells = [_fmt(v.get(c)) for c in cols]
            lines.append("| " + " | ".join([k] + cells) + " |")
        lines.append("")
    return "\n".join(lines)


def _fmt(x) -> str:
    if isinstance(x, float):
        return f"{x:.1%}" if x <= 1 else f"{x:.2f}"
    return "" if x is None else str(x)


if __name__ == "__main__":
    main()
