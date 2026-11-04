// Builds the search pack for "Ask the map" (lib/ask.js): every sourced passage the map may answer from, each with its
// place id (as the map page knows it) and its source links, plus the places the map can show and their pictures.
// Run after any change to the cards, the trade buildings, the research file or the archive passages:
//   node web/scripts/build-search-pack.mjs     (writes map/data/search-pack.json and web/lib/search-pack.json)
// Sources, in order:
//   1. the factory cards (map/data/places.json, and the pins of the 3D factories in models.json): facts and public
//      example memories, as the map shows them;
//   2. the trade buildings (map/data/trade.json);
//   3. the research file of Northampton works (meta/research/northampton-works.json): only facts marked "Confirmed"
//      (read at the linked page: Historic England list entries, HER records, Grace's Guide, Wikipedia);
//   4. archive records from the Northampton Heritage Archive (sources/ask/archive-passages.json, our own words);
//   5. facts about the town's trade and its firms (sources/ask/town-passages.json, our own words, each sourced);
//   6. memories people approved for the map (map/data/published.json) go in a separate, git-ignored memory pack
//      (web/lib/memory-pack.json): their own approved lines about the place, word for word. See memoryPassages().
// Kept out, as on the map: off_map places and stories, places the map hides (shown_by_model), anything unpublished.
// The build stops if a private name gets in (names from web/private-names.json or PRIVATE_NAMES; none there, it stops).
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { findPrivate, privateNames } from "../lib/private-names.js";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const read = (p) => JSON.parse(readFileSync(join(ROOT, p), "utf8"));

// Research works that are on the map under another id (same building: same list entry or HER record).
const ON_MAP = {
  "manfield-wellingborough-road": "works-manfield", "crockett-jones-perry-street": "works-crockett-jones",
  "trickers-st-michaels-road": "works-trickers", "hawkins-overstone-road": "works-hawkins",
  "miller-last-works-arthur-street": "miller-last-works-bunting-road",
};

