// Pin overlap check (3 Nov): opens the map at the opening zoom at phone (390x844) and desktop (1920x1080) size, lists every
// pair of visible pins whose tap boxes overlap, finds which pin is on top at each pin's centre, then taps Hawkins and
// Tricker's (from a fresh load each) and records which card opens. Screenshots for each size and tap. No Ask calls.
// Run (check nothing else is rendering first: pgrep -lf "chrome-headless-shell|ffmpeg|[Bb]lender"):
//   (cd map && python3 -m http.server 8792) &   node tools/map_check/pin_overlap_3nov.mjs out/phone-check-3nov/after-fix http://localhost:8792/
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync, writeFileSync } from "node:fs";

const OUT = process.argv[2] || "out/pin-overlap";
const URL = process.argv[3] || "http://localhost:8792/";
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(OUT, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const SIZES = {
  phone: { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
  desktop: { width: 1920, height: 1080, deviceScaleFactor: 1 },
};
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal"] });
const result = {};
const load = async (size) => {
  const page = await browser.newPage();
  await page.setViewport(SIZES[size]);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(`${URL}?demo=${Date.now()}`, { waitUntil: "networkidle2" });
  for (let i = 0; i < 30 && !(await page.evaluate(() => document.documentElement.dataset.mapReady && !document.getElementById("th-intro"))); i++) await pause(1000);
  await pause(3000);
  return { page, errors };
};
for (const size of Object.keys(SIZES)) {
  const { page, errors } = await load(size);
  await page.screenshot({ path: `${OUT}/${size}-opening.png` });
  const info = await page.evaluate(() => {
    const pins = [...document.querySelectorAll(".pin")].filter((p) => p.getClientRects().length && getComputedStyle(p).visibility !== "hidden" && !p.classList.contains("up"))
      .map((p) => { const r = p.getBoundingClientRect(); return { id: p.dataset.mapPlace || p.title, x: r.x + r.width / 2, y: r.y + r.height / 2, w: r.width, h: r.height, el: p }; })
      .filter((p) => p.x > 0 && p.y > 0 && p.x < innerWidth && p.y < innerHeight);
    const pairs = [];
    for (let i = 0; i < pins.length; i++) for (let j = i + 1; j < pins.length; j++) {
      const a = pins[i], b = pins[j], dx = Math.abs(a.x - b.x), dy = Math.abs(a.y - b.y);
      if (dx < a.w && dy < a.h) pairs.push({ a: a.id, b: b.id, dx: Math.round(dx), dy: Math.round(dy), centre_covered: dx < a.w / 2 && dy < a.h / 2 });
    }
    const onTop = pins.map((p) => ({ id: p.id, top: document.elementFromPoint(p.x, p.y)?.closest(".pin")?.dataset.mapPlace || document.elementFromPoint(p.x, p.y)?.closest(".pin")?.title || "none" }))
      .filter((p) => p.top !== p.id);
    return { pins: pins.length, overlapping_pairs: pairs, wrong_pin_on_top: onTop };
  });
  result[size] = { ...info, taps: {}, errors };
  await page.close();
  for (const id of ["works-hawkins", "works-trickers"]) {
    const { page: p, errors: e2 } = await load(size);
    const el = await p.$(`.pin[data-map-place="${id}"]`);
    if (size === "phone") await el.tap(); else await el.click();
    await pause(6500);
    const title = await p.evaluate(() => document.getElementById("panel-title")?.textContent || "");
    await p.screenshot({ path: `${OUT}/${size}-tap-${id}.png` });
    result[size].taps[id] = title;
    result[size].errors.push(...e2);
    await p.close();
  }
}
writeFileSync(`${OUT}/pin-overlap.json`, JSON.stringify(result, null, 1));
console.log(JSON.stringify(result, null, 1));
await browser.close();
