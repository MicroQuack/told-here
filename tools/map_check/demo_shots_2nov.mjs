// Demo film shots (2 Nov rough cut): records the live map at 1920x1080 with sound on, like hawkins_open.mjs.
//   rise: the town from above, then a tap on Church's and the building rises with its card (draft 7, 0:45).
//   ask:  Map options > Ask the map, "Where did they make Barratt's boots?" typed, and the agent's answer played out
//         (draft 7, 1:00). One paid Muse Spark Open call (about 1-2 US cents); the reply is saved in reply.json.
// Run (check nothing else is rendering first: pgrep -lf "chrome-headless-shell|ffmpeg|[Bb]lender"):
//   node tools/map_check/demo_shots_2nov.mjs rise out/meta-video-2nov/rough-cut/rise
//   node tools/map_check/demo_shots_2nov.mjs ask  out/meta-video-2nov/rough-cut/ask
//   A third argument asks another question (3 Nov):
//   node tools/map_check/demo_shots_2nov.mjs ask out/meta-video-2nov/rough-cut/ask-hawkins-1899 "What did the Hawkins factory look like in 1899?"
// Then make a constant 30 fps clip from frames/ (see the rough-cut builder, tools/demo_rough_cut_2nov.py).
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync, writeFileSync } from "node:fs";

const [mode = "rise", OUT = `out/demo-${mode}`, ASKED] = process.argv.slice(2);
const URL = "https://told-here.vercel.app/";
const QUESTION = ASKED || "Where did they make Barratt's boots?";
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(`${OUT}/frames`, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal", "--autoplay-policy=no-user-gesture-required"] });
const page = await browser.newPage();
await page.setViewport({ width: 1920, height: 1080 });
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
await page.evaluateOnNewDocument(() => {
  window.__sounds = [];
  const N = { tap: 0.32, "card-open": 0.735, "card-close": 0.59, rise: 2.2, "clock-in": 2.05, press: 3.2, skiving: 5.0, whistle: 10.28, hum: 24 };
  const start = AudioBufferSourceNode.prototype.start;
  AudioBufferSourceNode.prototype.start = function (...a) {
    const d = this.buffer?.duration || 0;
    const name = Object.entries(N).sort((x, y) => Math.abs(x[1] - d) - Math.abs(y[1] - d))[0][0];
    window.__sounds.push({ name, t: performance.now(), loop: this.loop });
    return start.apply(this, a);
  };
});
await page.goto(`${URL}?demo=${Date.now()}`, { waitUntil: "networkidle2" });
for (let i = 0; i < 30 && !(await page.evaluate(() => document.documentElement.dataset.mapReady && !document.getElementById("th-intro"))); i++) await pause(1000);
await page.evaluate(() => document.getElementById("sound-btn").click());
await pause(2500); // tiles and models settle before the shot starts

const cdp = await page.createCDPSession();
const frames = [];
let n = 0;
cdp.on("Page.screencastFrame", async (f) => {
  const file = `${OUT}/frames/${String(n++).padStart(5, "0")}.jpg`;
  writeFileSync(file, Buffer.from(f.data, "base64"));
  frames.push({ file, ts: f.metadata.timestamp });
  await cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
});
const origin = await page.evaluate(() => performance.timeOrigin / 1000);
await cdp.send("Page.startScreencast", { format: "jpeg", quality: 92, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
await pause(300);
const t0 = frames.length ? frames[0].ts : Date.now() / 1000;
const marks = {};
const mark = (k) => (marks[k] = Date.now() / 1000 - t0);
let reply = null;

if (mode === "rise") {
  const pins = await page.evaluate(() => [...document.querySelectorAll(".pin[data-map-place]")].map((p) => p.dataset.mapPlace));
  const church = pins.find((p) => p.includes("church"));
  console.log("pins:", pins.join(" "), "-> tapping", church);
  await pause(3000);
  mark("tap");
  await page.click(`.pin[data-map-place="${church}"]`);
  await pause(8000);
} else if (mode === "hawkins") {
  // v2 (Hawkins v7 live): tap Hawkins, scroll the card to Steve's memory, open "Read the whole memory", hold.
  await pause(1500);
  mark("tap");
  await page.click('.pin[data-map-place="works-hawkins"]');
  await pause(6500);
  mark("scroll");
  await page.evaluate(async () => {
    const body = document.getElementById("panel-body");
    const card = [...body.querySelectorAll(".story")].find((s) => s.textContent.includes("Opposite Hawkins"));
    const to = card.offsetTop - body.offsetTop - 70, from = body.scrollTop, ms = 2200;
    const t = performance.now();
    await new Promise((done) => { const step = (now) => { const k = Math.min(1, (now - t) / ms), e = k < .5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
      body.scrollTop = from + (to - from) * e; k < 1 ? requestAnimationFrame(step) : done(); }; requestAnimationFrame(step); });
  });
  await pause(2500);
  mark("more");
  await page.evaluate(() => { const card = [...document.querySelectorAll("#panel-body .story")].find((s) => s.textContent.includes("Opposite Hawkins"));
    const d = card?.querySelector("details.mem-more"); if (d) d.open = true; });
  await pause(5000);
} else {
  await pause(1500);
  mark("options");
  await page.click("#options summary");
  await pause(900);
  mark("ask");
  await page.click("#ask-btn");
  await pause(1200);
  mark("type");
  await page.type(".ask-box input", QUESTION, { delay: 70 });
  await pause(700);
  const res = page.waitForResponse((r) => r.url().endsWith("/api/ask") && r.request().method() === "POST", { timeout: 120000 });
  mark("submit");
  await page.click(".ask-box button[type=submit]");
  reply = await (await res).json();
  mark("reply");
  const play = 1500 + (reply.actions || []).reduce((t, a) => t + ({ fly_to: 3800, open_card: 3200, show_picture: 2400 }[a.do] || 0), 0);
  await pause(play + 2500);
  // Open "Searched N sources" so the agent's steps (search, fly, open card, show picture, code check) are on screen.
  mark("steps");
  await page.evaluate(() => { const d = document.querySelector(".ask-pinned details.agent"); d.open = true;
    d.scrollIntoView({ behavior: "smooth", block: "center" }); });
  await pause(5000);
}
await cdp.send("Page.stopScreencast");
await pause(300);

const sounds = await page.evaluate(() => window.__sounds);
const at = (s) => origin + s.t / 1000 - t0;
writeFileSync(`${OUT}/demo.json`, JSON.stringify({ t0, marks, frames: frames.filter((f) => f.ts >= t0).map((f) => ({ ...f, at: f.ts - t0 })),
  sounds: sounds.map((s) => ({ ...s, at: at(s) })).filter((s) => s.at > -0.5), errors }, null, 1));
if (reply) writeFileSync(`${OUT}/reply.json`, JSON.stringify(reply, null, 1));
console.log(JSON.stringify({ frames: frames.length, marks, sounds: sounds.map((s) => `${s.name} ${at(s).toFixed(2)}`), errors,
  answer: reply?.answer, actions: reply?.actions, cost: reply?.cost_usd }));
await browser.close();
