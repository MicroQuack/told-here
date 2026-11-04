// "Ask the map", an agent (1 Nov 2026). Muse Spark Open (Meta, on Baseten) works with tools that our code runs: it
// searches the map's sources (search-pack.json, built by scripts/build-search-pack.mjs), reads a place, and chooses
// what the map shows the visitor: fly to a place, open its card, show its picture, invite a memory. At most 3 rounds
// of tools, then it must answer. Code checks every answer before anyone sees it; the links shown come from the cited
// passages, never from the model. If Baseten fails, the same steps run on Muse Spark through Meta's own API.
// One brain: the map online (api/ask.js) and on the Mac (editor/server.py runs scripts/ask-cli.mjs) both use this file.
import { readFileSync } from "node:fs";
import { findPrivate, privateNames } from "./private-names.js";

const SOURCES = JSON.parse(readFileSync(new URL("./search-pack.json", import.meta.url), "utf8"));
// Memories people approved for the map: memory-pack.json, git-ignored so the public repo never holds anyone's words.
// It ships with the live site and is rebuilt before every deploy, so a memory taken down leaves Ask too.
let MEMORIES = [];
try { MEMORIES = JSON.parse(readFileSync(new URL("./memory-pack.json", import.meta.url), "utf8")).passages || []; } catch { /* none yet */ }
export const PACK = { ...SOURCES, passages: [...SOURCES.passages, ...MEMORIES] };
const PROVIDERS = [
  { name: "Muse Spark Open", url: "https://inference.baseten.co/v1/chat/completions", model: "meta-models/muse-spark-open-1026",
    keyName: "key", price: [1.25 / 1e6, 4.25 / 1e6] }, // US$ per token, Baseten pricing page, 30 Oct 2026
  { name: "Muse Spark", url: "https://api.meta.ai/v1/chat/completions", model: "muse-spark-1.3",
    keyName: "metaKey", price: [1.25 / 1e6, 4.25 / 1e6] }, // dev.meta.ai pricing (research/LIVING-MEMORY-RESEARCH.md)
];
export const MAX_QUESTION = 300;
export const MAX_ROUNDS = 3; // rounds of tool calls before it must answer
export const NOT_COVERED = "The map's sources don't answer that yet. If you or your family know, please share a memory: "
  + "it could help the next person who asks.";
export const OFF_TOPIC = "The map can't answer that. It answers questions about Northampton's shoe and leather trade from its own "
  + "sources, and never about private people.";
const HEDGE = /\b(report|reported|reportedly|is said|are said|was said|were said|it is said|said to|according to)\b/i;

const SYSTEM = `You are the guide on Told Here, a free map of Northampton's shoe factories. A visitor asks a question.
You have tools: search the map's sources, read one place, and move the map to show the visitor what you found.

How to work:
1. Call search_sources with a few plain keywords (firm, street, trade). You may search again with other words, or
   call get_place to read everything about one place. You have at most ${MAX_ROUNDS} rounds of tool calls.
2. Always show the visitor the place your answer is about, in this order: fly_to, then open_card, then show_picture
   if the place has a picture that fits the question. A "plan" is the factory's own part of an old fire-insurance
   plan, seen from above: choose it for questions about the layout, the floor plan, what it looked like inside or
   from above, or the 1888 or 1899 plans. If the place has no plan, say plainly that the map has no old plan of it,
   give one short fact about the place, and show its photo or model instead: that still counts as covered. For a question about two places, show one, then the other; for
   a list, show the first. Use only place ids and picture ids that the tools gave you. Passages with no place id are
   not on the map: don't move the map for them.
3. If the passages answer part of the question, that counts as covered: answer that part, and say plainly what the
   sources don't say. For a comparison ("which is older?"), give each fact side by side with its date and draw no
   conclusion the passages don't state: the visitor can compare. If the question takes for granted something the
   passages don't say (a fire, a closure, a date), say plainly that the sources don't say that, then give one thing
   they do say about the place: that counts as covered. A passage that starts "A shared memory" is a person's own
   words: say whose memory it is, keep to what they said, and add nothing to it.
   Only if they answer none of it: call invite_memory (with the place id, if the question is about one place on the
   map), and set covered to false.
4. Then reply with JSON only, and no tool call:
   {"covered": true or false, "answer": "...", "sources": ["S3", "S7"]}
   "sources" lists every passage id the answer uses.

Rules for the answer:
- Use ONLY the passages the tools returned. Never add anything they don't say: no dates, names, numbers or places of
  your own, and no guesses. If they answer only part of the question, say what they say and that the rest isn't known.
- Passages marked (reported) must be said as reported ("reportedly", "it is said").
- Questions that are not about Northampton's shoe and leather trade, or that ask about a living private person, are
  not covered: set covered to false without searching. A question about the factories' past (who worked there, what a
  room was like) is about the trade: search first.
- Plain, warm British English for older readers: at most 3 short sentences (about 60 words in all), no links, no
  passage ids in the text. Give the main point; leave out side details.
  Name each place; don't say "here" unless the visitor asked from that place's card.`;

