// Phone-size recording of one factory rising on the live map, for the film's opening (4 Nov): an iPhone-sized
// viewport (390x844, 2x), the ?film view (no haze; no pins or labels once the card is open), the card opened by
// script, the building rising, then a slow turn. Frames + demo.json like demo_shots_4nov.mjs. No paid calls.
// With a third argument `street` (Steve, 4 Nov: the phone should show the side of Hawkins the street footage shows):
// the camera stands on Overstone Road at street level (the app's own partCamera, bearing 95, matched to Steve's
// screenshot out/meta-video-4nov-v10/steve-refs/opening-idea-1536.jpg), the model is laid flat, then rises there.
// Run (nothing else rendering): node tools/map_check/phone_shot_4nov.mjs out/meta-video-4nov-v10/phone-hawkins works-hawkins
//   node tools/map_check/phone_shot_4nov.mjs out/meta-video-4nov-v10/phone-hawkins-street works-hawkins street
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync, writeFileSync } from "node:fs";

const [OUT, PLACE = "works-hawkins", MODE = "above"] = process.argv.slice(2);
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(`${OUT}/frames`, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal"] });
const page = await browser.newPage();
await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
await page.goto(`https://told-here.vercel.app/?nointro&film&t=${Date.now()}`, { waitUntil: "networkidle2" });
for (let i = 0; i < 30 && !(await page.evaluate(() => document.documentElement.dataset.mapReady)); i++) await pause(1000);
await pause(1000);
if (MODE === "street") {
  await page.evaluate((id) => window.livingMap.open(id), PLACE);
  await pause(6500);
  await page.evaluate(() => {
    const L = window.livingMap, m = L.MODELS.hawkins;
    window.__street = L.partCamera(m, { bearing: 95, w: 26, pitch: 84, low: 0.18, closer: 0.2 }, 0);
    L.cutFor(m, [window.__street]);
    L.map.jumpTo(window.__street);
    L.map.panBy([-45, 0], { duration: 0 });
    window.__street = { center: L.map.getCenter(), zoom: L.map.getZoom(), pitch: L.map.getPitch(), bearing: L.map.getBearing() };
    Object.assign(m, { value: 0, t0: 0, from: 0, to: 0, up: false, waiting: false });   // laid flat, to rise again
  });
  await pause(3000);   // tiles settle
}
const cdp = await page.createCDPSession();
const frames = [];
let n = 0;
cdp.on("Page.screencastFrame", async (f) => {
  const file = `${OUT}/frames/${String(n++).padStart(5, "0")}.jpg`;
  writeFileSync(file, Buffer.from(f.data, "base64"));
  frames.push({ file, ts: f.metadata.timestamp });
  await cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
});
await cdp.send("Page.startScreencast", { format: "jpeg", quality: 92, maxWidth: 780, maxHeight: 1688, everyNthFrame: 1 });
await pause(300);
const t0 = frames.length ? frames[0].ts : Date.now() / 1000;
const marks = {};
const mark = (k) => (marks[k] = Date.now() / 1000 - t0);
if (MODE === "street") {
  // a slow look along the front while it rises (a few degrees, a touch closer), so the screencast keeps sending frames
  await page.evaluate(() => { const L = window.livingMap, v = window.__street;
    L.map.easeTo({ ...v, bearing: v.bearing - 2, duration: 900, easing: (t) => t, essential: true }); });
  await pause(800);
  mark("rise");
  await page.evaluate(() => { const L = window.livingMap, m = L.MODELS.hawkins, v = window.__street;
    Object.assign(m, { from: 0, to: 1, t0: performance.now(), dur: 2200, up: true });
    L.map.easeTo({ ...v, bearing: v.bearing + 4, zoom: v.zoom + 0.12, duration: 8000, easing: (t) => t * (2 - t), essential: true }); });
  await pause(8200);
} else {
  mark("open");
  await page.evaluate((id) => window.livingMap.open(id), PLACE);
  await pause(5600);
  mark("turn");
  await page.evaluate(() => { const L = window.livingMap; L.map.easeTo({ bearing: L.map.getBearing() - 30, pitch: 62, duration: 9000, easing: (t) => t, essential: true }); });
  await pause(9500);
}
await cdp.send("Page.stopScreencast");
await pause(300);
writeFileSync(`${OUT}/demo.json`, JSON.stringify({ t0, marks, frames: frames.filter((f) => f.ts >= t0).map((f) => ({ ...f, at: f.ts - t0 })) }, null, 1));
console.log(JSON.stringify({ frames: frames.length, marks }));
await browser.close();
