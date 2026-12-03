"""E08 (2026-12-03 ~06:45): how long does PaddleOCR-VL take on a small crop of one field, and is the
reading right? If a crop takes seconds, PaddleOCR-VL can re-read only the fields the review check
flags (a cascade), instead of whole pages (250-570 s each in E07).

Crops are cut around the value lines PaddleOCR found for each field in a finished dev run, using the
raw OCR lines kept in its predictions. Layout detection is turned off, so the VLM reads the crop as one
block of text.
Run from the repo root:  python experiments/e08_vl_on_field_crops.py RUN_FOLDER ID [ID ...]
"""
import json
import os
import sys
import time
from pathlib import Path

import cv2
import numpy as np

os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
sys.path.insert(0, ".")
from ambulink_ocr import preprocess  # noqa: E402
from ambulink_ocr.pipeline import load_image  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
run = Path(sys.argv[1])
ids = sys.argv[2:]
labels = {json.loads(l)["id"]: json.loads(l) for l in open("data/labels.jsonl", encoding="utf-8")}
preds = {json.loads(l)["id"]: json.loads(l) for l in open(run / "predictions.jsonl", encoding="utf-8")}

from paddleocr import PaddleOCRVL  # noqa: E402

t = time.perf_counter()
vl = PaddleOCRVL(device="cpu", use_doc_orientation_classify=False, use_doc_unwarping=False,
                 use_layout_detection=False)
print(f"init {time.perf_counter() - t:.0f}s")

for sid in ids:
    lab, pred = labels[sid], preds[sid]
    img = load_image(lab["image"])
    flat, _ = preprocess.flatten_page(img)  # the engine read this page (PaddleOCR does not rescale)
    for field in ("company_name", "address"):
        truth = lab["truth"][field]
        got = pred["result"][field]
        # Crop: the OCR lines whose text overlaps the predicted value (or the whole label row), with margin.
        boxes = [l["box"] for l in pred["ocr_lines"] if got and l["text"].strip() and l["text"].strip()[:6] in got]
        if not boxes:
            print(f"{sid} {field}: no line to crop (prediction {got!r})")
            continue
        x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
        x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
        pad = int(0.6 * (y1 - y0) / max(1, len(boxes))) + 10
        h, w = flat.shape[:2]
        crop = flat[max(0, y0 - pad):min(h, y1 + pad), max(0, x0 - 3 * pad):min(w, x1 + 3 * pad)]
        path = Path(os.environ.get("TEMP", ".")) / f"e08_{sid}_{field}.png"
        cv2.imwrite(str(path), crop)
        t = time.perf_counter()
        res = vl.predict(str(path))
        dt = time.perf_counter() - t
        text = " ".join(b.get("block_content", "") if isinstance(b, dict) else str(getattr(b, "content", b))
                        for b in res[0].get("parsing_res_list", []))
        print(f"{sid} {field}: {dt:.0f}s crop {crop.shape[1]}x{crop.shape[0]}\n   truth: {truth}\n   paddle: {got}\n   vl:     {text[:160]}")
