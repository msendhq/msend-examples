# OpenAI Agents SDK + Slack

Connect an OpenAI Agents SDK agent to Slack through msend.
Guide: https://docs.msend.dev/guides/openai-agents-slack

Note: msend sets `addressed_to_agent: true` only on @mentions and active threads.

## Setup

```bash
cp .env.example .env
pip install -r requirements.txt
uvicorn server:app --port 4000
```
