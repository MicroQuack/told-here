// "Share a memory" online: the rules for one memory sent from the map's share page, and the pull that brings these
// and WhatsApp voice notes into the editor's inbox on Steve's Mac, where Meta's models run (engine/memory_intake.py).
// Storage is passed in, so tests run without the network.
import crypto from "node:crypto";

// Word for word what the person ticks on the share page, so the record holds what they agreed to.
export const CONSENT_TEXT = "I'm happy for Told Here to contact me about this memory. Nothing goes on the map until I've " +
  "seen it and said yes.";
// A Vercel function takes about 4.5 MB in one request: two minutes of 16 kHz voice, which the share page keeps to.
export const MAX_AUDIO_BYTES = 4 * 1024 * 1024;
const NAMING = ["full", "first", "former"];
const clean = (s, n) => String(s ?? "").split(/\s+/).filter(Boolean).join(" ").slice(0, n);

// fields: the form's text fields; audio: { bytes: Buffer, mime } or null.
// store: putJSON(path, obj, {overwrite}), putBytes(path, buf, mime). Returns { status, body }.
export async function saveShared(fields, audio, store, now = new Date()) {
  const typed = String(fields.typed ?? "").trim().slice(0, 20000);
  const name = clean(fields.name, 120);
  if (fields.consent !== "yes") return { status: 400, body: { ok: false, error: "Please tick the box to say you're happy for Told Here to contact you." } };
  if (!name) return { status: 400, body: { ok: false, error: "Please write your name." } };
  if (!audio && !typed) return { status: 400, body: { ok: false, error: "Please record your memory, or type it." } };
  if (audio && audio.bytes.length > MAX_AUDIO_BYTES) return { status: 413, body: { ok: false, error: "That recording is too long for this page. Please keep it to two minutes, or type the rest." } };
  if (audio && !/^audio\/(wav|x-wav|wave)$/.test(audio.mime)) return { status: 400, body: { ok: false, error: "Please record on this page." } };
  const id = "s" + now.toISOString().replace(/[-:T]/g, "").slice(0, 14) + "-" + crypto.randomBytes(3).toString("hex");
  const sub = {
    id, received_at: now.toISOString(), via: "share page (online)", name,
    naming: NAMING.includes(fields.naming) ? fields.naming : "first",
    whose: fields.whose === "family" ? "family" : "own", about: clean(fields.about, 120) || null,
    place_id: clean(fields.place_id, 80) || null, place_text: clean(fields.place_text, 200) || null,
    typed: typed || null, contact: clean(fields.contact, 200) || null,
    consent: { text: CONSENT_TEXT, ticked: true, at: now.toISOString() }, audio: null,
  };
  if (audio) {
    await store.putBytes(`memories/${id}/recording.wav`, audio.bytes, "audio/wav");
    sub.audio = { file: "recording.wav", mime: "audio/wav", bytes: audio.bytes.length,
      sha256: crypto.createHash("sha256").update(audio.bytes).digest("hex") };
  }
  await store.putJSON(`memories/${id}/submission.json`, sub, { overwrite: false });
  return { status: 200, body: { ok: true } };
}

// What the Mac pulls into its inbox: every shared memory, and every WhatsApp voice note or written message saved
// after the person said YES. seen: Set of record paths already pulled. store: listPaths(prefix), getJSON, getBytes.
// Returns [{ key, kind, record, media: { bytes, mime } | null }].
export async function pull(store, seen) {
  const out = [];
  for (const p of await store.listPaths("memories/")) {
    if (!p.endsWith("/submission.json") || seen.has(p)) continue;
    const record = await store.getJSON(p);
    const media = record.audio ? { bytes: await store.getBytes(`memories/${record.id}/${record.audio.file}`), mime: "audio/wav" } : null;
    out.push({ key: p, kind: "share", record, media });
  }
  for (const p of await store.listPaths("stories/")) {
    if (!p.endsWith(".json") || p.endsWith("/story.json") || seen.has(p)) continue;
    const record = await store.getJSON(p);
    const voice = record.type === "audio" && record.media;
    if (!voice && !(record.type === "text" && record.text)) continue; // photos stay for the film side
    out.push({ key: p, kind: "whatsapp", record, media: voice ? { bytes: await store.getBytes(record.media.path), mime: record.media.mime } : null });
  }
  return out;
}
