// Who was here + photo strip check (4 Nov): opens every factory card at desktop (1440x900) and phone (390x844) size,
// opens "Who was here", screenshots the card with the list open, then opens the photo viewer where there are photos,
// steps to the next photo with the arrow key and closes it with Esc. Lists console errors, sideways scroll, and checks
// the tour still starts. Run (check nothing else is rendering first: pgrep -lf "chrome-headless-shell|ffmpeg|[Bb]lender"):
//   node tools/map_check/firms_photos_4nov.mjs out/map-check/firms-photos-4nov http://localhost:8791/
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync, writeFileSync } from "node:fs";

const OUT = process.argv[2] || "out/map-check/firms-photos-4nov";
const URL = process.argv[3] || "http://localhost:8791/";
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(OUT, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal"] });
const report = { errors: [], cards: [], tour: null };

for (const [size, view] of [["desktop", { width: 1440, height: 900 }], ["phone", { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true }]]) {
  const page = await browser.newPage();
  await page.setViewport(view);
  page.on("pageerror", (e) => report.errors.push(`${size}: ${e.message}`));
  page.on("console", (m) => { if (m.type() === "error") report.errors.push(`${size} console: ${m.text()}`); });
  await page.goto(`${URL}?demo=${Date.now()}`, { waitUntil: "networkidle2" });
  for (let i = 0; i < 30 && !(await page.evaluate(() => document.documentElement.dataset.mapReady && !document.getElementById("th-intro"))); i++) await pause(1000);
  await pause(1500);
  const ids = await page.evaluate(() => Object.values(window.livingMap.MODELS).filter((m) => m.pinId && m.file).map((m) => m.pinId));
  for (const id of ids) {
    await page.evaluate((id) => window.livingMap.open(id), id);
    await pause(2500);
    const info = await page.evaluate(() => {
      const body = document.getElementById("panel-body"), d = body.querySelector("details.firms");
      if (d) { d.open = true; body.scrollTop = d.offsetTop - body.offsetTop - 12; }
      return { name: document.getElementById("panel-title").textContent, firms: body.querySelectorAll(".firm-list li").length,
        photos: body.querySelectorAll("[data-shot]").length, sideways: document.documentElement.scrollWidth > innerWidth + 1 };
    });
    await pause(300);
    const file = `${size}-${id}-firms.png`;
    await page.screenshot({ path: `${OUT}/${file}` });
    const card = { size, id, ...info, file };
    if (info.photos) {
      await page.evaluate(() => { const b = document.querySelector("#panel-body [data-shot]"); b.scrollIntoView({ block: "center" }); });
      await pause(300);
      await page.screenshot({ path: `${OUT}/${size}-${id}-strip.png` });
      await page.evaluate(() => document.querySelector("#panel-body [data-shot]").click());
      await pause(1500);
      card.viewer = await page.evaluate(() => { const v = document.getElementById("viewer"), img = v.querySelector("img");
        return { open: v.open, loaded: img.complete && img.naturalWidth > 0, count: v.querySelector(".v-count").textContent, info: v.querySelector(".v-info").textContent }; });
      await page.screenshot({ path: `${OUT}/${size}-${id}-viewer.png` });
      if (info.photos > 1) { await page.keyboard.press("ArrowRight"); await pause(1200);
        card.viewerNext = await page.evaluate(() => { const img = document.querySelector("#viewer img"); return { count: document.querySelector("#viewer .v-count").textContent, loaded: img.complete && img.naturalWidth > 0 }; }); }
      await page.keyboard.press("Escape"); await pause(400);
      card.closedByEsc = await page.evaluate(() => !document.getElementById("viewer").open && document.getElementById("panel").classList.contains("open"));
    }
    report.cards.push(card);
    console.log(JSON.stringify(card));
  }
  if (size === "desktop") { // the tour still starts and moves on
    await page.evaluate(() => document.getElementById("close").click()); await pause(800);
    await page.evaluate(() => document.getElementById("street-btn").click()); await pause(9000);
    report.tour = await page.evaluate(() => ({ touring: document.body.classList.contains("touring"), name: document.getElementById("tour-name").textContent }));
    await page.screenshot({ path: `${OUT}/desktop-tour.png` });
    console.log("tour", JSON.stringify(report.tour));
  }
  await page.close();
}
await browser.close();
writeFileSync(`${OUT}/report.json`, JSON.stringify(report, null, 1));
console.log("errors:", report.errors.length ? report.errors : "none");
