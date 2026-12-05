import asyncio
import os
import hmac
import time
from threading import Lock, BoundedSemaphore
from collections import deque

import io
import re
import unicodedata
from flask import Blueprint, request, jsonify, send_file

eva_voice = Blueprint("eva_voice", __name__)

VOICE = "tr-TR-EmelNeural"
MAX_TEXT = 4000

_ses_lock = Lock()
_ses_slot = BoundedSemaphore(1)
_ses_istekleri = deque()

def istek_izni():
    now = time.monotonic()
    with _ses_lock:
        while _ses_istekleri and now - _ses_istekleri[0] >= 60:
            _ses_istekleri.popleft()
        if len(_ses_istekleri) >= 12:
            return False
        _ses_istekleri.append(now)
        return True



def temizle(text):
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[*_#`~]", "", text)

    text = "".join(
        c for c in text
        if unicodedata.category(c) not in ("So", "Cs")
        and c not in "\ufe0f\u200d"
    )

    return re.sub(r"\s+", " ", text).strip()


async def ses_uret(text):
    import edge_tts

    ses = edge_tts.Communicate(
        text,
        VOICE,
        rate="-5%"
    )

    buffer = io.BytesIO()

    async for parca in ses.stream():
        if parca["type"] == "audio":
            buffer.write(parca["data"])

    buffer.seek(0)
    return buffer


@eva_voice.route("/api/eva/ses", methods=["POST"])
def eva_ses():
    if os.getenv("EVA_VOICE_ENABLED", "0") != "1":
        return jsonify(ok=False, error="Ses servisi kapali"), 503

    secret = os.getenv("EVA_ACCESS_TOKEN", "")
    token = request.headers.get("Authorization", "")

    if not secret:
        return jsonify(ok=False, error="Ses erisimi yapilandirilmamis"), 503

    if not hmac.compare_digest(
        token.encode("utf-8"),
        ("Bearer " + secret).encode("utf-8")
    ):
        return jsonify(ok=False, error="Yetkisiz erisim"), 401

    if request.content_length and request.content_length > 32768:
        return jsonify(ok=False, error="Istek cok buyuk"), 413

    veri = request.get_json(silent=True)

    if not isinstance(veri, dict):
        return jsonify(ok=False, error="Gecersiz JSON"), 400

    text = veri.get("text", "")

    if not isinstance(text, str) or len(text) > MAX_TEXT:
        return jsonify(ok=False, error="Gecersiz metin"), 400

    text = temizle(text)

    if not text:
        return jsonify(ok=False, error="Metin bos"), 400

    if not istek_izni():
        return jsonify(ok=False, error="Ses istek siniri"), 429

    if not _ses_slot.acquire(blocking=False):
        return jsonify(ok=False, error="Ses servisi mesgul"), 429

    try:
        buffer = asyncio.run(
            asyncio.wait_for(ses_uret(text), timeout=25)
        )

        if buffer.getbuffer().nbytes == 0:
            raise RuntimeError("Ses bos")

        response = send_file(buffer, mimetype="audio/mpeg")
        response.headers["Cache-Control"] = "no-store"
        return response

    except Exception:
        return jsonify(
            ok=False,
            error="EVA ses servisi kullanilamiyor"
        ), 503
    finally:
        _ses_slot.release()
