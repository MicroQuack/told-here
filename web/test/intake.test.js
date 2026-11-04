// Run: npm test   (no network; storage and WhatsApp are fakes)
import test from "node:test";
import assert from "node:assert/strict";
import crypto from "node:crypto";
import { handleMessage, senderKey, forwardStoryId, MediaTooLarge, TEXT } from "../lib/intake.js";
import { signatureOk } from "../api/whatsapp.js";

const STEVE = "447700900001";
const JEAN = "447700900002";
const SALT = "test-salt";

function fakes({ intakeOpen = true, sendFails = false, mediaFails = null, now = "2026-10-27T12:00:00Z" } = {}) {
  const files = new Map();
  const sent = [];
  const exists = (p) => files.has(p);
  const store = {
    async getJSON(p) { return files.has(p) ? JSON.parse(files.get(p)) : null; },
    async putJSON(p, o, { overwrite }) {
      if (!overwrite && exists(p)) throw new Error("Vercel Blob: This blob already exists");
      files.set(p, JSON.stringify(o));
    },
    async putBytes(p, b) {
      if (exists(p)) throw new Error("Vercel Blob: This blob already exists");
      files.set(p, b);
    },
    async exists(p) { return exists(p); },
    async del(p) { files.delete(p); },
    async delPrefix(prefix) {
      let n = 0;
      for (const k of [...files.keys()]) if (k.startsWith(prefix)) { files.delete(k); n++; }
      return n;
    },
  };
  const wa = {
    async send(phoneId, to, text) { if (sendFails) throw new Error("send failed 401"); sent.push({ to, text }); },
    async media(id) {
      if (mediaFails === "large") throw new MediaTooLarge();
      if (mediaFails === "temp") throw new Error("media download failed 503");
      return { bytes: Buffer.from(`bytes-of-${id}`), mime: id.startsWith("img") ? "image/jpeg" : "audio/ogg; codecs=opus" };
    },
  };
  const env = { salt: SALT, editors: [STEVE], privacyUrl: "https://example.test/privacy", intakeOpen };
  const clock = { t: new Date(now) };
  return { files, sent, clock, deps: { store, wa, env, now: () => clock.t } };
}

let n = 0;
const value = (name = "Someone") => ({ metadata: { phone_number_id: "PHONE" }, contacts: [{ profile: { name } }] });
const text = (from, body) => ({ id: `m${++n}`, from, type: "text", text: { body } });
const voice = (from, extra = {}) => ({ id: `m${++n}`, from, type: "audio", audio: { id: `aud${n}`, voice: true }, ...extra });
const photo = (from) => ({ id: `m${++n}`, from, type: "image", image: { id: `img${n}`, caption: "Nan, 1960s" } });
const storyFiles = (files) => [...files.keys()].filter((k) => k.startsWith("stories/"));

test("nothing is stored before YES, then items are saved", async () => {
  const { files, sent, deps } = fakes();
  const r1 = await handleMessage(voice(JEAN), value("Jean"), deps);
  assert.equal(r1.action, "asked-consent");
  assert.equal(storyFiles(files).length, 0);
  assert.match(sent.at(-1).text, /^I haven't saved that message\. I'm Steve/);
  const marker = JSON.parse(files.get(`senders/${senderKey(JEAN, SALT)}.json`));
  assert.equal(marker.number, undefined, "no phone number kept before consent");

  assert.equal((await handleMessage(text(JEAN, "Yes please!"), value("Jean"), deps)).action, "consented");
  assert.equal(sent.at(-1).text, TEXT.welcome);

  const r3 = await handleMessage(voice(JEAN), value("Jean"), deps);
  assert.equal(r3.action, "saved");
  assert.equal(storyFiles(files).length, 2, "voice note + record");
  const r4 = await handleMessage(photo(JEAN), value("Jean"), deps);
  assert.equal(r4.media.mime, "image/jpeg");
  assert.equal(sent.at(-1).text, TEXT.photoSaved);
});

test("a second message soon after asking gets a short reminder, not the whole consent text", async () => {
  const { sent, deps } = fakes();
  await handleMessage(text(JEAN, "hello"), value(), deps);
  await handleMessage(text(JEAN, "my story is..."), value(), deps);
  assert.equal(sent.at(-1).text, TEXT.notSavedAgain);
});