const fn = (name, description, properties = {}, required = Object.keys(properties)) =>
  ({ type: "function", function: { name, description, parameters: { type: "object", properties, required } } });
const PLACE = { type: "string", description: "A place id from the search results, e.g. barratt-footshape-kingsthorpe-road" };
export const TOOLS = [
  fn("search_sources", "Keyword search over the map's sourced passages (factory cards, trade buildings, Historic England and HER records, archive maps, public memories). Returns the best passages with their ids, place ids and pictures.",
    { query: { type: "string", description: "A few keywords" } }),
  fn("get_place", "Everything the map's sources say about one place on the map, with its pictures.", { place_id: PLACE }),
  fn("fly_to", "Fly the map to this place.", { place_id: PLACE }),
  fn("open_card", "Open this place's card on the map.", { place_id: PLACE }),
  fn("show_picture", "Show one picture on this place's card.", { place_id: PLACE, picture: { type: "string", description: "A picture id the tools listed for this place: photo, plan, then, now or model" } }),
  fn("invite_memory", "Offer the visitor a button to share a memory, when the sources don't know. place_id is optional.", { place_id: PLACE }, []),
];

// ---------- Search: BM25 over each passage's name and text ----------
const STOP = new Set(("a an and are as at be been by can could did do does for from had has have how i in into is it its me of on or "
  + "so tell than that the their them then there these they this those to was were what when where which who whom why will with "
  + "would you your about any some there's what's").split(" "));
