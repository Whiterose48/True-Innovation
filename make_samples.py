"""Generate SYNTHETIC intraoral-style images so the demo runs out-of-box.

These are NOT real clinical images — just colored/textured patches that exercise
the QC gate, the DEMO heuristic classifier, and the triage/Flex path.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

import config

RNG = np.random.default_rng(7)
H = W = 320


def _base(color, noise=12):
    img = np.zeros((H, W, 3), np.float32)
    img[:] = color
    img += RNG.normal(0, noise, img.shape)
    return img


def _white_patch(img, cx, cy, r, blend=0.82):
    yy, xx = np.mgrid[0:H, 0:W]
    mask = ((xx - cx) ** 2 + (yy - cy) ** 2) < r ** 2
    img[mask] = img[mask] * (1 - blend) + np.array([238, 235, 228]) * blend
    return img


def healthy():
    return _base((185, 95, 100), noise=8)      # even pink mucosa, smooth


def opmd():
    img = _base((180, 100, 105), noise=10)
    return _white_patch(img, 160, 160, 85)      # large clean pale patch


def oscc():
    img = _base((150, 72, 82), noise=42)        # darker, coarse texture
    img = _white_patch(img, 155, 150, 62)
    # irregular dark-red ulcer blotches -> high texture variance
    for _ in range(12):
        cx, cy = RNG.integers(70, 250, 2)
        r = int(RNG.integers(10, 22))
        yy, xx = np.mgrid[0:H, 0:W]
        m = ((xx - cx) ** 2 + (yy - cy) ** 2) < r ** 2
        img[m] = np.array([115, 35, 42])
    return img


def _save(arr, name, blur=False):
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    im = Image.fromarray(arr)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(6))
    path = config.SAMPLE_DIR / name
    im.save(path, quality=92)
    return path


def main():
    made = [
        _save(healthy(), "healthy.jpg"),
        _save(opmd(), "opmd.jpg"),
        _save(oscc(), "oscc.jpg"),
        _save(healthy(), "blurry_reject.jpg", blur=True),  # should fail QC
    ]
    for p in made:
        print(f"wrote {p}")


if __name__ == "__main__":
    main()
