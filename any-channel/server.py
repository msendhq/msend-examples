"""One agent for every msend channel. Python's standard library only: nothing to install, no AI key, no provider account.

It offers buttons, a list and a reaction. msend turns them into what each channel has (real buttons, a menu, or numbered
text) and hands the answer back in one form, so this file never asks which channel a message came from.
"""
import hashlib
import hmac
import json
import os
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.environ.get("MSEND_BASE_URL", "https://app.msend.dev/api/v1")
API_KEY = os.environ["MSEND_API_KEY"]
SECRET = os.environ["MSEND_WEBHOOK_SECRET"]
seen: set[str] = set()  # use a database in production: this is empty again after a restart
lock = threading.Lock()

ORDERS = [
    {"id": "order-1042", "title": "Order 1042", "description": "2 mugs"},
    {"id": "order-1043", "title": "Order 1043", "description": "1 teapot"},
]


def signed_by_msend(raw: bytes, timestamp: str, signature: str) -> bool:
    if not timestamp.isdigit() or abs(time.time() - int(timestamp)) > 300:
        return False
    digest = hmac.new(SECRET.encode(), timestamp.encode() + b"." + raw, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(f"v1={digest}", one.strip()) for one in signature.split(","))


def send(conversation_id: str, parts: list[dict], key: str) -> None:
    request = urllib.request.Request(
        f"{BASE}/conversations/{conversation_id}/messages",
        data=json.dumps({"parts": parts}).encode(),
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json", "Idempotency-Key": key},
    )
    with urllib.request.urlopen(request, timeout=15):
        pass


def answer(message: dict) -> list[dict]:
    """The agent. Replace this with your model; the parts stay the same."""
    choice = message["metadata"].get("button_id")  # set by a tap, and by a typed number where a channel has no buttons
    if choice == "track":
        return [{"type": "list", "text": "Which order?", "items": ORDERS}]
    if choice == "human":
        return [{"type": "text", "text": "A colleague will write to you here."}]
    if choice in [order["id"] for order in ORDERS]:
        return [{"type": "text", "text": f"**{choice.replace('order-', 'Order ')}** is on its way."}]
    return [{"type": "buttons", "text": "Hello! What do you need?",
             "buttons": [{"id": "track", "title": "Track an order"}, {"id": "human", "title": "Talk to a person"}]}]


def handle(event: dict) -> None:
    data = event["data"]
    if event["kind"] != "message.received" or not data["message"]["addressed_to_agent"]:
        return
    conversation = data["conversation"]
    if "reaction" in conversation["channel"]["capabilities"]["parts"]:  # a reaction has no text form, so ask first
        send(conversation["id"], [{"type": "reaction", "message_id": data["message"]["id"], "emoji": "👍"}], f"seen-{event['id']}")
    send(conversation["id"], answer(data["message"]), f"reply-{event['id']}")


class Webhook(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if not signed_by_msend(raw, self.headers.get("Msend-Timestamp", ""), self.headers.get("Msend-Signature", "")):
            return self.reply(401)
        event = json.loads(raw)
        with lock:
            new = event["id"] not in seen
            seen.add(event["id"])
        self.reply(200)  # answer first: msend sends an event again when it waits too long
        if new:
            handle(event)

    def reply(self, status: int) -> None:
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "4000"))
    print(f"Listening on port {port}")
    ThreadingHTTPServer(("", port), Webhook).serve_forever()
