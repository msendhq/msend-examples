const crypto = require("crypto");
const http = require("http");
require("dotenv").config();

const BASE = process.env.MSEND_BASE_URL || "https://app.msend.dev/api/v1";
const API_KEY = process.env.MSEND_API_KEY;
const SECRET = process.env.MSEND_WEBHOOK_SECRET;
const PORT = Number(process.env.PORT || 4000);
const seen = new Set();

function validSig(raw, ts, sig) {
  if (!/^\d+$/.test(ts || "") || Math.abs(Date.now() / 1000 - Number(ts)) > 300) {
    return false;
  }
  const expected =
    "v1=" +
    crypto.createHmac("sha256", SECRET).update(`${ts}.`).update(raw).digest("hex");
  const a = Buffer.from(expected);
  return (sig || "").split(",").some((c) => {
    const b = Buffer.from(c.trim());
    return a.length === b.length && crypto.timingSafeEqual(a, b);
  });
}

async function handleEvent(event) {
  const { conversation, message } = event.data;
  if (!message.addressed_to_agent) return;
  const subject = conversation.subject || "(no subject)";
  const reply = `Received your Email message (${subject}): ${message.text}`;
  await fetch(`${BASE}/conversations/${conversation.id}/messages`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${API_KEY}`,
      "Content-Type": "application/json",
      "Idempotency-Key": `reply-${event.id}`,
    },
    body: JSON.stringify({ text: reply }),
  });
}

http
  .createServer((req, res) => {
    const chunks = [];
    req.on("data", (c) => chunks.push(c));
    req.on("end", () => {
      const raw = Buffer.concat(chunks);
      const ts = req.headers["msend-timestamp"];
      const sig = req.headers["msend-signature"];
      if (!validSig(raw, ts, sig)) {
        res.writeHead(401).end();
        return;
      }
      const eid = req.headers["msend-event-id"];
      if (!seen.has(eid)) {
        seen.add(eid);
        const event = JSON.parse(raw.toString("utf8"));
        if (event.kind === "message.received") {
          handleEvent(event).catch(console.error);
        }
      }
      res.writeHead(200).end("ok");
    });
  })
  .listen(PORT, () => console.log(`Listening on http://0.0.0.0:${PORT}`));
