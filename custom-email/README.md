# Custom Agent + Email

Connect a custom Python or Node.js HTTP service to Email through msend.
Guide: https://docs.msend.dev/guides/custom-email

Note: msend sets `addressed_to_agent: false` when your address is only in Cc.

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