test("YES without having been asked does not count", async () => {
  const { files, deps } = fakes();
  assert.equal((await handleMessage(text(JEAN, "yes"), value(), deps)).action, "asked-consent");
  assert.equal(JSON.parse(files.get(`senders/${senderKey(JEAN, SALT)}.json`)).consent, "asked");
});

test("duplicates are skipped", async () => {
  const { files, sent, deps } = fakes();
  await handleMessage(text(JEAN, "hi"), value(), deps);
  await handleMessage(text(JEAN, "YES"), value(), deps);
  const msg = voice(JEAN);
  await handleMessage(msg, value(), deps);
  const before = sent.length;
  assert.equal((await handleMessage(msg, value(), deps)).action, "duplicate");
  assert.equal(sent.length, before, "no second reply");
  assert.equal(storyFiles(files).length, 2);
});

test("STOP blocks saving; DELETE removes everything", async () => {
  const { files, deps } = fakes();
  await handleMessage(text(JEAN, "hi"), value(), deps);
  await handleMessage(text(JEAN, "yes"), value(), deps);
  await handleMessage(voice(JEAN), value(), deps);
  await handleMessage(text(JEAN, "STOP"), value(), deps);
  assert.equal((await handleMessage(voice(JEAN), value(), deps)).action, "asked-consent");
  assert.equal(storyFiles(files).length, 2);
  const r = await handleMessage(text(JEAN, "delete"), value(), deps);
  assert.equal(r.removed, 2);
  assert.equal(storyFiles(files).length, 0);
  assert.equal(files.has(`senders/${senderKey(JEAN, SALT)}.json`), false);
});

test("closed intake turns away new people but not people already in", async () => {
  const { files, sent, deps } = fakes({ intakeOpen: false });
  assert.equal((await handleMessage(text(JEAN, "hi"), value(), deps)).action, "closed");
  assert.equal(sent.at(-1).text, TEXT.closed);
  assert.equal(files.has(`senders/${senderKey(JEAN, SALT)}.json`), false);
});

test("editor forwarding: FOR: name files text, voice note and photo in one story", async () => {
  const { files, sent, deps } = fakes();
  assert.equal((await handleMessage(text(STEVE, "FOR: Jean Smith"), value("Steve"), deps)).action, "for-on");
  assert.equal(sent.at(-1).text, TEXT.forOn("Jean Smith"));
  await handleMessage({ ...text(STEVE, "I started at Barratt's in 1958"), context: { forwarded: true } }, value("Steve"), deps);
  await handleMessage(voice(STEVE, { context: { forwarded: true } }), value("Steve"), deps);
  await handleMessage(photo(STEVE), value("Steve"), deps);
  const jeanId = forwardStoryId("Jean Smith", SALT);
  assert.doesNotMatch(jeanId, /jean/i, "no names in storage paths");
  const jean = storyFiles(files).filter((k) => k.startsWith(`stories/${jeanId}/`) && !k.endsWith("story.json"));
  assert.equal(jean.length, 5, "3 records + 2 media files");
  const rec = JSON.parse(files.get(jean.find((k) => k.endsWith(".json"))));
  assert.equal(rec.via, "editor-forward");
  assert.equal(rec.contributor, "Jean Smith");
  assert.equal(sent.at(-1).text, TEXT.forSaved("Jean Smith"));

  await handleMessage(text(STEVE, "FOR: off"), value("Steve"), deps);
  assert.equal((await handleMessage(voice(STEVE), value("Steve"), deps)).action, "asked-consent",
    "Steve's own story goes through the normal consent step");
});

test("FOR: from someone who is not the editor is just a message", async () => {
  const { deps } = fakes();
  assert.equal((await handleMessage(text(JEAN, "FOR: Bob"), value(), deps)).action, "asked-consent");
});

test("signature check refuses missing secret, missing header and wrong signature", () => {
  const raw = Buffer.from('{"a":1}');
  const good = "sha256=" + crypto.createHmac("sha256", "s3cret").update(raw).digest("hex");
  assert.equal(signatureOk(raw, good, "s3cret"), true);
  assert.equal(signatureOk(raw, good, undefined), false);
  assert.equal(signatureOk(raw, undefined, "s3cret"), false);
  assert.equal(signatureOk(raw, good.replace(/.$/, "0"), "s3cret"), good.endsWith("0"));
});

