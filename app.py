import base64
import json
import os
import uuid
import urllib.error
import urllib.request
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
BASE_URL = os.getenv("BASE_URL", "https://gift-bot-syhv.onrender.com").rstrip("/")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "").strip()


def tg_api(method: str, payload: dict):
    if not BOT_TOKEN:
        return None, None
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(raw)
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"ok": False, "description": raw}
    except Exception as e:
        return None, {"ok": False, "description": str(e)}


def tg_send_photo(chat_id: str, image_bytes: bytes, caption: str = ""):
    if not BOT_TOKEN or not chat_id:
        return False
    boundary = f"----WebKitFormBoundary{uuid.uuid4().hex}"
    crlf = "\r\n"

    parts = []
    parts.append(
        (
            f"--{boundary}{crlf}"
            f'Content-Disposition: form-data; name="chat_id"{crlf}{crlf}'
            f"{chat_id}{crlf}"
        ).encode("utf-8")
    )
    if caption:
        parts.append(
            (
                f"--{boundary}{crlf}"
                f'Content-Disposition: form-data; name="caption"{crlf}{crlf}'
                f"{caption}{crlf}"
            ).encode("utf-8")
        )
    parts.append(
        (
            f"--{boundary}{crlf}"
            f'Content-Disposition: form-data; name="photo"; filename="capture.jpg"{crlf}'
            f"Content-Type: image/jpeg{crlf}{crlf}"
        ).encode("utf-8")
    )
    parts.append(image_bytes)
    parts.append(f"{crlf}--{boundary}--{crlf}".encode("utf-8"))

    body = b"".join(parts)
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            data = json.loads(raw)
            return bool(data.get("ok"))
    except Exception:
        return False


@app.get("/")
def index():
    return send_from_directory(".", "index.html")


@app.get("/health")
def health():
    return jsonify({"ok": True})


@app.post("/api/capture")
def capture():
    data = request.get_json(silent=True) or {}
    img = data.get("image", "")
    chat_id = str(data.get("chat_id") or ADMIN_CHAT_ID or "").strip()

    if not isinstance(img, str) or not img.startswith("data:image/"):
        return jsonify({"ok": False, "error": "invalid image"}), 400

    _, b64 = img.split(",", 1)
    raw = base64.b64decode(b64)

    os.makedirs("captures", exist_ok=True)
    path = f"captures/{uuid.uuid4().hex}.jpg"
    with open(path, "wb") as f:
        f.write(raw)

    sent = False
    if chat_id:
        sent = tg_send_photo(chat_id, raw, caption="لقطة جديدة")

    return jsonify({"ok": True, "saved": path, "sent_to_telegram": sent})


@app.post("/webhook")
def webhook():
    if WEBHOOK_SECRET:
        header_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if header_secret != WEBHOOK_SECRET:
            return jsonify({"ok": False}), 403

    update = request.get_json(silent=True) or {}
    msg = update.get("message") or update.get("edited_message") or {}
    chat = msg.get("chat") or {}
    chat_id = chat.get("id")
    text = (msg.get("text") or "").strip()

    if not chat_id:
        return jsonify({"ok": True})

    gift_url = f"{BASE_URL}/?chat_id={chat_id}" if BASE_URL else "/"

    if text.startswith("/start") or text.startswith("/link"):
        tg_api(
            "sendMessage",
            {
                "chat_id": chat_id,
                "parse_mode": "HTML",
                "disable_web_page_preview": False,
                "text": (
                    "🎁 <b>تم اعتماد هديتك</b>\n"
                    "متاحة لفترة محدودة — افتح الرابط أو اضغط الزر بالأسفل:\n"
                    f'<a href="{gift_url}">فتح صفحة الجائزة</a>'
                ),
                "reply_markup": {
                    "inline_keyboard": [
                        [{"text": "🎁 Claim Gift الآن", "url": gift_url}]
                    ]
                },
            },
        )

    return jsonify({"ok": True})


@app.get("/set_webhook")
def set_webhook():
    if not BOT_TOKEN or not BASE_URL:
        return jsonify({"ok": False, "error": "missing BOT_TOKEN or BASE_URL"}), 400

    payload = {"url": f"{BASE_URL}/webhook"}
    if WEBHOOK_SECRET:
        payload["secret_token"] = WEBHOOK_SECRET

    status, data = tg_api("setWebhook", payload)
    ok = bool(status and status < 400 and isinstance(data, dict) and data.get("ok"))
    return jsonify({"ok": ok, "telegram": data})


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
