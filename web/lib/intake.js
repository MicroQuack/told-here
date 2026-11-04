// Intake rules for WhatsApp messages: consent before anything is stored, editor forwarding
// with "FOR: name", photos and other media saved, and each message handled once.
// Storage and WhatsApp sending are passed in, so tests can run without the network.
//
// Known limit (pilot of two or three people): two deliveries racing a DELETE across Vercel instances are not
// locked against each other. The editor checks a story is empty after any DELETE.
import crypto from "node:crypto";

export const CONSENT_VERSION = "2026-11-02";

export const TEXT = {
  consent: (privacyUrl) =>
    "I'm Steve, making Told Here, a map of Northampton's shoe factories. May I use AI to turn your story and permitted photos into a private " +
    "film, and message you about it? Meta, ElevenLabs and our hosting service help process it: " + privacyUrl +
    " Please leave out sensitive details about yourself or others. Your voice is used only if you choose. " +
    "Nothing is published without separate permission. You can stop or ask for deletion here. " +
    "Reply YES to begin, or ask me anything.",
  notSavedFirst: "I haven't saved that message. ",
  notSavedAgain: "Not saved yet. Please reply YES to the message above first.",
  welcome:
    "Thank you. Send your memory as a few lines of writing or a voice note. You can add old photos if you know " +
    "who took them. If these are someone else's memories, they need to say yes themselves first. " +
    "Send STOP to pause, or DELETE to remove everything you sent.",
  saved: "Saved, thank you.",
  photoSaved: "Photo saved, thank you. Who took it, and roughly when?",
  tooLarge: "Sorry, that file is too big for me to keep (25 MB at most). Could you send a shorter or smaller one?",
  sentBeforeYes: "That message was sent before you said YES, so I didn't keep it. Please send it again.",
  stopped: "Stopped. I won't save anything else you send. Send DELETE to remove what you sent, or YES to start again.",
  deleted: "Done. Everything you sent has been deleted. Send YES if you ever want to start again.",
  closed: "Told Here isn't taking new stories at the moment. Thank you for your interest.",
  unsupported: "Sorry, I can't keep that kind of message. Please send a voice note, some writing or a photo.",
  forOn: (name) => `Next items go into ${name}'s story. Send FOR: off when you finish. It switches off by itself after 2 hours.`,
  forOff: "Forwarding off. Your own messages go into your own story again.",
  forSaved: (name) => `Saved to ${name}'s story.`,
  forExpired: (name) => `Forwarding to ${name} ended after 2 hours without messages. That message was not saved. Send FOR: ${name} to carry on.`,
  forStopped: (name) => `Forwarding to ${name} stopped. Nothing else will go into ${name}'s story.`,
  forDeleteHow: (name) => `Forwarding to ${name} is on, so I didn't treat that as a message. To delete ${name}'s story, send DELETE FOR: ${name}.`,
  forDeleted: (name, n) => `Deleted ${name}'s story (${n} files).`,
  forClosed: "Told Here isn't taking new stories, so I can't start a new one.",
};

const MEDIA_TYPES = ["audio", "image", "video", "document"];
export const MAX_MEDIA_BYTES = 25 * 1024 * 1024;
const ASK_AGAIN_MS = 10 * 60 * 1000;
const FORWARD_IDLE_MS = 2 * 60 * 60 * 1000;

export class MediaTooLarge extends Error {}

export function senderKey(number, salt) {
  return crypto.createHmac("sha256", salt).update(String(number)).digest("hex").slice(0, 16);
}

// Opaque, stable story id for a forwarded storyteller: no names in storage paths.
export function forwardStoryId(name, salt) {
  const norm = name.trim().toLowerCase().replace(/\s+/g, " ");
  return "for-" + crypto.createHmac("sha256", salt).update("story:" + norm).digest("hex").slice(0, 12);
}

const norm = (t) => (t || "").trim().toLowerCase().replace(/[.!\s]+$/g, "");
const isYes = (t) => /^(yes|yes please|yes ok|ok yes|y)$/.test(norm(t));
const isStop = (t) => norm(t) === "stop";
const isDelete = (t) => norm(t) === "delete";

function parseFor(text) {
  const m = /^\s*for\s*:\s*(.+?)\s*$/i.exec(text || "");
  if (!m) return null;
  const off = ["off", "end", "me", "stop", "done"].includes(m[1].toLowerCase());
  return { name: off ? null : m[1] };
}

function parseDeleteFor(text) {
  const m = /^\s*delete\s+for\s*:\s*(.+?)\s*$/i.exec(text || "");
  return m ? m[1] : null;
}

