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

import numpy as np
from PIL import Image
from fastapi import FastAPI, UploadFile, File, Request, HTTPException
from fastapi.staticfiles import StaticFiles

import config

try:
    from dotenv import load_dotenv
    load_dotenv()  # read .env if present (LINE creds)
except ImportError:
    pass

from app.pipeline import run_pipeline

app = FastAPI(title="Oral Screening Prototype", version="0.1.0")
# serve pose example images (referenced by the how-to Flex over the tunnel)
app.mount("/static", StaticFiles(directory=str(config.STATIC_DIR)), name="static")

LINE_SECRET = os.getenv("LINE_CHANNEL_SECRET")
LINE_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")


def _read_image(raw: bytes) -> np.ndarray:
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    return np.array(img)


@app.get("/health")
def health():
    return {"status": "ok", "line_enabled": bool(LINE_SECRET and LINE_TOKEN)}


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
        )
        from linebot.v3.webhooks import (
            MessageEvent, ImageMessageContent, TextMessageContent, FollowEvent)
        from linebot.v3.exceptions import InvalidSignatureError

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
                try:
                    api.reply_message(ReplyMessageRequest(
                        reply_token=ev.reply_token,
                        messages=[TextMessage(text=_WELCOME)]))
                except Exception as e:
                    print(f"[webhook] follow reply error: {e}")
                continue
            if not isinstance(ev, MessageEvent):
                continue
            try:
                if isinstance(ev.message, ImageMessageContent):
                    raw = blob.get_message_content(ev.message.id)
                    image = _read_image(raw)
                    uid = getattr(ev.source, "user_id", "line-user")
                    res = run_pipeline(image, user_id=uid, station="line")
                    if res.rejected:
                        msg = TextMessage(text=f"⚠️ ภาพไม่ผ่านการตรวจสอบ: {res.qc.reason}\nกรุณาถ่ายใหม่ในที่แสงสว่างและให้ชัด")
                    else:
                        msg = FlexMessage(alt_text=res.flex["altText"],
                                          contents=FlexContainer.from_dict(res.flex["contents"]))
                    api.reply_message(ReplyMessageRequest(reply_token=ev.reply_token, messages=[msg]))
                elif isinstance(ev.message, TextMessageContent):
                    from app.flex import build_help_flex, build_scan_flex
                    text = (ev.message.text or "").strip()
                    fx = (build_help_flex(config.PUBLIC_BASE_URL) if "วิธีใช้" in text
                          else build_scan_flex(config.PUBLIC_BASE_URL))
                    msg = FlexMessage(alt_text=fx["altText"],
                                      contents=FlexContainer.from_dict(fx["contents"]))
                    api.reply_message(ReplyMessageRequest(
                        reply_token=ev.reply_token, messages=[msg]))
            except Exception as e:
                # never let one bad event fail the whole webhook (LINE wants 200)
                print(f"[webhook] event handling error: {e}")
    return {"ok": True}
