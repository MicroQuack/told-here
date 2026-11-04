// Screenshots of the map at desktop and phone size, for checking before Steve sees it.
// Run (map server on 8791 must be up; check nothing else is rendering first):
//   node tools/map_check/shots.mjs out/map-check/v3
//   node tools/map_check/shots.mjs out/map-check/v3-landmarks landmarks   (the Shoe Quarter and landmark cards only)
//   node tools/map_check/shots.mjs out/map-check/v3-examples examples     (the example memory cards only)
// Uses the headless Chrome that HyperFrames installed and a puppeteer-core from the npx cache.
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync } from "node:fs";

const OUT = process.argv[2] || "out/map-check/v3";
const ONLY_LANDMARKS = process.argv[3] === "landmarks", ONLY_EXAMPLES = process.argv[3] === "examples";
const URL = "http://127.0.0.1:8791/?shots=" + Date.now();
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(OUT, { recursive: true });

// Layout check only: placeholder words, never saved to the map data.
const TEST_EXAMPLE = { id: "test-example", status: "example", title: "TEST: layout check only, not a real memory",
  quote: "Placeholder words to check how a quotation looks on the card. Not a real memory and never saved.",
  who: "Name as the source gives it, years worked",
  source: { name: "Name of the public collection", link: "https://example.org", credit: "Credit line as the source asks", licence: "Licence or permission" } };

const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal"] });

const idle = (page) => page.evaluate(() => new Promise((r) => {
  const m = window.livingMap.map; m.triggerRepaint(); m.once("idle", r); setTimeout(r, 15000);
}));
const pause = (ms) => new Promise((r) => setTimeout(r, ms));

async function run(tag, viewport) {
  const page = await browser.newPage();
  await page.setViewport(viewport);
  page.on("pageerror", (e) => console.log(tag, "page error:", e.message));
  await page.goto(URL, { waitUntil: "networkidle2" });
  await page.waitForFunction(() => window.livingMap && !document.getElementById("loading"), { timeout: 30000 });
  await idle(page); await pause(800);
  const shot = async (name) => { await page.screenshot({ path: `${OUT}/${tag}-${name}.jpg`, quality: 85 }); console.log("saved", `${tag}-${name}`); };
  await shot("1-start");
  if (ONLY_LANDMARKS) return landmarks(page, shot);
  if (ONLY_EXAMPLES) return examples(page, shot);
  await page.click("#help-btn"); await pause(400);
  await shot("2-help");
  await page.click("#help-btn"); await pause(200);
  await page.evaluate(() => window.livingMap.open("works-st-james-works"));
  await pause(6500); await idle(page);
  await shot("3-building");
  await page.evaluate((ex) => { const L = window.livingMap; L.places["true-form-stimpson-avenue"].stories.unshift(ex); L.open("true-form-stimpson-avenue"); }, TEST_EXAMPLE);
  await pause(6500); await idle(page);
  await page.evaluate(() => { const p = document.getElementById("panel"); p.scrollTop = p.querySelector(".story.example").offsetTop - 60; });
  await pause(300);
  await shot("4-example-card");
  await page.click("#close"); await pause(1600);
  await page.click("#street-btn");
  await page.waitForFunction(() => document.getElementById("tour-name").textContent.startsWith("Barratt"), { timeout: 40000 });
  await pause(5200);
  await shot("5-sweep-barratts-turning");
  await page.waitForFunction(() => document.getElementById("tour-stop").textContent === "Lower them", { timeout: 90000 });
  await idle(page); await pause(500);
  await shot("6-sweep-end");
  await page.close();
}

// The example memories: each card, scrolled to its first example.
async function examples(page, shot) {
  for (const id of ["hollis-silver-street", "works-manfield"]) {
    await page.evaluate((id) => window.livingMap.open(id), id);
    await pause(4000); await idle(page);
    await shot(`10-example-${id}`);
    await page.evaluate(() => { const p = document.getElementById("panel"); p.scrollTop = p.querySelector(".story.example").offsetTop - 60; });
    await pause(300);
    await shot(`10-example-${id}-scrolled`);
  }
  await page.close();
}

// The Boot and Shoe Quarter card, then each landmark's card with its building.
async function landmarks(page, shot) {
  await page.evaluate(() => window.livingMap.openQuarter());
  await pause(2500); await idle(page);
  await shot("7-quarter");
  for (const id of ["guildhall", "all-saints", "lift-tower", "station"]) {
    await page.evaluate((id) => window.livingMap.openLandmark(window.livingMap.LANDMARKS[id]), id);
    await page.waitForFunction((id) => window.livingMap.LANDMARKS[id].load === "ready", { timeout: 30000 }, id);
    await pause(3500); await idle(page);
    await shot(`8-landmark-${id}`);
  }
  await page.click("#close"); await pause(300);
  await page.evaluate(() => window.livingMap.map.jumpTo({ center: [-0.9005, 52.2385], zoom: 15.6, pitch: 55, bearing: -20 }));
  await idle(page); await pause(500);
  await shot("9-town-centre-tilted");
  await page.close();
}

try {
  await run("desktop", { width: 1440, height: 900, deviceScaleFactor: 1 });
  await run("phone", { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
} finally {
  await browser.close();
}
