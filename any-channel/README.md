# One agent, every channel

The same file answers on web chat, Slack, WhatsApp and email. It sends buttons, a list and a reaction in msend's schema, and msend turns them into what each channel has. A tap in Slack and a typed `1` in an email reach the agent as the same `metadata.button_id`.

It uses Python's standard library only, with fixed answers instead of a model. Start with web chat, which every agent has: you need no Slack, Meta or mail account.

## Run it

You need Python 3.10 or newer.

```bash
cp .env.example .env    # then fill in both values
set -a; . ./.env; set +a
python3 server.py
```

1. Give port `4000` a public address, for example with `ngrok http 4000`.
2. On your agent in msend, set that address under **Settings**, **Endpoint**.
3. Open the agent's **Playground** and say hello.
4. Connect another channel and say hello there. Nothing in `server.py` changes.

## Make it yours

Replace `answer()` with your model. The other example folders show LangGraph, the OpenAI Agents SDK, the Claude Agents SDK and CrewAI.
