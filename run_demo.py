"""End-to-end demo WITHOUT LINE. Pushes sample images through the full
pipeline and prints QC -> prediction -> triage -> Flex summary, then the
Gold-layer aggregate the dashboard reads.

    python run_demo.py                 # uses sample_images/ (auto-generates)
    python run_demo.py path/to/img.jpg # run one real image
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import config
from app.pipeline import run_pipeline, gold_summary

LEVEL_EMOJI = {"green": "🟢", "yellow": "🟡", "red": "🔴"}


def _load(path: Path) -> np.ndarray:
    return np.array(Image.open(path).convert("RGB"))


def _run_one(path: Path):
    image = _load(path)
    res = run_pipeline(image, user_id="demo", station=path.stem)
    print("=" * 60)
    print(f"IMAGE: {path.name}   ({res.qc.width}x{res.qc.height})")
    print(f"  QC: sharpness={res.qc.blur:.0f} brightness={res.qc.brightness:.0f} "
          f"-> {'PASS' if res.qc.passed else 'REJECT: ' + res.qc.reason}")
    if res.rejected:
        print("  pipeline stopped at QC gate (as designed).")
        return
    p = res.prediction
    probs = "  ".join(f"{k} {v*100:.0f}%" for k, v in
                      sorted(p.probs.items(), key=lambda kv: -kv[1]))
    print(f"  MODEL[{p.mode}]: {p.label}  (conf {p.confidence*100:.0f}%)   {probs}")
    t = res.triage
    print(f"  TRIAGE: {LEVEL_EMOJI[t.level]} {t.level.upper()} — {t.title}")
    print(f"          {t.advice}")
    print(f"          refer={t.refer}  record_id={res.record_id}")


def main():
    args = sys.argv[1:]
    if args:
        paths = [Path(a) for a in args]
    else:
        # auto-generate synthetic samples if none present
        imgs = sorted(config.SAMPLE_DIR.glob("*.jpg"))
        if not imgs:
            print("no samples found -> generating synthetic set...\n")
            import make_samples
            make_samples.main()
            imgs = sorted(config.SAMPLE_DIR.glob("*.jpg"))
        paths = imgs

    for p in paths:
        _run_one(p)

    print("=" * 60)
    print("GOLD-LAYER SUMMARY (what the dashboard reads):")
    print(json.dumps(gold_summary(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
