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
WEIGHTS = ROOT / "app" / "weights.pt"     # trained model (optional)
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
BLUR_MIN = 100.0        # variance of Laplacian; below = too blurry
BRIGHTNESS_MIN = 40     # mean luma 0-255; below = too dark
BRIGHTNESS_MAX = 225    # above = overexposed
MIN_RESOLUTION = 128    # min side length in px

# --- Triage thresholds ---
CONF_LOW = 0.55         # below this = uncertain -> caution
