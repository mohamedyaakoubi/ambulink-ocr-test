"""A small HTTP API around the pipeline (the topic names FastAPI).

    uvicorn api.app:app --port 8000
    curl -F "file=@samples/fiche_fr.png" "http://127.0.0.1:8000/extract?engine=paddle"

POST /extract  an image file (PNG or JPEG) -> the JSON the test asks for, with per-field confidence and
               needs_review, the detected language and the engine used.
GET  /health   the engines available on this machine.

Engines are loaded once and reused. An upload is written to a temporary folder for the pipeline and
deleted as soon as the request ends.
"""

from __future__ import annotations

import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile

from ambulink_ocr.engines import ENGINES, get_engine
from ambulink_ocr.pipeline import run

MAX_BYTES = 10 * 1024 * 1024
EngineName = Literal[ENGINES]  # the allowed values of ?engine=
app = FastAPI(title="AmbuLink OCR test", version="1.0")


@lru_cache(maxsize=None)
def _engine(name: str):
    engine = get_engine(name)
    ok, info = engine.available()
    if not ok:
        raise HTTPException(503, f"engine {name} unavailable: {info}")
    return engine


@app.get("/health")
def health() -> dict:
    status = {}
    for name in ENGINES:
        try:
            status[name] = get_engine(name).available()[1]
        except Exception as e:  # optional package missing
            status[name] = f"unavailable: {e}"
    return {"engines": status}


@app.post("/extract")
async def extract(file: UploadFile = File(...), engine: EngineName = Query("paddle"),
                  lang: str | None = Query(None, pattern="^(fr|ar)$")) -> dict:
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "image larger than 10 MB")
    if not data:
        raise HTTPException(400, "empty file")
    # The pipeline reads from a path; a temporary file that is deleted right after keeps it simple.
    suffix = Path(file.filename or "upload.png").suffix or ".png"
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / f"upload{suffix}"
        path.write_bytes(data)
        try:
            out = run(path, _engine(engine), lang)
        except ValueError as e:
            raise HTTPException(400, str(e))
    out["image"] = file.filename
    out.pop("ocr_lines", None)
    return out
