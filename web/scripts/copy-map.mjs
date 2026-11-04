// Copies the map (../map, where Steve's sessions edit it) into public/ for the live site, leaving out anything
// private or unused: backups, published films (memories with the person's yes do go), stories and places marked off_map (family stories), old model
// versions, mockups. Run before every deploy: `node scripts/copy-map.mjs && npx vercel deploy --prod`.
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { findPrivate, privateNames } from "../lib/private-names.js";
import { writeMemoryPack } from "./build-search-pack.mjs";

privateNames(); // no list of private names (web/private-names.json or PRIVATE_NAMES): stop before touching public/

const WEB = join(dirname(fileURLToPath(import.meta.url)), "..");
const MAP = join(WEB, "..", "map");
const OUT = join(WEB, "public");
const KEEP = new Set(["privacy.html"]); // public/ files that belong to web/, not the map
const BACKUP = /\.bak|\.v\d+\.mp3$/;

for (const f of readdirSync(OUT)) if (!KEEP.has(f) && !BACKUP.test(f)) rmSync(join(OUT, f), { recursive: true });

const copy = (rel) => { mkdirSync(dirname(join(OUT, rel)), { recursive: true }); cpSync(join(MAP, rel), join(OUT, rel)); };
const read = (rel) => readFileSync(join(MAP, rel), "utf8");
const write = (rel, text) => { mkdirSync(dirname(join(OUT, rel)), { recursive: true }); writeFileSync(join(OUT, rel), text); };

// Pages (one code comment names a family story; it stays on the Mac)
write("index.html", read("index.html").replace(/(are not shown) \([^)\n]*, 29 Oct\)/, "$1"));
copy("share.html");

// Places: the same off_map filter the map applies on screen, done here so the private parts never leave the Mac.
const places = JSON.parse(read("data/places.json"));
places.places = places.places.filter((p) => !p.off_map);
for (const p of places.places) p.stories = p.stories.filter((s) => !s.off_map);
const placesText = JSON.stringify(places.places);
places.pictures = Object.fromEntries(Object.entries(places.pictures || {}).filter(([k, v]) => placesText.includes(`"${k}"`) || placesText.includes(v.src)));
write("data/places.json", JSON.stringify(places, null, 1));

// Memories are published from the editor on the Mac, only after the person's own yes to that exact card. Online they
// go up as they are (no stories: those are films, still Mac only). No file yet: an empty one keeps the console clean.
const pub = existsSync(join(MAP, "data/published.json")) ? JSON.parse(read("data/published.json")) : {};
write("data/published.json", JSON.stringify({ stories: [], memories: pub.memories || [], updated: pub.updated }, null, 1));
// Ask's memory pack (lib/memory-pack.json, git-ignored): rebuilt from the published memories before every deploy, so a
// memory taken down leaves Ask at the same time it leaves the map.
console.log(`memory pack: ${writeMemoryPack(JSON.parse(read("data/search-pack.json")).places, pub.memories || [])} passages`);
copy("data/memory-pack.json");

// search-pack.json: the passages Ask searches (built by scripts/build-search-pack.mjs; public sources only), so anyone can see them
for (const f of ["models.json", "trade.json", "search-pack.json", "context-buildings.geojson", "shoe-quarter.geojson", "barratt-footprint-osm.geojson"]) copy(`data/${f}`);

// Models: only the versions models.json names (factories and landmarks)
for (const m of new Set(read("data/models.json").match(/models\/[\w-]+\.glb/g))) if (existsSync(join(MAP, m))) copy(m);

// Pictures: only those a page or data file names
const used = [read("index.html"), read("share.html"), JSON.stringify(places), read("data/models.json")].join(" ");
for (const dir of ["img", "img/thumbs"]) for (const f of readdirSync(join(MAP, dir))) { // thumbs: the card's photo strip (4 Nov)
  if (statSync(join(MAP, dir, f)).isFile() && used.includes(`${dir}/${f}`)) copy(`${dir}/${f}`);
}

for (const f of readdirSync(join(MAP, "fonts"))) if (f.endsWith(".woff2")) copy(`fonts/${f}`);

// Sounds: the effects and the tour voice, no backups or old takes
for (const dir of ["sounds", "sounds/tour"]) for (const f of readdirSync(join(MAP, dir))) {
  if (f.endsWith(".mp3") && !BACKUP.test(f) && statSync(join(MAP, dir, f)).isFile()) copy(`${dir}/${f}`);
}

// Last check: nothing private by name
const sizes = [];
const walk = (d) => { for (const f of readdirSync(d)) { const p = join(d, f); statSync(p).isDirectory() ? walk(p) : sizes.push([p, statSync(p).size]); } };
walk(OUT);
const text = sizes.filter(([p]) => /\.(html|json|geojson)$/.test(p)).map(([p]) => readFileSync(p, "utf8")).join(" ");
if (findPrivate(text)) throw new Error("A private name is in public/ (see web/private-names.json). Do not deploy.");
console.log(`public/: ${sizes.length} files, ${(sizes.reduce((a, [, s]) => a + s, 0) / 1e6).toFixed(1)} MB`);
