"""Classifier inference service.

If trained weights exist -> use the real LightweightOralCNN.
Else -> clearly-labeled DEMO mode: a deterministic heuristic derived from
image color/texture stats so the whole pipeline is demonstrable end-to-end
WITHOUT a trained model. DEMO output is NOT a clinical prediction.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

import config


@dataclass
class Prediction:
    label: str
    confidence: float
    probs: dict          # class -> prob
    mode: str            # "MODEL" or "DEMO"


def _softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max())
    return e / e.sum()


class OralClassifier:
    def __init__(self):
        self.mode = "DEMO"
        self._model = None
        self._torch = None
        self._load()

    def _load(self):
        if not config.WEIGHTS.exists():
            return
        try:
            import torch
            from app.model import build_model
            model = build_model()
            state = torch.load(config.WEIGHTS, map_location="cpu")
            model.load_state_dict(state)
            model.eval()
            self._model = model
            self._torch = torch
            self.mode = "MODEL"
        except Exception as e:  # fall back to demo, never crash the pipeline
            print(f"[inference] weights load failed ({e}); using DEMO mode")

    # --- real model path ---
    def _predict_model(self, chw: np.ndarray) -> Prediction:
        torch = self._torch
        with torch.no_grad():
            t = torch.from_numpy(chw).unsqueeze(0).float()
            logits = self._model(t)[0].numpy()
        probs = _softmax(logits)
        idx = int(probs.argmax())
        return Prediction(config.CLASSES[idx], float(probs[idx]),
                          dict(zip(config.CLASSES, map(float, probs))), "MODEL")

    # --- demo heuristic path ---
    def _predict_demo(self, image_rgb: np.ndarray) -> Prediction:
        """Deterministic pseudo-prediction from simple visual features.

        Heuristic intuition (demo only):
          - lots of red/pink, low white-patch area -> Healthy
          - noticeable white/pale patch area       -> OPMD
          - white patch + irregular dark/red mix   -> OSCC
        """
        img = image_rgb.astype(np.float32) / 255.0
        r, g, b = img[..., 0], img[..., 1], img[..., 2]
        luma = 0.299 * r + 0.587 * g + 0.114 * b

        whiteish = float(((r > 0.72) & (g > 0.72) & (b > 0.68)).mean())  # pale patch area
        irregular = float(luma.std())                                    # texture variance
        # dark reddish area ~ ulceration / necrosis (OSCC hallmark)
        darkred = float(((luma < 0.40) & ((r - g) > 0.15)).mean())

        # score each class (unnormalized logits)
        #   Healthy: little white area, smooth, no ulceration
        #   OPMD   : notable white patch, no ulceration
        #   OSCC   : dark-red ulcerated area dominates
        healthy = -6.0 * whiteish - 10.0 * irregular - 8.0 * darkred + 2.2
        opmd = 10.0 * whiteish + 2.0 * irregular - 6.0 * darkred - 1.2
        oscc = 12.0 * darkred + 6.0 * irregular + 3.0 * whiteish - 2.0

        logits = np.array([healthy, opmd, oscc], dtype=np.float32)
        probs = _softmax(logits)
        idx = int(probs.argmax())
        return Prediction(config.CLASSES[idx], float(probs[idx]),
                          dict(zip(config.CLASSES, map(float, probs))), "DEMO")

    def predict(self, image_rgb: np.ndarray, chw: np.ndarray) -> Prediction:
        if self.mode == "MODEL":
            return self._predict_model(chw)
        return self._predict_demo(image_rgb)


# module-level singleton
_clf: OralClassifier | None = None


def get_classifier() -> OralClassifier:
    global _clf
    if _clf is None:
        _clf = OralClassifier()
    return _clf
