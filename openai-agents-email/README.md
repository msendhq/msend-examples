# OpenAI Agents SDK + Email

Connect an OpenAI Agents SDK agent to Email through msend.
Guide: https://docs.msend.dev/guides/openai-agents-email

Note: msend sets `addressed_to_agent: false` when your address is only in Cc.

## Setup

```bash
cp .env.example .env
pip install -r requirements.txt
uvicorn server:app --port 4000
```
