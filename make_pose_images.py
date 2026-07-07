"""Generate simple, friendly pose illustrations for the how-to guide.

Two flat cartoon faces showing the capture poses:
  pose_ee.png -> "อี": smile wide, show teeth + gums
  pose_aa.png -> "อ้า": open mouth, show tongue

Drawn with PIL primitives (no assets). 20:13 ratio to fit a LINE Flex hero.
"""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

import config

W, H = 1040, 676
BG = "#EAF7F0"
SKIN = "#FFD9A8"
SKIN_LINE = "#E9B27C"
LIP = "#D98089"
DARK = "#33413B"
FONT = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"


def _font(sz):
    try:
        return ImageFont.truetype(FONT, sz)
    except Exception:
        return ImageFont.load_default()


def _center(d, cx, cy, text, font, fill):
    b = d.textbbox((0, 0), text, font=font)
    d.text((cx - (b[2] - b[0]) / 2, cy - (b[3] - b[1]) / 2 - b[1] / 2),
           text, fill=fill, font=font)


def _face(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SKIN, outline=SKIN_LINE, width=6)
    # eyes
    for ex in (cx - r * 0.42, cx + r * 0.42):
        d.ellipse([ex - 26, cy - r * 0.28 - 26, ex + 26, cy - r * 0.28 + 26], fill=DARK)


def _badge(d, cx, top, label, hint):
    _center(d, cx, top, label, _font(76), "#1E6E48")
    _center(d, cx, top + 74, hint, _font(40), "#4A5A52")


def pose_ee():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    cx, cy, r = W // 2, 250, 210
    _face(d, cx, cy, r)
    # wide smiling mouth: gum strip (top) + white teeth
    mx0, mx1, my0, my1 = cx - 150, cx + 150, cy + 70, cy + 165
    d.rounded_rectangle([mx0, my0, mx1, my1], radius=40, fill=LIP)       # lips
    d.rounded_rectangle([mx0 + 16, my0 + 14, mx1 - 16, my1 - 16], radius=26, fill="#FFFFFF")
    d.rectangle([mx0 + 16, my0 + 14, mx1 - 16, my0 + 42], fill="#F3B6BE")  # gum line
    for i in range(1, 5):                                                 # teeth gaps
        x = mx0 + 16 + i * ((mx1 - mx0 - 32) / 5)
        d.line([x, my0 + 42, x, my1 - 16], fill="#E4E4E4", width=5)
    _badge(d, cx, 540, "ท่า \"อี\"", "ยิ้มกว้าง ให้เห็นฟันและเหงือก")
    img.save(config.STATIC_DIR / "pose_ee.png")


def pose_aa():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    cx, cy, r = W // 2, 250, 210
    _face(d, cx, cy, r)
    # open mouth: dark oval, teeth arc on top, tongue at bottom
    mx0, mx1, my0, my1 = cx - 130, cx + 130, cy + 55, cy + 200
    d.ellipse([mx0, my0, mx1, my1], fill="#7A2E33")                       # open cavity
    d.chord([mx0 + 10, my0 - 20, mx1 - 10, my0 + 90], 180, 360, fill="#FFFFFF")  # upper teeth
    d.ellipse([cx - 78, my1 - 110, cx + 78, my1 - 6], fill=LIP)           # tongue
    _badge(d, cx, 560, "ท่า \"อ้า\"", "อ้าปากกว้าง แลบลิ้น ให้เห็นลิ้น")
    img.save(config.STATIC_DIR / "pose_aa.png")


def main():
    pose_ee()
    pose_aa()
    for p in ("pose_ee.png", "pose_aa.png"):
        print(f"wrote {config.STATIC_DIR / p}")


if __name__ == "__main__":
    main()
