// Pull new memories from the private Blob store (online share page and WhatsApp) into a folder on Steve's Mac, for
// the editor to add to its inbox (editor/inbox.py receive_pulled). Run by the editor's "Check for new memories" button:
//   node web/scripts/pull-inbox.mjs <out dir> <seen.json>
// Needs BLOB_READ_WRITE_TOKEN (web/.env.local). Prints the folders it wrote, one per line.
import { mkdirSync, readFileSync, writeFileSync, existsSync } from "node:fs";
import { join } from "node:path";
import { pull } from "../lib/memory.js";

const [out, seenFile] = process.argv.slice(2);
const envFile = new URL("../.env.local", import.meta.url);
if (!process.env.BLOB_READ_WRITE_TOKEN && existsSync(envFile)) {
  for (const line of readFileSync(envFile, "utf8").split("\n")) {
    const m = /^([A-Z_]+)=["']?(.*?)["']?$/.exec(line.trim());
    if (m && !process.env[m[1]]) process.env[m[1]] = m[2];
  }
}
const { blobStore } = await import("../lib/blobstore.js");
const seen = new Set(existsSync(seenFile) ? JSON.parse(readFileSync(seenFile, "utf8")) : []);
for (const item of await pull(blobStore, seen)) {
  const dir = join(out, item.key.replace(/[^a-zA-Z0-9-]+/g, "_"));
  mkdirSync(dir, { recursive: true });
  if (item.media) writeFileSync(join(dir, "media.bin"), item.media.bytes);
  writeFileSync(join(dir, "pulled.json"), JSON.stringify({ key: item.key, kind: item.kind, record: item.record,
    media_mime: item.media?.mime ?? null }, null, 2));
  seen.add(item.key);
  writeFileSync(seenFile, JSON.stringify([...seen], null, 2));
  console.log(dir);
}
