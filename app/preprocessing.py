"""Image quality-control gate + preprocessing pipeline (pj.md 6.2).

QC gate rejects blurry / dark / overexposed / low-res images BEFORE the model,
matching the "strict input filter" recommendation from the sources.
Preprocessing: noise reduction -> CLAHE -> resize -> ImageNet normalize.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

import cv2
import numpy as np

import config


@dataclass
class QCResult:
    passed: bool
    reason: str
    blur: float          # variance of Laplacian (higher = sharper)
    brightness: float    # mean luma 0-255
    width: int
    height: int

    def as_dict(self) -> dict:
        return asdict(self)


def _to_bgr(image: np.ndarray) -> np.ndarray:
    """Accept RGB or grayscale; return 3-channel BGR uint8."""
    if image.ndim == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    if image.shape[2] == 4:
        return cv2.cvtColor(image, cv2.COLOR_RGBA2BGR)
    # assume incoming is RGB (PIL); convert to BGR for cv2 ops
    return cv2.cvtColor(image, cv2.COLOR_RGB2BGR)


def quality_gate(image_rgb: np.ndarray) -> QCResult:
    """Run QC checks. `image_rgb` is HxWx3 uint8 RGB."""
    bgr = _to_bgr(image_rgb)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape[:2]

    blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())

    reason = "ok"
    passed = True
    if min(h, w) < config.MIN_RESOLUTION:
        passed, reason = False, f"resolution too low ({w}x{h})"
    elif blur < config.BLUR_MIN:
        passed, reason = False, f"image too blurry (sharpness={blur:.0f})"
    elif brightness < config.BRIGHTNESS_MIN:
        passed, reason = False, f"image too dark ({brightness:.0f})"
    elif brightness > config.BRIGHTNESS_MAX:
        passed, reason = False, f"image overexposed ({brightness:.0f})"

    return QCResult(passed, reason, blur, brightness, w, h)


def preprocess(image_rgb: np.ndarray) -> np.ndarray:
    """Full preprocessing. Returns CHW float32 tensor-ready array (normalized)."""
    bgr = _to_bgr(image_rgb)

    # 1. Noise reduction: median (salt-and-pepper) + gaussian (high-freq)
    den = cv2.medianBlur(bgr, 3)
    den = cv2.GaussianBlur(den, (3, 3), 0)

    # 2. CLAHE on the luminance channel (contrast without amplifying noise)
    lab = cv2.cvtColor(den, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=config.CLAHE_CLIP, tileGridSize=config.CLAHE_TILE)
    l = clahe.apply(l)
    den = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)

    # 3. Resize to model input
    resized = cv2.resize(den, (config.INPUT_SIZE, config.INPUT_SIZE),
                         interpolation=cv2.INTER_AREA)

    # 4. BGR->RGB, scale to [0,1], normalize with ImageNet stats
    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    mean = np.array(config.IMAGENET_MEAN, dtype=np.float32)
    std = np.array(config.IMAGENET_STD, dtype=np.float32)
    rgb = (rgb - mean) / std

    # HWC -> CHW
    return np.transpose(rgb, (2, 0, 1))
