// Phone check of the live site (3 Nov): 390x844 with touch, like an iPhone. Screenshots each step: map loads, tap G. T. Hawkins,
// its card, "Read the whole memory" on Steve's memory, close, Map options > Ask the map, a typed question and the answer.
// Each step also lists anything that runs off the screen. One paid Ask call (about 1-2 US cents); the reply is saved.
// Run (check nothing else is rendering first: pgrep -lf "chrome-headless-shell|ffmpeg|[Bb]lender"):
//   node tools/map_check/phone_check_3nov.mjs out/phone-check-3nov
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync, writeFileSync } from "node:fs";

const OUT = process.argv[2] || "out/phone-check-3nov";
const URL = process.argv[3] || "https://told-here.vercel.app/"; // or the Mac's map, e.g. http://localhost:8792/ (Ask needs the live site)
const QUESTION = "Where did they make Barratt's boots?";
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(OUT, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal"] });
const page = await browser.newPage();
await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
await page.setUserAgent("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1");
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
const steps = [];
let k = 0;
// Visible elements (not the map itself) whose box runs past the screen's edges, plus page-level sideways scroll.
const offscreen = () => page.evaluate(() => {
  const W = innerWidth, H = innerHeight, out = [];
  for (const el of document.querySelectorAll("body *")) {
    if (el.closest(".maplibregl-canvas-container, .maplibregl-marker, canvas")) continue;
    const s = getComputedStyle(el);
    if (s.display === "none" || s.visibility === "hidden" || +s.opacity === 0) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2 || r.bottom < 0 || r.top > H) continue;
    let p = el.parentElement, clipped = false;
    for (; p && p !== document.body; p = p.parentElement) { const o = getComputedStyle(p); if (/(auto|scroll|hidden|clip)/.test(o.overflowX + o.overflow)) { clipped = true; break; } }
    if (clipped) continue;
    if (r.right > W + 1 || r.left < -1) out.push(`${el.tagName.toLowerCase()}${el.id ? "#" + el.id : ""}${el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\s+/).join(".") : ""} [${Math.round(r.left)}..${Math.round(r.right)}]`);
  }
  return { sideways: document.documentElement.scrollWidth > W + 1, offscreen: out.slice(0, 12) };
});
const shot = async (name, note = "") => {
  const file = `${String(++k).padStart(2, "0")}-${name}.png`;
  await page.screenshot({ path: `${OUT}/${file}` });
  const o = await offscreen();
  steps.push({ file, note, ...o });
  console.log(file, note, JSON.stringify(o));
};
const tap = async (sel) => {
  const el = await page.$(sel);
  if (!el) throw new Error(`not found: ${sel}`);
  try { await el.tap(); } catch { await el.evaluate((e) => e.click()); return "clicked by code (not tappable on screen)"; }
  return "tapped";
};
const step = async (name, fn) => { try { const note = await fn(); await shot(name, note || ""); } catch (e) { await shot(`${name}-FAILED`, e.message); } };

await page.goto(`${URL}?demo=${Date.now()}`, { waitUntil: "networkidle2" });
for (let i = 0; i < 30 && !(await page.evaluate(() => document.documentElement.dataset.mapReady && !document.getElementById("th-intro"))); i++) await pause(1000);
await pause(3000);
await shot("map-loaded", `mapReady=${await page.evaluate(() => document.documentElement.dataset.mapReady || "")}`);

// At the opening zoom the Hawkins and Tricker's pins overlap (run 1: a tap on Hawkins opened Tricker's). Record which pin is on top
// of Hawkins' centre, tap it as a person would, then open Hawkins from "Browse all places" if the wrong card opened.
const title = () => page.evaluate(() => document.getElementById("panel-title")?.textContent || "");
await step("pin-tap", async () => {
  const top = await page.evaluate(() => { const r = document.querySelector('.pin[data-map-place="works-hawkins"]').getBoundingClientRect();
    return document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)?.closest(".pin")?.dataset.mapPlace || "none"; });
  const how = await tap('.pin[data-map-place="works-hawkins"]'); await pause(6500);
  return `${how}; pin on top at Hawkins' centre: ${top}; card opened: ${await title()}`;
});
if (!/hawkins/i.test(await title())) {
  await tap("#close"); await pause(1500);
  await step("browse-list", async () => { const how = await tap("#list-btn"); await pause(1500); return how; });
  await step("hawkins-card", async () => {
    await page.evaluate(() => [...document.querySelectorAll("#panel-body button, #panel-body a")].find((b) => /Hawkins/.test(b.textContent))?.setAttribute("data-check-h", "1"));
    const how = await tap('[data-check-h="1"]'); await pause(6500);
    return `${how}; card opened: ${await title()}`;
  });
}
await step("card-scrolled-to-memory", async () => {
  const found = await page.evaluate(() => {
    const card = [...document.querySelectorAll("#panel-body .story")].find((s) => s.textContent.includes("Opposite Hawkins"));
    if (!card) return false;
    card.scrollIntoView({ block: "start" }); return true;
  });
  await pause(800);
  return found ? "memory found" : "memory NOT found on the card";
});
await step("read-whole-memory", async () => {
  const how = await page.evaluate(() => { const c = [...document.querySelectorAll("#panel-body .story")].find((s) => s.textContent.includes("Opposite Hawkins"));
    c?.querySelector("details.mem-more summary")?.setAttribute("data-check", "1"); return !!c; });
  const res = await tap('summary[data-check="1"]');
  await pause(800);
  const open = await page.evaluate(() => document.querySelector('summary[data-check="1"]').parentElement.open);
  return `${res}; open=${open}`;
});
await step("memory-end", async () => {
  await page.evaluate(() => document.querySelector('summary[data-check="1"]').parentElement.querySelector(".mem-less")?.scrollIntoView({ block: "end" }));
  await pause(600);
});
await step("card-closed", async () => { const how = await tap("#close"); await pause(1500); return how; });
await step("options-open", async () => { const how = await tap("#options summary"); await pause(900); return how; });
await step("ask-open", async () => { const how = await tap("#ask-btn"); await pause(1200); return how; });
let reply = null;
await step("ask-typed", async () => { await tap(".ask-box input"); await page.type(".ask-box input", QUESTION, { delay: 40 }); await pause(500); });
await step("ask-answer", async () => {
  const res = page.waitForResponse((r) => r.url().endsWith("/api/ask") && r.request().method() === "POST", { timeout: 120000 });
  await tap(".ask-box button[type=submit]");
  reply = await (await res).json();
  await pause(2000);
  return `answered by ${reply.model || "?"}`;
});
await step("ask-after-moves", async () => { await pause(1500 + (reply?.actions || []).reduce((t, a) => t + ({ fly_to: 3800, open_card: 3200, show_picture: 2400 }[a.do] || 0), 0)); });
await step("ask-answer-card-top", async () => { await page.evaluate(() => document.querySelector(".ask-pinned")?.scrollIntoView({ block: "start" })); await pause(600); });

writeFileSync(`${OUT}/phone-check.json`, JSON.stringify({ steps, errors, reply }, null, 1));
console.log(JSON.stringify({ errors, answer: reply?.answer, actions: reply?.actions, cost: reply?.cost_usd }));
await browser.close();
