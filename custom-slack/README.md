# Custom Agent + Slack

Connect a custom Python or Node.js HTTP service to Slack through msend.
Guide: https://docs.msend.dev/guides/custom-slack

Note: msend sets `addressed_to_agent: true` only on @mentions and active threads.

## Python

```bash
cp .env.example .env
pip install -r requirements.txt
python server.py
```

## Node.js

```bash
cp .env.example .env
npm install
npm start
```
