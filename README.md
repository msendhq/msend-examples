# msend Examples

Runnable starter projects for connecting AI agent frameworks—and custom HTTP services—to WhatsApp, Slack, and Email through [msend](https://msend.dev).

Each folder is self-contained with its own `server.py` (or `server.js`), dependencies, `.env.example`, and `README.md` so you can copy one directory and run it immediately.

## Start here: one agent, every channel

[`any-channel`](./any-channel) answers on web chat, Slack, WhatsApp and email with the same file, and shows buttons, a list and a reaction. It needs Python 3.10 or newer and nothing else: no packages, no AI key, no provider account.

## Integration Matrix

| Agent Framework | WhatsApp (Meta Cloud API) | Slack (Events API) | Email (SMTP / IMAP) |
|---|---|---|---|
| **LangGraph** | [`langgraph-whatsapp`](./langgraph-whatsapp) · [Guide](https://docs.msend.dev/guides/langgraph-whatsapp) | [`langgraph-slack`](./langgraph-slack) · [Guide](https://docs.msend.dev/guides/langgraph-slack) | [`langgraph-email`](./langgraph-email) · [Guide](https://docs.msend.dev/guides/langgraph-email) |
| **OpenAI Agents SDK** | [`openai-agents-whatsapp`](./openai-agents-whatsapp) · [Guide](https://docs.msend.dev/guides/openai-agents-whatsapp) | [`openai-agents-slack`](./openai-agents-slack) · [Guide](https://docs.msend.dev/guides/openai-agents-slack) | [`openai-agents-email`](./openai-agents-email) · [Guide](https://docs.msend.dev/guides/openai-agents-email) |
| **Claude Agents SDK** | [`claude-agents-whatsapp`](./claude-agents-whatsapp) · [Guide](https://docs.msend.dev/guides/claude-agents-whatsapp) | [`claude-agents-slack`](./claude-agents-slack) · [Guide](https://docs.msend.dev/guides/claude-agents-slack) | [`claude-agents-email`](./claude-agents-email) · [Guide](https://docs.msend.dev/guides/claude-agents-email) |
| **CrewAI** | [`crewai-whatsapp`](./crewai-whatsapp) · [Guide](https://docs.msend.dev/guides/crewai-whatsapp) | [`crewai-slack`](./crewai-slack) · [Guide](https://docs.msend.dev/guides/crewai-slack) | [`crewai-email`](./crewai-email) · [Guide](https://docs.msend.dev/guides/crewai-email) |
| **Custom Agent (HTTP)** | [`custom-whatsapp`](./custom-whatsapp) · [Guide](https://docs.msend.dev/guides/custom-whatsapp) | [`custom-slack`](./custom-slack) · [Guide](https://docs.msend.dev/guides/custom-slack) | [`custom-email`](./custom-email) · [Guide](https://docs.msend.dev/guides/custom-email) |

## Quick Start

1. Pick a folder above and copy `.env.example` to `.env`.
2. Fill in `MSEND_API_KEY`, `MSEND_WEBHOOK_SECRET`, and your LLM provider key (if applicable).
3. Install dependencies and start the server on port `4000`.
4. Expose port `4000` with `ngrok http 4000` and set **Settings › Endpoint** in [app.msend.dev](https://app.msend.dev).

## Smoke Testing

Run the local syntax and signed-webhook smoke test:

```bash
python3 scripts/smoke_test.py
```
