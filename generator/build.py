"""Build the showcase sheets and the measured dataset.

    python -m generator.build                 # default: 60 companies per language, seed 2026
    python -m generator.build --companies 10  # a quick small set

Output:
    samples/fiche_fr.png, samples/fiche_ar.png    the two sheets the test asks for
    data/images/<split>/<id>.jpg                  one image per company, language and condition
    data/labels.jsonl                             one line per image: the answers and how it was made

Split: the first 60% of companies form the "dev" set (looked at while improving the extractor), the
rest form the "test" set, scored only at the end, so the reported accuracy is not tuned to it.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import cv2
import numpy as np

from .degrade import CONDITIONS, degrade, encode_jpeg
from .fake_data import make_record
from .layouts import render_html
from .render import renderer

ROOT = Path(__file__).resolve().parents[1]


def _decode(png: bytes) -> np.ndarray:
    return cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)


def build_samples(render, seed: int) -> list[dict]:
    out_dir = ROOT / "samples"
    out_dir.mkdir(exist_ok=True)
    rows = []
    for lang in ("fr", "ar"):
        rng = random.Random(f"{seed}-showcase-{lang}")
        rec = make_record(rng, lang)
        html, meta = render_html(rec, rng, layout="form")
        path = out_dir / f"fiche_{lang}.png"
        path.write_bytes(render(html))
        rows.append({"id": f"fiche_{lang}", "image": path.relative_to(ROOT).as_posix(), "lang": lang,
                     "condition": "clean", "truth": rec.truth(), "record": rec.to_dict(), "meta": meta})
    (out_dir / "truth.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return rows


def build_dataset(render, companies: int, seed: int) -> int:
    data = ROOT / "data"
    n_dev = int(round(companies * 0.6))
    count = 0
    with open(data / "labels.jsonl", "w", encoding="utf-8") as labels:
        for lang in ("fr", "ar"):
            for i in range(companies):
                split = "dev" if i < n_dev else "test"
                rng = random.Random(f"{seed}-{lang}-{i}")
                rec = make_record(rng, lang)
                html, meta = render_html(rec, rng)
                clean = _decode(render(html))
                for cond in CONDITIONS:
                    np_rng = np.random.default_rng([seed, i, CONDITIONS.index(cond), lang == "ar"])
                    img = degrade(clean, cond, np_rng)
                    sid = f"{lang}_{i:03d}_{cond}"
                    path = data / "images" / split / f"{sid}.jpg"
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(encode_jpeg(img, cond))
                    labels.write(json.dumps({
                        "id": sid, "split": split, "lang": lang, "condition": cond,
                        "image": path.relative_to(ROOT).as_posix(), "truth": rec.truth(),
                        "record": rec.to_dict(), "meta": meta,
                    }, ensure_ascii=False) + "\n")
                    count += 1
    return count


def _git_commit() -> str:
    import subprocess
    try:
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                             check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        return sha + (" (with uncommitted changes)" if dirty else "")
    except Exception:
        return "unknown"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--companies", type=int, default=60, help="companies per language")
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    (ROOT / "data").mkdir(exist_ok=True)
    with renderer() as render:
        build_samples(render, args.seed)
        n = build_dataset(render, args.companies, args.seed)
        browser = render.browser_version
    info = {"seed": args.seed, "companies_per_language": args.companies, "images": n,
            "dev_share": 0.6, "git_commit": _git_commit(), "browser": browser,
            "command": f"python -m generator.build --companies {args.companies} --seed {args.seed}"}
    (ROOT / "data" / "build_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(f"samples: samples/fiche_fr.png, samples/fiche_ar.png; dataset: {n} images in data/")


if __name__ == "__main__":
    main()
