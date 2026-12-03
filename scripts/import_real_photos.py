"""Import the phone photos of sheets shown on a PC screen into data/real_photos/, with their answers.

    python scripts/import_real_photos.py

Each photo shows one image of the generated set in the Windows photo viewer; the file name is visible
at the top of most photos and was read by eye (photos 10 and 15 by content and background colour).
The answers are copied from that image's record in data/labels.jsonl, never from any OCR output.
The photos had no EXIF metadata (no location, no device), checked before import.
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "PC Phone photography"
DST = ROOT / "data" / "real_photos"

# photo number (sorted file order) -> dataset image shown on the screen
SHOWN = {1: "fr_009_photo", 2: "fr_009_scan", 3: "fr_008_scan", 4: "fr_009_clean", 5: "fr_008_clean",
         6: "fr_008_photo", 7: "fr_005_photo", 8: "fr_005_clean", 9: "fr_008_clean", 10: "fr_004_photo",
         11: "fr_004_clean", 12: "fr_004_scan", 13: "fr_003_scan", 14: "fr_004_clean", 15: "fr_003_clean",
         16: "fr_002_scan", 17: "fr_003_photo", 18: "fr_002_clean", 19: "fr_001_scan", 20: "fr_001_photo",
         21: "fr_002_photo", 22: "fr_001_clean", 23: "fr_000_scan", 24: "fr_000_photo", 25: "fr_001_photo",
         26: "fr_000_clean"}

labels = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / "data" / "labels.jsonl", encoding="utf-8")}
files = sorted(p for p in SRC.iterdir() if p.suffix.lower() in (".jpg", ".jpeg"))
assert len(files) == len(SHOWN), f"expected {len(SHOWN)} photos, found {len(files)}"
DST.mkdir(parents=True, exist_ok=True)
with open(DST / "labels.jsonl", "w", encoding="utf-8") as out:
    for i, f in enumerate(files, 1):
        src = labels[SHOWN[i]]
        name = f"real_{i:02d}_{SHOWN[i]}.jpg"
        shutil.copyfile(f, DST / name)
        out.write(json.dumps({
            "id": f"real_{i:02d}", "split": "real", "lang": src["lang"], "condition": "screen_photo",
            "image": f"data/real_photos/{name}", "truth": src["truth"], "shows": SHOWN[i],
            "shown_condition": src["condition"], "record": src["record"], "meta": src["meta"],
        }, ensure_ascii=False) + "\n")
print(f"imported {len(files)} photos into {DST.relative_to(ROOT)}")
