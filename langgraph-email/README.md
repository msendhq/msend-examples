# LangGraph + Email

Connect a LangGraph agent to Email through msend.
Guide: https://docs.msend.dev/guides/langgraph-email

Note: msend sets `addressed_to_agent: false` when your address is only in Cc.

## Setup

```bash
cp .env.example .env
pip install -r requirements.txt
uvicorn server:app --port 4000
```
