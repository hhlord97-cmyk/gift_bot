import base64
import os
import uuid
import requests
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
BASE_URL = os.getenv("BASE_URL", "https://gift-bot-syhv.onrender.com").rstrip("/")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "").strip()


def tg_api(method: str, payload: dict):
    if not BOT_TOKEN:
        return None
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    return requests.post(url, json=payload, timeout=15)


def tg_send_photo(chat_id: str, image_bytes: bytes, caption: str = ""):
    if not BOT_TOKEN or not chat_id:
        return None
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
    files = {"photo": ("capture.jpg", image_bytes, "image/jpeg")}
    data = {"chat_id": chat_id, "caption": caption}
    return requests.post(url, data=data, files=files, timeout=20)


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
        resp = tg_send_photo(chat_id, raw, caption="لقطة جديدة من استلام الهدية")
        sent = bool(resp and resp.ok)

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
    text = (msg.get("
