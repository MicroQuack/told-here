// Run: npm test   (no network; storage is a fake)
import test from "node:test";
import assert from "node:assert/strict";
import { saveShared, pull, MAX_AUDIO_BYTES } from "../lib/memory.js";
import { readForm } from "../api/memory.js";

function fakeStore() {
  const files = new Map();
  return {
    files,
    async putJSON(p, o, { overwrite }) { if (!overwrite && files.has(p)) throw new Error("exists"); files.set(p, JSON.stringify(o)); },
    async putBytes(p, b) { files.set(p, b); },
    async getJSON(p) { return files.has(p) ? JSON.parse(files.get(p)) : null; },
    async getBytes(p) { return files.get(p); },
    async listPaths(prefix) { return [...files.keys()].filter((k) => k.startsWith(prefix)); },
  };
}
const WAV = { bytes: Buffer.from("RIFF test"), mime: "audio/wav" };

test("a memory needs the consent tick, a name and words", async () => {
  const s = fakeStore();
  assert.equal((await saveShared({ name: "A", typed: "x" }, null, s)).status, 400);
  assert.equal((await saveShared({ consent: "yes", typed: "x" }, null, s)).status, 400);
  assert.equal((await saveShared({ consent: "yes", name: "A" }, null, s)).status, 400);
  assert.equal(s.files.size, 0);
});

test("a recording is saved privately with the form, as sent", async () => {
  const s = fakeStore();
  const r = await saveShared({ consent: "yes", name: "Jean", naming: "full", place_id: "works-trickers" }, WAV, s);
  assert.equal(r.status, 200);
  const [subPath] = [...s.files.keys()].filter((k) => k.endsWith("submission.json"));
  const sub = JSON.parse(s.files.get(subPath));
  assert.equal(sub.naming, "full");
  assert.equal(sub.consent.ticked, true);
  assert.deepEqual(s.files.get(subPath.replace("submission.json", "recording.wav")), WAV.bytes);
});

test("too long, or not a WAV from the page, is refused", async () => {
  const s = fakeStore();
  assert.equal((await saveShared({ consent: "yes", name: "A" }, { bytes: Buffer.alloc(MAX_AUDIO_BYTES + 1), mime: "audio/wav" }, s)).status, 413);
  assert.equal((await saveShared({ consent: "yes", name: "A" }, { bytes: Buffer.from("x"), mime: "video/mp4" }, s)).status, 400);
});

test("the form is read from a real multipart body", async () => {
  const f = new FormData();
  f.append("name", "Jean"); f.append("consent", "yes");
  f.append("audio", new Blob([WAV.bytes], { type: "audio/wav" }), "memory.wav");
  const req = new Request("http://x/", { method: "POST", body: f });
  const { fields, audio } = await readForm(Buffer.from(await req.arrayBuffer()), req.headers.get("content-type"));
  assert.equal(fields.name, "Jean");
  assert.deepEqual(audio.bytes, WAV.bytes);
});

test("pull brings shared memories and WhatsApp voice notes and writing, once each; photos stay", async () => {
  const s = fakeStore();
  await saveShared({ consent: "yes", name: "Jean" }, WAV, s);
  s.files.set("stories/wa-1/story.json", "{}");
  s.files.set("stories/wa-1/m1.json", JSON.stringify({ type: "audio", media: { path: "stories/wa-1/m1.ogg", mime: "audio/ogg" } }));
  s.files.set("stories/wa-1/m1.ogg", Buffer.from("OggS"));
  s.files.set("stories/wa-1/m2.json", JSON.stringify({ type: "text", text: "I was a closer" }));
  s.files.set("stories/wa-1/m3.json", JSON.stringify({ type: "image", media: { path: "stories/wa-1/m3.jpg" } }));
  const got = await pull(s, new Set());
  assert.deepEqual(got.map((x) => x.kind).sort(), ["share", "whatsapp", "whatsapp"]);
  assert.deepEqual(got.find((x) => x.key.endsWith("m1.json")).media.bytes, Buffer.from("OggS"));
  assert.equal((await pull(s, new Set(got.map((x) => x.key)))).length, 0);
});
