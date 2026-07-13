"""Oral-condition -> systemic-health knowledge layer (the project's differentiator).

This is deliberately NOT a model. It is a curated, citation-backed mapping from a
detected oral condition to its established links with SYSTEMIC (whole-body) disease,
in plain Thai, with a clear action. Keeping it rule-based (not ML) means every claim
is traceable to a source and cannot be hallucinated — which is exactly what a health
tool needs.

IMPORTANT framing for honesty:
  - These are ASSOCIATIONS reported in the literature, not proof of cause in an
    individual, and NOT a diagnosis. Every card routes the user to a professional.
  - The oral-systemic science itself is well-established (AHA/EFP consensus, umbrella
    reviews) — it is not "new". The novelty of this product is packaging it into an
    accessible community screening flow, not the science.

Sources (see SOURCES): periodontitis<->diabetes, periodontitis->CVD,
OPMD->oral cancer transformation, poor oral hygiene->aspiration pneumonia (elderly).
"""
from __future__ import annotations

from dataclasses import dataclass, field


SOURCES = {
    "perio_dm_umbrella": "Umbrella review, periodontitis & noncommunicable disease, NCBI PMC12474539 (2024)",
    "perio_dm_meta": "Bidirectional perio–diabetes cohort meta-analysis, NCBI PMC8249442 (incident DM RR≈1.26)",
    "perio_cvd_consensus": "Periodontitis & CVD Consensus Report (EFP/WHF), Global Heart PMC7218770",
    "perio_cvd_aha": "AHA Scientific Statement, periodontal disease & ASCVD (Circulation, 2025)",
    "opmd_transform": "Malignant transformation of oral leukoplakia, meta-analysis, NCBI PMC11808172 (~6.6–9.7%)",
    "pneumonia_elderly": "Oral hygiene & aspiration pneumonia in older people, Age & Ageing 50(1):81 (2020)",
    "candidiasis_dm": "Diabetes & oral candidiasis, J Global Oral Health; Oral Candidiasis, StatPearls NBK545282",
    "glossitis_b12": "Vitamin B12/iron deficiency & atrophic glossitis, BMC Oral Health PMC9617421",
    "cheilitis_nutrition": "Angular cheilitis — nutritional/candidal etiology, StatPearls NBK536929",
    "olp_transform": "Malignant transformation of oral lichen planus ~1.1–1.4%, meta-analysis NCBI PMC10177058",
}


@dataclass
class SystemicLink:
    system: str            # affected body system, Thai
    note: str              # plain-Thai association note (hedged, with a figure)
    strength: str          # "strong" | "moderate" | "emerging"
    source_key: str        # -> SOURCES


@dataclass
class ConditionInfo:
    key: str
    th_name: str           # condition name shown to the user
    summary: str           # one-line plain-Thai description
    action: str            # the single clear next step
    urgent: bool = False
    links: list[SystemicLink] = field(default_factory=list)


