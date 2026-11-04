// Screenshots of build session 4's map changes at desktop and phone size, for checking before Steve sees them.
// Run (map server on 8791 up; check nothing else is rendering first):
//   node tools/map_check/shots_v4.mjs out/map-check/v4-map
// The then-and-now slider is shown with placeholder pictures drawn in the browser only (never saved): no old photo
// is cleared yet. The share page and the editor are checked by share_e2e.mjs.
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync } from "node:fs";

const OUT = process.argv[2] || "out/map-check/v4-map";
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(OUT, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const TEST_THEN_NOW = { confirmed: true,
  then: { src: "img/skiving-1928.jpg", year: "TEST", credit: "TEST placeholder, layout check only", licence: "not for display" },
  now: { src: "img/barratts-2024.jpg", year: "2024", credit: "Bearas, Wikimedia Commons", licence: "CC BY 4.0" } };

const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal", "--autoplay-policy=no-user-gesture-required"] });

async function run(tag, viewport) {
  const page = await browser.newPage();
  await page.setViewport(viewport);
  page.on("pageerror", (e) => console.log(tag, "page error:", e.message));
  await page.goto("http://127.0.0.1:8791/?v4=" + Date.now(), { waitUntil: "networkidle2" });
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: "networkidle2" });
  await page.waitForFunction(() => window.livingMap && !document.getElementById("loading"), { timeout: 30000 });
  await pause(1500);
  const shot = async (name) => { await page.screenshot({ path: `${OUT}/${tag}-${name}.jpg`, quality: 85 }); console.log("saved", `${tag}-${name}`); };
  const close = () => page.evaluate(() => document.getElementById("panel").classList.contains("open") && document.getElementById("close").click());
  await shot("1-start");
  await page.click("#help-btn"); await pause(500);
  await page.evaluate(() => document.querySelector("#help .version:last-of-type").scrollIntoView({ block: "end" })); await pause(300);
  await shot("2-help-key-and-sound-credits");
  await page.click("#help-btn"); await pause(300);
  await page.click("#how-btn"); await pause(800);
  await shot("3-how-it-works");
  await close(); await pause(1200);
  await page.click("#list-btn"); await pause(800);
  await shot("4-list");
  await page.evaluate(() => document.querySelector("[data-id=works-trickers]").click()); await pause(7000);
  await shot("5-list-to-trickers");
  await page.evaluate(() => { const p = document.getElementById("panel"); p.scrollTop = p.querySelector(".share-btn").offsetTop - 120; }); await pause(300);
  await shot("6-share-button-on-card");
  await close(); await pause(1600);
  await page.click("#sound-btn"); await pause(600);
  await page.click("#size-btn"); await pause(800);
  await shot("7-bigger-text-sound-on");
  await page.evaluate((t) => { const L = window.livingMap; L.places["barratt-footshape-kingsthorpe-road"].then_now = t; L.open("barratt-footshape-kingsthorpe-road"); }, TEST_THEN_NOW);
  await pause(7000);
  await page.evaluate(() => { const p = document.getElementById("panel"); p.scrollTop = p.querySelector(".thennow").offsetTop - 80; }); await pause(300);
  await shot("8-then-now-TEST-placeholder-big-text");
  await page.close();
}
await run("desktop", { width: 1440, height: 900, deviceScaleFactor: 1 });
await run("phone", { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
await browser.close();
