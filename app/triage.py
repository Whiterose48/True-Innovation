"""Business logic: model prediction -> triage level (pj.md 6.4).

Adjunctive, NOT autonomous. Output frames as screening/triage advice with a
human referral path — never a definitive diagnosis.
  green  = ปกติ (routine)
  yellow = เฝ้าระวัง / นัดติดตาม (watch / follow-up)
  red    = ส่งต่อพบทันตแพทย์ทันที (refer now)
"""
from __future__ import annotations

from dataclasses import dataclass

import config
from app import oral_systemic
from app.inference import Prediction


@dataclass
class Triage:
    level: str        # green | yellow | red
    title: str
    advice: str
    refer: bool


def triage(pred: Prediction) -> Triage:
    """Map any model output (lesion OR dental) to a traffic-light level.

    Driven by the oral_systemic knowledge base so both models share one path:
      healthy        -> green
      urgent (OSCC)  -> red
      anything else  -> yellow (see a dentist)
    """
    label, conf = pred.label, pred.confidence

    # Low confidence anywhere -> caution, ask to retake / consult
    if conf < config.CONF_LOW:
        return Triage(
            "yellow",
            "ผลไม่ชัดเจน — เฝ้าระวัง",
            "ภาพหรือผลไม่ชัดเจน แนะนำถ่ายใหม่ในที่แสงดี หรือปรึกษา อสม./ทันตแพทย์เพื่อความมั่นใจ",
            refer=False,
        )

    info = oral_systemic.info_for(label)

    if label.lower() == "healthy":
        return Triage("green", info.th_name, info.action, refer=False)

    if info.urgent:   # OSCC — highest priority
        return Triage("red", info.th_name, info.action, refer=True)

    # OPMD + all dental conditions (caries, gingivitis, ...) -> see a dentist
    return Triage("yellow", info.th_name, info.action, refer=True)
