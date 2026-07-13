"""Download the usable Kaggle datasets and remap them into the 3-class
ImageFolder layout train/train.py expects:  data/train/{Healthy,OPMD,OSCC}/

Two of the four proposed datasets are intentionally EXCLUDED:
  - salmansajid05/oral-diseases : general dentistry (caries/gingivitis/…),
    not OSCC/OPMD — an aphthous "Ulcer" is benign, would mislabel.
  - thngdngvn/biohit-tongue     : Traditional Chinese Medicine tongue-coating
    diagnosis, a different image distribution entirely — would poison labels.

Mapping is by folder-name substring (case-insensitive) so it survives the
exact casing Kaggle uses. Anything unmatched is REPORTED and skipped, never
silently mislabeled — after the first run, eyeball the printed tree + the
"UNMAPPED" list and adjust MAPPING below if a folder was missed.

Prereqs:
  - kaggle CLI (installed) + ~/.kaggle/kaggle.json  (chmod 600)
Run:
  python prep_data.py                 # download + build data/train
  python prep_data.py --no-download   # rebuild from already-downloaded _raw
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import config

RAW_DIR = config.DATA_DIR / "_raw"
TRAIN_DIR = config.DATA_DIR / "train"
IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# Kaggle datasets to pull (the two that actually depict OSCC / lesions).
DATASETS = [
    "shivam17299/oral-cancer-lips-and-tongue-images",
    "mohamedgobara/oral-lesions-malignancy-detection-dataset",
    # To get a real OPMD class, also add the annotated comprehensive set here,
    # e.g. its Kaggle mirror, then extend MAPPING with an 'opmd'/'leukoplakia'
    # -> "OPMD" rule below.
]

# folder-name substring (lowercased) -> target class, or None to EXCLUDE.
# First match wins; order matters (specific before generic).
MAPPING: list[tuple[str, str | None]] = [
    ("non cancer", "Healthy"),   # shivam "NON CANCER"
    ("non-cancer", "Healthy"),
    ("noncancer", "Healthy"),
    ("normal", "Healthy"),
    ("healthy", "Healthy"),
    ("benign", "Healthy"),       # NOTE: benign lumps healthy+benign lesions.
                                 #       set to None to exclude if it hurts F1.
    ("opmd", "OPMD"),            # picked up only if you add an annotated set
    ("leukoplakia", "OPMD"),
    ("erythroplakia", "OPMD"),
    ("premalignant", "OPMD"),
    ("potentially", "OPMD"),
    ("malignant", "OSCC"),       # mohamedgobara "malignant" (after 'non/pre')
    ("oscc", "OSCC"),
    ("cancer", "OSCC"),          # shivam "CANCER" (after 'non cancer' above)
    ("carcinoma", "OSCC"),
]


# Path substrings that DELIBERATELY exclude an image (not "unmapped"):
# pre-augmented copies leak across a random train/val split and inflate F1 —
# train.py augments on the fly, so we keep only the raw originals.
EXCLUDE_PATH = ["augment"]


def classify(folder_name: str) -> str | None:
    low = folder_name.lower()
    for key, target in MAPPING:
        if key in low:
            return target
    return None


def download(slug: str):
    dest = RAW_DIR / slug.split("/")[-1]
    if dest.exists() and any(dest.rglob("*")):
        print(f"  [skip] already present: {dest}")
        return dest
    dest.mkdir(parents=True, exist_ok=True)
    print(f"  downloading {slug} ...")
    r = subprocess.run(
        ["kaggle", "datasets", "download", "-d", slug, "-p", str(dest), "--unzip"],
        capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr, file=sys.stderr)
        if "403" in r.stderr or "credentials" in r.stderr.lower():
            sys.exit(
                "\nKaggle auth failed. Create a token:\n"
                "  kaggle.com > (avatar) > Settings > API > Create New Token\n"
                "  mkdir -p ~/.kaggle && mv ~/Downloads/kaggle.json ~/.kaggle/\n"
                "  chmod 600 ~/.kaggle/kaggle.json\n"
                "then re-run: python prep_data.py")
        sys.exit(f"download failed for {slug} (see error above)")
    return dest


def build():
    # start clean so re-runs don't double-count
    if TRAIN_DIR.exists():
        shutil.rmtree(TRAIN_DIR)
    for c in config.CLASSES:
        (TRAIN_DIR / c).mkdir(parents=True, exist_ok=True)

    counts: dict[str, int] = {c: 0 for c in config.CLASSES}
    unmapped: dict[str, int] = {}
    excluded = 0

    for slug in DATASETS:
        src = RAW_DIR / slug.split("/")[-1]
        if not src.exists():
            print(f"  [warn] not downloaded, skipping: {src}")
            continue
        prefix = slug.split("/")[-1][:8]
        for img in src.rglob("*"):
            if img.suffix.lower() not in IMG_EXT or not img.is_file():
                continue
            rel = str(img.relative_to(src)).lower()
            if any(x in rel for x in EXCLUDE_PATH):
                excluded += 1
                continue
            # decide class by the nearest ancestor folder that maps, searching
            # only subfolders BELOW the dataset root — never the dataset root
            # itself (its slug, e.g. "oral-cancer-...", would false-match).
            target = None
            for parent in img.parents:
                if parent == src:
                    break
                target = classify(parent.name)
                if target is not None:
                    break
            if target is None:
                # report the immediate parent folder that went unmatched
                unmapped[img.parent.name] = unmapped.get(img.parent.name, 0) + 1
                continue
            dst = TRAIN_DIR / target / f"{prefix}_{counts[target]:06d}{img.suffix.lower()}"
            shutil.copy2(img, dst)
            counts[target] += 1

    print("\n=== built data/train ===")
    for c in config.CLASSES:
        print(f"  {c:8s}: {counts[c]:6d}")
    if excluded:
        print(f"  (excluded {excluded} pre-augmented images -> "
              f"train.py augments on the fly instead)")
    # drop any class folder that ended up empty so ImageFolder won't choke
    present = [c for c in config.CLASSES if counts[c] > 0]
    for c in config.CLASSES:
        if counts[c] == 0:
            (TRAIN_DIR / c).rmdir()
            print(f"  [note] '{c}' had 0 images -> folder removed; "
                  f"model will train {len(present)}-class {present}")
    if unmapped:
        print("\n  UNMAPPED folders (skipped — extend MAPPING if any belong):")
        for name, n in sorted(unmapped.items(), key=lambda kv: -kv[1]):
            print(f"    {name!r}: {n}")

    total = sum(counts.values())
    if total == 0:
        sys.exit("no images mapped — check the printed tree / MAPPING rules")
    print(f"\nready. classes present: {present}")
    print("next:  python -m train.train --epochs 20 --batch 32")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-download", action="store_true",
                    help="skip download, rebuild from data/_raw")
    args = ap.parse_args()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if not args.no_download:
        print("downloading datasets...")
        for slug in DATASETS:
            download(slug)
    build()


if __name__ == "__main__":
    main()
