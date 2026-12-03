import cv2
import numpy as np
from fastapi.testclient import TestClient

import api.app as appmod
from ambulink_ocr.extract import Field


class StubEngine:
    """Reads fields directly, so the test checks the API wiring without running any OCR."""
    name = "stub"
    reads_fields = True

    def available(self):
        return True, "stub"

    def extract_fields(self, image, lang):
        return {"company_name": Field("Ets Test SARL", 1.0, False, "model", raw_value="Ets Test SARL"),
                "matricule_fiscal": Field("1234567/K/A/M/000", 1.0, False, "model", True, raw_value="1234567/K/A/M/000"),
                "address": Field(None, 0.0, True, "none")}


def _png() -> bytes:
    ok, buf = cv2.imencode(".png", np.full((60, 80, 3), 255, np.uint8))
    return buf.tobytes()


def test_extract_returns_the_three_fields(monkeypatch):
    monkeypatch.setattr(appmod, "_engine", lambda name: StubEngine())
    client = TestClient(appmod.app)
    r = client.post("/extract?engine=paddle&lang=fr", files={"file": ("sheet.png", _png(), "image/png")})
    assert r.status_code == 200
    body = r.json()
    assert body["result"] == {"company_name": "Ets Test SARL", "matricule_fiscal": "1234567/K/A/M/000", "address": None}
    assert body["details"]["address"]["needs_review"] is True
    assert body["image"] == "sheet.png"


def test_empty_and_non_image_uploads_are_refused(monkeypatch):
    monkeypatch.setattr(appmod, "_engine", lambda name: StubEngine())
    client = TestClient(appmod.app)
    assert client.post("/extract?lang=fr", files={"file": ("a.png", b"", "image/png")}).status_code == 400
    assert client.post("/extract?lang=fr", files={"file": ("a.png", b"not an image", "image/png")}).status_code == 400
