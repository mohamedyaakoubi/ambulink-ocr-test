"""E11: where the time goes, step by step, on CPU and on GPU.

Times each pipeline step on the same images: load, language detection, page flattening, dark-region
inversion, text-height scaling, OCR, field extraction. The model load (first call) is timed apart,
because a server loads a model once and then serves many pages.

    python experiments/e11_stage_timing.py --engine paddle [--device gpu] [--images ID ...]

Default images: one clean, one scan and one photo per language from the dev set. Run it on an idle
machine: another run on the CPU at the same time inflates every number.
"""
import argparse
import json
import os
import statistics
import sys
import time

sys.path.insert(0, ".")
DEFAULT = ["fr_003_clean", "fr_009_scan", "fr_007_photo", "ar_001_clean", "ar_008_scan", "ar_005_photo"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="paddle")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--images", nargs="*", default=DEFAULT)
    args = ap.parse_args()
    os.environ["AMBULINK_DEVICE"] = args.device

    from ambulink_ocr import preprocess
    from ambulink_ocr.engines import get_engine
    from ambulink_ocr.extract import extract
    from ambulink_ocr.pipeline import detect_language, load_image

    labels = {json.loads(l)["id"]: json.loads(l) for l in open("data/labels.jsonl", encoding="utf-8")}
    engine = get_engine(args.engine)
    print(engine.available()[1])

    # Model load: one call per language on the first image of that language, timed apart.
    loads = {}
    for lang in ("fr", "ar"):
        first = next(i for i in args.images if labels[i]["lang"] == lang)
        img = load_image(labels[first]["image"])
        t = time.perf_counter()
        engine.read(img, lang)
        loads[lang] = time.perf_counter() - t
    print("first call per language (model load + one page):", {k: round(v, 1) for k, v in loads.items()})

    steps = {k: [] for k in ("load", "language", "flatten", "invert", "scale", "ocr", "extract", "total")}
    for sid in args.images:
        lab = labels[sid]
        t0 = time.perf_counter()
        img = load_image(lab["image"]); t1 = time.perf_counter()
        flat, found = preprocess.flatten_page(img); t2 = time.perf_counter()
        lang, _ = detect_language(flat); t3 = time.perf_counter()
        flat, _ = preprocess.lighten_dark_backgrounds(flat, page_found=found); t4 = time.perf_counter()
        scaled = preprocess.normalise_scale(flat)[0] if getattr(engine, "scale_text", True) else flat
        t5 = time.perf_counter()
        page = engine.read(scaled, lang); t6 = time.perf_counter()
        extract(page); t7 = time.perf_counter()
        for k, v in zip(steps, (t1 - t0, t3 - t2, t2 - t1, t4 - t3, t5 - t4, t6 - t5, t7 - t6, t7 - t0)):
            steps[k].append(v)
        print(f"{sid:14} total {t7 - t0:6.2f}s  ocr {t6 - t5:6.2f}s  language {t3 - t2:5.2f}s")
    print("median seconds per step:", {k: round(statistics.median(v), 2) for k, v in steps.items()})


if __name__ == "__main__":
    main()
