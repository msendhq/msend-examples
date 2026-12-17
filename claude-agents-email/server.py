import hashlib
import hmac
import json
import os
import time
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request

load_dotenv()

BASE = os.environ.get("MSEND_BASE_URL", "https://app.msend.dev/api/v1")
API_KEY = os.environ["MSEND_API_KEY"]
SECRET = os.environ["MSEND_WEBHOOK_SECRET"]
HEADERS = {"Authorization": f"Bearer {API_KEY}"}

app = FastAPI()
seen: set[str] = set()


def valid_sig(raw: bytes, ts: str, sig: str) -> bool:
    if not ts.isdigit() or abs(time.time() - int(ts)) > 300:
        return False
    expected = "v1=" + hmac.new(
        SECRET.encode(), f"{ts}.".encode() + raw, hashlib.sha256
    ).hexdigest()
    return any(hmac.compare_digest(expected, c.strip()) for c in sig.split(","))

import asyncio
import contextvars
import tempfile
import requests
from claude_agent_sdk import (
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    create_sdk_mcp_server,
    tool,
)

sessions: dict[str, str] = {}
current_event_id: contextvars.ContextVar[str] = contextvars.ContextVar(
    "current_event_id", default=""
)


def post_reply(cid: str, text: str, event_id: str) -> dict:
    headers = dict(HEADERS)
    if event_id:
        headers["Idempotency-Key"] = f"reply-{event_id}"
    resp = requests.post(
        f"{BASE}/conversations/{cid}/messages",
        headers=headers,
        json={"text": text},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()


@tool(
    "send_message",
    "Reply in a Email msend conversation.",
    {"conversation_id": str, "text": str},
)
async def send_message(args):
    msg = await asyncio.to_thread(
        post_reply, args["conversation_id"], args["text"], current_event_id.get()
    )
    return {"content": [{"type": "text", "text": f"Sent {msg['id']}"}]}


msend_tools = create_sdk_mcp_server("msend", tools=[send_message])


async def run_agent(event: dict) -> None:
    data = event["data"]
    if not data["message"].get("addressed_to_agent"):
        return
    cid = data["conversation"]["id"]
    subject = data["conversation"].get("subject") or "(no subject)"
    options = ClaudeAgentOptions(
        system_prompt="You are an email support agent. Reply with send_message.",
        mcp_servers={"msend": msend_tools},
        allowed_tools=["mcp__msend__send_message"],
        tools=[],
        setting_sources=[],
        strict_mcp_config=True,
        cwd=tempfile.gettempdir(),
        max_turns=5,
        resume=sessions.get(cid),
    )
    prompt = (
        f"conversation_id={cid}\nevent_id={event['id']}\nsubject={subject}\n"
        f"Message: {data['message']['text']}"
    )
    token = current_event_id.set(event["id"])
    try:
        async with ClaudeSDKClient(options=options) as client:
            await client.query(prompt)
            async for message in client.receive_response():
                if isinstance(message, ResultMessage):
                    sessions[cid] = message.session_id
    finally:
        current_event_id.reset(token)


@app.post("/webhook")
async def webhook(
    request: Request,
    bg: BackgroundTasks,
    msend_timestamp: str = Header(default=""),
    msend_signature: str = Header(default=""),
    msend_event_id: str = Header(default=""),
):
    raw = await request.body()
    if not valid_sig(raw, msend_timestamp, msend_signature):
        raise HTTPException(status_code=401, detail="Invalid signature")
    if msend_event_id not in seen:
        seen.add(msend_event_id)
        event = json.loads(raw)
        if event["kind"] == "message.received":
            bg.add_task(run_agent, event)
    return {"ok": True}

