"""Build data/train_dental/ (Model A: common dental conditions) from the
salmansajid05/oral-diseases Kaggle dataset.

That dataset is a heterogeneous scrape: each condition ships an 'original' set
AND a large pre-augmented 'preview' set, plus a YOLO-annotated folder that mixes
classes. We keep ONLY original images, exclude augmented/annotated, and CAP per
class so no single (possibly augmented-heavy) class dominates. Result: a smaller
but leak-reduced, roughly balanced ImageFolder tree.

Labels are the canonical keys used by app/oral_systemic.py so the systemic-link
card maps straight from the model output.

Run:
  python prep_dental.py                 # download (if needed) + build
  python prep_dental.py --no-download
"""
from __future__ import annotations

import argparse
import random
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import config

SLUG = "salmansajid05/oral-diseases"
RAW = config.DATA_DIR / "_raw" / "oral-diseases"
OUT = config.DATA_DIR / "train_dental"
IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
CAP = 300          # max images per class (balance + speed)

# skip anything whose path contains these — augmented copies leak across the
# train/val split; the YOLO 'annotated' folder mixes classes in one directory.
EXCLUDE = ["augment", "preview", "annotated", "yolo", "/images/"]

# canonical class key -> path substring that identifies it (checked in order).
CLASS_MATCH = [
    ("hypodontia", "hypodontia"),
    ("calculus", "calculus"),
    ("gingivitis", "gingivitis"),
    ("discoloration", "discolor"),
    ("caries", "caries"),
    ("ulcer", "ulcer"),
]


def download():
    if RAW.exists() and any(RAW.rglob("*.jpg")):
        print(f"[skip] already downloaded: {RAW}")
        return
    RAW.mkdir(parents=True, exist_ok=True)
    print(f"downloading {SLUG} ...")
    r = subprocess.run(["kaggle", "datasets", "download", "-d", SLUG,
                        "-p", str(RAW), "--unzip"], capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
        sys.exit("download failed — check kaggle auth (KAGGLE_KEY / ~/.kaggle/kaggle.json)")


def classify(rel_low: str) -> str | None:
    if any(x in rel_low for x in EXCLUDE):
        return None
    for key, sub in CLASS_MATCH:
        if sub in rel_low:
            return key
    return None


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    # gather candidates per class, then cap with a shuffle for fairness
    pools: dict[str, list[Path]] = defaultdict(list)
    for img in RAW.rglob("*"):
        if img.suffix.lower() not in IMG_EXT or not img.is_file():
            continue
        cls = classify(str(img.relative_to(RAW)).lower())
        if cls:
            pools[cls].append(img)

    rng = random.Random(42)
    counts = {}
    for cls, files in pools.items():
        rng.shuffle(files)
        files = files[:CAP]
        dst = OUT / cls
        dst.mkdir(parents=True, exist_ok=True)
        for i, f in enumerate(files):
            shutil.copy2(f, dst / f"{cls}_{i:05d}{f.suffix.lower()}")
        counts[cls] = len(files)

    print("\n=== built data/train_dental ===")
    for cls in sorted(counts):
        print(f"  {cls:16s}: {counts[cls]:5d}")
    total = sum(counts.values())
    if total == 0:
        sys.exit("no images mapped — inspect the tree / CLASS_MATCH rules")
    print(f"  {'TOTAL':16s}: {total:5d}  ({len(counts)} classes)")
    print("\nnext:  python -m train.train --data-dir data/train_dental "
          f"--out {config.WEIGHTS_DENTAL} --epochs 12")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-download", action="store_true")
    args = ap.parse_args()
    if not args.no_download:
        download()
    build()


if __name__ == "__main__":
    main()
