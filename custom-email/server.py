import hashlib
import hmac
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
import requests
from dotenv import load_dotenv

load_dotenv()

BASE = os.environ.get("MSEND_BASE_URL", "https://app.msend.dev/api/v1")
API_KEY = os.environ["MSEND_API_KEY"]
SECRET = os.environ["MSEND_WEBHOOK_SECRET"]
PORT = int(os.environ.get("PORT", "4000"))
seen: set[str] = set()


def valid_sig(raw: bytes, ts: str, sig: str) -> bool:
    if not ts.isdigit() or abs(time.time() - int(ts)) > 300:
        return False
    expected = "v1=" + hmac.new(
        SECRET.encode(), f"{ts}.".encode() + raw, hashlib.sha256
    ).hexdigest()
    return any(hmac.compare_digest(expected, c.strip()) for c in sig.split(","))


def handle_event(event: dict) -> None:
    data = event["data"]
    if not data["message"].get("addressed_to_agent"):
        return
    cid = data["conversation"]["id"]
    subject = data["conversation"].get("subject") or "(no subject)"
    reply = f"Received your Email message ({subject}): {data['message']['text']}"
    requests.post(
        f"{BASE}/conversations/{cid}/messages",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Idempotency-Key": f"reply-{event['id']}",
        },
        json={"text": reply},
        timeout=15,
    ).raise_for_status()


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        ts = self.headers.get("Msend-Timestamp", "")
        sig = self.headers.get("Msend-Signature", "")
        if not valid_sig(raw, ts, sig):
            self.send_response(401)
            self.end_headers()
            return
        eid = self.headers.get("Msend-Event-Id", "")
        if eid not in seen:
            seen.add(eid)
            event = json.loads(raw)
            if event["kind"] == "message.received":
                threading.Thread(
                    target=handle_event, args=(event,), daemon=True
                ).start()
        self.send_response(200)
        self.end_headers()


if __name__ == "__main__":
    print(f"Listening on http://0.0.0.0:{PORT}")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
