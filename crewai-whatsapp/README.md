# CrewAI + WhatsApp

Connect a CrewAI agent to WhatsApp through msend.
Guide: https://docs.msend.dev/guides/crewai-whatsapp

Note: WhatsApp enforces a 24-hour customer service window for free-form replies.

## Setup

```bash
cp .env.example .env
pip install -r requirements.txt
uvicorn server:app --port 4000
```