export function words(s) {
  return String(s || "").toLowerCase().replace(/[’']s\b/g, "").replace(/[^a-z0-9]+/g, " ").split(" ")
    .filter((w) => w && !STOP.has(w)).map(stem);
}
// A light stemmer, enough for "makes", "making" and "make" (or "closed" and "closing") to meet.
function stem(w) {
  if (w.length > 3 && w.endsWith("s") && !w.endsWith("ss")) w = w.slice(0, -1);
  if (w.length > 5 && w.endsWith("ing")) w = w.slice(0, -3);
  else if (w.length > 5 && w.endsWith("ed")) w = w.slice(0, -2);
  return w.length > 3 && w.endsWith("e") ? w.slice(0, -1) : w;
}
function index(passages) {
  const docs = passages.map((p) => { const t = [...words(p.name), ...words(p.name), ...words(p.text)]; return { p, t, tf: t.reduce((m, w) => m.set(w, (m.get(w) || 0) + 1), new Map()) }; });
  const df = new Map();
  for (const d of docs) for (const w of d.tf.keys()) df.set(w, (df.get(w) || 0) + 1);
  return { docs, df, avg: docs.reduce((a, d) => a + d.t.length, 0) / Math.max(1, docs.length) };
}
const INDEXES = new WeakMap();
export function search(query, pack = PACK, k = 6) {
  if (!INDEXES.has(pack)) INDEXES.set(pack, index(pack.passages));
  const { docs, df, avg } = INDEXES.get(pack), q = [...new Set(words(query))], N = docs.length;
  return docs.map((d) => {
    let s = 0;
    for (const w of q) {
      const f = d.tf.get(w);
      if (!f) continue;
      const idf = Math.log(1 + (N - df.get(w) + 0.5) / (df.get(w) + 0.5));
      s += (idf * f * 2.2) / (f + 1.2 * (0.25 + (0.75 * d.t.length) / avg));
    }
    return [s, d.p];
  }).filter(([s]) => s > 0).sort((a, b) => b[0] - a[0]).map(([, p]) => p)
    .filter((p, i, all) => all.slice(0, i).filter((x) => (x.place || x.name) === (p.place || p.name)).length < 3) // a spread of places
    .slice(0, k);
}

// ---------- The tools, run by our code ----------
const line = (p, pack) => {
  const place = p.place && pack.places[p.place];
  const where = place ? `place ${p.place}${place.pictures.length ? `; pictures: ${place.pictures.map((x) => x.id).join(", ")}` : ""}` : "not on the map";
  return `[${p.id}] ${p.name} (${where})${p.reported ? " (reported)" : ""}: ${p.text}`;
};
export function placeId(id, pack = PACK) {
  id = String(id || "").trim();
  return pack.places[id] ? id : pack.alias[id] || null;
}
// Runs one tool call. Returns the text for the model; records what it read and what the page should do.
function runTool(name, args, state, pack) {
  if (name === "search_sources") {
    const found = search(args.query, pack);
    state.trail.push({ step: "search", query: String(args.query || "").slice(0, 80), found: found.length });
    found.forEach((p) => state.read.set(p.id, p));
    return found.length ? found.map((p) => line(p, pack)).join("\n") : "Nothing in the map's sources matches those words.";
  }
  const id = placeId(args.place_id, pack), place = id && pack.places[id];
  if (name === "invite_memory") {
    state.actions.push({ do: "invite_memory", place: id || null });
    state.trail.push({ step: "invite_memory", place: id || null });
    return "Done: the visitor will see a button to share a memory.";
  }
  if (!place) return `There is no place "${String(args.place_id || "").slice(0, 60)}" on the map. Use a place id from the search results.`;
  if (name === "get_place") {
    const ps = pack.passages.filter((p) => p.place === id);
    ps.forEach((p) => state.read.set(p.id, p));
    state.trail.push({ step: "read", place: id });
    return `${place.full} (${place.kind}), ${place.address}. Pictures: ${place.pictures.map((x) => `${x.id} (${x.caption})`).join("; ") || "none"}.\n`
      + ps.map((p) => line(p, pack)).join("\n");
  }
  if (name === "fly_to" || name === "open_card") {
    state.actions.push({ do: name, place: id });
    return `Done: the map will ${name === "fly_to" ? "fly to" : "open the card for"} ${place.name}.`;
  }
  if (name === "show_picture") {
    const pic = place.pictures.find((x) => x.id === String(args.picture || "").trim().toLowerCase());
    if (!pic) return `${place.name} has no picture "${String(args.picture || "").slice(0, 30)}". Its pictures: ${place.pictures.map((x) => x.id).join(", ") || "none"}.`;
    state.actions.push({ do: "show_picture", place: id, picture: pic.id });
    return `Done: the card will show ${pic.caption}.`;
  }
  return `Unknown tool ${name}.`;
}

// ---------- Checks on the answer ----------
const NUM = /\d+/g, LINK = /(https?:\/\/\S+|www\.\S+)/g;
// Sentence ends, not counting initials ("W. Barratt") or short forms ("Co.", "St.").
export const sentences = (t) => (t.replace(/\b([A-Z]|Co|St|Ltd|Bros|Mr|Mrs|Dr|No|c)\./g, "$1").match(/[.!?]+(\s|$)/g) || []).length;
// [data, reason]: reason is null when the answer passes every check. `read` holds the passages the tools handed over.
export function check(reply, read, question) {
  let data;
  try { data = JSON.parse(reply.slice(reply.indexOf("{"), reply.lastIndexOf("}") + 1)); } catch { return [null, "The reply was not JSON."]; }
  const byId = new Map(read.map((p) => [p.id, p]));
  const ids = data.sources ?? data.facts ?? [];
  if (!Array.isArray(ids) || ids.some((i) => !byId.has(i))) return [null, "It cites passages the tools did not return. Cite only passage ids from the tool results."];
  const answer = String(data.answer || "").trim();
  if (!data.covered) return [{ covered: false, answer, sources: [] }, null];
  if (!ids.length || !answer) return [null, "A covered answer must cite at least one passage."];
  if (answer.length > 700) return [null, "The answer is too long."];
  if (sentences(answer) > 3) return [null, "The answer has more than 3 sentences. Keep to the main point, in at most 3 short sentences."];
  if (findPrivate(answer)) return [null, "The answer names someone the map keeps private."];
  const cited = ids.map((i) => byId.get(i));
  const allowed = new Set(cited.flatMap((p) => p.sources));
  const badLinks = (answer.match(LINK) || []).filter((u) => !allowed.has(u.replace(/[.,)]+$/, "")));
  if (badLinks.length) return [null, `The answer has links that are not sources of the cited passages: ${badLinks.join(", ")}.`];
  const known = new Set((cited.map((p) => p.text).join(" ") + " " + question).match(NUM) || []);
  const newNumbers = (answer.match(NUM) || []).filter((n) => !known.has(n));
  if (newNumbers.length) return [null, `The answer has numbers that are not in the cited passages: ${newNumbers.join(", ")}.`];
  if (cited.some((p) => p.reported) && !HEDGE.test(answer)) return [null, "It cites a reported passage: say that part as reported (\"reportedly\")."];
  return [{ covered: true, answer, sources: ids }, null];
}

// The page plays only actions for places the answer is about, with real ids and pictures, at most 3 places.
export function pageActions(actions, data, read, focus, pack = PACK) {
  const about = new Set(data.covered ? data.sources.map((i) => read.find((p) => p.id === i)?.place).filter(Boolean) : []);
  if (focus) about.add(focus);
  const out = [], places = [];
  for (const a of actions) {
    if (a.do === "invite_memory") { if (!out.some((x) => x.do === "invite_memory")) out.push(a); continue; }
    if (!data.covered || !about.has(a.place) || !pack.places[a.place]) continue;
    if (a.do === "show_picture" && !pack.places[a.place].pictures.some((x) => x.id === a.picture)) continue;
    if (!places.includes(a.place)) { if (places.length === 3) continue; places.push(a.place); }
    const last = out[out.length - 1];
    if (!last || last.do !== a.do || last.place !== a.place || last.picture !== a.picture) out.push(a);
  }
  // A flight always ends with the card open: add open_card where the model flew to a place but didn't open it.
  for (let i = out.length - 1; i >= 0; i--) {
    const a = out[i];
    if (a.do === "fly_to" && !out.slice(i + 1).some((x) => x.do === "open_card" && x.place === a.place)) {
      const next = out.findIndex((x, j) => j > i && x.do === "fly_to");
      out.splice(next < 0 ? out.length : next, 0, { do: "open_card", place: a.place, by: "code" });
    }
  }
  return out;
}

// ---------- One call to the model ----------
async function call(provider, key, messages, toolChoice) {
  const r = await fetch(provider.url, { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${key}` },
    // The last turn sends no tools ("none" is not accepted by Meta's API), so the model must answer.
    body: JSON.stringify({ model: provider.model, messages, ...(toolChoice !== "none" && { tools: TOOLS, tool_choice: toolChoice }), max_tokens: 3000, temperature: 0.1 }) });
  if (!r.ok) throw new Error(`${provider.name} ${r.status}`);
  const out = await r.json();
  const m = out.choices?.[0]?.message || {};
  return { message: { role: "assistant", content: m.content || "", ...(m.tool_calls?.length && { tool_calls: m.tool_calls }) },
    tin: out.usage?.prompt_tokens || 0, tout: out.usage?.completion_tokens || 0 };
}

export async function ask(question, focusId, { key, metaKey, pack = PACK, callModel = call } = {}) {
  question = String(question || "").split(/\s+/).join(" ").trim().slice(0, MAX_QUESTION);
  if (question.length < 3) return { ok: false, error: "Please type a question." };
  privateNames(); // no list of private names, no answers: stops here rather than skip the check
  const focus = placeId(focusId, pack);
  const here = focus ? `\nThe visitor is asking from the card for ${pack.places[focus].full} (place ${focus}); "here" or "this factory" means that place.` : "";
  const messages = [{ role: "system", content: SYSTEM }, { role: "user", content: question + here }];
  const keys = { key, metaKey }, cost = { usd: 0, tin: 0, tout: 0 };
  let p = PROVIDERS.findIndex((x) => keys[x.keyName]);
  if (p < 0) throw new Error("No model key");
  const step = async (toolChoice) => { // one model call, moving to Meta's API if Baseten fails
    for (;;) {
      try {
        const r = await callModel(PROVIDERS[p], keys[PROVIDERS[p].keyName], messages, toolChoice);
        cost.tin += r.tin; cost.tout += r.tout; cost.usd += r.tin * PROVIDERS[p].price[0] + r.tout * PROVIDERS[p].price[1];
        return r.message;
      } catch (e) {
        const next = PROVIDERS.findIndex((x, i) => i > p && keys[x.keyName]);
        if (next < 0) throw e;
        console.error("ask_fallback", e?.message || "Error"); // never the question itself
        p = next;
      }
    }
  };
  const state = { read: new Map(), actions: [], trail: [] };
  let data = null, reason = null, rounds = 0, retried = false;
  for (;;) {
    const m = await step(rounds < MAX_ROUNDS ? "auto" : "none");
    if (!m.tool_calls || rounds >= MAX_ROUNDS) messages.push({ role: "assistant", content: m.content });
    else {
      messages.push(m);
      rounds++;
      for (const t of m.tool_calls) {
        let args = {};
        try { args = JSON.parse(t.function?.arguments || "{}"); } catch { /* an empty call */ }
        messages.push({ role: "tool", tool_call_id: t.id, content: runTool(t.function?.name, args, state, pack) });
      }
      if (rounds === MAX_ROUNDS) messages.push({ role: "user", content: "That was the last round of tools. Answer now, as JSON." });
      continue;
    }
    [data, reason] = check(m.content || "", [...state.read.values()], question);
    if (!reason || retried) break;
    retried = true;
    messages.push({ role: "user", content: `That answer was rejected: ${reason} Answer again using only the passages, as JSON.` });
  }
  const searched = new Set([...state.read.values()].flatMap((x) => x.sources)).size; // distinct sources handed over
  const out = { ok: true, model: PROVIDERS[p].name, rounds, trail: state.trail, read: state.read.size, searched,
    tokens_in: cost.tin, tokens_out: cost.tout, cost_usd: Math.round(cost.usd * 1e5) / 1e5 };
  if (reason || !data.covered) {
    const invite = state.actions.find((a) => a.do === "invite_memory");
    if (!reason && !invite && !state.trail.length) return { ...out, covered: false, answer: OFF_TOPIC, sources: [], actions: [] }; // not the map's subject
    return { ...out, covered: false, answer: NOT_COVERED, sources: [], actions: [invite || { do: "invite_memory", place: focus }], ...(reason && { rejected: reason }) };
  }
  const read = [...state.read.values()], seen = new Set(), sources = [];
  for (const id of data.sources) {
    const ps = read.find((x) => x.id === id);
    for (const url of ps.sources) if (!seen.has(url)) { seen.add(url); sources.push({ url, about: ps.name }); }
  }
  let actions = pageActions(state.actions, data, read, focus, pack);
  // If the model forgot to show a place, the map still goes there: the first place the answer cites, and for an answer
  // about exactly two places, the second one too.
  const cited = [...new Set(data.sources.map((i) => read.find((x) => x.id === i).place).filter(Boolean))];
  for (const id of cited.length === 2 ? cited : cited.slice(0, 1)) {
    if (!actions.some((a) => a.do === "open_card" && a.place === id)) actions.push({ do: "fly_to", place: id, by: "code" }, { do: "open_card", place: id, by: "code" });
  }
  return { ...out, covered: true, answer: data.answer, sources, cited: data.sources.length, actions };
}