export function build() {
  privateNames(); // stop before any work if there is no list to check against
  const data = read("map/data/places.json"), models = read("map/data/models.json").models;
  const trade = read("map/data/trade.json").sites, works = read("../research/northampton-works.json").works;
  const archive = read("sources/ask/archive-passages.json").passages;
  const places = {}, alias = {}, passages = [];
  const add = (place, name, text, sources, reported = false, from = "card") => {
    sources = [...new Set(sources.filter((s) => typeof s === "string" && s.startsWith("http")))];
    text = String(text || "").split(/\s+/).join(" ").trim();
    if (text && sources.length) passages.push({ id: `S${passages.length + 1}`, place, name, text, sources, reported, from });
  };

  // The places the page has, worked out as map/index.html does: cards that are on the map, and a works pin for each
  // 3D factory whose story place is not.
  const shown = data.places.filter((p) => !p.off_map && !p.shown_by_model);
  for (const p of shown) places[p.id] = { name: p.short || p.name, full: p.name, kind: "factory", address: p.address, card: p };
  for (const m of models) {
    if (m.place && places[m.place]) { places[m.place].model = true; continue; }
    if (!m.pin) continue;
    const id = `works-${m.id}`;
    places[id] = { name: m.pin.short || m.pin.name, full: m.pin.name, kind: "factory", address: m.pin.address, model: true, card: m.pin };
    if (m.place) alias[m.place] = id; // the id the share page and the card's Ask box use for it
  }
  for (const t of trade) places[t.id] = { name: t.name, full: t.name, kind: "trade building", address: t.address };

  // Pictures the page can show on each card (map/index.html render(): photo, then-and-now slider, old plan, 3D building).
  // "plan": the factory's own crop of a cleared Goad fire-insurance plan (models.json pin "plan", or a card's "plan").
  // A place may have one plan or a list (1888 and 1899); "plan" shows them all, oldest first.
  const plansOf = (c) => [].concat(c.plan || []).sort((a, b) => String(a.year).localeCompare(String(b.year)));
  for (const p of Object.values(places)) {
    const c = p.card || {}, tn = c.then_now, pics = [];
    if (tn && tn.confirmed && tn.then?.licence && tn.now?.licence) pics.push({ id: "then", caption: `${tn.then.caption || "Then"} (${tn.then.year})` }, { id: "now", caption: `${tn.now.caption || "Now"} (${tn.now.year})` });
    else if (c.photo) pics.push({ id: "photo", caption: c.photo.caption });
    if (c.plan) pics.push({ id: "plan", caption: plansOf(c).map((x) => x.caption).join("; and ") });
    if (p.model) pics.push({ id: "model", caption: "The 3D building, which rises on the map" });
    p.pictures = pics;
  }

  // 1. Cards
  for (const [id, p] of Object.entries(places)) {
    const c = p.card;
    if (!c) continue;
    const facts = c.facts || [];
    add(id, p.full, `${p.full} (${c.kind || "shoe factory"}), ${c.address || ""}.`, facts.slice(0, 1).map((f) => f.source));
    for (const f of facts) add(id, p.full, f.text, [f.source], f.kind === "reported");
    for (const s of c.stories || []) {
      if (s.off_map || s.status !== "example") continue; // public, sourced examples only
      add(id, p.full, `A public example memory: "${s.quote || ""}" (${s.who || ""}). ${s.summary || ""}`, [s.source?.link], false, "memory");
    }
    // Who was here (4 Nov): one passage with every firm, oldest first, then one per firm, each with its own source
    const firms = c.firms || [];
    if (firms.length) {
      const today = c.firms_today ? ` Today: ${c.firms_today.text}` : "";
      add(id, p.full, `Who was here at ${p.full}, oldest first: ${firms.map((f) => `${f.name} (${f.years})`).join("; ")}.${today}`,
        firms.map((f) => f.source).concat(c.firms_today ? [c.firms_today.source] : []));
      for (const f of firms) add(id, p.full, `${f.name} was at ${p.full}: ${f.years}.`, [f.source]);
      if (c.firms_today) add(id, p.full, `${p.full} today: ${c.firms_today.text}`, [c.firms_today.source]);
    }
    if (c.photo) add(id, p.full, `Photo on the card: ${c.photo.caption}. Credit: ${c.photo.credit}.`, [c.photo.link], false, "picture");
    for (const ph of c.photos || []) if (ph.link) add(id, p.full, `Photo on the card: ${ph.caption}${ph.date ? `, ${ph.date}` : ""}. Credit: ${ph.credit}${ph.licence ? `, ${ph.licence}` : ""}.`, [ph.link], false, "picture");
    for (const pl of plansOf(c)) add(id, p.full, `Old plan on the card, showing the factory's layout from above: ${pl.caption}. Credit: ${pl.credit}.`, [pl.link], false, "picture");
  }
  // 2. Trade buildings
  for (const t of trade) {
    const bits = [`${t.name}: ${t.kind}, ${t.address}.`];
    if (t.years) bits.push(`Years: ${t.years}.`);
    if (t.standing && t.standing !== "Unknown") bits.push(`Still standing: ${t.standing}.`);
    if (t.now) bits.push(`Now: ${t.now}.`);
    if (t.note) bits.push(`Note: ${t.note}.`);
    add(t.id, t.name, bits.join(" "), t.sources, !!t.reported, "trade");
  }
  // 3. Research file: one passage per confirmed fact, with that fact's own source.
  const off = new Set(data.places.filter((p) => p.off_map).map((p) => p.id));
  for (const w of works) {
    if (off.has(w.id)) continue;
    const place = places[w.id] ? w.id : ON_MAP[w.id] || null;
    const name = place ? places[place].full : w.aliases?.find((a) => a.status === "Confirmed")?.value || w.firm;
    const label = `${name} (${w.firm}, ${w.kind})`;
    const ok = (f) => f && f.status === "Confirmed" && f.value != null && f.source?.startsWith("http");
    if (ok(w.address)) add(place, name, `${label}: ${w.address.value}.`, [w.address.source], false, "research");
    for (const y of w.years || []) if (ok(y)) add(place, name, `${label}: ${y.value}.`, [y.source], false, "research");
    if (ok(w.standing)) add(place, name, `${label}, still standing: ${w.standing.value}.`, [w.standing.source], false, "research");
    if (ok(w.now_used_as)) add(place, name, `${label}, used now as: ${w.now_used_as.value}.`, [w.now_used_as.source], false, "research");
  }
  // 4. Archive records
  for (const a of archive) add(a.place && places[a.place] ? a.place : null, a.name, a.text, a.sources, a.kind === "reported", "archive");
  // 5. The town's trade and its firms
  const town = existsSync(join(ROOT, "sources/ask/town-passages.json")) ? read("sources/ask/town-passages.json").passages : [];
  for (const a of town) add(a.place && places[a.place] ? a.place : null, a.name, a.text, a.sources, a.kind === "reported", "town");
  // 6. Approved memories go in a separate pack (memoryPassages, below), never in this one: this pack is committed and
  // goes into the public repo, and a person who takes their memory down must be able to take it out of Ask too.

  const out = { made: new Date().toISOString().slice(0, 10),
    places: Object.fromEntries(Object.entries(places).map(([id, p]) => [id, { name: p.name, full: p.full, kind: p.kind, address: p.address, pictures: p.pictures }])),
    alias, passages };
  const text = JSON.stringify(out, null, 0);
  if (findPrivate(text)) throw new Error("The search pack contains a private name. Nothing was written.");
  return { out, text };
}

