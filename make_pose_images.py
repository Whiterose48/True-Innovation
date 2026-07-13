"""Generate clear 'how to photograph your mouth' guide images for the how-to /
scan cards. Elderly-friendly: a camera framing bracket, a big detailed mouth in
the correct pose, a pose badge, and a large label + lighting tip.

  pose_ee.png -> "อี": smile wide, show teeth + gums
  pose_aa.png -> "อ้า": open mouth, show tongue

Drawn with PIL primitives (no external assets). 20:13 ratio to fit a Flex hero.
Run:  python make_pose_images.py
"""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

import config

W, H = 1040, 676
GREEN = "#1E8E5A"
GREEN_DK = "#156E48"
INK = "#2A3A33"
SUB = "#5A6B62"
LIP = "#D46A74"
LIP_DK = "#B84E59"
GUM = "#E8909B"
TOOTH = "#FFFFFF"
TOOTH_LINE = "#E2E6E4"
TONGUE = "#E0727C"
TONGUE_MID = "#C85862"
CAVITY = "#6E2A30"
FONT = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"


def _font(sz: int):
    try:
        return ImageFont.truetype(FONT, sz)
    except Exception:
        return ImageFont.load_default()


def _center(d, cx, cy, text, font, fill):
    b = d.textbbox((0, 0), text, font=font)
    d.text((cx - (b[2] - b[0]) / 2, cy - (b[3] - b[1]) / 2 - b[1] / 2),
           text, fill=fill, font=font)


def _bg(d):
    """Soft vertical green gradient."""
    top, bot = (0xF1, 0xFA, 0xF6), (0xDD, 0xF1, 0xE8)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)],
               fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))


def _card(d):
    """White rounded card with a soft shadow + camera framing brackets."""
    x0, y0, x1, y1 = 90, 70, W - 90, H - 70
    d.rounded_rectangle([x0 + 8, y0 + 12, x1 + 8, y1 + 12], radius=40,
                        fill="#C9DED4")                       # shadow
    d.rounded_rectangle([x0, y0, x1, y1], radius=40, fill="#FFFFFF")
    # green corner brackets = "line up your mouth in the frame"
    L, T = 46, 10
    for (bx, by, sx, sy) in [(x0, y0, 1, 1), (x1, y0, -1, 1),
                             (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        ox, oy = bx + sx * 34, by + sy * 34
        d.line([(ox, oy), (ox + sx * L, oy)], fill=GREEN, width=T)
        d.line([(ox, oy), (ox, oy + sy * L)], fill=GREEN, width=T)
    return (x0, y0, x1, y1)


def _badge(d, cx, cy, txt):
    d.ellipse([cx - 54, cy - 54, cx + 54, cy + 54], fill=GREEN)
    _center(d, cx, cy, txt, _font(52), "#FFFFFF")


def _teeth_row(d, x0, x1, y0, y1, n=7, down=False):
    w = (x1 - x0) / n
    for i in range(n):
        tx0 = x0 + i * w
        pad = w * 0.10
        r = 16
        if down:
            d.rounded_rectangle([tx0 + pad, y0, tx0 + w - pad, y1], radius=r,
                                fill=TOOTH, outline=TOOTH_LINE, width=3)
        else:
            d.rounded_rectangle([tx0 + pad, y0, tx0 + w - pad, y1], radius=r,
                                fill=TOOTH, outline=TOOTH_LINE, width=3)


def pose_ee():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    _bg(d)
    x0, y0, x1, y1 = _card(d)
    cx = W // 2

    # big wide smile: lips frame + gums + two rows of teeth
    mx0, mx1, my0, my1 = cx - 250, cx + 250, 178, 398
    d.rounded_rectangle([mx0 - 22, my0 - 22, mx1 + 22, my1 + 22], radius=120,
                        fill=LIP, outline=LIP_DK, width=6)              # lips
    d.rounded_rectangle([mx0, my0, mx1, my1], radius=90, fill=CAVITY)   # inside
    # upper gum + teeth
    d.rounded_rectangle([mx0 + 8, my0 + 6, mx1 - 8, my0 + 70], radius=40, fill=GUM)
    _teeth_row(d, mx0 + 16, mx1 - 16, my0 + 48, my0 + 128, n=8)
    # lower teeth
    _teeth_row(d, mx0 + 30, mx1 - 30, my1 - 120, my1 - 40, n=7, down=True)

    _badge(d, mx0 + 20, my0 + 10, "อี")
    _center(d, cx, 478, "ท่า “อี”", _font(82), GREEN_DK)
    _center(d, cx, 546, "ยิ้มกว้าง ให้เห็นฟันบน-ล่าง และเหงือก", _font(38), INK)
    _center(d, cx, 596, "ถ่ายในที่แสงสว่าง ให้ปากเต็มกรอบ", _font(32), SUB)
    img.save(config.STATIC_DIR / "pose_ee.png")


def pose_aa():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    _bg(d)
    x0, y0, x1, y1 = _card(d)
    cx = W // 2

    # wide-open mouth: lips oval -> dark cavity -> upper teeth arc -> big tongue
    mx0, mx1, my0, my1 = cx - 235, cx + 235, 168, 448
    d.ellipse([mx0 - 20, my0 - 20, mx1 + 20, my1 + 20], fill=LIP, outline=LIP_DK, width=6)
    d.ellipse([mx0, my0, mx1, my1], fill=CAVITY)                       # cavity
    d.chord([mx0 + 16, my0 - 30, mx1 - 16, my0 + 120], 180, 360, fill=TOOTH,
            outline=TOOTH_LINE, width=3)                              # upper teeth
    for i in range(1, 8):                                            # tooth gaps
        x = mx0 + 16 + i * ((mx1 - mx0 - 32) / 8)
        d.line([x, my0 + 6, x, my0 + 78], fill=TOOTH_LINE, width=3)
    # big tongue filling the lower cavity
    d.ellipse([cx - 150, my1 - 210, cx + 150, my1 - 8], fill=TONGUE)
    d.line([cx, my1 - 190, cx, my1 - 40], fill=TONGUE_MID, width=8)   # midline

    _badge(d, mx0 + 20, my0 + 6, "อ้า")
    _center(d, cx, 512, "ท่า “อ้า”", _font(82), GREEN_DK)
    _center(d, cx, 580, "อ้าปากกว้าง แลบลิ้น ให้เห็นลิ้นชัดๆ", _font(38), INK)
    _center(d, cx, 630, "ถ่ายในที่แสงสว่าง ให้ปากเต็มกรอบ", _font(32), SUB)
    img.save(config.STATIC_DIR / "pose_aa.png")


def main():
    pose_ee()
    pose_aa()
    for p in ("pose_ee.png", "pose_aa.png"):
        print(f"wrote {config.STATIC_DIR / p}")


if __name__ == "__main__":
    main()
