"""E07 (2026-12-03 ~05:50): can PaddleOCR-VL 1.6 (0.9B document VLM, Apache 2.0) run on this laptop's
CPU, how long does a page take, and does it read our Arabic and French sheets?

Setup it needed beyond requirements.txt: `pip install "paddlex[ocr]==3.7.2"`, then
`pip install sentencepiece==0.2.0` (0.2.3 was built for protobuf 7 and PaddlePaddle 3.2 pins protobuf 6).
Run from the repo root:  python experiments/e07_paddleocr_vl_feasibility.py [image ...]
"""
import os
import sys
import time

os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
from paddleocr import PaddleOCRVL  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
images = sys.argv[1:] or ["samples/fiche_ar.png", "data/images/dev/fr_001_photo.jpg"]
t = time.perf_counter()
vl = PaddleOCRVL(device="cpu", use_doc_orientation_classify=False, use_doc_unwarping=False)
print(f"init {time.perf_counter() - t:.0f}s")
for img in images:
    t = time.perf_counter()
    res = vl.predict(img)
    dt = time.perf_counter() - t
    r = res[0]
    print(f"===== {img}  {dt:.0f}s")
    for block in r.get("parsing_res_list", []):
        print("  ", str(block)[:240].replace("\n", " | "))
