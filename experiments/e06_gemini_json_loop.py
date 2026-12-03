"""E06 (2026-12-03 05:45): why Gemini returns 504 on fr_021_clean, and what avoids it.

The company name on that sheet contains "Santé". With a strict JSON schema the model began writing the
accent as an escape and repeated "0" without end until the server deadline (504 DEADLINE_EXCEEDED on
4 of 4 attempts with a 60 s limit; with a 1,024-token cap it stopped at MAX_TOKENS after 9 s).

This script asks the same image three ways and prints the finish reason and the start of the answer.
Run from the repo root (needs the .env for Vertex AI):  python experiments/e06_gemini_json_loop.py
"""
import os
import sys
import time

import cv2
from dotenv import load_dotenv
from google import genai
from google.genai import types

sys.path.insert(0, ".")
from ambulink_ocr.engines.gemini import PROMPT, SCHEMA  # noqa: E402

load_dotenv(".env")
sys.stdout.reconfigure(encoding="utf-8")
client = genai.Client(vertexai=True, project=os.environ["GCP_PROJECT"], location=os.environ["GCP_LOCATION"],
                      http_options=types.HttpOptions(timeout=120_000))
ok, jpg = cv2.imencode(".jpg", cv2.imread("data/images/dev/fr_021_clean.jpg"), [cv2.IMWRITE_JPEG_QUALITY, 92])
image = types.Part.from_bytes(data=jpg.tobytes(), mime_type="image/jpeg")
KEYS = "company_name, matricule_fiscal, address, company_name_unsure, matricule_fiscal_unsure, address_unsure"
NO_ESCAPES = ("\nAnswer with one JSON object with the keys " + KEYS + ". Write accented and Arabic letters as "
              "themselves, never as backslash-u escapes.")

variants = {
    "strict schema": dict(response_json_schema=SCHEMA, prompt=PROMPT),
    "json, no schema": dict(prompt=PROMPT + NO_ESCAPES),
    "strict schema + no-escape rule": dict(response_json_schema=SCHEMA, prompt=PROMPT + NO_ESCAPES),
}
for name, v in variants.items():
    prompt = v.pop("prompt")
    cfg = types.GenerateContentConfig(
        temperature=0, seed=2026, response_mime_type="application/json", max_output_tokens=1024,
        thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.LOW),
        media_resolution=types.MediaResolution.MEDIA_RESOLUTION_HIGH, **v)
    t = time.perf_counter()
    try:
        r = client.models.generate_content(model="gemini-3.8-flash", contents=[image, prompt], config=cfg)
        print(f"{name}: {time.perf_counter() - t:.0f}s finish={r.candidates[0].finish_reason} "
              f"tokens={r.usage_metadata.candidates_token_count}\n   {(r.text or '')[:220]}")
    except Exception as e:
        print(f"{name}: {time.perf_counter() - t:.0f}s FAILED {e!r}"[:300])
