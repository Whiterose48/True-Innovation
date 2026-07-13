"""LINE Flex Message builder — minimal, modern, elderly-friendly.

Design principles:
  - ONE clear result, large type (xxl title, lg body) — low cognitive load
  - high-contrast color band per triage level (🟢🟡🔴)
  - a single simple confidence bar instead of a dense table
  - big tap targets in the footer
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta
from urllib.parse import quote

import config
from app import oral_systemic
from app.triage import Triage
from app.inference import Prediction

# soft, modern, high-contrast palette
_ACCENT = {"green": "#1E8E5A", "yellow": "#E8A317", "red": "#D64545"}
_TINT = {"green": "#E8F6EF", "yellow": "#FDF3E0", "red": "#FBEAEA"}
_EMOJI = {"green": "🟢", "yellow": "🟡", "red": "🔴"}
_TH = {"Healthy": "ปกติ", "OPMD": "รอยโรคก่อนมะเร็ง", "OSCC": "เสี่ยงมะเร็งช่องปาก",
       # dental conditions (Model A)
       "caries": "ฟันผุ", "gingivitis": "เหงือกอักเสบ", "calculus": "หินปูน",
       "discoloration": "ฟันเปลี่ยนสี", "ulcer": "แผลในช่องปาก",
       "hypodontia": "ฟันหายแต่กำเนิด",
       # tongue / lip / mouth (knowledge layer, pending a detector)
       "candidiasis": "เชื้อราในช่องปาก", "glossitis": "ลิ้นอักเสบ",
       "angular_cheilitis": "มุมปากอักเสบ", "lichen_planus": "ไลเคนพลานัส"}


def th_label(label: str) -> str:
    """Short Thai display name for a model label (lesion or dental)."""
    return _TH.get(label, label)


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


def _step(num: str, text: str) -> dict:
    """One big, readable step row: number badge + large text."""
    return {
        "type": "box", "layout": "horizontal", "spacing": "md", "alignItems": "center",
        "contents": [
            {"type": "box", "layout": "vertical", "width": "40px", "height": "40px",
             "backgroundColor": "#1E8E5A", "cornerRadius": "20px", "flex": 0,
             "justifyContent": "center",
             "contents": [{"type": "text", "text": num, "color": "#FFFFFF",
                           "size": "xl", "weight": "bold", "align": "center"}]},
            {"type": "text", "text": text, "size": "lg", "color": "#2A2A2A",
             "weight": "bold", "wrap": True, "flex": 1, "gravity": "center"},
        ],
    }


def build_help_flex(base_url: str) -> dict:
    """Single big-type card (no swiping) — 3 steps + pose photos + color key."""
    ee = f"{base_url}/static/pose_ee.png"
    aa = f"{base_url}/static/pose_aa.png"
    return {
        "type": "flex",
        "altText": "วิธีใช้งาน: ถ่ายรูปปาก 2 ท่า แล้วส่งเข้ามา",
        "contents": {
            "type": "bubble", "size": "mega",
            "header": {
                "type": "box", "layout": "vertical", "backgroundColor": "#1E8E5A",
                "paddingAll": "22px",
                "contents": [
                    {"type": "text", "text": "📖 วิธีใช้งาน", "color": "#FFFFFF",
                     "size": "xxl", "weight": "bold"}],
            },
            "body": {
                "type": "box", "layout": "vertical", "spacing": "lg", "paddingAll": "22px",
                "contents": [
                    _step("1", "กดปุ่ม “เริ่มสแกน”"),
                    _step("2", "ถ่ายรูปปาก 2 ท่า ในที่แสงสว่าง"),
                    _step("3", "ส่งรูปเข้ามา รอสักครู่ เห็นผล"),
                    {"type": "box", "layout": "horizontal", "spacing": "md", "contents": [
                        _pose_thumb(ee, "ท่า “อี”"), _pose_thumb(aa, "ท่า “อ้า”")]},
                    {"type": "box", "layout": "vertical", "backgroundColor": "#F4F6F5",
                     "cornerRadius": "14px", "paddingAll": "16px", "spacing": "sm",
                     "contents": [
                        {"type": "text", "text": "ผลจะเป็นสีง่ายๆ", "size": "md",
                         "color": "#555555", "weight": "bold"},
                        {"type": "text", "text": "🟢 ปกติ", "size": "lg",
                         "weight": "bold", "color": "#1E8E5A"},
                        {"type": "text", "text": "🟡 ควรเฝ้าระวัง", "size": "lg",
                         "weight": "bold", "color": "#C8890B"},
                        {"type": "text", "text": "🔴 ควรพบหมอ", "size": "lg",
                         "weight": "bold", "color": "#D64545"}]},
                ],
            },
            "footer": {
                "type": "box", "layout": "vertical", "paddingAll": "18px",
                "paddingTop": "0px", "contents": [
                    {"type": "button", "style": "primary", "color": "#1E8E5A",
                     "height": "md", "action": {"type": "message",
                     "label": "เริ่มสแกนเลย", "text": "เริ่มสแกน"}}],
            },
        },
    }


def _pose_thumb(image_url: str, label: str) -> dict:
    return {
        "type": "box", "layout": "vertical", "spacing": "sm", "flex": 1,
        "contents": [
            {"type": "image", "url": image_url, "size": "full",
             "aspectRatio": "20:13", "aspectMode": "cover", "cornerRadius": "12px"},
            {"type": "text", "text": label, "size": "lg", "weight": "bold",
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
                "type": "box", "layout": "vertical", "spacing": "lg", "paddingAll": "22px",
                "contents": [
                    {"type": "box", "layout": "horizontal", "spacing": "md",
                     "contents": [_pose_thumb(ee, "ท่า “อี”"),
                                  _pose_thumb(aa, "ท่า “อ้า”")]},
                    {"type": "box", "layout": "vertical", "backgroundColor": "#E8F6EF",
                     "cornerRadius": "14px", "paddingAll": "18px", "spacing": "xs",
                     "contents": [
                        {"type": "text", "text": "📩 ถ่ายเสร็จ ส่งรูปเข้ามาเลย",
                         "size": "xl", "color": "#1E6E48", "weight": "bold", "wrap": True},
                        {"type": "text", "text": "รอผลไม่กี่วินาที",
                         "size": "md", "color": "#2A2A2A", "wrap": True},
                     ]},
                    {"type": "text",
                     "text": "เครื่องมือคัดกรองเบื้องต้น ไม่ใช่การวินิจฉัย",
                     "size": "xs", "color": "#AAAAAA", "wrap": True},
                ],
            },
        },
    }


# plain-language one-liner shown under the verdict (what it means, no jargon)
_MEANING = {
    "green": "ภาพนี้ยังไม่พบสัญญาณที่น่ากังวล",
    "yellow": "ภาพนี้มีจุดที่ควรให้ผู้เชี่ยวชาญดูเพิ่ม",
    "red": "ภาพนี้พบลักษณะที่ควรรีบตรวจยืนยัน",
}
# the single clear action per level, with an icon
_NEXT = {
    "green": ("🦷", "ดูแลช่องปากตามปกติ และถ่ายตรวจซ้ำหากมีแผล/ก้อน/ปื้นขาว-แดงที่ไม่หายใน 2 สัปดาห์"),
    "yellow": ("👩‍⚕️", "แนะนำให้พบทันตแพทย์เพื่อตรวจยืนยัน"),
    "red": ("🚑", "ควรพบทันตแพทย์ให้เร็วที่สุด"),
}


def _conf_word(c: float) -> str:
    return "สูง" if c >= 0.85 else ("ปานกลาง" if c >= 0.70 else "ต่ำ")


def _bar(pct: float, color: str) -> dict:
    """Rounded confidence bar (filled portion in accent color)."""
    filled = max(6, min(100, round(pct * 100)))
    return {
        "type": "box", "layout": "vertical", "backgroundColor": "#00000012",
        "height": "10px", "cornerRadius": "6px", "contents": [{
            "type": "box", "layout": "vertical", "width": f"{filled}%",
            "backgroundColor": color, "cornerRadius": "6px", "contents": [],
        }],
    }


def _panel_box(panel: list[dict]) -> dict:
    """Transparent 'multiple specialist models' readout — the differentiator.
    panel = [{"model": str, "label_th": str, "conf": float}, ...]"""
    rows = []
    for p in panel:
        rows.append({
            "type": "box", "layout": "baseline", "spacing": "sm", "contents": [
                {"type": "text", "text": p["model"], "size": "xs",
                 "color": "#888888", "flex": 5},
                {"type": "text", "text": p["label_th"], "size": "xs",
                 "color": "#2A2A2A", "weight": "bold", "align": "end", "flex": 4},
                {"type": "text", "text": f"{p['conf']*100:.0f}%", "size": "xs",
                 "color": "#888888", "align": "end", "flex": 2},
            ],
        })
    return {
        "type": "box", "layout": "vertical", "spacing": "sm",
        "backgroundColor": "#F4F6F5", "cornerRadius": "12px", "paddingAll": "13px",
        "contents": [
            {"type": "text", "text": "🔬 ผลจากหลายโมเดล (multi-model)", "size": "xxs",
             "weight": "bold", "color": "#0E5A44"},
            *rows,
        ],
    }


def build_flex(triage: Triage, pred: Prediction,
               panel: list[dict] | None = None) -> dict:
    accent = _ACCENT[triage.level]
    tint = _TINT[triage.level]
    result_th = _TH.get(pred.label, pred.label)
    icon, next_step = _NEXT[triage.level]
    # make the detected condition unmistakable: label the big word explicitly
    is_healthy = pred.label.lower() == "healthy"
    eyebrow = "ผลการคัดกรองเบื้องต้น" if is_healthy else "🔍 โรค/ภาวะที่ตรวจพบ"

    disclaimer = "เครื่องมือคัดกรองเบื้องต้น ไม่ใช่การวินิจฉัยทางการแพทย์ · โปรดพบทันตแพทย์เพื่อยืนยันผลเสมอ"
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

    result_bubble = {
            "type": "bubble", "size": "mega",
            # top color band = instant traffic-light read
            "header": {
                "type": "box", "layout": "vertical", "backgroundColor": accent,
                "paddingAll": "24px", "spacing": "md",
                "contents": [
                    {"type": "text", "text": eyebrow,
                     "color": "#FFFFFFDD", "size": "sm", "weight": "bold"},
                    {"type": "box", "layout": "baseline", "spacing": "md",
                     "contents": [
                        {"type": "text", "text": _EMOJI[triage.level], "size": "xxl", "flex": 0},
                        {"type": "text", "text": result_th, "color": "#FFFFFF",
                         "size": "xxl", "weight": "bold", "wrap": True}]},
                    {"type": "text", "text": _MEANING[triage.level],
                     "color": "#FFFFFFDD", "size": "sm", "wrap": True},
                ],
            },
            "body": {
                "type": "box", "layout": "vertical", "paddingAll": "22px",
                "spacing": "lg", "backgroundColor": "#FFFFFF",
                "contents": [
                    # next action — the one thing the user should do
                    {"type": "box", "layout": "horizontal", "spacing": "md",
                     "backgroundColor": tint, "cornerRadius": "14px",
                     "paddingAll": "16px",
                     "contents": [
                        {"type": "text", "text": icon, "size": "xxl", "flex": 0,
                         "gravity": "center"},
                        {"type": "box", "layout": "vertical", "flex": 5, "spacing": "xs",
                         "contents": [
                            {"type": "text", "text": "สิ่งที่ควรทำต่อ", "size": "sm",
                             "weight": "bold", "color": accent},
                            {"type": "text", "text": next_step, "size": "lg",
                             "color": "#2A2A2A", "wrap": True}]},
                     ]},
                    # honest confidence — a calibrated hint, not a verdict
                    {"type": "box", "layout": "vertical", "spacing": "sm",
                     "contents": [
                        {"type": "box", "layout": "baseline", "contents": [
                            {"type": "text", "text": "ความมั่นใจของ AI", "size": "sm",
                             "color": "#888888", "flex": 4},
                            {"type": "text",
                             "text": f"{_conf_word(pred.confidence)} · {pred.confidence*100:.0f}%",
                             "size": "sm", "weight": "bold", "align": "end",
                             "color": "#2A2A2A", "flex": 4}]},
                        _bar(pred.confidence, accent),
                        {"type": "text",
                         "text": "ตัวเลขนี้คือความมั่นใจของ AI ไม่ใช่ความถูกต้องของผล",
                         "size": "xxs", "color": "#B0B0B0", "wrap": True}]},
                    *([_panel_box(panel)] if panel else []),
                    {"type": "separator", "color": "#EEEEEE"},
                    {"type": "text", "text": "ℹ️ " + disclaimer, "wrap": True,
                     "size": "xxs", "color": "#AAAAAA"},
                ],
            },
            "footer": {
                "type": "box", "layout": "vertical", "spacing": "sm",
                "paddingAll": "18px", "paddingTop": "0px", "contents": footer,
            },
            "styles": {"header": {"separator": False}},
    }

    # attach a second bubble linking the finding to systemic health (the
    # research-cited differentiator). Result stays first; carousel only if links.
    bubbles = [result_bubble]
    sysb = _systemic_bubble(pred.label)
    if sysb is not None:
        bubbles.append(sysb)
    contents = bubbles[0] if len(bubbles) == 1 else {
        "type": "carousel", "contents": bubbles}
    return {"type": "flex",
            "altText": f"ผลการคัดกรอง: {triage.title}", "contents": contents}


_STRENGTH = {
    "strong": ("หลักฐานชัดเจน", "#D64545"),
    "moderate": ("หลักฐานปานกลาง", "#E8A317"),
    "emerging": ("หลักฐานเบื้องต้น", "#8A8A8A"),
}


def _systemic_bubble(label: str) -> dict | None:
    """A cited 'how this links to whole-body health' bubble for a condition.
    Returns None when the condition has no documented systemic links."""
    info = oral_systemic.info_for(label)
    if not info.links:
        return None

    link_rows = []
    for ln in info.links[:3]:
        badge_txt, badge_col = _STRENGTH.get(ln.strength, _STRENGTH["emerging"])
        link_rows.append({
            "type": "box", "layout": "vertical", "spacing": "xs",
            "paddingBottom": "10px",
            "contents": [
                {"type": "box", "layout": "baseline", "spacing": "sm", "contents": [
                    {"type": "text", "text": "● " + ln.system, "size": "sm",
                     "weight": "bold", "color": "#2A2A2A", "flex": 5},
                    {"type": "text", "text": badge_txt, "size": "xxs",
                     "color": badge_col, "align": "end", "flex": 4}]},
                {"type": "text", "text": ln.note, "size": "xs", "color": "#555555",
                 "wrap": True},
            ],
        })

    cites = sorted({oral_systemic.citation_text(ln) for ln in info.links[:3]})
    cite_rows = [{"type": "text", "text": "• " + c, "size": "xxs",
                  "color": "#AAAAAA", "wrap": True} for c in cites]

    return {
        "type": "bubble", "size": "mega",
        "header": {
            "type": "box", "layout": "vertical", "backgroundColor": "#0E5A44",
            "paddingAll": "20px", "spacing": "xs",
            "contents": [
                {"type": "text", "text": "🩺 เชื่อมโยงกับสุขภาพร่างกาย",
                 "color": "#FFFFFF", "size": "lg", "weight": "bold", "wrap": True},
                {"type": "text", "text": info.th_name, "color": "#CFEBDF",
                 "size": "sm", "wrap": True},
            ],
        },
        "body": {
            "type": "box", "layout": "vertical", "paddingAll": "20px", "spacing": "sm",
            "contents": [
                # visual "chain": this condition -> systemic diseases it links to
                {"type": "box", "layout": "vertical", "backgroundColor": "#F4F6F5",
                 "cornerRadius": "12px", "paddingAll": "14px",
                 "contents": [
                    {"type": "text",
                     "text": info.th_name.split(" (")[0] + " → "
                             + " → ".join(ln.system for ln in info.links[:3]),
                     "size": "md", "weight": "bold", "color": "#0E5A44",
                     "wrap": True}]},
                {"type": "text",
                 "text": "โรค/ภาวะนี้มีงานวิจัยเชื่อมโยงกับโรคทางร่างกาย ดังนี้",
                 "size": "xs", "color": "#888888", "wrap": True},
                *link_rows,
                {"type": "separator", "color": "#EEEEEE"},
                {"type": "text", "text": "อ้างอิงงานวิจัย", "size": "xxs",
                 "weight": "bold", "color": "#888888"},
                *cite_rows,
                {"type": "text",
                 "text": "เป็นความสัมพันธ์จากงานวิจัย ไม่ใช่การวินิจฉัยรายบุคคล",
                 "size": "xxs", "color": "#B0B0B0", "wrap": True},
            ],
        },
        "footer": {
            "type": "box", "layout": "vertical", "paddingAll": "16px",
            "paddingTop": "0px", "contents": [
                {"type": "button", "style": "primary", "color": "#0E5A44",
                 "height": "md", "action": {"type": "message",
                 "label": "นัดหมาย / ปรึกษา อสม.", "text": "ขอนัดหมาย"}}],
        },
    }


# ==================================================================
# Appointment / consult flow — makes the referral feel like a real
# clinical booking (a screening tool must hand off to a human).
# All specifics below are ILLUSTRATIVE demo data, labelled as such.
# ==================================================================
_GREEN = "#1E8E5A"
_INK = "#2A2A2A"
_SUB = "#888888"

_TH_MONTHS = ["", "ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
              "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
_TH_DOW = ["จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์", "อาทิตย์"]

# mock provider + facility shown on the card (replace with real data later)
_CLINIC = "คลินิกทันตกรรม รพ.สต. ใกล้บ้าน"
_DENTIST = "ทพญ. สมหญิง ใจดี"
_DENTIST_ROLE = "ทันตแพทย์ · งานคัดกรองมะเร็งช่องปาก"


def _next_slot(days: int = 3) -> str:
    """A plausible next weekday appointment date in Thai (BE year)."""
    d = datetime.now() + timedelta(days=days)
    while d.weekday() >= 5:          # roll Sat/Sun forward to Monday
        d += timedelta(days=1)
    return f"{_TH_DOW[d.weekday()]} {d.day} {_TH_MONTHS[d.month]} {d.year + 543}"


def _ref_no() -> str:
    return "SB" + datetime.now().strftime("%y%m%d") + "-" + f"{random.randint(0, 999):03d}"


def _kv(icon: str, label: str, value: str) -> dict:
    return {
        "type": "box", "layout": "baseline", "spacing": "sm",
        "contents": [
            {"type": "text", "text": f"{icon} {label}", "size": "sm",
             "color": _SUB, "flex": 3},
            {"type": "text", "text": value, "size": "sm", "color": _INK,
             "weight": "bold", "flex": 6, "wrap": True},
        ],
    }


def _maps_url(query: str) -> str:
    return "https://www.google.com/maps/search/" + quote(query)


def build_appointment_flex(base_url: str = "") -> dict:
    """Doctor-style appointment card: provider profile + next slot + prep."""
    slot = _next_slot()
    return {
        "type": "flex",
        "altText": "นัดหมายปรึกษาทันตแพทย์",
        "contents": {
            "type": "bubble", "size": "mega",
            "header": {
                "type": "box", "layout": "vertical", "backgroundColor": _GREEN,
                "paddingAll": "20px", "spacing": "xs",
                "contents": [
                    {"type": "text", "text": "🏥 นัดหมายปรึกษาทันตแพทย์",
                     "color": "#FFFFFF", "size": "xl", "weight": "bold", "wrap": True},
                    {"type": "text", "text": "ระบบคัดกรอง Smile Buddy",
                     "color": "#EAF7F0", "size": "sm"},
                ],
            },
            "body": {
                "type": "box", "layout": "vertical", "spacing": "md",
                "paddingAll": "20px",
                "contents": [
                    # provider profile row
                    {"type": "box", "layout": "horizontal", "spacing": "md",
                     "contents": [
                        {"type": "box", "layout": "vertical", "width": "56px",
                         "height": "56px", "backgroundColor": "#E8F6EF",
                         "cornerRadius": "28px", "justifyContent": "center",
                         "contents": [{"type": "text", "text": "👩‍⚕️", "size": "xxl",
                                       "align": "center", "gravity": "center"}]},
                        {"type": "box", "layout": "vertical", "flex": 5,
                         "justifyContent": "center", "contents": [
                            {"type": "text", "text": _DENTIST, "size": "md",
                             "weight": "bold", "color": _INK, "wrap": True},
                            {"type": "text", "text": _DENTIST_ROLE, "size": "xs",
                             "color": _SUB, "wrap": True}]},
                     ]},
                    {"type": "separator"},
                    # appointment details
                    _kv("📅", "วันนัด", slot),
                    _kv("🕘", "เวลา", "09:30 น."),
                    _kv("📍", "สถานที่", _CLINIC),
                    # prep box
                    {"type": "box", "layout": "vertical", "backgroundColor": "#E8F6EF",
                     "cornerRadius": "12px", "paddingAll": "14px", "spacing": "xs",
                     "contents": [
                        {"type": "text", "text": "เตรียมตัวก่อนพบแพทย์",
                         "size": "sm", "weight": "bold", "color": "#1E6E48"},
                        {"type": "text", "text": "• นำบัตรประชาชนมาด้วย",
                         "size": "sm", "color": _INK, "wrap": True},
                        {"type": "text", "text": "• งดสูบบุหรี่/เคี้ยวหมากก่อนตรวจ",
                         "size": "sm", "color": _INK, "wrap": True},
                        {"type": "text", "text": "• นำผลคัดกรองนี้แสดงต่อเจ้าหน้าที่",
                         "size": "sm", "color": _INK, "wrap": True}]},
                    {"type": "text",
                     "text": "ตัวอย่างระบบนัดหมาย (เดโม) — โปรดยืนยันกับสถานพยาบาลจริง",
                     "size": "xs", "color": "#AAAAAA", "wrap": True},
                ],
            },
            "footer": {
                "type": "box", "layout": "vertical", "spacing": "sm",
                "paddingAll": "16px", "paddingTop": "0px", "contents": [
                    {"type": "button", "style": "primary", "color": _GREEN,
                     "height": "md", "action": {"type": "message",
                     "label": "ยืนยันนัดหมาย", "text": "ยืนยันนัดหมาย"}},
                    {"type": "button", "style": "secondary", "height": "md",
                     "action": {"type": "message", "label": "ปรึกษาเจ้าหน้าที่ อสม.",
                     "text": "ปรึกษาเจ้าหน้าที่"}},
                ],
            },
        },
    }


def build_appointment_confirmed_flex(base_url: str = "") -> dict:
    """Post-confirm card with a reference number — reads as an official booking."""
    slot = _next_slot()
    ref = _ref_no()
    return {
        "type": "flex",
        "altText": f"ยืนยันนัดหมายสำเร็จ ({ref})",
        "contents": {
            "type": "bubble", "size": "mega",
            "header": {
                "type": "box", "layout": "vertical", "backgroundColor": _GREEN,
                "paddingAll": "22px", "spacing": "xs",
                "contents": [
                    {"type": "text", "text": "✅ ยืนยันนัดหมายสำเร็จ",
                     "color": "#FFFFFF", "size": "xl", "weight": "bold", "wrap": True},
                    {"type": "text", "text": f"เลขที่นัด {ref}",
                     "color": "#EAF7F0", "size": "sm"},
                ],
            },
            "body": {
                "type": "box", "layout": "vertical", "spacing": "md",
                "paddingAll": "20px",
                "contents": [
                    _kv("👩‍⚕️", "แพทย์", _DENTIST),
                    _kv("📅", "วันนัด", slot),
                    _kv("🕘", "เวลา", "09:30 น."),
                    _kv("📍", "สถานที่", _CLINIC),
                    {"type": "separator"},
                    {"type": "text",
                     "text": "กรุณามาก่อนเวลานัด 15 นาที และนำบัตรประชาชนมาด้วย",
                     "size": "sm", "color": _INK, "wrap": True},
                    {"type": "text",
                     "text": "ตัวอย่างระบบนัดหมาย (เดโม) — ไม่ใช่การนัดหมายจริง",
                     "size": "xs", "color": "#AAAAAA", "wrap": True},
                ],
            },
            "footer": {
                "type": "box", "layout": "vertical", "spacing": "sm",
                "paddingAll": "16px", "paddingTop": "0px", "contents": [
                    {"type": "button", "style": "primary", "color": _GREEN,
                     "height": "md", "action": {"type": "uri",
                     "label": "หาสถานพยาบาลใกล้ฉัน",
                     "uri": _maps_url("คลินิกทันตกรรม รพ.สต. ใกล้ฉัน")}},
                ],
            },
        },
    }


def build_consult_flex(base_url: str = "") -> dict:
    """Acknowledge a consult request — a human (อสม.) will follow up."""
    ref = _ref_no()
    return {
        "type": "flex",
        "altText": "รับเรื่องปรึกษาแล้ว",
        "contents": {
            "type": "bubble",
            "body": {
                "type": "box", "layout": "vertical", "spacing": "md",
                "paddingAll": "20px",
                "contents": [
                    {"type": "text", "text": "📞 รับเรื่องปรึกษาแล้ว",
                     "size": "xl", "weight": "bold", "color": _GREEN, "wrap": True},
                    {"type": "text",
                     "text": "เจ้าหน้าที่ / อสม. ในพื้นที่จะติดต่อกลับภายใน 24 ชม. "
                             "เพื่อประเมินและนัดหมายตรวจยืนยัน",
                     "size": "md", "color": _INK, "wrap": True},
                    {"type": "box", "layout": "vertical", "backgroundColor": "#E8F6EF",
                     "cornerRadius": "12px", "paddingAll": "14px",
                     "contents": [_kv("🎫", "เลขคำร้อง", ref)]},
                    {"type": "text",
                     "text": "หากมีอาการเจ็บ/เลือดออก/ก้อนโตเร็ว ควรพบแพทย์ทันที",
                     "size": "xs", "color": "#AAAAAA", "wrap": True},
                ],
            },
            "footer": {
                "type": "box", "layout": "vertical", "paddingAll": "16px",
                "paddingTop": "0px", "contents": [
                    {"type": "button", "style": "primary", "color": _GREEN,
                     "height": "md", "action": {"type": "message",
                     "label": "นัดหมายทันตแพทย์", "text": "ขอนัดหมาย"}},
                ],
            },
        },
    }


def build_facility_flex(base_url: str = "") -> dict:
    """Nearby-facility card with a Google Maps deep link."""
    return {
        "type": "flex",
        "altText": "หาสถานพยาบาลใกล้คุณ",
        "contents": {
            "type": "bubble", "size": "mega",
            "header": {
                "type": "box", "layout": "vertical", "backgroundColor": _GREEN,
                "paddingAll": "20px", "contents": [
                    {"type": "text", "text": "📍 สถานพยาบาลใกล้คุณ",
                     "color": "#FFFFFF", "size": "xl", "weight": "bold", "wrap": True}]},
            "body": {
                "type": "box", "layout": "vertical", "spacing": "md",
                "paddingAll": "20px",
                "contents": [
                    {"type": "text",
                     "text": "กดปุ่มด้านล่างเพื่อค้นหาคลินิกทันตกรรม / โรงพยาบาล "
                             "ที่ใกล้ตำแหน่งของคุณบนแผนที่",
                     "size": "md", "color": _INK, "wrap": True},
                    {"type": "box", "layout": "vertical", "backgroundColor": "#E8F6EF",
                     "cornerRadius": "12px", "paddingAll": "14px", "spacing": "xs",
                     "contents": [
                        {"type": "text", "text": "แนะนำให้ไป:", "size": "sm",
                         "weight": "bold", "color": "#1E6E48"},
                        {"type": "text",
                         "text": "• รพ.สต. หรือ คลินิกทันตกรรมใกล้บ้าน",
                         "size": "sm", "color": _INK, "wrap": True},
                        {"type": "text",
                         "text": "• โรงพยาบาลชุมชน (แผนกทันตกรรม)",
                         "size": "sm", "color": _INK, "wrap": True}]},
                ],
            },
            "footer": {
                "type": "box", "layout": "vertical", "spacing": "sm",
                "paddingAll": "16px", "paddingTop": "0px", "contents": [
                    {"type": "button", "style": "primary", "color": _GREEN,
                     "height": "md", "action": {"type": "uri",
                     "label": "เปิดแผนที่ค้นหา",
                     "uri": _maps_url("คลินิกทันตกรรม โรงพยาบาล ใกล้ฉัน")}},
                    {"type": "button", "style": "secondary", "height": "md",
                     "action": {"type": "message", "label": "นัดหมายทันตแพทย์",
                     "text": "ขอนัดหมาย"}},
                ],
            },
        },
    }


def route_text(text: str, base_url: str) -> dict | None:
    """Map an inbound text (rich-menu tap or typed) to the right Flex payload.
    Returns None for anything unrecognized so the bot stays SILENT on typos /
    random text (elderly-friendly: no confusing wall of cards for a mistype).
    Order matters: check specific phrases before generic substrings."""
    t = (text or "").strip()
    if "วิธีใช้" in t:
        return build_help_flex(base_url)
    if "ยืนยันนัดหมาย" in t:
        return build_appointment_confirmed_flex(base_url)
    if "ปรึกษาเจ้าหน้าที่" in t or "ปรึกษา อสม" in t:
        return build_consult_flex(base_url)
    if "นัดหมาย" in t:                       # "ขอนัดหมาย", "นัดหมาย..."
        return build_appointment_flex(base_url)
    if "สถานพยาบาล" in t:
        return build_facility_flex(base_url)
    if "สแกน" in t:                          # "เริ่มสแกน" (menu tap or typed)
        return build_scan_flex(base_url)
    return None                              # unrecognized -> stay silent
