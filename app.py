import base64
import os
import uuid
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)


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
    if not isinstance(img, str) or not img.startswith("data:image/"):
        return jsonify({"ok": False, "error": "invalid image"}), 400

    _, b64 = img.split(",", 1)
    raw = base64.b64decode(b64)

    os.makedirs("captures", exist_ok=True)
    path = f"captures/{uuid.uuid4().hex}.jpg"
    with open(path, "wb") as f:
        f.write(raw)

    return jsonify({"ok": True, "saved": path})


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
