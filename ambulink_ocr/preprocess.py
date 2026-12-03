"""Image clean-up before OCR, and a text-line finder that does not depend on any OCR engine.

- `flatten_page`: in a photo, find the sheet (the largest four-cornered shape) and warp it to a flat
  rectangle. If no sheet is found, the image is kept as it is.
- `normalise_scale`: resize so that text is about 32 pixels high, the size the recognisers like.
- `find_lines`: binarise, remove table borders, and join characters into line boxes. Columns stay
  apart because the joining distance follows the text height, and gaps between table cells are wider.
"""

from __future__ import annotations

import cv2
import numpy as np

TARGET_TEXT_HEIGHT = 32
A4_RATIO = 297 / 210  # every sheet here is A4; real documents mostly are too


def to_gray(img: np.ndarray) -> np.ndarray:
    return img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def flatten_page(img: np.ndarray) -> tuple[np.ndarray, bool]:
    """Return (image, True) with the sheet warped flat, or (image, False) if no sheet was found."""
    gray = to_gray(img)
    small_scale = 800 / max(gray.shape)
    small = cv2.resize(gray, None, fx=small_scale, fy=small_scale, interpolation=cv2.INTER_AREA)
    blur = cv2.GaussianBlur(small, (5, 5), 0)
    edges = cv2.Canny(blur, 40, 120)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8))
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    area_min = 0.25 * small.shape[0] * small.shape[1]
    for c in sorted(contours, key=cv2.contourArea, reverse=True)[:5]:
        if cv2.contourArea(c) < area_min:
            break
        quad = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(quad) != 4:
            continue
        pts = _order_corners(quad.reshape(4, 2).astype(np.float32) / small_scale)
        # Skip a "page" that is just the whole image border (a scan or a clean render).
        h, w = gray.shape
        if np.all(np.abs(pts - np.float32([[0, 0], [w, 0], [w, h], [0, h]])) < 0.02 * max(h, w)):
            return img, False
        width = int(max(np.linalg.norm(pts[1] - pts[0]), np.linalg.norm(pts[2] - pts[3])))
        height = int(max(np.linalg.norm(pts[3] - pts[0]), np.linalg.norm(pts[2] - pts[1])))
        ratio = max(width, height) / max(1, min(width, height))
        # 1.16 to 1.70: a real page seen at an angle measured down to 1.242 (fr_021_photo), and the white
        # column of a modern-design sheet, which must be rejected, measured 1.825 or more on dev photos.
        if not 1.16 <= ratio <= 1.70:
            # Not a whole sheet. On the modern design the dark side band merges with a dark desk, and the
            # "page" found was only the white column: the band, with the address, was cut away.
            return img, False
        dst = np.float32([[0, 0], [width, 0], [width, height], [0, height]])
        m = cv2.getPerspectiveTransform(pts, dst)
        return cv2.warpPerspective(img, m, (width, height), flags=cv2.INTER_CUBIC), True
    return img, False


def _order_corners(pts: np.ndarray) -> np.ndarray:
    """Top-left, top-right, bottom-right, bottom-left."""
    s, d = pts.sum(axis=1), np.diff(pts, axis=1).ravel()
    return np.float32([pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]])


def binarise(gray: np.ndarray) -> np.ndarray:
    """Black text on white. Adaptive, so uneven light in photos does not swallow the text."""
    block = max(15, (min(gray.shape) // 40) | 1)
    return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, block, 15)


def rules_mask(binary: np.ndarray) -> np.ndarray:
    """Long horizontal and vertical lines (table borders, underlines, dotted leaders), as a mask."""
    inv = 255 - binary
    length = max(30, binary.shape[1] // 25)
    horiz = cv2.morphologyEx(inv, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (length, 1)))
    vert = cv2.morphologyEx(inv, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, length)))
    return cv2.dilate(horiz | vert, np.ones((3, 3), np.uint8))


def remove_rules(binary: np.ndarray) -> np.ndarray:
    """Paint table borders and other long lines white."""
    return cv2.bitwise_or(binary, rules_mask(binary))


