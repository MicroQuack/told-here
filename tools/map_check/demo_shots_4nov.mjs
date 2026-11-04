// Demo film v9 shots (4 Nov): records the live map at 1920x1080, like demo_shots_2nov.mjs.
//   town: Webb's (Express Boot, Bunting Road) rises close up and the camera turns along its gables; then the camera
//         pulls back over the whole town while the other 12 factories rise one after another (script v9, 0:00-0:20).
//         The card, Map options and the legend are hidden; the header stays. No paid calls.
//   card <place id> <firms|photo|memory>: the card opens and the building rises, the camera turns slowly round it, then
//         the card scrolls to "Who was here" and opens it (firms), opens the first photo full screen (photo), or scrolls
//         to the shared memory (memory). No paid calls.
//   britain: from over the town (all pins showing), the camera rises and flattens until Britain fills the frame, then
//         holds; the screen positions of Northampton and the ending's three places are saved in demo.json. No paid calls.
//   ask "<question>": the front card's "Ask the map a question", the question typed, the agent's answer played out and
//         "Searched N sources" opened. One paid Muse Spark Open call (about 1.3 US cents); the reply goes in reply.json.
// Run (check nothing else is rendering first: pgrep -lf "chrome-headless-shell|ffmpeg|[Bb]lender"):
//   node tools/map_check/demo_shots_4nov.mjs town out/meta-video-4nov-v9/town
//   node tools/map_check/demo_shots_4nov.mjs card out/meta-video-4nov-v9/churchs churchs-st-james-road firms
//   node tools/map_check/demo_shots_4nov.mjs ask out/meta-video-4nov-v9/ask "Who showed the Queen round Church's?"
// Then make a constant 30 fps clip from frames/ (tools/demo_v9_4nov.py clip).
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync, writeFileSync } from "node:fs";

