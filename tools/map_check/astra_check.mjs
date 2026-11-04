// Full check of the new look (index-astra.html, 1 Nov) before it replaces index.html: first load, every factory model,
// Share links, the whole tour to its end, and the phone layout. Writes screenshots and a report.json.
// Run (map server on 8791 up; check nothing else is rendering first):
//   node tools/map_check/astra_check.mjs out/map-check/astra [page]      page defaults to index-astra.html
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync, writeFileSync } from "node:fs";

const OUT = process.argv[2] || "out/map-check/astra";
const PAGE = process.argv[3] || "index-astra.html";
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(OUT, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const report = { page: PAGE, errors: [], models: [], share: [], tour: [], phone: {} };
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal", "--autoplay-policy=no-user-gesture-required"] });

async function open(viewport, tag) {
  const page = await browser.newPage();
  await page.setViewport(viewport);
  page.on("pageerror", (e) => report.errors.push(`${tag} page error: ${e.message}`));
  page.on("console", (m) => { if (["error", "warning"].includes(m.type())) report.errors.push(`${tag} ${m.type()}: ${m.text()}`); });
  await page.goto(`http://127.0.0.1:8791/${PAGE}?check=${Date.now()}`, { waitUntil: "networkidle2" });
  await page.waitForFunction(() => window.livingMap && !document.getElementById("loading")?.offsetParent, { timeout: 30000 });
  await pause(3000);
  return page;
}
const shot = (page, name) => page.screenshot({ path: `${OUT}/${name}.jpg`, quality: 80 });

// ---- Desktop: first screen and every model ----
const d = await open({ width: 1440, height: 900 }, "desktop");
await shot(d, "desktop-first");
const ids = await d.evaluate(() => Object.keys(window.livingMap.MODELS));
for (const id of ids) {
  await d.evaluate((id) => window.livingMap.open("works-" + id), id);
  try {
    await d.waitForFunction((id) => ["ready", "failed"].includes(window.livingMap.MODELS[id].load), { timeout: 30000 }, id);
  } catch { /* recorded below */ }
  await pause(5000); // the camera arrives and the model rises
  const r = await d.evaluate((id) => {
    const m = window.livingMap.MODELS[id];
    return { id, load: m.load, risen: Math.round((m.value ?? 0) * 100) / 100,
      title: document.getElementById("panel-title")?.textContent.trim() || "",
      sourcesClosed: !document.querySelector("#panel-body details[open]") };
  }, id);
  report.models.push(r);
  await shot(d, `model-${id}`);
}
report.share = await d.evaluate(() => [...document.querySelectorAll('a[href*="share.html"]')].map((a) => a.getAttribute("href")));
await d.evaluate(() => document.getElementById("close").click());
await pause(2000);

// ---- Desktop: the whole tour ----
await d.evaluate(() => document.getElementById("street-btn").click());
const t0 = Date.now();
let last = "", n = 0;
while (Date.now() - t0 < 7 * 60 * 1000) {
  await pause(4000);
  const s = await d.evaluate(() => ({ name: document.getElementById("tour-name").textContent,
    count: document.getElementById("tour-count").textContent, stop: document.getElementById("tour-stop").textContent,
    touring: document.body.classList.contains("touring") }));
  const key = s.name + "|" + s.count;
  if (key !== last) {
    report.tour.push({ at: Math.round((Date.now() - t0) / 1000), ...s });
    last = key;
    await pause(6000); // mid-stop picture
    await shot(d, `tour-${String(++n).padStart(2, "0")}`);
  }
  if (s.stop !== "Stop" || !s.touring) { report.tour.push({ at: Math.round((Date.now() - t0) / 1000), end: true, ...s }); break; }
}
await pause(9000);
await shot(d, "tour-end");
await d.close();

// ---- Phone ----
const p = await open({ width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }, "phone");
await shot(p, "phone-first");
for (const id of ["globe-leather-works", "barratt"]) {
  await p.evaluate((id) => window.livingMap.open("works-" + id), id);
  await pause(9000);
  report.phone[id] = await p.evaluate((id) => window.livingMap.MODELS[id].load, id);
  await shot(p, `phone-${id}`);
}
await p.evaluate(() => document.getElementById("read-more")?.click());
await pause(2000);
await shot(p, "phone-barratt-read-more");

writeFileSync(`${OUT}/report.json`, JSON.stringify(report, null, 2));
await browser.close();
console.log(JSON.stringify({ errors: report.errors.length, models: report.models.map((m) => `${m.id}:${m.load}:${m.risen}`),
  tourSteps: report.tour.length, tourEnd: report.tour.at(-1), phone: report.phone }, null, 1));
