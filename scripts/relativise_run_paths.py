"""Rewrite absolute image paths in run predictions to repo-relative ones (data/...).

    python scripts/relativise_run_paths.py

Runs made before commit 75a2c22 stored the absolute path of each image, which put a local folder name
into published files. New runs store relative paths; this script fixes the old ones in place.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
changed_files = 0
for f in sorted((ROOT / "runs").glob("*/predictions.jsonl")):
    rows = [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
    changed = False
    for r in rows:
        img = r.get("image", "").replace(chr(92), "/")
        if "/data/" in img and not img.startswith("data/"):
            r["image"] = img[img.index("/data/") + 1:]
            changed = True
    if changed:
        f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        changed_files += 1
print(f"rewrote {changed_files} files")
