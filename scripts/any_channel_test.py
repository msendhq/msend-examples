"""Runs any-channel/server.py against a stand-in for msend and checks that the agent answers the same on every channel."""
import hashlib
import hmac
import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SECRET = "whsec_test"
SERVER = Path(__file__).resolve().parent.parent / "any-channel" / "server.py"
sent: list[dict] = []


class Msend(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        sent.append({"path": self.path, "key": self.headers["Idempotency-Key"], "part": body["parts"][0]})
        self.send_response(201)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *_args) -> None:
        pass


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def event(number: int, parts: list[str], button_id: str | None = None) -> dict:
    metadata = {"button_id": button_id} if button_id else {}
    return {"id": f"evt_{number}", "kind": "message.received", "data": {
        "conversation": {"id": "cnv_1", "channel": {"capabilities": {"parts": parts}}},
        "message": {"id": f"msg_{number}", "text": "Hello", "addressed_to_agent": True, "metadata": metadata}}}


def post(port: int, payload: dict, secret: str = SECRET) -> int:
    raw, now = json.dumps(payload).encode(), str(int(time.time()))
    signature = "v1=" + hmac.new(secret.encode(), now.encode() + b"." + raw, hashlib.sha256).hexdigest()
    request = urllib.request.Request(f"http://127.0.0.1:{port}/", data=raw, headers={"Msend-Timestamp": now, "Msend-Signature": signature})
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def wait_for(count: int) -> list[dict]:
    deadline = time.time() + 5
    while len(sent) < count and time.time() < deadline:
        time.sleep(0.02)
    time.sleep(0.1)  # anything sent twice would show up now
    result, sent[:] = list(sent), []
    assert len(result) == count, f"expected {count} calls, got {result}"
    return result


def main() -> None:
    msend = HTTPServer(("127.0.0.1", 0), Msend)
    threading.Thread(target=msend.serve_forever, daemon=True).start()
    port = free_port()
    environment = {**os.environ, "PORT": str(port), "MSEND_API_KEY": "msk_test", "MSEND_WEBHOOK_SECRET": SECRET,
                   "MSEND_BASE_URL": f"http://127.0.0.1:{msend.server_port}/api/v1"}
    agent = subprocess.Popen([sys.executable, str(SERVER)], env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            with socket.socket() as probe:
                if probe.connect_ex(("127.0.0.1", port)) == 0:
                    break
            time.sleep(0.05)
        answers = {}
        for start, (channel, parts) in enumerate({"with reactions": ["text", "buttons", "reaction"], "text only": ["text"]}.items()):
            extra = 1 if "reaction" in parts else 0
            answers[channel] = []
            for step, choice in enumerate([None, "track", "order-1042", "human"]):
                hook = event(start * 10 + step, parts, choice)
                assert [post(port, hook), post(port, hook)] == [200, 200]  # the second is a repeat, and must not be answered
                calls = wait_for(1 + extra)
                assert all(call["path"] == "/api/v1/conversations/cnv_1/messages" for call in calls)
                assert [call["part"]["type"] for call in calls[:-1]] == ["reaction"] * extra
                answers[channel].append(calls[-1]["part"])
        assert [part["type"] for part in answers["text only"]] == ["buttons", "list", "text", "text"]
        assert answers["with reactions"] == answers["text only"]
        assert post(port, event(99, ["text"]), secret="wrong") == 401
        wait_for(0)
    finally:
        agent.terminate()
        agent.wait()
        msend.shutdown()
    print("OK: any-channel gives the same answers on every channel, once, and refuses a wrong signature.")


if __name__ == "__main__":
    main()
