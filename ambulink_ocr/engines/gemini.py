"""Gemini on Vertex AI: reads the three fields straight from the image, as JSON.

Used as the accuracy ceiling (decision record 0006). It sends the image to Google's servers; for real
company or health documents that is a data-protection decision, not a technical one.

Configuration comes from the environment (a local, git-ignored .env): GCP_PROJECT, GCP_LOCATION,
GOOGLE_APPLICATION_CREDENTIALS, and GEMINI_MODEL (default gemini-3.8-flash; the models a project can
use are listed by `client.models.list()`, checked on 2026-12-03).

The model is asked for the text exactly as printed; no rewriting is applied to its answer except the
matricule, which goes through the same format reader as every other engine. needs_review is set when
the matricule fails the format check, when a field is empty, or when the model itself marks a field as
unsure; model-reported certainty is weak evidence, which the review metrics measure.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import cv2

from .. import matricule as mf
from ..extract import Field
from ..text_norm import clean

ROOT = Path(__file__).resolve().parents[2]
REQUEST_TIMEOUT_MS = 60_000

PROMPT = """You read one company information sheet (French or Arabic, possibly a photo or a scan).
Return the company's legal name, its "matricule fiscal" (Tunisian tax number, like 1234567/A/B/M/000),
and the head-office address.

Rules:
- Copy each value exactly as printed on the sheet, in its own language and script. Do not translate,
  correct, complete or reformat anything.
- The address is the full head-office address, all its lines joined with a comma.
- If a value is not on the sheet or cannot be read, return null for it.
- For each field, set "<field>_unsure" to true if any character was hard to read.
- Write accented and Arabic letters as themselves, never as backslash-u escapes.
"""
# The last rule and MAX_OUTPUT_TOKENS come from experiment E06: in strict JSON mode the model wrote the
# "é" of "Santé" as an escape and then repeated "0" without end, until the server's deadline (504).
MAX_OUTPUT_TOKENS = 1024

SCHEMA = {
    "type": "object",
    "properties": {
        "company_name": {"type": ["string", "null"]},
        "matricule_fiscal": {"type": ["string", "null"]},
        "address": {"type": ["string", "null"]},
        "company_name_unsure": {"type": "boolean"},
        "matricule_fiscal_unsure": {"type": "boolean"},
        "address_unsure": {"type": "boolean"},
    },
    "required": ["company_name", "matricule_fiscal", "address",
                 "company_name_unsure", "matricule_fiscal_unsure", "address_unsure"],
}


class GeminiEngine:
    reads_fields = True

    def __init__(self, model: str | None = None):
        try:
            from dotenv import load_dotenv
            load_dotenv(ROOT / ".env")
        except ImportError:
            pass
        self.model = model or os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
        self.name = f"gemini:{self.model}"
        self._client = None
        # Every failed attempt is kept (status code, error type, wait), so a run manifest shows whether
        # Vertex rate-limited us (429) or a request stalled, instead of leaving it to guesswork.
        self.usage = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "failed_attempts": []}

    def available(self) -> tuple[bool, str]:
        missing = [k for k in ("GCP_PROJECT", "GCP_LOCATION", "GOOGLE_APPLICATION_CREDENTIALS") if not os.environ.get(k)]
        if missing:
            return False, f"missing environment values: {missing} (see .env.example)"
        try:
            from importlib import metadata
            return True, f"google-genai {metadata.version('google-genai')}, model {self.model} on Vertex AI"
        except Exception as e:
            return False, f"google-genai not installed: {e}"

    def _get(self):
        if self._client is None:
            from google import genai
            from google.genai import types
            # A time limit per request: without one, a stalled request waited forever and froze a
            # whole evaluation run at image 64. A timed-out request is retried like other errors.
            self._client = genai.Client(vertexai=True, project=os.environ["GCP_PROJECT"],
                                        location=os.environ["GCP_LOCATION"],
                                        http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS))
        return self._client

    def extract_fields(self, image, lang: str) -> dict[str, Field]:
        from google.genai import types
        ok, jpg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if not ok:
            raise RuntimeError("JPEG encoding failed")
        config = types.GenerateContentConfig(
            temperature=0, seed=2026, response_mime_type="application/json", response_json_schema=SCHEMA,
            max_output_tokens=MAX_OUTPUT_TOKENS,
            thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.LOW),
            media_resolution=types.MediaResolution.MEDIA_RESOLUTION_HIGH,
        )
        last_error = None
        for attempt in range(4):  # transient errors (429, 5xx) are retried with a growing wait
            try:
                resp = self._get().models.generate_content(
                    model=self.model,
                    contents=[types.Part.from_bytes(data=jpg.tobytes(), mime_type="image/jpeg"), PROMPT],
                    config=config)
                break
            except Exception as e:
                last_error = e
                wait = 2 * (attempt + 1) ** 2
                self.usage["failed_attempts"].append({
                    "attempt": attempt + 1, "status": getattr(e, "code", None) or getattr(e, "status_code", None),
                    "error": type(e).__name__, "message": str(e)[:160], "wait_s": wait})
                time.sleep(wait)
        else:
            raise RuntimeError(f"Gemini failed after retries: {last_error!r}")
        meta = getattr(resp, "usage_metadata", None)
        self.usage["calls"] += 1
        if meta:
            self.usage["input_tokens"] += meta.prompt_token_count or 0
            self.usage["output_tokens"] += (meta.candidates_token_count or 0) + (getattr(meta, "thoughts_token_count", 0) or 0)
        finish = str(resp.candidates[0].finish_reason) if resp.candidates else "none"
        if "MAX_TOKENS" in finish:
            # A runaway answer cut off by the cap is a failure, never a value: every field goes to review.
            self.usage["failed_attempts"].append({"attempt": 0, "status": None, "error": "MaxTokens",
                                                  "message": (resp.text or "")[:120], "wait_s": 0})
            return {f: Field(None, 0.0, True, "model-cut-off") for f in ("company_name", "matricule_fiscal", "address")}
        data = json.loads(resp.text)
        out = {}
        for f in ("company_name", "matricule_fiscal", "address"):
            raw = data.get(f)
            raw = clean(raw) if isinstance(raw, str) and raw.strip() else None
            unsure = bool(data.get(f + "_unsure"))
            if f == "matricule_fiscal":
                m = mf.parse(raw) if raw else None
                value = m.canonical() if m else raw
                out[f] = Field(value, 0.0 if (unsure or not m) else 1.0, unsure or not m, "model", bool(m), raw_value=raw)
            else:
                out[f] = Field(raw, 0.0 if (unsure or raw is None) else 1.0, unsure or raw is None, "model", raw_value=raw)
        return out
