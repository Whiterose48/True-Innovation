"""LINE Flex Message builder — minimal, modern, elderly-friendly.

Design principles:
  - ONE clear result, large type (xxl title, lg body) — low cognitive load
  - high-contrast color band per triage level (🟢🟡🔴)
  - a single simple confidence bar instead of a dense table
  - big tap targets in the footer
"""
from __future__ import annotations

import config
from app.triage import Triage
from app.inference import Prediction

# soft, modern, high-contrast palette
_ACCENT = {"green": "#1E8E5A", "yellow": "#E8A317", "red": "#D64545"}
_TINT = {"green": "#E8F6EF", "yellow": "#FDF3E0", "red": "#FBEAEA"}
_EMOJI = {"green": "🟢", "yellow": "🟡", "red": "🔴"}
_TH = {"Healthy": "ปกติ", "OPMD": "ควรเฝ้าระวัง", "OSCC": "ความเสี่ยงสูง"}


def _pose_bubble(step: str, image_url: str, title: str, desc: str) -> dict:
    return {
        "type": "bubble",
        "hero": {"type": "image", "url": image_url, "size": "full",
                 "aspectRatio": "20:13", "aspectMode": "cover"},
        "body": {
            "type": "box", "layout": "vertical", "spacing": "sm", "paddingAll": "18px",
            "contents": [
                {"type": "text", "text": step, "size": "sm", "weight": "bold",
                 "color": "#1E8E5A"},
                {"type": "text", "text": title, "size": "xl", "weight": "bold",
                 "color": "#2A2A2A", "wrap": True},
                {"type": "text", "text": desc, "size": "md", "color": "#555555",
                 "wrap": True},
            ],
        },
    }


def build_help_flex(base_url: str) -> dict:
    """3-card carousel: 2 pose examples with pictures + a simple steps card."""
    ee = f"{base_url}/static/pose_ee.png"
    aa = f"{base_url}/static/pose_aa.png"
    steps = {
        "type": "bubble",
        "body": {
            "type": "box", "layout": "vertical", "spacing": "md", "paddingAll": "20px",
            "contents": [
                {"type": "text", "text": "ใช้งานง่ายๆ 3 ขั้นตอน", "size": "lg",
                 "weight": "bold", "color": "#1E8E5A", "wrap": True},
                {"type": "text", "text": "1) กดปุ่ม \"เริ่มสแกน\"", "size": "md",
                 "color": "#2A2A2A", "wrap": True},
                {"type": "text", "text": "2) ถ่ายรูปปาก 2 ท่า ในที่แสงสว่าง",
                 "size": "md", "color": "#2A2A2A", "wrap": True},
                {"type": "text", "text": "3) ส่งรูปเข้ามา รอสักครู่ เห็นผลเลย",
                 "size": "md", "color": "#2A2A2A", "wrap": True},
                {"type": "separator"},
                {"type": "text", "text": "ผลจะเป็นสีง่ายๆ:", "size": "sm",
                 "color": "#555555"},
                {"type": "text", "text": "🟢 ปกติ   🟡 ควรเฝ้าระวัง   🔴 ควรพบหมอ",
                 "size": "md", "weight": "bold", "wrap": True, "color": "#2A2A2A"},
            ],
        },
        "footer": {
            "type": "box", "layout": "vertical", "paddingAll": "16px", "contents": [
                {"type": "button", "style": "primary", "color": "#1E8E5A", "height": "md",
                 "action": {"type": "message", "label": "เริ่มสแกนเลย",
                            "text": "เริ่มสแกน"}},
            ],
        },
    }
    return {
        "type": "flex",
        "altText": "วิธีใช้งาน: ถ่ายรูปปาก 2 ท่า",
        "contents": {"type": "carousel", "contents": [
            steps,
            _pose_bubble("ท่าที่ 1", ee, "ท่า \"อี\"",
                         "ยิ้มกว้าง ให้เห็นฟันและเหงือกชัดๆ"),
            _pose_bubble("ท่าที่ 2", aa, "ท่า \"อ้า\"",
                         "อ้าปากกว้าง แลบลิ้น ให้เห็นลิ้นชัดๆ"),
        ]},
    }


def _pose_thumb(image_url: str, label: str) -> dict:
    return {
        "type": "box", "layout": "vertical", "spacing": "sm", "flex": 1,
        "contents": [
            {"type": "image", "url": image_url, "size": "full",
             "aspectRatio": "20:13", "aspectMode": "cover", "cornerRadius": "12px"},
            {"type": "text", "text": label, "size": "md", "weight": "bold",
             "align": "center", "color": "#1E6E48"},
        ],
    }


