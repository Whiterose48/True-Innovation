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
    def __init__(self, weights_path=None, allow_demo: bool = True):
        # weights_path lets one class serve BOTH the lesion model (default) and
        # the dental model (Model A). allow_demo=False means "if no weights,
        # this model is simply unavailable" (used for the dental model, which
        # has no hand-written heuristic).
        self.weights_path = weights_path or config.WEIGHTS
        self.allow_demo = allow_demo
        self.mode = "DEMO"
        self._model = None
        self._torch = None
        self.classes = list(config.CLASSES)   # overwritten by the checkpoint
        self._load()

    @property
    def available(self) -> bool:
        return self.mode == "MODEL"

    def _load(self):
        if not self.weights_path.exists():
            return
        try:
            import torch
            from app.model import build_model
            state = torch.load(self.weights_path, map_location="cpu",
                               weights_only=True)
            # new checkpoint format: {"arch", "classes", "state_dict"};
            # legacy format: a raw state_dict (implies the custom CNN)
            if isinstance(state, dict) and "state_dict" in state:
                arch = state.get("arch", "custom")
                classes = state.get("classes", list(config.CLASSES))
                state_dict = state["state_dict"]
            else:  # legacy: raw state_dict from the 3-class custom CNN
                arch, classes, state_dict = "custom", list(config.CLASSES), state
            model = build_model(arch, num_classes=len(classes))
            model.load_state_dict(state_dict)
            model.eval()
            self._model = model
            self._torch = torch
            self.classes = classes
            self.mode = "MODEL"
            print(f"[inference] loaded weights ({arch}, {len(classes)}-class "
                  f"{classes}) -> MODEL mode")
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
        return Prediction(self.classes[idx], float(probs[idx]),
                          dict(zip(self.classes, map(float, probs))), "MODEL")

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


# module-level singletons
_clf: OralClassifier | None = None          # Model B: lesion/malignancy
_dental: OralClassifier | None = None       # Model A: dental conditions


def get_classifier() -> OralClassifier:
    """Model B — lesion/malignancy (Healthy/OPMD/OSCC). Falls back to DEMO."""
    global _clf
    if _clf is None:
        _clf = OralClassifier()
    return _clf


def get_dental_classifier() -> OralClassifier:
    """Model A — common dental conditions. No heuristic fallback: if the
    weights aren't trained yet, `.available` is False and callers skip it."""
    global _dental
    if _dental is None:
        _dental = OralClassifier(weights_path=config.WEIGHTS_DENTAL, allow_demo=False)
    return _dental


@dataclass
class Combined:
    primary: Prediction               # the finding that drives verdict + triage
    lesion: Prediction                # Model B raw output (cancer screen)
    dental: Prediction | None         # Model A raw output (None if unavailable)


def classify_combined(image_rgb: np.ndarray, chw: np.ndarray) -> Combined:
    """Two specialist models, one coherent verdict.

    Priority order, safety first:
      1. A lesion OPMD/OSCC signal wins — BUT only if it is at least as confident
         as the dental model. The lesion model was trained on lesion close-ups
         and mislabels ordinary dental photos as 'OSCC' at 70-80%; a strong
         dental prediction (e.g. gingivitis 95%) is allowed to veto that false
         alarm so a gum inflammation is not shown as cancer.
      2. Else, name the dental condition when the dental model is confident
         (Model A has no 'healthy' class, so a weak guess must not override).
      3. Else the lesion model's verdict (Healthy / uncertain) stands.
    """
    lesion = get_classifier().predict(image_rgb, chw)
    dental_clf = get_dental_classifier()
    dental = dental_clf.predict(image_rgb, chw) if dental_clf.available else None

    lesion_urgent = lesion.label.lower() in ("opmd", "oscc")
    dental_conf = dental.confidence if dental is not None else 0.0

    if lesion_urgent and lesion.confidence >= config.CONF_LOW \
            and lesion.confidence >= dental_conf:
        primary = lesion
    elif dental is not None and dental.confidence >= config.DENTAL_MIN_CONF:
        primary = dental
    else:
        primary = lesion
    return Combined(primary, lesion, dental)
