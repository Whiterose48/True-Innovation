"""Create + upload the LINE Rich Menu with a "เริ่มสแกน" button and set it as
the default menu (pj.md section 1 Input Layer).

Generates a simple pastel / flat menu image with PIL (no external asset needed),
uploads it, and registers it. Tapping the button sends the text "เริ่มสแกน",
which the webhook answers with the 2-pose capture guide.

Run (after LINE_CHANNEL_ACCESS_TOKEN is set in .env):
    python setup_richmenu.py
"""
from __future__ import annotations

import io
import os
import sys

from PIL import Image, ImageDraw, ImageFont

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")

# full-size rich menu (more room for large, elderly-friendly targets)
W, H = 2500, 1686
SPLIT = 1090  # y where the big scan zone ends and the help zone begins

_FONT_PATH = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"


def _font(size: int):
    try:
        return ImageFont.truetype(_FONT_PATH, size)
    except Exception:
        return ImageFont.load_default()


def _center_text(d, cx, cy, text, font, fill):
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text((cx - tw / 2, cy - th / 2 - bbox[1] / 2), text, fill=fill, font=font)


def _camera(d, cx, cy, s, color):
    """Minimal flat camera glyph centered at (cx, cy), scale ~s."""
    body = [cx - s, cy - s * 0.62, cx + s, cy + s * 0.62]
    d.rounded_rectangle(body, radius=int(s * 0.22), fill=color)
    # viewfinder bump
    d.rounded_rectangle([cx - s * 0.42, cy - s * 0.9, cx - s * 0.02, cy - s * 0.55],
                        radius=int(s * 0.12), fill=color)
    # lens (donut: outer color ring already body; punch inner hole with bg tint)
    d.ellipse([cx - s * 0.36, cy - s * 0.36, cx + s * 0.36, cy + s * 0.36],
              fill="#1E8E5A")
    d.ellipse([cx - s * 0.2, cy - s * 0.2, cx + s * 0.2, cy + s * 0.2],
              fill=color)


def _menu_image() -> bytes:
    img = Image.new("RGB", (W, H), "#FFFFFF")   # clean white base
    d = ImageDraw.Draw(img)
    m = 70

    # --- Zone A: primary "เริ่มสแกน" (big green card) ---
    d.rounded_rectangle([m, m, W - m, SPLIT - m // 2], radius=64, fill="#1E8E5A")
    _camera(d, W / 2, 330, 150, "#FFFFFF")
    _center_text(d, W / 2, 620, "เริ่มสแกน", _font(220), "#FFFFFF")
    _center_text(d, W / 2, 820, "ถ่ายภาพช่องปาก ตรวจเบื้องต้น",
                 _font(80), "#EAF7F0")

    # --- Zone B: secondary "วิธีใช้งาน" (soft tinted card) ---
    d.rounded_rectangle([m, SPLIT + m // 2, W - m, H - m], radius=64,
                        fill="#E8F6EF", outline="#1E8E5A", width=6)
    # simple drawn "?" badge to the left of the label (no emoji font needed)
    by = (SPLIT + H) / 2 + 10
    d.ellipse([W / 2 - 470, by - 66, W / 2 - 338, by + 66], outline="#1E6E48", width=10)
    _center_text(d, W / 2 - 404, by, "?", _font(96), "#1E6E48")
    _center_text(d, W / 2 + 40, by, "วิธีใช้งาน", _font(120), "#1E6E48")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def main():
    if not TOKEN:
        sys.exit("LINE_CHANNEL_ACCESS_TOKEN not set. Add it to .env first.")

    from linebot.v3.messaging import (
        Configuration, ApiClient, MessagingApi, MessagingApiBlob,
        RichMenuRequest, RichMenuArea, RichMenuBounds, RichMenuSize,
        MessageAction,
    )

    cfg = Configuration(access_token=TOKEN)
    menu = RichMenuRequest(
        size=RichMenuSize(width=W, height=H),
        selected=True,
        name="oral-screen-menu-v2",
        chat_bar_text="เมนูคัดกรอง",
        areas=[
            # top big card -> start scan
            RichMenuArea(
                bounds=RichMenuBounds(x=0, y=0, width=W, height=SPLIT),
                action=MessageAction(label="เริ่มสแกน", text="เริ่มสแกน"),
            ),
            # bottom card -> how to use
            RichMenuArea(
                bounds=RichMenuBounds(x=0, y=SPLIT, width=W, height=H - SPLIT),
                action=MessageAction(label="วิธีใช้งาน", text="วิธีใช้งาน"),
            ),
        ],
    )

    with ApiClient(cfg) as client:
        api = MessagingApi(client)
        blob = MessagingApiBlob(client)
        rid = api.create_rich_menu(rich_menu_request=menu).rich_menu_id
        print(f"created rich menu: {rid}")
        blob.set_rich_menu_image(rich_menu_id=rid, body=_menu_image(),
                                 _headers={"Content-Type": "image/png"})
        print("uploaded menu image")
        api.set_default_rich_menu(rich_menu_id=rid)
        print("set as default rich menu ✅")


if __name__ == "__main__":
    main()
