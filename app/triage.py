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
from app.inference import Prediction


@dataclass
class Triage:
    level: str        # green | yellow | red
    title: str
    advice: str
    refer: bool


def triage(pred: Prediction) -> Triage:
    label, conf = pred.label, pred.confidence

    # Low confidence anywhere -> caution, ask to retake / consult
    if conf < config.CONF_LOW:
        return Triage(
            "yellow",
            "ผลไม่ชัดเจน — เฝ้าระวัง",
            "ภาพหรือผลไม่ชัดเจน แนะนำถ่ายใหม่ในที่แสงดี หรือปรึกษา อสม./ทันตแพทย์เพื่อความมั่นใจ",
            refer=False,
        )

    if label == "Healthy":
        return Triage(
            "green",
            "ไม่พบความผิดปกติ",
            "ดูแลสุขอนามัยช่องปากตามปกติ และตรวจซ้ำเป็นระยะ",
            refer=False,
        )

    if label == "OPMD":
        return Triage(
            "yellow",
            "พบรอยโรคที่ควรเฝ้าระวัง (OPMD)",
            "พบลักษณะรอยโรคก่อนมะเร็งที่ควรติดตาม แนะนำนัดพบทันตแพทย์เพื่อตรวจยืนยันภายใน 1–2 สัปดาห์",
            refer=True,
        )

    # OSCC
    return Triage(
        "red",
        "พบสัญญาณเสี่ยงสูง — ควรส่งต่อทันที",
        "พบลักษณะที่มีความเสี่ยงสูง ควรพบทันตแพทย์/แพทย์เฉพาะทางโดยเร็วที่สุดเพื่อตรวจวินิจฉัยยืนยัน",
        refer=True,
    )