const consented = async (deps) => {
  await handleMessage(text(JEAN, "hi"), value(), deps);
  await handleMessage(text(JEAN, "yes"), value(), deps);
};

test("editor STOP and DELETE while forwarding are commands, never story text", async () => {
  const { files, sent, deps } = fakes();
  await handleMessage(text(STEVE, "FOR: Jean"), value(), deps);
  assert.equal((await handleMessage(text(STEVE, "DELETE"), value(), deps)).action, "for-delete-how");
  assert.equal(storyFiles(files).filter((k) => !k.endsWith("story.json")).length, 0);
  await handleMessage(voice(STEVE), value(), deps);
  const r = await handleMessage(text(STEVE, "DELETE FOR: Jean"), value(), deps);
  assert.equal(r.removed, 3, "record + media + story marker");
  assert.equal((await handleMessage(text(STEVE, "STOP"), value(), deps)).action, "for-stopped");
  assert.equal(sent.at(-1).text, TEXT.forStopped("Jean"));
});

test("forwarding switches itself off after 2 idle hours", async () => {
  const { files, sent, clock, deps } = fakes();
  await handleMessage(text(STEVE, "FOR: Jean"), value(), deps);
  clock.t = new Date(clock.t.getTime() + 3 * 3600 * 1000);
  assert.equal((await handleMessage(voice(STEVE), value(), deps)).action, "for-expired");
  assert.equal(storyFiles(files).length, 0);
  assert.equal(sent.at(-1).text, TEXT.forExpired("Jean"));
});

test("a temporary media failure is not marked seen, so Meta's retry can save it", async () => {
  const f = fakes({ mediaFails: "temp" });
  await consented(f.deps);
  const msg = voice(JEAN);
  await assert.rejects(handleMessage(msg, value(), f.deps));
  assert.notEqual(f.sent.at(-1).text, TEXT.saved);
  f.deps.wa.media = async (id) => ({ bytes: Buffer.from("ok"), mime: "audio/ogg" });
  assert.equal((await handleMessage(msg, value(), f.deps)).action, "saved");
});

test("a file over the limit gets an honest reply and no record", async () => {
  const { files, sent, deps } = fakes({ mediaFails: "large" });
  await consented(deps);
  assert.equal((await handleMessage(voice(JEAN), value(), deps)).action, "too-large");
  assert.equal(sent.at(-1).text, TEXT.tooLarge);
  assert.equal(storyFiles(files).length, 0);
});

test("media saved but record missing: the retry finishes the record instead of calling it a duplicate", async () => {
  const { files, deps } = fakes();
  await consented(deps);
  const msg = voice(JEAN);
  files.set(`stories/wa-${senderKey(JEAN, SALT)}/${msg.id}.ogg`, Buffer.from("x"));
  assert.equal((await handleMessage(msg, value(), deps)).action, "saved");
});

test("a message sent before YES but arriving after it is not kept", async () => {
  const { files, sent, deps } = fakes();
  await consented(deps);
  const late = { ...voice(JEAN), timestamp: String(Date.parse("2026-10-27T11:00:00Z") / 1000) };
  assert.equal((await handleMessage(late, value(), deps)).action, "sent-before-yes");
  assert.equal(storyFiles(files).length, 0);
  assert.equal(sent.at(-1).text, TEXT.sentBeforeYes);
});

test("if the consent message cannot be sent, a later YES does not count", async () => {
  const f = fakes({ sendFails: true });
  await handleMessage(text(JEAN, "hi"), value(), f.deps);
  assert.equal(f.files.has(`senders/${senderKey(JEAN, SALT)}.json`), false);
  assert.equal((await handleMessage(text(JEAN, "yes"), value(), f.deps)).action, "asked-consent");
});

test("closing intake also stops people who were asked but never said YES", async () => {
  const f = fakes();
  await handleMessage(text(JEAN, "hi"), value(), f.deps);
  f.deps.env.intakeOpen = false;
  assert.equal((await handleMessage(text(JEAN, "yes"), value(), f.deps)).action, "closed");
});

test("DELETE leaves nothing behind, not even seen markers", async () => {
  const { files, deps } = fakes();
  await consented(deps);
  await handleMessage(voice(JEAN), value(), deps);
  await handleMessage(text(JEAN, "DELETE"), value(), deps);
  const key = senderKey(JEAN, SALT);
  assert.deepEqual([...files.keys()].filter((k) => k.includes(key)), []);
});
