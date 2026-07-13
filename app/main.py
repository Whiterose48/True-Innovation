"""FastAPI backend: LINE webhook + a test /predict endpoint.

- /health            liveness
- /predict           multipart image upload -> full pipeline (test without LINE)
- /webhook           LINE Messaging API entrypoint (guarded: only active when
                     LINE_CHANNEL_SECRET + LINE_CHANNEL_ACCESS_TOKEN are set and
                     line-bot-sdk is installed)
"""
from __future__ import annotations

import io
import os

# MUST load .env BEFORE importing config: config reads PUBLIC_BASE_URL /
# LINE_* from os.environ at import time, so loading .env afterwards would be
# too late and the stale hardcoded default URL would win (dead pose images).
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import numpy as np
from PIL import Image
from fastapi import FastAPI, UploadFile, File, Request, HTTPException
from fastapi.staticfiles import StaticFiles

import config

from app.pipeline import run_pipeline
from app import privacy

app = FastAPI(title="Oral Screening Prototype", version="0.1.0")
# serve pose example images (referenced by the how-to Flex over the tunnel)
app.mount("/static", StaticFiles(directory=str(config.STATIC_DIR)), name="static")

LINE_SECRET = os.getenv("LINE_CHANNEL_SECRET")
LINE_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")

if not os.getenv("PUBLIC_BASE_URL"):
    # quick tunnels (trycloudflare/ngrok) mint a NEW url every start — a stale
    # default means broken Flex images + a dead webhook in the LINE console.
    print("[main] WARNING: PUBLIC_BASE_URL not set in .env — Flex images will "
          f"use the stale default {config.PUBLIC_BASE_URL}\n"
          "[main]          run ./start_demo.sh (it writes the fresh tunnel URL "
          "into .env), then update the webhook URL in the LINE console.")


def _read_image(raw: bytes) -> np.ndarray:
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    return np.array(img)


@app.on_event("startup")
def _warm():
    """Load the classifier (and lazily the torch weights) at boot, not on the
    first user's image. A LINE reply_token is valid for ~1 min and one use —
    paying model-load latency mid-request risks blowing that window."""
    from app.inference import get_classifier
    clf = get_classifier()
    print(f"[main] classifier warm ({clf.mode} mode)")


@app.get("/health")
def health():
    from app.inference import get_classifier
    return {"status": "ok", "line_enabled": bool(LINE_SECRET and LINE_TOKEN),
            "model_mode": get_classifier().mode}


@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    """Upload an intraoral image, get QC + triage + Flex JSON back."""
    image = _read_image(await file.read())
    res = run_pipeline(image, user_id="api-test", station="api")
    if res.rejected:
        return {"record_id": res.record_id, "qc": res.qc.as_dict(),
                "rejected": True, "message": res.qc.reason}
    return {
        "record_id": res.record_id,
        "qc": res.qc.as_dict(),
        "prediction": {"label": res.prediction.label,
                       "confidence": res.prediction.confidence,
                       "probs": res.prediction.probs,
                       "mode": res.prediction.mode},
        "triage": {"level": res.triage.level, "title": res.triage.title,
                   "advice": res.triage.advice, "refer": res.triage.refer},
        "flex": res.flex,
    }


# ----------------- LINE webhook (optional) -----------------
_line_ready = False
if LINE_SECRET and LINE_TOKEN:
    try:
        from linebot.v3 import WebhookParser
        from linebot.v3.messaging import (
            Configuration, ApiClient, MessagingApi, MessagingApiBlob,
            ReplyMessageRequest, FlexMessage, FlexContainer, TextMessage,
            QuickReply, QuickReplyItem, MessageAction,
        )
        from linebot.v3.webhooks import (
            MessageEvent, ImageMessageContent, TextMessageContent, FollowEvent)
        from linebot.v3.exceptions import InvalidSignatureError

        def _consent_quick_reply():
            """One-tap consent chips — no typing needed (smooth for judges)."""
            return QuickReply(items=[
                QuickReplyItem(action=MessageAction(label="✅ ยินยอม", text="ยินยอม")),
                QuickReplyItem(action=MessageAction(label="วิธีใช้งาน", text="วิธีใช้งาน")),
            ])

        _parser = WebhookParser(LINE_SECRET)
        _cfg = Configuration(access_token=LINE_TOKEN)
        _line_ready = True
    except Exception as e:  # sdk missing -> webhook disabled, rest still works
        print(f"[main] LINE sdk not available ({e}); /webhook disabled")


