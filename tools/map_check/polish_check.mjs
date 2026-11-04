// UI polish check (1 Nov): top bar logo, front card, share page, at desktop and phone size. Writes screenshots + report.
// Run (map server on 8791 up; check nothing else is rendering first): node tools/map_check/polish_check.mjs out/map-check/polish-1nov
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync, writeFileSync } from "node:fs";
const OUT = process.argv[2] || "out/map-check/polish-1nov";
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(OUT, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const report = { errors: [], checks: {} };
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal"] });
async function page(viewport, tag, url, ready) {
  const p = await browser.newPage(); await p.setViewport(viewport);
  p.on("pageerror", (e) => report.errors.push(`${tag} page error: ${e.message}`));
  p.on("console", (m) => { if (["error", "warning"].includes(m.type())) report.errors.push(`${tag} ${m.type()}: ${m.text()}`); });
  p.on("requestfailed", (r) => report.errors.push(`${tag} request failed: ${r.url()}`));
  await p.goto(url, { waitUntil: "networkidle2" });
  if (ready) await p.waitForFunction(ready, { timeout: 30000 });
  await pause(2500); return p;
}
const MAP = `http://127.0.0.1:8791/index.html?nointro&check=${Date.now()}`;
const mapReady = () => window.livingMap && !document.getElementById("loading")?.offsetParent;
for (const [tag, vp] of [["desktop", { width: 1440, height: 900 }], ["phone", { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true }]]) {
  const p = await page(vp, tag, MAP, mapReady);
  await p.screenshot({ path: `${OUT}/${tag}-first.jpg`, quality: 85 });
  await p.screenshot({ path: `${OUT}/${tag}-topbar.png`, clip: { x: 0, y: 0, width: vp.width, height: tag === "desktop" ? 72 : 62 } });
  report.checks[tag] = await p.evaluate(() => {
    const img = document.querySelector(".brand-logo"), r = img.getBoundingClientRect(), f = document.getElementById("feature-btn");
    return { logo: img.currentSrc.split("/").pop(), logoBox: [r.x, r.y, r.width, r.height].map(Math.round), logoLoaded: img.complete && img.naturalWidth > 0,
      homeName: document.getElementById("home-btn").getAttribute("aria-label"), featureEnabled: !f.disabled, featureLabel: f.getAttribute("aria-label"),
      featurePhotoLoaded: f.querySelector("img").naturalWidth > 0,
      barrackRoadShown: !!window.livingMap && JSON.stringify(Object.keys(window.livingMap.places || {})).includes("hutton-barrack-road"),
      pins: [...document.querySelectorAll(".pin")].map((e) => e.getAttribute("aria-label") || e.textContent).filter((t) => /hutton/i.test(t)) };
  });
  await p.click("#feature-btn"); await pause(4000);
  report.checks[tag].afterFeature = await p.evaluate(() => document.getElementById("panel-title")?.textContent);
  await p.screenshot({ path: `${OUT}/${tag}-feature-open.jpg`, quality: 80 });
  await p.click("#home-btn"); await pause(1500);
  report.checks[tag].homeClosesPanel = await p.evaluate(() => getComputedStyle(document.getElementById("panel")).display);
  await p.evaluate(() => document.getElementById("list-btn").click()); await pause(1200);
  report.checks[tag].listHasBarrack = await p.evaluate(() => /Barrack Road/.test(document.body.innerText.replace(/runs back towards Barrack Road/g, "")));
  await p.close();
  const s = await page(vp, `share-${tag}`, `http://127.0.0.1:8791/share.html?check=${Date.now()}`);
  await s.screenshot({ path: `${OUT}/share-${tag}.jpg`, quality: 85, fullPage: true });
  await s.click("#type-btn"); await pause(400);
  report.checks[`share-${tag}`] = await s.evaluate(() => ({ typeOpen: !document.getElementById("type-area").hidden,
    recBtn: getComputedStyle(document.getElementById("rec-btn")).backgroundColor, hasSteve: /Steve/.test(document.body.innerText),
    logo: document.querySelector(".logo img").currentSrc.split("/").pop() }));
  await s.close();
}
writeFileSync(`${OUT}/report.json`, JSON.stringify(report, null, 1)); console.log(JSON.stringify(report, null, 1));
await browser.close();