def build_scan_flex(base_url: str) -> dict:
    """The 'เริ่มสแกน' reply: two pose pictures + a clear 'send photo' prompt."""
    ee = f"{base_url}/static/pose_ee.png"
    aa = f"{base_url}/static/pose_aa.png"
    return {
        "type": "flex",
        "altText": "เริ่มสแกน: ถ่ายรูปปาก 2 ท่า แล้วส่งเข้ามา",
        "contents": {
            "type": "bubble", "size": "mega",
            "header": {
                "type": "box", "layout": "vertical", "backgroundColor": "#1E8E5A",
                "paddingAll": "20px", "spacing": "xs",
                "contents": [
                    {"type": "text", "text": "📸 เริ่มสแกนช่องปาก", "color": "#FFFFFF",
                     "size": "xl", "weight": "bold", "wrap": True},
                    {"type": "text", "text": "ถ่าย 2 ท่านี้ ในที่แสงสว่าง",
                     "color": "#EAF7F0", "size": "md", "wrap": True},
                ],
            },
            "body": {
                "type": "box", "layout": "vertical", "spacing": "lg", "paddingAll": "20px",
                "contents": [
                    {"type": "box", "layout": "horizontal", "spacing": "md",
                     "contents": [_pose_thumb(ee, "ท่า \"อี\""),
                                  _pose_thumb(aa, "ท่า \"อ้า\"")]},
                    {"type": "separator"},
                    {"type": "box", "layout": "vertical", "backgroundColor": "#E8F6EF",
                     "cornerRadius": "12px", "paddingAll": "16px", "spacing": "xs",
                     "contents": [
                        {"type": "text", "text": "📷 ถ่ายเสร็จแล้ว",
                         "size": "sm", "color": "#1E6E48", "weight": "bold"},
                        {"type": "text", "text": "ส่งรูปเข้ามาในแชทนี้ได้เลย รอผลไม่กี่วินาที",
                         "size": "md", "color": "#2A2A2A", "wrap": True},
                     ]},
                    {"type": "text",
                     "text": "เครื่องมือคัดกรองเบื้องต้น ไม่ใช่การวินิจฉัย",
                     "size": "xs", "color": "#AAAAAA", "wrap": True},
                ],
            },
        },
    }


def _bar(pct: float, color: str) -> dict:
    """Simple horizontal confidence bar (filled portion in accent color)."""
    filled = max(4, min(100, round(pct * 100)))
    return {
        "type": "box", "layout": "vertical", "backgroundColor": "#ECECEC",
        "height": "14px", "cornerRadius": "8px",
        "contents": [{
            "type": "box", "layout": "vertical", "width": f"{filled}%",
            "backgroundColor": color, "cornerRadius": "8px", "contents": [],
        }],
    }


def build_flex(triage: Triage, pred: Prediction) -> dict:
    accent = _ACCENT[triage.level]
    tint = _TINT[triage.level]
    result_th = _TH.get(pred.label, pred.label)

    disclaimer = "เครื่องมือคัดกรองเบื้องต้น ไม่ใช่การวินิจฉัย"
    if pred.mode == "DEMO":
        disclaimer = "โหมดสาธิต (DEMO) — ไม่ใช่ผลจริง"

    footer = [{
        "type": "button", "style": "primary", "color": accent, "height": "md",
        "action": {"type": "message", "label": "นัดหมาย / ปรึกษา อสม.",
                   "text": "ขอนัดหมาย"},
    }]
    if triage.refer:
        footer.append({
            "type": "button", "style": "secondary", "height": "md",
            "action": {"type": "message", "label": "หาสถานพยาบาลใกล้ฉัน",
                       "text": "หาสถานพยาบาล"},
        })

    return {
        "type": "flex",
        "altText": f"ผลการคัดกรอง: {triage.title}",
        "contents": {
            "type": "bubble", "size": "mega",
            # top color band = instant traffic-light read
            "header": {
                "type": "box", "layout": "vertical", "backgroundColor": accent,
                "paddingAll": "22px", "spacing": "sm",
                "contents": [
                    {"type": "text", "text": "ผลการคัดกรอง", "color": "#FFFFFFCC",
                     "size": "md", "weight": "bold"},
                    {"type": "text", "text": f"{_EMOJI[triage.level]}  {result_th}",
                     "color": "#FFFFFF", "size": "xxl", "weight": "bold", "wrap": True},
                ],
            },
            "body": {
                "type": "box", "layout": "vertical", "paddingAll": "22px",
                "spacing": "lg", "backgroundColor": "#FFFFFF",
                "contents": [
                    # big, readable advice
                    {"type": "text", "text": triage.advice, "wrap": True,
                     "size": "lg", "color": "#2A2A2A"},
                    # confidence chip + bar
                    {"type": "box", "layout": "vertical", "spacing": "sm",
                     "backgroundColor": tint, "cornerRadius": "12px",
                     "paddingAll": "14px",
                     "contents": [
                        {"type": "box", "layout": "horizontal", "contents": [
                            {"type": "text", "text": "ความมั่นใจของระบบ", "size": "sm",
                             "color": "#555555", "flex": 3},
                            {"type": "text", "text": f"{pred.confidence*100:.0f}%",
                             "size": "lg", "weight": "bold", "align": "end",
                             "color": accent, "flex": 2},
                        ]},
                        _bar(pred.confidence, accent),
                     ]},
                    {"type": "text", "text": disclaimer, "wrap": True,
                     "size": "xs", "color": "#AAAAAA"},
                ],
            },
            "footer": {
                "type": "box", "layout": "vertical", "spacing": "sm",
                "paddingAll": "18px", "paddingTop": "0px", "contents": footer,
            },
            "styles": {"header": {"separator": False}},
        },
    }
