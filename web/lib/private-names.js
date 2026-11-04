// The names the map keeps private (Steve's family). They are never written in the code: they come from
//   1. the PRIVATE_NAMES environment setting (a JSON list, or names split by commas), or
//   2. web/private-names.json (a JSON list; git-ignored, so it stays on the Mac and never reaches GitHub).
// See web/private-names.example.json for the shape. If neither is there, everything that checks for private names
// stops with an error (the build scripts, the site copy, and Ask) rather than skipping the check.
// Matching ignores capitals, accents and apostrophes: "Someone's nan" also catches "someones nan", "é" also "e".
import { readFileSync } from "node:fs";

const FILE = new URL("../private-names.json", import.meta.url);
let cached = null;

export const fold = (s) => String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/['’`]/g, "").toLowerCase();

function parse(text, where) {
  text = String(text).trim();
  let list;
  if (text.startsWith("[")) {
    try { list = JSON.parse(text); } catch { throw new Error(`${where} is not a valid JSON list of names.`); }
  } else list = text.split(",");
  if (!Array.isArray(list)) throw new Error(`${where} must be a list of names.`);
  list = list.map((n) => String(n).trim()).filter(Boolean);
  if (!list.length) throw new Error(`${where} has no names in it.`);
  return list;
}

// Reads the list afresh. Throws if there is none, so a missing list can never mean "no check".
export function readPrivateNames(env = process.env, file = FILE) {
  if (env.PRIVATE_NAMES) return parse(env.PRIVATE_NAMES, "PRIVATE_NAMES");
  let text;
  try { text = readFileSync(file, "utf8"); } catch {
    throw new Error("No private names list. Copy web/private-names.example.json to web/private-names.json and put "
      + "the real names in it (or set PRIVATE_NAMES). Stopping rather than skipping the private-name check.");
  }
  return parse(text, "web/private-names.json");
}

// The list, read once.
export function privateNames() {
  return (cached ??= readPrivateNames());
}

// The first private name found in the text, or null.
export function findPrivate(text, names = privateNames()) {
  const hay = fold(text);
  return names.find((n) => hay.includes(fold(n))) ?? null;
}
