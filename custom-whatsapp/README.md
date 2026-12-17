# Custom Agent + WhatsApp

Connect a custom Python or Node.js HTTP service to WhatsApp through msend.
Guide: https://docs.msend.dev/guides/custom-whatsapp

Note: WhatsApp enforces a 24-hour customer service window for free-form replies.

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
