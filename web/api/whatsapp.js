// WhatsApp Cloud API webhook: verifies the subscription, refuses anything not signed by Meta,
// and passes each incoming message to the intake rules in lib/intake.js.
import crypto from "node:crypto";
import { handleMessage, MediaTooLarge } from "../lib/intake.js";
import { blobStore } from "../lib/blobstore.js";

export const config = { api: { bodyParser: false } };

const GRAPH = "https://graph.facebook.com/v23.0";

async function rawBody(req) {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  return Buffer.concat(chunks);
}

export function signatureOk(raw, header, secret) {
  if (!secret || !header) return false;
  const want = "sha256=" + crypto.createHmac("sha256", secret).update(raw).digest("hex");
  return header.length === want.length && crypto.timingSafeEqual(Buffer.from(header), Buffer.from(want));
}

const auth = () => ({ Authorization: `Bearer ${process.env.WA_TOKEN}` });

const wa = {
  async send(phoneId, to, text) {
    const r = await fetch(`${GRAPH}/${phoneId}/messages`, {
      method: "POST",
      headers: { ...auth(), "Content-Type": "application/json" },
      body: JSON.stringify({ messaging_product: "whatsapp", to, type: "text", text: { body: text } }),
    });
    if (!r.ok) throw new Error(`send failed ${r.status}: ${await r.text()}`);
  },
  async media(id, maxBytes) {
    const meta = await (await fetch(`${GRAPH}/${id}`, { headers: auth(), signal: AbortSignal.timeout(15000) })).json();
    if (!meta.url) throw new Error(`no media url: ${meta.error?.code ?? "unknown"}`);
    if (Number(meta.file_size) > maxBytes) throw new MediaTooLarge();
    // The download URL expires after 5 minutes, so fetch it now; stop reading past the size limit.
    const r = await fetch(meta.url, { headers: auth(), signal: AbortSignal.timeout(45000) });
    if (!r.ok) throw new Error(`media download failed ${r.status}`);
    const chunks = [];
    let total = 0;
    for await (const c of r.body) {
      total += c.length;
      if (total > maxBytes) throw new MediaTooLarge();
      chunks.push(c);
    }
    return { bytes: Buffer.concat(chunks), mime: meta.mime_type };
  },
};

function env() {
  return {
    salt: process.env.SENDER_SALT,
    editors: (process.env.EDITOR_NUMBERS || "").split(",").map((s) => s.trim()).filter(Boolean),
    privacyUrl: process.env.PRIVACY_URL || "https://told-here.vercel.app/privacy.html",
    intakeOpen: process.env.INTAKE_OPEN !== "false",
  };
}

export default async function handler(req, res) {
  if (req.method === "GET") {
    const q = req.query;
    if (q["hub.mode"] === "subscribe" && q["hub.verify_token"] === process.env.WA_VERIFY_TOKEN) {
      return res.status(200).send(q["hub.challenge"]);
    }
    return res.status(403).send("forbidden");
  }
  if (req.method !== "POST") return res.status(405).end();

  const raw = await rawBody(req);
  if (!signatureOk(raw, req.headers["x-hub-signature-256"], process.env.WA_APP_SECRET)) {
    return res.status(401).send("bad signature");
  }
  if (!process.env.SENDER_SALT) return res.status(500).send("not configured");

  const body = JSON.parse(raw.toString("utf8") || "{}");
  const deps = { store: blobStore, wa, env: env() };
  const results = [];
  for (const entry of body.entry || []) {
    for (const change of entry.changes || []) {
      for (const msg of change.value?.messages || []) {
        try {
          results.push((await handleMessage(msg, change.value, deps)).action);
        } catch (e) {
          // Log no ids, numbers or content: a fixed code and the message type only. Meta will retry.
          console.error("intake_failed", msg.type, e?.name || "Error");
          return res.status(500).json({ ok: false });
        }
      }
    }
  }
  return res.status(200).json({ ok: true, results });
}
