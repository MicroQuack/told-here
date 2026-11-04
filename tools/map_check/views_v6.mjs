// Fixed views for the 30 Oct upgrade (town, Map in 1900, light), at desktop and phone size, for before/after.
// Run (map server on 8791 up; check nothing else is rendering first):
//   node tools/map_check/views_v6.mjs out/map-check/v6/c-light-before
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync } from "node:fs";

const OUT = process.argv[2] || "out/map-check/v6/views";
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(OUT, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal"] });

// Each view: a camera, whether the factories stand, and whether the 1900 map shows.
const VIEWS = [
  ["1-start", null, false, false],
  ["2-quarter", { center: [-0.8905, 52.2425], zoom: 16.2, pitch: 55, bearing: -20 }, true, false],
  ["3-trickers-street", "trickers", true, false],
  ["4-then-start", null, false, true],
  ["5-then-quarter", { center: [-0.8905, 52.2425], zoom: 16.2, pitch: 0, bearing: 0 }, true, true],
];
for (const [tag, vp] of [["desktop", { width: 1440, height: 900 }], ["phone", { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true }]]) {
  const page = await browser.newPage();
  await page.setViewport(vp);
  page.on("pageerror", (e) => console.log(tag, "page error:", e.message));
  page.on("console", (m) => ["error", "warn"].includes(m.type()) && !m.text().includes("404") && !m.text().includes("found null") && console.log(tag, "console:", m.text()));
  await page.goto("http://127.0.0.1:8791/?v6=" + Date.now(), { waitUntil: "networkidle2" });
  await page.waitForFunction(() => window.livingMap && !document.getElementById("loading"), { timeout: 30000 });
  await page.waitForFunction(() => Object.values(window.livingMap.MODELS).every((m) => m.load === "ready"), { timeout: 90000 });
  const start = await page.evaluate(() => { const m = window.livingMap.map; return { center: m.getCenter().toArray(), zoom: m.getZoom(), pitch: 0, bearing: 0 }; });
  for (const [name, cam, up, then] of VIEWS) {
    await page.evaluate((cam, up, then, start) => {
      const L = window.livingMap;
      for (const m of Object.values(L.MODELS)) { m.value = up ? 1 : 0; m.t0 = 0; }
      L.setThen?.(then);
      document.body.classList.toggle("touring", typeof cam === "string");
      document.getElementById("tour").classList.toggle("on", typeof cam === "string");
      L.map.setMaxPitch(85);
      L.map.jumpTo(typeof cam === "string" ? L.tourCamera(L.MODELS[cam], 0.5) : cam || start);
    }, cam, up, then, start);
    await page.evaluate(() => new Promise((r) => window.livingMap.map.once("idle", r)));
    await pause(1200); // the 1900 map fades in
    await page.screenshot({ path: `${OUT}/${tag}-${name}.jpg`, quality: 82 });
    console.log("saved", `${tag}-${name}`);
  }
  await page.close();
}
await browser.close();