const [mode = "town", OUT = `out/demo-${mode}`, ARG1, ARG2] = process.argv.slice(2);
const URL = "https://told-here.vercel.app/";
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(`${OUT}/frames`, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal", "--autoplay-policy=no-user-gesture-required"] });
const page = await browser.newPage();
await page.setViewport({ width: 1920, height: 1080 });
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
await page.goto(`${URL}?demo=${Date.now()}`, { waitUntil: "networkidle2" });
for (let i = 0; i < 30 && !(await page.evaluate(() => document.documentElement.dataset.mapReady && !document.getElementById("th-intro"))); i++) await pause(1000);


async function startRecording() {
  const cdp = await page.createCDPSession();
  const frames = [];
  let n = 0;
  cdp.on("Page.screencastFrame", async (f) => {
    const file = `${OUT}/frames/${String(n++).padStart(5, "0")}.jpg`;
    writeFileSync(file, Buffer.from(f.data, "base64"));
    frames.push({ file, ts: f.metadata.timestamp });
    await cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
  });
  await cdp.send("Page.startScreencast", { format: "jpeg", quality: 92, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
  await pause(300);
  const t0 = frames.length ? frames[0].ts : Date.now() / 1000;
  return { cdp, frames, t0 };
}
if (mode === "town") {
const WEBBS = "express-boot";
// Load every model first: opening each card loads its building (one stands at a time; the last is lowered below).
const ids = await page.evaluate(() => Object.values(window.livingMap.MODELS).filter((m) => m.pinId && m.file).map((m) => m.id));
for (const id of ids) {
  await page.evaluate((id) => { const L = window.livingMap; L.open(L.MODELS[id].pinId); }, id);
  await pause(600);
}
for (let i = 0; i < 60 && !(await page.evaluate(() => Object.values(window.livingMap.MODELS).filter((m) => m.pinId && m.file).every((m) => m.load === "ready"))); i++) await pause(1000);
await page.evaluate((WEBBS) => {
  const L = window.livingMap, m = L.MODELS[WEBBS];
  document.getElementById("close")?.click();
  const s = document.createElement("style");
  s.textContent = "#intro,#panel,#options,.legend,#legend,.map-legend,.maplibregl-ctrl-bottom-right,.maplibregl-ctrl-bottom-left{display:none!important}";
  document.head.append(s);
  for (const x of Object.values(L.MODELS)) Object.assign(x, { value: 0, t0: 0, from: 0, to: 0, up: false, waiting: false });
  // Close on Bunting Road, a little to the left of the best side, so the turn runs along the Dutch gables.
  window.__webbsView = { center: m.centre, zoom: 19.75 + Math.log2(41.5 / m.size) + 0.35, pitch: 66, bearing: m.bearing - 22,
    padding: { top: 260, bottom: 0, left: 0, right: 0 } };
  L.map.jumpTo(window.__webbsView);
  L.cutFor(m, [window.__webbsView, { ...window.__webbsView, bearing: m.bearing + 12 }]);
}, WEBBS);
await pause(3500); // tiles settle

const cdp = await page.createCDPSession();
const frames = [];
let n = 0;
cdp.on("Page.screencastFrame", async (f) => {
  const file = `${OUT}/frames/${String(n++).padStart(5, "0")}.jpg`;
  writeFileSync(file, Buffer.from(f.data, "base64"));
  frames.push({ file, ts: f.metadata.timestamp });
  await cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
});
await cdp.send("Page.startScreencast", { format: "jpeg", quality: 92, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
await pause(300);
const t0 = frames.length ? frames[0].ts : Date.now() / 1000;
const marks = {};
const mark = (k) => (marks[k] = Date.now() / 1000 - t0);

// A tiny drift from the first frame, so the screencast keeps sending frames.
await page.evaluate(() => { const L = window.livingMap, v = window.__webbsView;
  L.map.easeTo({ ...v, bearing: v.bearing + 3, duration: 1200, easing: (t) => t, essential: true }); });
await pause(1000);
mark("rise");
await page.evaluate((WEBBS) => {
  const L = window.livingMap, m = L.MODELS[WEBBS], v = window.__webbsView, now = performance.now();
  Object.assign(m, { from: 0, to: 1, t0: now, dur: 2200, up: true });
  L.map.easeTo({ ...v, bearing: m.bearing + 12, zoom: v.zoom + 0.15, duration: 9000, easing: (t) => t * (2 - t), essential: true });
}, WEBBS);
await pause(8200);
mark("pullback");
await page.evaluate((WEBBS) => {
  const L = window.livingMap, all = Object.values(L.MODELS).filter((m) => m.pinId && m.file), now = performance.now();
  L.uncut();
  const b = all.reduce((b, m) => b.extend(m.centre), new maplibregl.LngLatBounds(all[0].centre, all[0].centre));
  const wide = L.map.cameraForBounds(b, { bearing: 20, padding: { top: 160, bottom: 110, left: 140, right: 140 } });
  const m0 = L.MODELS[WEBBS];
  // The others rise one after another, nearest first, while the camera climbs.
  const rest = all.filter((m) => m !== m0).sort((a, c) => Math.hypot(a.centre[0] - m0.centre[0], a.centre[1] - m0.centre[1])
    - Math.hypot(c.centre[0] - m0.centre[0], c.centre[1] - m0.centre[1]));
  rest.forEach((m, i) => Object.assign(m, { from: 0, to: 1, t0: now + 1500 + i * 450, dur: 2000, up: true }));
  const smooth = (t) => (1 - Math.cos(Math.PI * t)) / 2;
  L.map.easeTo({ center: wide.center, zoom: wide.zoom + 0.55, pitch: 55, bearing: 20, padding: { top: 0, bottom: 0, left: 0, right: 0 },
    duration: 10000, easing: smooth, essential: true });
  window.__wide = wide;
}, WEBBS);
await pause(10200);
mark("wide");
await page.evaluate(() => { const L = window.livingMap;
  L.map.easeTo({ bearing: 28, zoom: L.map.getZoom() + 0.08, duration: 6000, easing: (t) => t, essential: true }); });
await pause(6000);
await cdp.send("Page.stopScreencast");
await pause(300);
writeFileSync(`${OUT}/demo.json`, JSON.stringify({ t0, marks, frames: frames.filter((f) => f.ts >= t0).map((f) => ({ ...f, at: f.ts - t0 })), errors }, null, 1));
console.log(JSON.stringify({ frames: frames.length, marks, errors }));

} else {
let places = null;
if (mode === "britain") {
  await page.evaluate(() => {
    const L = window.livingMap, all = Object.values(L.MODELS).filter((m) => m.pinId && m.file);
    const s = document.createElement("style");
    s.textContent = "#intro,#panel,#options,.legend,#legend,.map-legend{display:none!important}";
    document.head.append(s);
    const b = all.reduce((b, m) => b.extend(m.centre), new maplibregl.LngLatBounds(all[0].centre, all[0].centre));
    const wide = L.map.cameraForBounds(b, { bearing: 20, padding: { top: 160, bottom: 110, left: 140, right: 140 } });
    L.map.jumpTo({ center: wide.center, zoom: wide.zoom + 0.55, pitch: 55, bearing: 28, padding: { top: 0, bottom: 0, left: 0, right: 0 } });
  });
  await pause(4000);
}
const { cdp, frames, t0 } = await startRecording();
const marks = {};
const mark = (k) => (marks[k] = Date.now() / 1000 - t0);
let reply = null;
// Keep the page drawing while nothing moves, so the screencast sends frames.
await page.evaluate(() => { const L = window.livingMap; L.map.easeTo({ bearing: L.map.getBearing() + 2, duration: 1500, essential: true }); });
await pause(1200);
if (mode === "britain") {
  mark("rise");
  // England and Wales fill the frame; Northampton sits a little right of the middle.
  const BRITAIN = { center: [-2.0, 52.85], zoom: 6.25, pitch: 0, bearing: 0 };
  await page.evaluate((v) => { const L = window.livingMap, smooth = (t) => (1 - Math.cos(Math.PI * t)) / 2;
    // The pins fade as the camera climbs: far out, the map spreads them apart so they could be tapped, which would
    // look like factories all over England.
    const s = document.createElement("style");
    s.textContent = ".pin,.pin-name,.place-name,.label-leaders,.maplibregl-marker{transition:opacity 1.6s;opacity:0!important}";
    setTimeout(() => document.head.append(s), 2200);
    L.map.easeTo({ ...v, duration: 9000, easing: smooth, essential: true }); }, BRITAIN);
  await pause(9600);
  mark("still");
  places = await page.evaluate(() => { const L = window.livingMap, P = { northampton: [-0.897, 52.237], stoke: [-2.18, 53.003],
    lancashire: [-2.40, 53.76], wales: [-3.45, 51.65] };
    return Object.fromEntries(Object.entries(P).map(([k, ll]) => { const p = L.map.project(ll); return [k, [p.x, p.y]]; })); });
  await pause(1500);
} else if (mode === "card") {
  const [place, extra] = [ARG1, ARG2 || "firms"];
  mark("open");
  await page.evaluate((id) => window.livingMap.open(id), place);
  await pause(5200); // fly 2.4 s, rise 2 s
  mark("turn");
  await page.evaluate(() => { const L = window.livingMap; L.map.easeTo({ bearing: L.map.getBearing() + 25, duration: 14000, easing: (t) => t, essential: true }); });
  await pause(2500);
  mark("scroll");
  await page.evaluate(async (extra) => {
    const body = document.getElementById("panel-body");
    const el = extra === "firms" ? body.querySelector("details.firms") : extra === "photo" ? body.querySelector("[data-shot]") : body.querySelector(".story.memory");
    const to = el.offsetTop - body.offsetTop - 16, from = body.scrollTop, ms = 1800, t = performance.now();
    await new Promise((done) => { const step = (now) => { const k = Math.min(1, (now - t) / ms), e = k < .5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
      body.scrollTop = from + (to - from) * e; k < 1 ? requestAnimationFrame(step) : done(); }; requestAnimationFrame(step); });
  }, extra);
  await pause(1200);
  mark("extra");
  await page.evaluate((extra) => {
    const body = document.getElementById("panel-body");
    if (extra === "firms") body.querySelector("details.firms").open = true;
    if (extra === "photo") body.querySelector("[data-shot]").click();
    if (extra === "memory") { const d = body.querySelector(".story.memory details.mem-more"); if (d) d.open = true; }
  }, extra);
  await pause(6500);
} else if (mode === "ask") {
  await pause(800);
  mark("ask");
  await page.click("#intro-ask");
  await pause(1200);
  mark("type");
  await page.type(".ask-box input", ARG1, { delay: 70 });
  await pause(700);
  const res = page.waitForResponse((r) => r.url().endsWith("/api/ask") && r.request().method() === "POST", { timeout: 120000 });
  mark("submit");
  await page.click(".ask-box button[type=submit]");
  reply = await (await res).json();
  mark("reply");
  const play = 1500 + (reply.actions || []).reduce((t, a) => t + ({ fly_to: 3800, open_card: 3200, show_picture: 2400 }[a.do] || 0), 0);
  await pause(play + 3000);
  mark("steps");
  await page.evaluate(() => { const d = document.querySelector(".ask-pinned details.agent"); d.open = true;
    d.scrollIntoView({ behavior: "smooth", block: "center" }); });
  await pause(6000);
}
await cdp.send("Page.stopScreencast");
await pause(300);
writeFileSync(`${OUT}/demo.json`, JSON.stringify({ t0, marks, places, frames: frames.filter((f) => f.ts >= t0).map((f) => ({ ...f, at: f.ts - t0 })), errors }, null, 1));
if (reply) writeFileSync(`${OUT}/reply.json`, JSON.stringify(reply, null, 1));
console.log(JSON.stringify({ frames: frames.length, marks, errors, answer: reply?.answer, actions: reply?.actions, cost: reply?.cost_usd }));
}
await browser.close();