function extFor(mime) {
  const m = (mime || "").split(";")[0].trim();
  return { "audio/ogg": "ogg", "audio/mpeg": "mp3", "audio/mp4": "m4a", "audio/aac": "aac", "audio/amr": "amr",
    "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "video/mp4": "mp4", "video/3gpp": "3gp",
    "application/pdf": "pdf" }[m] || "bin";
}

// deps: { store, wa, env, now }
//   store: getJSON(path) -> obj|null, putJSON(path, obj, {overwrite}), putBytes(path, buf, mime),
//          exists(path) -> bool, delPrefix(prefix) -> count, del(path)
//   wa: send(phoneNumberId, to, text) (throws on failure),
//       media(id, maxBytes) -> { bytes: Buffer, mime } | throws MediaTooLarge | throws (temporary)
//   env: { salt, editors: [numbers], privacyUrl, intakeOpen }
export async function handleMessage(msg, value, deps) {
  const { store, wa, env } = deps;
  const now = deps.now ? deps.now() : new Date();
  const phoneId = value?.metadata?.phone_number_id;
  const from = msg.from;
  const trySend = async (text) => {
    try { await wa.send(phoneId, from, text); return true; } catch { return false; }
  };

  if (!msg.id || !from) return { action: "ignored" };
  const key = senderKey(from, env.salt);
  const seenPath = `seen/${key}/${msg.id}`;
  if (await store.exists(seenPath)) return { action: "duplicate" };
  const markSeen = async (action, extra = {}) => {
    try {
      await store.putJSON(seenPath, { action }, { overwrite: false });
    } catch (e) {
      if (!isExists(e)) throw e;
    }
    return { action, ...extra };
  };
  if (msg.type === "reaction") return markSeen("ignored");

  const senderPath = `senders/${key}.json`;
  const sender = (await store.getJSON(senderPath)) || {};
  const text = msg.text?.body ?? null;
  const isEditor = env.editors.includes(from);
  const sentAt = msg.timestamp ? new Date(Number(msg.timestamp) * 1000) : null;

  if (isEditor) {
    const fwd = sender.forwarding_for;
    // Editor commands come first, so a command is never saved as someone's story text.
    const delName = msg.type === "text" ? parseDeleteFor(text) : null;
    if (delName) {
      const removed = await store.delPrefix(`stories/${forwardStoryId(delName, env.salt)}/`);
      await trySend(TEXT.forDeleted(delName, removed));
      return markSeen("for-deleted", { removed });
    }
    if (msg.type === "text" && parseFor(text)) {
      const { name } = parseFor(text);
      if (name && !env.intakeOpen) {
        const existing = await store.getJSON(`stories/${forwardStoryId(name, env.salt)}/story.json`);
        if (!existing) {
          await trySend(TEXT.forClosed);
          return markSeen("for-closed");
        }
      }
      await store.putJSON(senderPath, { ...sender, forwarding_for: name, forwarding_last: now.toISOString() }, { overwrite: true });
      await trySend(name ? TEXT.forOn(name) : TEXT.forOff);
      return markSeen(name ? "for-on" : "for-off");
    }
    if (fwd && msg.type === "text" && isStop(text)) {
      await store.putJSON(senderPath, { ...sender, forwarding_for: null }, { overwrite: true });
      await trySend(TEXT.forStopped(fwd));
      return markSeen("for-stopped");
    }
    if (fwd && msg.type === "text" && isDelete(text)) {
      await trySend(TEXT.forDeleteHow(fwd));
      return markSeen("for-delete-how");
    }
    if (fwd) {
      const idle = now - new Date(sender.forwarding_last || 0);
      if (idle > FORWARD_IDLE_MS) {
        await store.putJSON(senderPath, { ...sender, forwarding_for: null }, { overwrite: true });
        await trySend(TEXT.forExpired(fwd));
        return markSeen("for-expired");
      }
      const storyId = forwardStoryId(fwd, env.salt);
      if (!(await store.exists(`stories/${storyId}/story.json`))) {
        await store.putJSON(`stories/${storyId}/story.json`, { name: fwd, created_at: now.toISOString() }, { overwrite: false })
          .catch((e) => { if (!isExists(e)) throw e; });
      }
      const result = await saveItem(msg, deps, markSeen, {
        storyId, contributor: fwd, via: "editor-forward",
        consent: { how: "the editor said consent was given in Facebook Messenger (FOR command)",
          evidence: "editor's own record, outside this system", version: CONSENT_VERSION },
      });
      await store.putJSON(senderPath, { ...sender, forwarding_last: now.toISOString() }, { overwrite: true });
      if (result.action === "saved") await trySend(TEXT.forSaved(fwd));
      if (result.action === "too-large") await trySend(TEXT.tooLarge);
      return result;
    }
  }

  // Contributor flow (also the editor's own story when not forwarding).
  if (msg.type === "text" && isDelete(text)) {
    const removed = await store.delPrefix(`stories/wa-${key}/`);
    await store.del(senderPath);
    await store.delPrefix(`seen/${key}/`);
    await trySend(TEXT.deleted);
    return { action: "deleted", removed }; // no seen marker: nothing of theirs is left behind
  }
  if (msg.type === "text" && isStop(text)) {
    if (sender.consent === "yes") {
      await store.putJSON(senderPath, { ...sender, consent: "stopped", stopped_at: now.toISOString() }, { overwrite: true });
    }
    await trySend(TEXT.stopped);
    return markSeen("stopped");
  }

  if (sender.consent !== "yes") {
    const asked = sender.consent === "asked" || sender.consent === "stopped";
    if (msg.type === "text" && isYes(text) && asked) {
      if (!env.intakeOpen && sender.consent !== "stopped") {
        await trySend(TEXT.closed);
        return markSeen("closed");
      }
      await store.putJSON(senderPath, {
        consent: "yes", consent_at: now.toISOString(), consent_version: CONSENT_VERSION,
        number: from, name: value?.contacts?.[0]?.profile?.name || null,
      }, { overwrite: true });
      await trySend(TEXT.welcome);
      return markSeen("consented");
    }
    if (!asked && !env.intakeOpen) {
      await trySend(TEXT.closed);
      return markSeen("closed");
    }
    // Nothing from this message is kept. Only a "we asked" marker with no number or content,
    // written only once the explanation really reached them.
    const recentlyAsked = sender.asked_at && now - new Date(sender.asked_at) < ASK_AGAIN_MS;
    if (recentlyAsked) {
      await trySend(TEXT.notSavedAgain);
    } else if (await trySend((sender.consent ? "" : TEXT.notSavedFirst) + TEXT.consent(env.privacyUrl))) {
      await store.putJSON(senderPath, { consent: sender.consent || "asked", asked_at: now.toISOString() }, { overwrite: true });
    }
    return markSeen("asked-consent");
  }

  if (sentAt && sender.consent_at && sentAt < new Date(sender.consent_at)) {
    await trySend(TEXT.sentBeforeYes);
    return markSeen("sent-before-yes");
  }

  const result = await saveItem(msg, deps, markSeen, {
    storyId: `wa-${key}`, contributor: sender.name, via: "direct",
    consent: { how: "YES on WhatsApp", at: sender.consent_at, version: sender.consent_version },
  });
  if (result.action === "saved") await trySend(msg.type === "image" ? TEXT.photoSaved : TEXT.saved);
  if (result.action === "too-large") await trySend(TEXT.tooLarge);
  if (result.action === "unsupported") await trySend(TEXT.unsupported);
  return result;
}

