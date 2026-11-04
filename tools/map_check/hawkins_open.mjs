// Demo film opening (2 Nov): records the live map at 1920x1080 with sound on, from the logo intro: tap G. T. Hawkins, watch it rise, then
// the card scrolls to Steve's memory "Opposite Hawkins". Logs every sound the page starts (as sound_demo.mjs does), so
// the app's own files can be laid under the frames. Headless browsers record no audio themselves.
// Run (check nothing else is rendering first): node tools/map_check/hawkins_open.mjs out/meta-video-2nov/test-opening/map
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync, writeFileSync } from "node:fs";

const OUT = process.argv[2] || "out/hawkins-open";
const URL = process.argv[3] || "https://told-here.vercel.app/";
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
await page.goto(`${URL}?intro&demo=${Date.now()}`, { waitUntil: "networkidle2" });
for (let i = 0; i < 30 && !(await page.evaluate(() => document.documentElement.dataset.mapReady && !document.getElementById("th-intro"))); i++) await pause(1000);
// Sound on without opening the menu on screen, so the shot runs straight from the logo intro to the tap.
await page.evaluate(() => document.getElementById("sound-btn").click());
const origin = await page.evaluate(() => performance.timeOrigin / 1000);
const t0 = frames.length ? frames[0].ts : Date.now() / 1000; // the shot starts with the page's own logo intro

await pause(1200);
const tap = Date.now() / 1000;
await page.click('.pin[data-map-place="works-hawkins"]'); await pause(6500);
// Slow scroll down the card to the memory, then hold on it.
await page.evaluate(async () => {
  const body = document.getElementById("panel-body");
  const card = [...body.querySelectorAll(".story")].find((s) => s.textContent.includes("Opposite Hawkins"));
  const to = card.offsetTop - body.offsetTop - 70, from = body.scrollTop, ms = 2200;
  const t = performance.now();
  await new Promise((done) => { const step = (now) => { const k = Math.min(1, (now - t) / ms), e = k < .5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
    body.scrollTop = from + (to - from) * e; k < 1 ? requestAnimationFrame(step) : done(); }; requestAnimationFrame(step); });
});
await pause(4000);
await cdp.send("Page.stopScreencast");
await pause(300);

const sounds = await page.evaluate(() => window.__sounds);
const at = (s) => origin + s.t / 1000 - t0;
writeFileSync(`${OUT}/demo.json`, JSON.stringify({ t0, frames: frames.filter((f) => f.ts >= t0).map((f) => ({ ...f, at: f.ts - t0 })),
  sounds: sounds.map((s) => ({ ...s, at: at(s) })).filter((s) => s.at > -0.5), errors, tapAt: tap - t0 }, null, 1));
console.log(JSON.stringify({ frames: frames.filter((f) => f.ts >= t0).length, sounds: sounds.map((s) => `${s.name} ${at(s).toFixed(2)}`), errors }));
await browser.close();
