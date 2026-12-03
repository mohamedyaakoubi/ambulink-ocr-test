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
def renderer(scale: float = 2.0, viewport: tuple[int, int] = (794, 1123)):
    """Yield a function html -> image bytes of one element. One browser is reused for every call.

    The defaults render a sheet (A4 at 96 dpi, element #sheet, PNG); other figures pass their own
    viewport, selector and Playwright screenshot options (type, quality, omit_background)."""
    channel = os.environ.get("SHEET_BROWSER", "msedge")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=None if channel == "chromium" else channel)
        page = browser.new_page(viewport={"width": viewport[0], "height": viewport[1]}, device_scale_factor=scale)

        def render(html: str, selector: str = "#sheet", **shot) -> bytes:
            page.set_content(html, wait_until="load")
            page.evaluate("document.fonts.ready")
            return page.locator(selector).screenshot(**({"type": "png"} | shot))

        render.browser_version = f"{channel} {browser.version}"
        try:
            yield render
        finally:
            browser.close()


def render_to_file(html: str, out: Path, scale: float = 2.0) -> Path:
    with renderer(scale) as render:
        out.write_bytes(render(html))
    return out
