"""Import the phone photos of sheets shown on a PC screen into data/real_photos/, with their answers.

    python scripts/import_real_photos.py

Each photo shows one image of the generated set in the Windows photo viewer; the file name is visible
at the top of most photos and was read by eye. Photos without a visible name were identified by the
company name, the layout, and for "photo" images the desk colour around the sheet, all checked against
the dataset (French 10 and 15; Arabic 8, 17, 18, 30, 31, 34, 35, 40). Some photos were taken with the
screen brightness changed on purpose; some show the same image twice.
The answers are copied from that image's record in data/labels.jsonl, never from any OCR output.
The photos had no EXIF metadata (no location, no device), checked before import.
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = [ROOT / "PC Phone photography", ROOT / "PC Phone photography" / "AR phone"]
DST = ROOT / "data" / "real_photos"

# per folder: photo number (sorted file order) -> dataset image shown on the screen
SHOWN_FR = {1: "fr_009_photo", 2: "fr_009_scan", 3: "fr_008_scan", 4: "fr_009_clean", 5: "fr_008_clean",
         6: "fr_008_photo", 7: "fr_005_photo", 8: "fr_005_clean", 9: "fr_008_clean", 10: "fr_004_photo",
         11: "fr_004_clean", 12: "fr_004_scan", 13: "fr_003_scan", 14: "fr_004_clean", 15: "fr_003_clean",
         16: "fr_002_scan", 17: "fr_003_photo", 18: "fr_002_clean", 19: "fr_001_scan", 20: "fr_001_photo",
         21: "fr_002_photo", 22: "fr_001_clean", 23: "fr_000_scan", 24: "fr_000_photo", 25: "fr_001_photo",
         26: "fr_000_clean"}
SHOWN_AR = {1: "ar_014_scan", 2: "ar_000_photo", 3: "ar_000_scan", 4: "ar_000_clean", 5: "ar_001_photo",
            6: "ar_001_scan", 7: "ar_001_clean", 8: "ar_002_photo", 9: "ar_002_scan", 10: "ar_003_clean",
            11: "ar_002_scan", 12: "ar_002_clean", 13: "ar_004_clean", 14: "ar_003_scan", 15: "ar_004_photo",
            16: "ar_004_scan", 17: "ar_003_photo", 18: "ar_005_clean", 19: "ar_005_clean", 20: "ar_005_clean",
            21: "ar_005_clean", 22: "ar_005_scan", 23: "ar_006_photo", 24: "ar_006_clean", 25: "ar_006_scan",
            26: "ar_007_photo", 27: "ar_007_scan", 28: "ar_007_clean", 29: "ar_007_clean", 30: "ar_008_photo",
            31: "ar_008_photo", 32: "ar_008_scan", 33: "ar_009_clean", 34: "ar_008_clean", 35: "ar_009_photo",
            36: "ar_010_clean", 37: "ar_009_clean", 38: "ar_009_clean", 39: "ar_010_scan", 40: "ar_010_photo",
            41: "ar_011_photo", 42: "ar_010_clean"}

labels = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / "data" / "labels.jsonl", encoding="utf-8")}
DST.mkdir(parents=True, exist_ok=True)
n = 0
with open(DST / "labels.jsonl", "w", encoding="utf-8") as out:
    for folder, shown in zip(FOLDERS, (SHOWN_FR, SHOWN_AR)):
        files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg"))
        assert len(files) == len(shown), f"{folder}: expected {len(shown)} photos, found {len(files)}"
        for i, f in enumerate(files, 1):
            n += 1
            src = labels[shown[i]]
            name = f"real_{n:02d}_{shown[i]}.jpg"
            shutil.copyfile(f, DST / name)
            out.write(json.dumps({
                "id": f"real_{n:02d}", "split": "real", "lang": src["lang"], "condition": "screen_photo",
                "image": f"data/real_photos/{name}", "truth": src["truth"], "shows": shown[i],
                "shown_condition": src["condition"], "record": src["record"], "meta": src["meta"],
            }, ensure_ascii=False) + "\n")
print(f"imported {n} photos into {DST.relative_to(ROOT)}")
