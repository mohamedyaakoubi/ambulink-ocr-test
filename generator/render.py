"""Render sheet HTML to PNG with a real browser engine.

A browser shapes Arabic letters and orders right-to-left text correctly; Pillow alone needs an extra
shaping library on Windows. Playwright drives the Edge browser already installed on Windows
(channel "msedge"), so no browser download is needed. Set SHEET_BROWSER=chromium to use
Playwright's own Chromium instead (after `playwright install chromium`).
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import sync_playwright


@contextmanager
def renderer(scale: float = 2.0):
    """Yield a function html -> PNG bytes. One browser is reused for every sheet."""
    channel = os.environ.get("SHEET_BROWSER", "msedge")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=None if channel == "chromium" else channel)
        page = browser.new_page(viewport={"width": 794, "height": 1123}, device_scale_factor=scale)

        def render(html: str) -> bytes:
            page.set_content(html, wait_until="load")
            page.evaluate("document.fonts.ready")
            return page.locator("#sheet").screenshot(type="png")

        render.browser_version = f"{channel} {browser.version}"
        try:
            yield render
        finally:
            browser.close()


def render_to_file(html: str, out: Path, scale: float = 2.0) -> Path:
    with renderer(scale) as render:
        out.write_bytes(render(html))
    return out
