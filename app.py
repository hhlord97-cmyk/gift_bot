import os
from flask import Flask, request, jsonify, send_from_directory
import httpx

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
BASE_URL = os.environ.get("BASE_URL", "").strip().rstrip("/")

SESSIONS = {}


def send_tg(method: str, payload: dict):
    if not BOT_TOKEN:
        return None
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    with httpx.Client(timeout=15.0) as client:
        r = client.post(url, json=payload)
        return r.json()


@app.get("/")
def index():
    return send_from_directory(".", "index.html")


@app.get("/health")
def health():
    return jsonify({"ok": True})


@app.post("/webhook")
def webhook():
    data = request.get_json(silent=True) or {}
    msg = data.get("message") or data.get("edited_message") or {}
    chat_id = (msg.get("chat") or {}).get("id")
    text = (msg.get("text") or "").strip()

    if chat_id and text in ("/start", "/link"):
        token = str(chat_id)
        SESSIONS[token] = chat_id
        link = f"{BASE_URL}/?t={token}" if BASE_URL else "/?t=" + token
        send_tg("sendMessage", {
            "chat_id": chat_id,
            "text": f"رابط الهدية جاهز:\n{link}"
        })

    return jsonify({"ok": True})


@app.post("/claim")
def claim():
    data = request.get_json(silent=True) or {}
    token = str(data.get("token") or "").strip()
    chat_id = SESSIONS.get(token)

    if chat_id:
        send_tg("sendMessage", {
            "chat_id": chat_id,
            "text": "تم الاستلام"
        })

    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)
