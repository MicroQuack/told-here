// "Ask the map" on the Mac: the same brain as the live site (lib/ask.js), run by editor/server.py and engine/ask_map.py.
//   node web/scripts/ask-cli.mjs "Where did they make Barratt's boots?" [place_id]
//   echo '{"question": "...", "place_id": null}' | node web/scripts/ask-cli.mjs
// Keys come from the environment or meta/.env (BASETEN_API_KEY; META_API_KEY for the fallback). Prints one JSON reply.
import { readFileSync } from "node:fs";
import { ask } from "../lib/ask.js";

const ENV = new URL("../../../.env", import.meta.url);
function env(name) {
  if (process.env[name]) return process.env[name];
  try {
    for (const l of readFileSync(ENV, "utf8").split("\n")) if (l.startsWith(name + "=")) return l.slice(name.length + 1).trim().replace(/^["']|["']$/g, "");
  } catch { /* no .env */ }
  return undefined;
}

let input = { question: process.argv[2], place_id: process.argv[3] || null };
if (!input.question) input = JSON.parse(readFileSync(0, "utf8") || "{}");
const t0 = Date.now();
try {
  const out = await ask(input.question, input.place_id, { key: env("BASETEN_API_KEY"), metaKey: env("META_API_KEY") });
  console.log(JSON.stringify({ ...out, seconds: Math.round((Date.now() - t0) / 100) / 10 }));
} catch (e) {
  console.error("ask failed:", e?.message || "Error");
  console.log(JSON.stringify({ ok: false, error: "Sorry, the map couldn't answer just now. Please try again." }));
  process.exitCode = 1;
}
