// "Share a memory" from the map, online: saves the form and the recording to the private Blob store, like the
// WhatsApp webhook. Meta's models run when the editor on Steve's Mac pulls it into the inbox (web/scripts/pull-inbox.mjs).
// On since 3 Nov (Steve said yes). It needs SHARE_OPEN=yes in the project; without it, it answers "coming soon".
import { saveShared, MAX_AUDIO_BYTES } from "../lib/memory.js";
import { blobStore } from "../lib/blobstore.js";

export const config = { api: { bodyParser: false } };

// A few memories per visitor (IP address), as Ask limits questions: enough for anyone, not enough to fill the store.
const PER_HOUR = 3, PER_DAY = 10;
const senders = new Map(); // ip -> [timestamps in the last day]
function limited(ip, now = Date.now()) {
  const times = (senders.get(ip) || []).filter((t) => now - t < 86_400_000);
  if (times.length >= PER_DAY || times.filter((t) => now - t < 3_600_000).length >= PER_HOUR) return true;
  senders.set(ip, [...times, now]);
  return false;
}

async function rawBody(req, limit) {
  const chunks = [];
  let total = 0;
  for await (const c of req) {
    total += c.length;
    if (total > limit) return null;
    chunks.push(c);
  }
  return Buffer.concat(chunks);
}

export async function readForm(raw, contentType) {
  const form = await new Request("http://local/", { method: "POST", headers: { "Content-Type": contentType }, body: raw }).formData();
  const fields = {};
  let audio = null;
  for (const [k, v] of form.entries()) {
    if (typeof v === "string") fields[k] = v;
    else if (k === "audio" && v.size) audio = { bytes: Buffer.from(await v.arrayBuffer()), mime: v.type };
  }
  return { fields, audio };
}

export default async function handler(req, res) {
  if (req.method !== "POST") return res.status(405).end();
  if (process.env.SHARE_OPEN !== "yes") return res.status(503).json({ ok: false, error: "Recording memories online is coming soon." });
  const ip = String(req.headers["x-forwarded-for"] || req.headers["x-real-ip"] || "unknown").split(",")[0].trim();
  if (limited(ip)) return res.status(429).json({ ok: false, error: "Thank you: we have your memories. Please wait an hour before sending another." });
  const ctype = req.headers["content-type"] || "";
  if (!ctype.startsWith("multipart/form-data")) return res.status(400).json({ ok: false, error: "bad form" });
  const raw = await rawBody(req, MAX_AUDIO_BYTES + 200_000);
  if (!raw) return res.status(413).json({ ok: false, error: "That recording is too long for this page. Please keep it to two minutes, or type the rest." });
  try {
    const { fields, audio } = await readForm(raw, ctype);
    const r = await saveShared(fields, audio, blobStore);
    return res.status(r.status).json(r.body);
  } catch (e) {
    console.error("share_failed", e?.name || "Error"); // no content in logs
    return res.status(500).json({ ok: false, error: "Sorry, it did not send. Please try again." });
  }
}
