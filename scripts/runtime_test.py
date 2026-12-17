import hashlib
import hmac
import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

os.environ.setdefault("MSEND_API_KEY", "msk_test")
os.environ.setdefault("MSEND_WEBHOOK_SECRET", "whsec_test")
os.environ.setdefault("OPENAI_API_KEY", "sk-test")
os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-test")

FASTAPI_EXAMPLES = [
    "langgraph-whatsapp",
    "langgraph-slack",
    "langgraph-email",
    "openai-agents-whatsapp",
    "openai-agents-slack",
    "openai-agents-email",
    "claude-agents-whatsapp",
    "claude-agents-slack",
    "claude-agents-email",
    "crewai-whatsapp",
    "crewai-slack",
    "crewai-email",
]

CUSTOM_EXAMPLES = [
    "custom-whatsapp",
    "custom-slack",
    "custom-email",
]


def sign(raw: bytes, secret: str = "whsec_test") -> tuple[str, str]:
    ts = str(int(time.time()))
    sig = "v1=" + hmac.new(
        secret.encode(), f"{ts}.".encode() + raw, hashlib.sha256
    ).hexdigest()
    return ts, sig


def make_event(channel_kind: str, addressed: bool, event_id: str) -> bytes:
    payload = {
        "id": event_id,
        "kind": "message.received",
        "created_at": "2026-12-17T10:00:00Z",
        "data": {
            "conversation": {
                "id": "cnv_test123",
                "subject": "Test Subject" if channel_kind == "email" else None,
                "channel": {"id": "chn_test123", "kind": channel_kind},
            },
            "message": {
                "id": "msg_test123",
                "text": "Hello from test",
                "addressed_to_agent": addressed,
            },
        },
    }
    return json.dumps(payload).encode()


def test_fastapi_examples() -> None:
    from fastapi.testclient import TestClient

    for name in FASTAPI_EXAMPLES:
        ch = name.rsplit("-", 1)[1]
        path = ROOT / name / "server.py"
        spec = importlib.util.spec_from_file_location(f"mod_{name}", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        client = TestClient(mod.app)
        body = make_event(ch, addressed=False, event_id=f"evt_{name}")
        ts, sig = sign(body)

        bad = client.post(
            "/webhook",
            content=body,
            headers={
                "Msend-Timestamp": ts,
                "Msend-Signature": "v1=deadbeef",
                "Msend-Event-Id": f"evt_{name}_bad",
            },
        )
        assert bad.status_code == 401, f"{name}: expected 401, got {bad.status_code}"

        ok = client.post(
            "/webhook",
            content=body,
            headers={
                "Msend-Timestamp": ts,
                "Msend-Signature": sig,
                "Msend-Event-Id": f"evt_{name}",
            },
        )
        assert ok.status_code == 200, f"{name}: expected 200, got {ok.status_code}"
        print(f"PASS [FastAPI] {name}")


def test_custom_examples() -> None:
    received: list[dict] = []
    done_evt = threading.Event()

    class MockMsend(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))
            received.append(
                {
                    "path": self.path,
                    "auth": self.headers.get("Authorization"),
                    "idem": self.headers.get("Idempotency-Key"),
                    "body": body,
                }
            )
            done_evt.set()
            self.send_response(202)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"id":"msg_reply_1","status":"queued"}')

        def log_message(self, *args):
            pass

    mock = HTTPServer(("127.0.0.1", 0), MockMsend)
    mock_port = mock.server_address[1]
    threading.Thread(target=mock.serve_forever, daemon=True).start()

    try:
        for idx, name in enumerate(CUSTOM_EXAMPLES):
            ch = name.rsplit("-", 1)[1]
            port = 4100 + idx * 2
            env = {
                **os.environ,
                "MSEND_BASE_URL": f"http://127.0.0.1:{mock_port}",
                "PORT": str(port),
            }

            # Test Python custom server
            done_evt.clear()
            received.clear()
            proc = subprocess.Popen(
                [sys.executable, str(ROOT / name / "server.py")],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                time.sleep(0.6)
                body = make_event(ch, addressed=True, event_id=f"evt_py_{name}")
                ts, sig = sign(body)
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/webhook",
                    data=body,
                    headers={
                        "Content-Type": "application/json",
                        "Msend-Timestamp": ts,
                        "Msend-Signature": sig,
                        "Msend-Event-Id": f"evt_py_{name}",
                    },
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    assert resp.status == 200
                assert done_evt.wait(timeout=5), f"{name} (py): no reply posted to mock msend"
                assert received[0]["path"] == "/conversations/cnv_test123/messages"
                assert received[0]["auth"] == "Bearer msk_test"
                assert received[0]["idem"] == f"reply-evt_py_{name}"
                print(f"PASS [Custom Python E2E] {name}")
            finally:
                proc.terminate()
                proc.wait(timeout=5)

            # Test Node.js custom server
            node_port = port + 1
            env["PORT"] = str(node_port)
            done_evt.clear()
            received.clear()
            proc_js = subprocess.Popen(
                ["node", str(ROOT / name / "server.js")],
                cwd=str(ROOT / name),
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                time.sleep(0.6)
                body = make_event(ch, addressed=True, event_id=f"evt_js_{name}")
                ts, sig = sign(body)
                req = urllib.request.Request(
                    f"http://127.0.0.1:{node_port}/webhook",
                    data=body,
                    headers={
                        "Content-Type": "application/json",
                        "Msend-Timestamp": ts,
                        "Msend-Signature": sig,
                        "Msend-Event-Id": f"evt_js_{name}",
                    },
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    assert resp.status == 200
                assert done_evt.wait(timeout=5), f"{name} (node): no reply posted to mock msend"
                assert received[0]["path"] == "/conversations/cnv_test123/messages"
                assert received[0]["auth"] == "Bearer msk_test"
                assert received[0]["idem"] == f"reply-evt_js_{name}"
                print(f"PASS [Custom Node.js E2E] {name}")
            finally:
                proc_js.terminate()
                proc_js.wait(timeout=5)
    finally:
        mock.shutdown()


if __name__ == "__main__":
    test_fastapi_examples()
    test_custom_examples()
    print("ALL 15 EXAMPLES PASSED RUNTIME TESTS.")