@app.post("/webhook")
async def webhook(request: Request):
    if not _line_ready:
        raise HTTPException(503, "LINE not configured (set secret+token, install line-bot-sdk)")
    signature = request.headers.get("X-Line-Signature", "")
    body = (await request.body()).decode("utf-8")
    try:
        events = _parser.parse(body, signature)
    except InvalidSignatureError:
        raise HTTPException(400, "invalid signature")
    except Exception as e:
        # malformed/unsupported payload — log and ack 200 so LINE doesn't retry
        print(f"[webhook] parse error (non-signature): {e}")
        return {"ok": True, "skipped": "unparsable payload"}

    _SCAN_GUIDE = (
        "📸 เริ่มสแกนช่องปาก\n\n"
        "ถ่าย 2 ท่า ในที่แสงสว่าง:\n"
        "1) ท่า \"อี\" — ยิ้มเผยเหงือกและฟัน\n"
        "2) ท่า \"อ้า\" — อ้าปากกว้างเผยลิ้น\n\n"
        "แล้วส่งรูปเข้ามาได้เลย ระบบจะคัดกรองให้ทันที"
    )
    _WELCOME = (
        "สวัสดีค่ะ 🦷 ยินดีต้อนรับสู่ Smile Buddy\n"
        "ผู้ช่วยคัดกรองความเสี่ยงมะเร็งช่องปากเบื้องต้น\n\n"
        "กดเมนู \"เริ่มสแกน\" ด้านล่าง หรือพิมพ์ \"เริ่มสแกน\" เพื่อเริ่มได้เลยค่ะ\n\n"
        "หมายเหตุ: เป็นเครื่องมือคัดกรองเบื้องต้น ไม่ใช่การวินิจฉัยทางการแพทย์"
    )
    _HELP = (
        "📖 วิธีใช้งาน Smile Buddy\n\n"
        "1) กดปุ่ม \"เริ่มสแกน\"\n"
        "2) ถ่ายภาพช่องปาก 2 ท่า ในที่แสงสว่าง\n"
        "     • ท่า \"อี\" — ยิ้มเผยเหงือกและฟัน\n"
        "     • ท่า \"อ้า\" — อ้าปากเผยลิ้น\n"
        "3) ส่งรูปเข้ามา รอผลไม่กี่วินาที\n\n"
        "ผลจะแสดงเป็นสี:\n"
        "🟢 ปกติ   🟡 ควรเฝ้าระวัง   🔴 ควรพบแพทย์\n\n"
        "หากผลเป็น 🟡 หรือ 🔴 แนะนำพบทันตแพทย์เพื่อตรวจยืนยัน"
    )

    with ApiClient(_cfg) as client:
        api = MessagingApi(client)
        blob = MessagingApiBlob(client)
        for ev in events:
            # user just added the bot -> send our own welcome (replaces the
            # default greeting once you disable it in OA Manager)
            if isinstance(ev, FollowEvent):
                # welcome + one-tap consent up front, so scanning is friction-free
                try:
                    api.reply_message(ReplyMessageRequest(
                        reply_token=ev.reply_token,
                        messages=[TextMessage(
                            text=_WELCOME + "\n\nกดปุ่ม \"✅ ยินยอม\" ด้านล่างเพื่อเริ่มใช้งาน",
                            quick_reply=_consent_quick_reply())]))
                except Exception as e:
                    print(f"[webhook] follow reply error: {e}")
                continue
            if not isinstance(ev, MessageEvent):
                continue
            try:
                uid = getattr(ev.source, "user_id", "line-user")
                if isinstance(ev.message, ImageMessageContent):
                    # PDPA gate: no image is downloaded, processed, or stored
                    # until the user has accepted the current privacy notice.
                    if not privacy.has_consent(uid):
                        api.reply_message(ReplyMessageRequest(
                            reply_token=ev.reply_token,
                            messages=[TextMessage(text=privacy.PRIVACY_NOTICE,
                                                  quick_reply=_consent_quick_reply())]))
                        continue
                    raw = blob.get_message_content(ev.message.id)
                    image = _read_image(raw)
                    res = run_pipeline(image, user_id=uid, station="line")
                    if res.rejected:
                        msg = TextMessage(text=f"⚠️ ภาพไม่ผ่านการตรวจสอบ: {res.qc.reason}\nกรุณาถ่ายใหม่ในที่แสงสว่างและให้ชัด")
                    else:
                        msg = FlexMessage(alt_text=res.flex["altText"],
                                          contents=FlexContainer.from_dict(res.flex["contents"]))
                    api.reply_message(ReplyMessageRequest(reply_token=ev.reply_token, messages=[msg]))
                elif isinstance(ev.message, TextMessageContent):
                    text = (ev.message.text or "").strip()
                    # PDPA consent + erasure commands
                    if "ยินยอม" in text:
                        # consent -> flow straight into the scan guide (no dead end)
                        privacy.record_consent(uid)
                        from app.flex import build_scan_flex
                        fx = build_scan_flex(config.PUBLIC_BASE_URL)
                        api.reply_message(ReplyMessageRequest(
                            reply_token=ev.reply_token, messages=[
                                TextMessage(text="✅ รับความยินยอมแล้ว เริ่มถ่ายได้เลย (ยกเลิกได้: พิมพ์ \"ลบข้อมูลของฉัน\")"),
                                FlexMessage(alt_text=fx["altText"],
                                            contents=FlexContainer.from_dict(fx["contents"]))]))
                        continue
                    if "ลบข้อมูล" in text:
                        n = privacy.erase(uid)
                        api.reply_message(ReplyMessageRequest(
                            reply_token=ev.reply_token, messages=[TextMessage(
                                text=f"🗑️ ลบข้อมูลของคุณเรียบร้อยแล้ว ({n} ภาพ) และยกเลิกความยินยอมแล้ว")]))
                        continue
                    from app.flex import route_text
                    fx = route_text(text, config.PUBLIC_BASE_URL)
                    if fx is None:
                        continue   # unrecognized text -> stay silent (no spam)
                    msg = FlexMessage(alt_text=fx["altText"],
                                      contents=FlexContainer.from_dict(fx["contents"]))
                    api.reply_message(ReplyMessageRequest(
                        reply_token=ev.reply_token, messages=[msg]))
            except Exception as e:
                # never let one bad event fail the whole webhook (LINE wants 200)
                print(f"[webhook] event handling error: {e}")
    return {"ok": True}
