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

import requests
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent


@tool
def send_message(conversation_id: str, text: str, event_id: str) -> dict:
    """Reply to the user in a Email msend conversation."""
    resp = requests.post(
        f"{BASE}/conversations/{conversation_id}/messages",
        headers={**HEADERS, "Idempotency-Key": f"reply-{event_id}"},
        json={"text": text},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()


model = ChatOpenAI(model="gpt-4o-mini")
graph = create_react_agent(model, [send_message], checkpointer=MemorySaver())


def run_agent(event: dict) -> None:
    data = event["data"]
    if not data["message"].get("addressed_to_agent"):
        return
    cid = data["conversation"]["id"]
    subject = data["conversation"].get("subject") or "(no subject)"
    prompt = (
        f"You are an email support agent. Always reply with send_message. "
        f"conversation_id={cid}, event_id={event['id']}, subject={subject}"
    )
    graph.invoke(
        {"messages": [("system", prompt), ("user", data["message"]["text"])]},
        config={"configurable": {"thread_id": cid}},
    )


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

