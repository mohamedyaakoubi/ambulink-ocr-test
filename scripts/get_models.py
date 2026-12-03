"""Download the Tesseract models used in this project and check their SHA-256 fingerprints.

    python scripts/get_models.py

Two sets, each from one public repository, at the commit pinned below:
- models/tessdata_std  <- github.com/tesseract-ocr/tessdata       (ara, eng, fra, osd)
- models/tessdata_best <- github.com/tesseract-ocr/tessdata_best  (ara, eng, fra) + osd from tessdata
A file whose fingerprint differs from the pinned one is refused, so every run uses the same models.
"""
from __future__ import annotations

import hashlib
import shutil
import ssl
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://github.com/tesseract-ocr/{repo}/raw/{ref}/{name}.traineddata"
PINNED: dict[str, dict[str, tuple[str, str, str]]] = {
    # set -> file -> (repository, commit, sha256); files downloaded and pinned on 2026-12-03
    "std": {
        "ara": ("tessdata", "ced78752cc61322fb554c280d13360b35b8684e4", "2005976778bbc14fc56a4ea8d43c6080847aeee72fcc2201488f240daca15c5b"),
        "eng": ("tessdata", "ced78752cc61322fb554c280d13360b35b8684e4", "daa0c97d651c19fba3b25e81317cd697e9908c8208090c94c3905381c23fc047"),
        "fra": ("tessdata", "ced78752cc61322fb554c280d13360b35b8684e4", "eac01c1d72540d6090facb7b2f42dd0a2ee8fc57c5be1b20548ae668e2761913"),
        "osd": ("tessdata", "ced78752cc61322fb554c280d13360b35b8684e4", "e19f2ae860792fdf372cf48d8ce70ae5da3c4052962fe22e9de1f680c374bb0e"),
    },
    "best": {
        "ara": ("tessdata_best", "e12c65a915945e4c28e237a9b52bc4a8f39a0cec", "ab9d157d8e38ca00e7e39c7d5363a5239e053f5b0dbdb3167dde9d8124335896"),
        "eng": ("tessdata_best", "e12c65a915945e4c28e237a9b52bc4a8f39a0cec", "8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba"),
        "fra": ("tessdata_best", "e12c65a915945e4c28e237a9b52bc4a8f39a0cec", "907743d98915c91a3906dfbf6e48b97598346698fe53aaa797e1a064ffcac913"),
        "osd": ("tessdata", "ced78752cc61322fb554c280d13360b35b8684e4", "e19f2ae860792fdf372cf48d8ce70ae5da3c4052962fe22e9de1f680c374bb0e"),
    },
}


def download(url: str, path: Path) -> None:
    # certifi's certificate bundle: on some Windows set-ups Python's default store cannot verify GitHub.
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ctx = ssl.create_default_context()
    with urllib.request.urlopen(url, context=ctx) as r, open(path, "wb") as out:
        shutil.copyfileobj(r, out)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ok = True
    for set_name, files in PINNED.items():
        folder = ROOT / "models" / f"tessdata_{set_name}"
        folder.mkdir(parents=True, exist_ok=True)
        for name, (repo, ref, digest) in files.items():
            path = folder / f"{name}.traineddata"
            if not path.exists() or sha256(path) != digest:
                url = BASE.format(repo=repo, ref=ref, name=name)
                print(f"downloading {url}")
                download(url, path)
            got = sha256(path)
            if got != digest:
                print(f"FINGERPRINT MISMATCH {path}: {got} != {digest}")
                ok = False
            else:
                print(f"ok {path.relative_to(ROOT)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