// Ask's memory pack: for each memory people approved for the map (published.json "memories"), the person's own lines
// about the place, word for word: the lines that name it, with one line either side; the first two lines if none
// does. The source is the map, where the whole memory is. The pack is git-ignored (web/lib/memory-pack.json): it ships
// with the live site, is rebuilt by copy-map.mjs before every deploy, and a memory taken down leaves Ask with it.
// places: { id: { name, full } } as in the search pack. Returns passages with ids M1, M2, ...
export function memoryPassages(places, memories) {
  const GENERIC = new Set(["works", "factory", "road", "street", "boot", "shoe", "leather", "sons"]);
  const tokens = (s) => String(s || "").toLowerCase().replace(/[’']s\b/g, "").split(/[^a-z]+/).filter((w) => w.length > 3 && !GENERIC.has(w));
  const out = [];
  for (const m of memories || []) {
    const lines = (m.words || []).map((w) => String(w).split(/\s+/).join(" ").trim()).filter(Boolean);
    for (const id of m.place_ids || []) {
      if (!places[id] || !lines.length) continue;
      const names = new Set(tokens(places[id].name));
      const hits = lines.map((l, i) => (tokens(l).some((w) => names.has(w)) ? i : -1)).filter((i) => i >= 0);
      const keep = hits.length ? [...new Set(hits.flatMap((i) => [i - 1, i, i + 1]))].filter((i) => i >= 0 && i < lines.length).sort((a, b) => a - b) : [0, 1].filter((i) => i < lines.length);
      out.push({ id: `M${out.length + 1}`, place: id, name: places[id].full, reported: false, from: "shared memory",
        text: `A shared memory on the map, "${m.title}", by ${m.who}, in their own words, approved by them for the ${places[id].name} card: ${keep.map((i) => `"${lines[i]}"`).join(" ")}`,
        sources: ["https://told-here.vercel.app/"] });
    }
  }
  return out;
}

export function writeMemoryPack(places, memories) {
  const text = JSON.stringify({ made: new Date().toISOString().slice(0, 10), passages: memoryPassages(places, memories) });
  if (findPrivate(text)) throw new Error("The memory pack contains a private name. Nothing was written.");
  for (const p of ["map/data/memory-pack.json", "web/lib/memory-pack.json"]) writeFileSync(join(ROOT, p), text);
  return JSON.parse(text).passages.length;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const { out, text } = build();
  for (const p of ["map/data/search-pack.json", "web/lib/search-pack.json"]) { mkdirSync(dirname(join(ROOT, p)), { recursive: true }); writeFileSync(join(ROOT, p), text); }
  const published = existsSync(join(ROOT, "map/data/published.json")) ? read("map/data/published.json").memories || [] : [];
  console.log(`memory pack: ${writeMemoryPack(out.places, published)} passages from ${published.length} published memories`);
  const by = {};
  for (const p of out.passages) by[p.from] = (by[p.from] || 0) + 1;
  console.log(`search pack: ${out.passages.length} passages (${Object.entries(by).map(([k, v]) => `${k} ${v}`).join(", ")}), ${Object.keys(out.places).length} places`);
}
