# Claude Agents SDK + WhatsApp

Connect a Claude Agents SDK agent to WhatsApp through msend.
Guide: https://docs.msend.dev/guides/claude-agents-whatsapp

Note: WhatsApp enforces a 24-hour customer service window for free-form replies.

## Setup

```bash
cp .env.example .env
pip install -r requirements.txt
uvicorn server:app --port 4000
```
