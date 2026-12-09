import time
from collections import defaultdict, deque

from flask import Flask, jsonify, render_template, request

from detector import Detector

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024
detector = Detector()

_hits = defaultdict(deque)  # tiny in-memory rate limiter: 30 requests per minute per IP


def too_many(ip, limit=30, window=60):
    now = time.time()
    q = _hits[ip]
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        return True
    q.append(now)
    return False


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify(ok=True, model_ready=detector.ready)


@app.get("/api/model-info")
def model_info():
    if not detector.ready:
        return jsonify(trained=False)
    m = detector.metrics or {}
    return jsonify(trained=True, trained_on=m.get("trained_on"), rows=m.get("rows"), test=m.get("test"))


@app.post("/api/analyze")
def analyze():
    if too_many(request.remote_addr or "?"):
        return jsonify(error="Too many requests. Please wait a minute."), 429
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()
    if len(text) < 40:
        return jsonify(error="Please paste the full job description (at least 40 characters)."), 400
    return jsonify(detector.analyze(text))


@app.errorhandler(413)
def too_big(_):
    return jsonify(error="Text is too large."), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
