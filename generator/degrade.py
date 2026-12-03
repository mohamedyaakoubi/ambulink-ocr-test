"""Turn a clean sheet image into a scan-like or phone-photo-like image.

Three conditions:
- clean:  the rendered page, saved as JPEG (quality 92).
- scan:   paper and ink damage from Augraphy (ink bleed, faded ink lines, paper texture and tint,
          photocopier specks, drum lines, a fold), then grey, a small tilt, light blur and noise,
          lower resolution, JPEG 80.
- photo:  Augraphy paper damage, a fold and a cast shadow, then the page on a desk seen at an angle
          (perspective), uneven light, colour cast, blur, noise, a phone-like resolution, JPEG 65.

Augraphy (https://github.com/sparkfish/augraphy, ICDAR 2023) is a library made to imitate the damage of
printing, scanning and photocopying. Its default pipeline is far too strong for this test (the first
try gave a page no person could read), so only mild settings are used: every damaged sheet must stay
readable by a person, otherwise the score would measure noise, not reading.

Every step takes its random values from a seed, so the same seed gives the same image.
"""

from __future__ import annotations

import augraphy as ag
import cv2
import numpy as np

CONDITIONS = ("clean", "scan", "photo")


def degrade(img: np.ndarray, condition: str, rng: np.random.Generator) -> np.ndarray:
    if condition == "clean":
        return img
    if condition == "scan":
        return _scan(_paper(img, condition, rng), rng)
    if condition == "photo":
        return _photo(_paper(img, condition, rng), rng)
    raise ValueError(f"unknown condition {condition!r}")


def _scan_pipeline(seed: int) -> ag.AugraphyPipeline:
    return ag.AugraphyPipeline(
        ink_phase=[
            ag.InkBleed(intensity_range=(0.1, 0.3), kernel_size=(3, 3), severity=(0.1, 0.2), p=0.4),
            ag.LowInkPeriodicLines(count_range=(1, 3), period_range=(30, 60), noise_probability=0.05, p=0.3),
        ],
        paper_phase=[
            ag.ColorPaper(hue_range=(20, 40), saturation_range=(5, 20), p=0.3),
            ag.NoiseTexturize(sigma_range=(2, 5), turbulence_range=(2, 4), p=0.4),
            ag.BrightnessTexturize(texturize_range=(0.9, 0.99), deviation=0.03, p=0.3),
        ],
        post_phase=[
            ag.DirtyDrum(line_width_range=(1, 2), line_concentration=0.05, noise_intensity=0.2, p=0.25),
            ag.BadPhotoCopy(noise_iteration=(1, 1), noise_size=(1, 2), noise_sparsity=(0.6, 0.9),
                            noise_concentration=(0.05, 0.15), p=0.25),
            ag.Folding(fold_count=1, gradient_width=(0.1, 0.15), gradient_height=(0.005, 0.01), p=0.2),
            ag.SubtleNoise(subtle_range=6, p=0.5),
        ],
        random_seed=seed,
    )


def _photo_pipeline(seed: int) -> ag.AugraphyPipeline:
    return ag.AugraphyPipeline(
        ink_phase=[ag.InkBleed(intensity_range=(0.1, 0.25), kernel_size=(3, 3), severity=(0.1, 0.2), p=0.3)],
        paper_phase=[
            ag.ColorPaper(hue_range=(20, 40), saturation_range=(5, 25), p=0.4),
            ag.NoiseTexturize(sigma_range=(2, 5), turbulence_range=(2, 4), p=0.3),
        ],
        post_phase=[
            ag.Folding(fold_count=1, gradient_width=(0.1, 0.2), gradient_height=(0.005, 0.015), p=0.3),
            ag.ShadowCast(shadow_opacity_range=(0.15, 0.4), shadow_blur_kernel_range=(101, 201), p=0.5),
            ag.SubtleNoise(subtle_range=6, p=0.5),
        ],
        random_seed=seed,
    )


def _paper(img: np.ndarray, condition: str, rng: np.random.Generator) -> np.ndarray:
    seed = int(rng.integers(0, 2**31 - 1))
    pipeline = _scan_pipeline(seed) if condition == "scan" else _photo_pipeline(seed)
    out = pipeline(img)
    return cv2.cvtColor(out, cv2.COLOR_GRAY2BGR) if out.ndim == 2 else out


def encode_jpeg(img: np.ndarray, condition: str) -> bytes:
    quality = {"clean": 92, "scan": 80, "photo": 65}[condition]
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise RuntimeError("JPEG encoding failed")
    return buf.tobytes()


def _rotate(img: np.ndarray, angle: float, border) -> np.ndarray:
    h, w = img.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    return cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=border)


def _noise(img: np.ndarray, sigma: float, rng: np.random.Generator) -> np.ndarray:
    n = rng.normal(0, sigma, img.shape)
    return np.clip(img.astype(np.float32) + n, 0, 255).astype(np.uint8)


def _scan(img: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    grey = _rotate(grey, rng.uniform(-2.0, 2.0), 255)
    grey = cv2.GaussianBlur(grey, (0, 0), rng.uniform(0.4, 0.9))
    grey = cv2.convertScaleAbs(grey, alpha=rng.uniform(0.85, 1.05), beta=rng.uniform(0, 18))
    grey = _noise(grey, rng.uniform(3, 8), rng)
    scale = rng.uniform(0.62, 0.8)
    grey = cv2.resize(grey, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(grey, cv2.COLOR_GRAY2BGR)


def _photo(img: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    h, w = img.shape[:2]
    # A desk around the page.
    pad = int(0.12 * max(h, w))
    desk_colour = rng.integers(60, 150, size=3).astype(np.uint8)
    canvas = np.empty((h + 2 * pad, w + 2 * pad, 3), np.uint8)
    canvas[:] = desk_colour
    canvas = _noise(canvas, 10, rng)
    canvas[pad:pad + h, pad:pad + w] = img
    H, W = canvas.shape[:2]

    # Seen at an angle: move each page corner inwards or outwards by a few percent.
    src = np.float32([[pad, pad], [pad + w, pad], [pad + w, pad + h], [pad, pad + h]])
    jitter = rng.uniform(-0.06, 0.06, size=(4, 2)) * np.float32([w, h])
    dst = (src + jitter).astype(np.float32)
    m = cv2.getPerspectiveTransform(src, dst)
    canvas = cv2.warpPerspective(canvas, m, (W, H), borderValue=desk_colour.tolist())
    canvas = _rotate(canvas, rng.uniform(-5, 5), desk_colour.tolist())

    # Uneven light: a gradient across the page plus one soft shadow blob.
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    angle = rng.uniform(0, 2 * np.pi)
    grad = (np.cos(angle) * xx / W + np.sin(angle) * yy / H)
    light = 1.0 - rng.uniform(0.15, 0.35) * (grad - grad.min()) / (np.ptp(grad) + 1e-6)
    cx, cy = rng.uniform(0, W), rng.uniform(0, H)
    r = rng.uniform(0.25, 0.5) * max(H, W)
    shadow = 1.0 - rng.uniform(0.1, 0.3) * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))
    out = canvas.astype(np.float32) * (light * shadow)[..., None]

    # Warm or cold colour cast, blur, noise, phone resolution.
    out *= rng.uniform(0.9, 1.08, size=3)
    out = np.clip(out, 0, 255).astype(np.uint8)
    out = cv2.GaussianBlur(out, (0, 0), rng.uniform(0.8, 1.6))
    out = _noise(out, rng.uniform(5, 10), rng)
    target_w = int(rng.uniform(1100, 1500))
    scale = target_w / out.shape[1]
    return cv2.resize(out, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