async function saveItem(msg, deps, markSeen, story) {
  const { store, wa } = deps;
  const now = deps.now ? deps.now() : new Date();
  const base = `stories/${story.storyId}/${msg.id}`;
  const record = {
    story_id: story.storyId,
    contributor: story.contributor,
    via: story.via,
    consent: story.consent,
    msg_id: msg.id,
    received_at: now.toISOString(),
    sent_at: msg.timestamp ? new Date(Number(msg.timestamp) * 1000).toISOString() : null,
    type: msg.type,
    forwarded: Boolean(msg.context?.forwarded || msg.context?.frequently_forwarded),
    text: msg.text?.body ?? null,
    caption: msg[msg.type]?.caption ?? null,
    media: null,
  };

  if (msg.type !== "text" && !MEDIA_TYPES.includes(msg.type)) return markSeen("unsupported");

  if (MEDIA_TYPES.includes(msg.type)) {
    let m;
    try {
      m = await wa.media(msg[msg.type].id, MAX_MEDIA_BYTES);
    } catch (e) {
      if (e instanceof MediaTooLarge) return markSeen("too-large");
      throw e; // temporary: not marked seen, so Meta's retry tries again
    }
    const path = `${base}.${extFor(m.mime)}`;
    try {
      await store.putBytes(path, m.bytes, m.mime);
    } catch (e) {
      if (!isExists(e)) throw e; // already there from an earlier attempt: carry on to the record
    }
    record.media = {
      path, mime: m.mime, bytes: m.bytes.length,
      sha256: crypto.createHash("sha256").update(m.bytes).digest("hex"),
      voice: Boolean(msg.audio?.voice),
      filename: msg.document?.filename ?? null,
    };
  }

  try {
    await store.putJSON(`${base}.json`, record, { overwrite: false });
  } catch (e) {
    if (isExists(e)) return markSeen("duplicate");
    throw e;
  }
  return markSeen("saved", { storyId: story.storyId, media: record.media });
}

export function isExists(e) {
  return /already exists/i.test(String(e?.message || e));
}