# key must match the classifier's output labels (lowercased). Add/rename as the
# multi-disease model's label set grows.
CONDITIONS: dict[str, ConditionInfo] = {
    "healthy": ConditionInfo(
        "healthy", "ไม่พบสัญญาณเสี่ยงจากภาพนี้",
        "ภาพนี้ยังไม่พบลักษณะที่น่ากังวล",
        "ดูแลช่องปากตามปกติ ตรวจซ้ำหากมีแผล/ก้อน/ปื้นขาว-แดงที่ไม่หายใน 2 สัปดาห์",
    ),
    "gingivitis": ConditionInfo(
        "gingivitis", "เหงือกอักเสบ / ปริทันต์",
        "เหงือกอักเสบจากคราบจุลินทรีย์ ถ้าปล่อยไว้ลุกลามเป็นโรคปริทันต์",
        "แปรงฟันให้สะอาด ใช้ไหมขัดฟัน และพบทันตแพทย์ขูดหินปูน",
        links=[
            SystemicLink("เบาหวาน",
                "โรคปริทันต์กับเบาหวานสัมพันธ์กันสองทาง — ผู้เป็นปริทันต์มีความเสี่ยงเบาหวานเพิ่ม (RR≈1.26) และการรักษาปริทันต์ช่วยลด HbA1c ได้ราว 0.4%",
                "strong", "perio_dm_meta"),
            SystemicLink("หัวใจและหลอดเลือด",
                "โรคปริทันต์รุนแรงสัมพันธ์กับความเสี่ยงโรคหัวใจและหลอดเลือดเพิ่มขึ้น (AHA/EFP consensus)",
                "moderate", "perio_cvd_consensus"),
            SystemicLink("ปอดอักเสบ (ผู้สูงอายุ)",
                "สุขอนามัยช่องปากไม่ดีเพิ่มเชื้อก่อโรค เสี่ยงปอดอักเสบจากการสำลักในผู้สูงอายุ การดูแลช่องปากช่วยลดความเสี่ยง",
                "moderate", "pneumonia_elderly"),
        ],
    ),
    "calculus": ConditionInfo(
        "calculus", "หินปูน (หินน้ำลาย)",
        "คราบแข็งเกาะฟัน เป็นตัวเร่งให้เกิดโรคปริทันต์",
        "พบทันตแพทย์เพื่อขูดหินปูน แปรงฟันวันละ 2 ครั้งและใช้ไหมขัดฟัน",
        links=[
            SystemicLink("เบาหวาน / หัวใจ",
                "หินปูนนำไปสู่โรคปริทันต์ ซึ่งสัมพันธ์กับเบาหวานและโรคหัวใจและหลอดเลือด",
                "moderate", "perio_dm_umbrella"),
        ],
    ),
    "caries": ConditionInfo(
        "caries", "ฟันผุ",
        "เนื้อฟันถูกทำลายจากกรดของแบคทีเรีย ถ้าลุกลามถึงโพรงประสาทจะปวดและติดเชื้อ",
        "พบทันตแพทย์เพื่ออุดฟัน ลดของหวาน และแปรงฟันด้วยยาสีฟันฟลูออไรด์",
        links=[
            SystemicLink("การติดเชื้อลุกลาม",
                "ฟันผุที่ไม่รักษาอาจติดเชื้อถึงรากฟันและเนื้อเยื่อรอบข้าง",
                "emerging", "perio_dm_umbrella"),
        ],
    ),
    "ulcer": ConditionInfo(
        "ulcer", "แผลในช่องปาก",
        "แผลส่วนใหญ่หายเองใน 1–2 สัปดาห์ แต่แผลเรื้อรังที่ไม่หายเป็นสัญญาณเตือน",
        "ถ้าแผลไม่หายใน 2 สัปดาห์ ควรพบทันตแพทย์เพื่อตรวจแยกโรค",
        links=[
            SystemicLink("มะเร็งช่องปาก",
                "แผลเรื้อรังที่ไม่หายเกิน 2 สัปดาห์ ควรตรวจแยกมะเร็งช่องปาก",
                "moderate", "opmd_transform"),
        ],
    ),
    "opmd": ConditionInfo(
        "opmd", "รอยโรคก่อนมะเร็ง (OPMD)",
        "ปื้นขาว/แดง (เช่น ลิวโคเพลเกีย) ที่อาจพัฒนาเป็นมะเร็งได้",
        "พบทันตแพทย์เพื่อตรวจยืนยันภายใน 1–2 สัปดาห์ และงดบุหรี่/หมาก",
        urgent=False,   # refer/watch (yellow), not an emergency like OSCC
        links=[
            SystemicLink("มะเร็งช่องปาก",
                "ลิวโคเพลเกียมีอัตราการกลายเป็นมะเร็งราว 6.6–9.7% ยิ่งสูบบุหรี่/มีดิสพลาเซียยิ่งเสี่ยง",
                "strong", "opmd_transform"),
        ],
    ),
    "oscc": ConditionInfo(
        "oscc", "สัญญาณเสี่ยงมะเร็งช่องปาก",
        "พบลักษณะที่มีความเสี่ยงสูง ควรตรวจวินิจฉัยยืนยันโดยเร็ว",
        "พบทันตแพทย์/แพทย์เฉพาะทางโดยเร็วที่สุด",
        urgent=True,
        links=[
            SystemicLink("การลุกลาม/แพร่กระจาย",
                "มะเร็งช่องปากยิ่งพบเร็วยิ่งรักษาได้ผลดี การวินิจฉัยล่าช้าเพิ่มความรุนแรง",
                "strong", "opmd_transform"),
        ],
    ),
    "discoloration": ConditionInfo(
        "discoloration", "ฟันเปลี่ยนสี",
        "คราบสีจากอาหาร บุหรี่ หรือหินปูน ส่วนใหญ่เป็นเรื่องความสวยงาม",
        "ขูดหินปูน/ขัดฟัน ลดชา-กาแฟ-บุหรี่",
        links=[
            SystemicLink("ปัจจัยเสี่ยงบุหรี่",
                "คราบจากบุหรี่เป็นสัญญาณการสูบ ซึ่งเป็นปัจจัยเสี่ยงหลักของมะเร็งช่องปากและโรคปริทันต์",
                "moderate", "opmd_transform"),
        ],
    ),
    "hypodontia": ConditionInfo(
        "hypodontia", "ฟันหายแต่กำเนิด (Hypodontia)",
        "ภาวะฟันไม่ครบตั้งแต่กำเนิด กระทบการเคี้ยวและการเรียงฟัน",
        "พบทันตแพทย์เพื่อวางแผนการรักษา (จัดฟัน/ทดแทนฟัน)",
    ),

    # --- ลิ้น / ปาก / ริมฝีปาก (knowledge layer — ยังไม่มีในโมเดลตรวจภาพ) ---
    "candidiasis": ConditionInfo(
        "candidiasis", "เชื้อราในช่องปาก (ฝ้าขาว)",
        "ฝ้าขาวคล้ายนมที่เช็ดออกได้ พบบ่อยในคนภูมิคุ้มกันต่ำหรือคุมน้ำตาลไม่ดี",
        "พบแพทย์/ทันตแพทย์เพื่อรักษาเชื้อรา และตรวจน้ำตาลในเลือด",
        links=[
            SystemicLink("เบาหวาน",
                "น้ำตาลในเลือดสูงทำให้น้ำลายมีน้ำตาล เชื้อราเติบโตง่าย เชื้อราในช่องปากซ้ำๆ อาจเป็นสัญญาณเบาหวานที่คุมไม่ดี",
                "strong", "candidiasis_dm"),
            SystemicLink("ภูมิคุ้มกันบกพร่อง",
                "พบบ่อยในผู้มีภูมิคุ้มกันต่ำ (เช่น HIV, ยากดภูมิ, สเตียรอยด์นาน) ควรตรวจหาสาเหตุ",
                "moderate", "candidiasis_dm"),
        ],
    ),
    "glossitis": ConditionInfo(
        "glossitis", "ลิ้นอักเสบ / ลิ้นเลี่ยน",
        "ลิ้นแดงเลี่ยน เจ็บแสบ มักสัมพันธ์กับการขาดวิตามิน/ธาตุเหล็ก",
        "พบแพทย์เพื่อตรวจเลือด (ธาตุเหล็ก B12 โฟเลต) และภาวะโลหิตจาง",
        links=[
            SystemicLink("โลหิตจาง / ขาดสารอาหาร",
                "ลิ้นเลี่ยนเป็นสัญญาณคลาสสิกของการขาดธาตุเหล็ก วิตามิน B12 หรือโฟเลต ซึ่งทำให้เกิดโลหิตจางได้",
                "strong", "glossitis_b12"),
        ],
    ),
    "angular_cheilitis": ConditionInfo(
        "angular_cheilitis", "มุมปากอักเสบ (ปากนกกระจอก)",
        "แผล/รอยแตกที่มุมปาก มักจากเชื้อรา ร่วมกับการขาดสารอาหาร",
        "พบแพทย์/ทันตแพทย์ ทายาตามสาเหตุ และตรวจภาวะขาดธาตุเหล็ก/วิตามิน",
        links=[
            SystemicLink("ขาดธาตุเหล็ก/วิตามิน B",
                "มุมปากอักเสบเรื้อรังสัมพันธ์กับการขาดธาตุเหล็กและวิตามินบี และการติดเชื้อรา",
                "moderate", "cheilitis_nutrition"),
        ],
    ),
    "lichen_planus": ConditionInfo(
        "lichen_planus", "ไลเคนพลานัสในช่องปาก",
        "รอยลายขาว/แผลเรื้อรังจากภูมิคุ้มกัน ควรติดตามระยะยาว",
        "พบทันตแพทย์เพื่อตรวจยืนยันและติดตามเป็นระยะ",
        links=[
            SystemicLink("มะเร็งช่องปาก (ความเสี่ยงต่ำ)",
                "มีโอกาสกลายเป็นมะเร็งต่ำ ราว 1.1–1.4% แต่ควรติดตามโดยทันตแพทย์",
                "moderate", "olp_transform"),
        ],
    ),
}


def info_for(label: str) -> ConditionInfo:
    """Look up condition info by classifier label (case-insensitive).
    Falls back to a safe 'unknown' card that still routes to a professional."""
    key = (label or "").strip().lower()
    if key in CONDITIONS:
        return CONDITIONS[key]
    return ConditionInfo(
        key or "unknown", label or "ไม่ทราบผล",
        "ระบบไม่แน่ใจกับภาพนี้",
        "แนะนำถ่ายใหม่ในที่แสงดี หรือพบทันตแพทย์เพื่อตรวจยืนยัน",
    )


def citation_text(link: SystemicLink) -> str:
    return SOURCES.get(link.source_key, link.source_key)