def text_height(binary: np.ndarray) -> float:
    """Typical height of character blobs. Specks (under 6 pixels high or tiny) are left out, because
    on damaged pages they outnumber the letters and pull the estimate down."""
    n, _, stats, _ = cv2.connectedComponentsWithStats(255 - binary, connectivity=8)
    hs = [stats[i, cv2.CC_STAT_HEIGHT] for i in range(1, n)
          if 6 <= stats[i, cv2.CC_STAT_HEIGHT] <= 200 and stats[i, cv2.CC_STAT_AREA] >= 25]
    return float(np.percentile(hs, 60)) if hs else float(TARGET_TEXT_HEIGHT)


def normalise_scale(img: np.ndarray) -> tuple[np.ndarray, float]:
    h = text_height(remove_rules(binarise(to_gray(img))))
    scale = float(np.clip(TARGET_TEXT_HEIGHT / h, 0.6, 3.0))
    if abs(scale - 1) < 0.1:
        return img, 1.0
    interp = cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA
    return cv2.resize(img, None, fx=scale, fy=scale, interpolation=interp), scale


def find_lines(img: np.ndarray) -> tuple[list[tuple[int, int, int, int]], np.ndarray]:
    """Line boxes (x0, y0, x1, y1), top to bottom, and the grey image (borders painted white) to cut
    them from. Grey, not black-and-white: in experiment E01b Tesseract read grey line cuts better."""
    gray = to_gray(img)
    binary = binarise(gray)
    rules = rules_mask(binary)
    clean = cv2.bitwise_or(binary, rules)
    h = text_height(clean)
    ink = 255 - clean
    # Drop specks before joining, so a row of specks cannot become a "line".
    n, labels, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    small = (stats[:, cv2.CC_STAT_AREA] < max(12, 0.04 * h * h)) | (stats[:, cv2.CC_STAT_HEIGHT] < 0.25 * h)
    small[0] = False
    ink[small[labels]] = 0
    join = cv2.getStructuringElement(cv2.MORPH_RECT, (max(3, int(1.2 * h)), max(1, int(0.25 * h))))
    blobs = cv2.dilate(ink, join)
    n, _, stats, _ = cv2.connectedComponentsWithStats(blobs, connectivity=8)
    boxes = []
    for i in range(1, n):
        x, y, w, bh, _ = stats[i]
        if bh < 0.5 * h or bh > 4 * h or w < 0.6 * h:
            continue  # blocks too small, or too tall to be one line
        if np.count_nonzero(ink[y:y + bh, x:x + w]) < 0.15 * h * h:
            continue  # too little ink to hold even one character
        boxes.append((int(x), int(y), int(x + w), int(y + bh)))
    boxes.sort(key=lambda b: (b[1], b[0]))
    gray_clean = gray.copy()
    gray_clean[rules > 0] = 255
    return boxes, gray_clean


def lighten_dark_backgrounds(img: np.ndarray, dark_below: int = 110, page_found: bool = True) -> tuple[np.ndarray, float]:
    """Invert the parts of the page whose background is dark (a coloured side band, a dark header),
    so light text on a dark ground becomes dark text on a light ground, which OCR engines expect.
    Returns the image and the share of the page that was inverted. Light pages are left unchanged.

    When the page was not found in a photo (`page_found=False`) and most of the image border is dark,
    that border is a desk: dark regions touching it are left alone. Inverting a desk turned one photo
    into a negative and PaddleOCR-VL read six lines of it (experiment E09)."""
    gray = to_gray(img)
    h, w = gray.shape
    scale = 400 / max(h, w)
    small = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    background = cv2.medianBlur(small, 31)  # text strokes vanish; the ground they sit on stays
    mask = (background < dark_below).astype(np.uint8)
    border = np.concatenate([mask[0], mask[-1], mask[:, 0], mask[:, -1]])
    has_desk = (not page_found) and border.mean() > 0.6
    # A desk darkens nearly the whole border of a photo; a sheet's side band darkens one side only.
    # A clean render or a scan has no desk: there the band touches the border and must still be inverted.
    if has_desk:
        n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        sh, sw = mask.shape
        for i in range(1, n):
            x, y, w2, h2, _ = stats[i]
            if x == 0 or y == 0 or x + w2 >= sw or y + h2 >= sh:
                mask[labels == i] = 0  # touches the border: the desk around the sheet
    share = float(mask.mean())
    if share < 0.01 or share > 0.6:
        return img, 0.0  # nothing dark enough, or a dark photo frame: leave the page as it is
    mask = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST).astype(bool)
    out = img.copy()
    out[mask] = 255 - out[mask]
    return out, share
