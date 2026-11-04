// Sound demo (1 Nov): records the map at desktop size with sound on (tap a factory, watch it rise, close the card, tap
// another) and logs every sound the page starts, with its time and level. sound_demo_mix.py then lays the real files
// under the frames, so Steve can judge the new sounds in place. Headless browsers record no audio themselves.
// Run (map server on 8791 up; check nothing else is rendering first): node tools/map_check/sound_demo.mjs out/sound-demo
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync, writeFileSync } from "node:fs";

const OUT = process.argv[2] || "out/sound-demo";
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(`${OUT}/frames`, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal", "--autoplay-policy=no-user-gesture-required"] });
const page = await browser.newPage();
await page.setViewport({ width: 1280, height: 800 });
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
// Log each sound as it starts: the file it came from (matched by length), the time, and the gain it fades up to.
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
const cdp = await page.createCDPSession();
const frames = [];
let n = 0;
cdp.on("Page.screencastFrame", async (f) => {
  const file = `${OUT}/frames/${String(n++).padStart(5, "0")}.jpg`;
  writeFileSync(file, Buffer.from(f.data, "base64"));
  frames.push({ file, ts: f.metadata.timestamp });
  await cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
});
await cdp.send("Page.startScreencast", { format: "jpeg", quality: 85, everyNthFrame: 1 });
// The screencast runs from the start: without it a headless page draws no frames and the intro never finishes.
await page.goto(`http://127.0.0.1:8791/index.html?demo=${Date.now()}`, { waitUntil: "networkidle2" });
for (let i = 0; i < 30 && !(await page.evaluate(() => window.livingMap && !document.getElementById("th-intro"))); i++) await pause(1000);
console.log(await page.evaluate(() => JSON.stringify({ lm: !!window.livingMap, intro: !!document.getElementById("th-intro"), ready: document.documentElement.dataset.mapReady, cls: document.getElementById("th-intro")?.className })), frames.length);
await pause(1500);
const origin = await page.evaluate(() => performance.timeOrigin / 1000); // page clock to wall clock, as the frames use
const t0 = frames.length ? frames.at(-1).ts : Date.now() / 1000; // the demo starts here; earlier frames are dropped

await pause(800);
await page.click("#options > summary"); await pause(500);
await page.click("#sound-btn"); await pause(700);
await page.click("#options > summary"); await pause(900);
await page.click('.pin[data-map-place="works-crockett-jones"]'); await pause(7500);
await page.click("#close"); await pause(2600);
await page.click('.pin[data-map-place="works-trickers"]'); await pause(7000);
await cdp.send("Page.stopScreencast");
await pause(300);

const sounds = await page.evaluate(() => window.__sounds);
const at = (s) => origin + s.t / 1000 - t0;
writeFileSync(`${OUT}/demo.json`, JSON.stringify({ t0, frames: frames.filter((f) => f.ts >= t0).map((f) => ({ ...f, at: f.ts - t0 })),
  sounds: sounds.map((s) => ({ ...s, at: at(s) })).filter((s) => s.at > -0.5), errors }, null, 1));
console.log(JSON.stringify({ frames: frames.filter((f) => f.ts >= t0).length, sounds: sounds.map((s) => `${s.name} ${at(s).toFixed(2)}`), errors }));
await browser.close();
