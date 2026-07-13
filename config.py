"""Central config for the Oral Screening demo prototype.

Clinical scope: OSCC / OPMD screening (see pj.md section 6).
All numbers grounded in the NotebookLM reference papers.
"""
from pathlib import Path

# --- Paths ---
import os

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
BRONZE_DIR = DATA_DIR / "bronze"          # raw images + metadata
WAREHOUSE = DATA_DIR / "warehouse.duckdb"  # silver + gold tables
WEIGHTS = ROOT / "app" / "weights.pt"          # Model B: lesion/malignancy (Healthy/OPMD/OSCC)
WEIGHTS_DENTAL = ROOT / "app" / "weights_dental.pt"  # Model A: common dental conditions
SAMPLE_DIR = ROOT / "sample_images"
STATIC_DIR = ROOT / "static"              # public assets (pose examples)

for _d in (DATA_DIR, BRONZE_DIR, SAMPLE_DIR, STATIC_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Public HTTPS base (the tunnel) — LINE needs absolute https image URLs.
# Override in .env if the tunnel URL changes.
PUBLIC_BASE_URL = os.getenv(
    "PUBLIC_BASE_URL",
    "https://horizon-stationery-biblical-duty.trycloudflare.com").rstrip("/")

# --- Classes (3-class schema, recommended for MVP in pj.md 6.3) ---
CLASSES = ["Healthy", "OPMD", "OSCC"]
NUM_CLASSES = len(CLASSES)

# --- Preprocessing (pj.md 6.2) ---
INPUT_SIZE = 224                 # classification input
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)
CLAHE_CLIP = 2.0
CLAHE_TILE = (8, 8)

# --- Quality gate thresholds (input QC before model) ---
# Sharpness is measured after downscaling the longest side to BLUR_EVAL_SIDE,
# because variance-of-Laplacian depends on resolution: LINE recompresses phone
# photos (~1MP JPEG) and their raw score drops below any threshold tuned on
# small synthetic images. Calibrated 2026-07-11 on stored images:
#   real LINE photos scored 173-246 at eval scale, synthetic blurred ~0.3.
BLUR_EVAL_SIDE = 720    # px; longest side used for the sharpness measurement
# Calibrated 2026-07-12 on 60 real oral photos: they score 6-400 (median ~78),
# and a threshold of 60 wrongly rejected 40% of usable images. Truly blurred
# images score ~0.3, so 15 rejects garbage while passing real (soft) photos.
BLUR_MIN = 15.0         # variance of Laplacian at eval scale; below = too blurry
BRIGHTNESS_MIN = 40     # mean luma 0-255; below = too dark
BRIGHTNESS_MAX = 225    # above = overexposed
MIN_RESOLUTION = 128    # min side length in px

# --- Privacy / PDPA (required before ANY real users) ---
# Intraoral photos + a LINE user id are personal (health) data under Thailand's
# PDPA. Privacy-by-design defaults: DON'T keep the raw image, pseudonymize the
# user id, require explicit consent, and support erasure + retention limits.
PRIVACY_VERSION = "1.0"        # bump to re-ask consent when the notice changes
RETENTION_DAYS = 30            # auto-purge records/images older than this
STORE_IMAGES = os.getenv("STORE_IMAGES", "false").lower() == "true"  # off by default

# --- Triage thresholds ---
CONF_LOW = 0.55         # below this = uncertain -> caution
# Model A (dental) has no 'healthy' class, so a weak dental guess must not
# override the lesion model's Healthy verdict — only name a dental condition
# when the dental model is at least this confident.
DENTAL_MIN_CONF = 0.55
