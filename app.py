import os
import uuid
import httpx
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
BASE_URL = os.environ.get("BASE_URL", "https://gift-bot-syhv.onrender.com").rstrip("/")
SESSIONS = {}


def send_tg(method: str, payload: dict):
    if not BOT_TOKEN:
        return None
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    with httpx.Client(timeout=15.0) as client:
        r = client.post(url, json=payload)
        print("TG_RESP:", method, r.status_code, r.text, flush=True)
        return r.json()


@app.get("/")
def index():
    return send_from_directory(".", "index.html")


@app.get("/health")
def health():
    return jsonify({"ok": True})


@app.get("/claim/<sid>")
def claim(sid):
    if sid not in SESSIONS:
        return "Invalid or expired link", 404
    return send_from_directory(".", "index.html")


@app.post("/webhook")
def webhook():
    data = request.get_json(silent=True) or {}
    msg = data.get("message") or data.get("edited_message") or {}
    chat_id = (msg.get("chat") or {}).get("id")
    text = (msg.get("text") or "").strip()

    if chat_id and text.startswith("/link"):
        sid = uuid.uuid4().hex[:10]
        SESSIONS[sid] = chat_id
        payload = {
            "chat_id": chat_id,
            "text": "Your gift is ready. Tap below to open:",
            "reply_markup": {
                "inline_keyboard": [[
                    {"text": "Open Gift", "url": f"{BASE_URL}/claim/{sid}"}
                ]]
            },
        }
        send_tg("sendMessage", payload)

    return jsonify({"ok": True}), 200
