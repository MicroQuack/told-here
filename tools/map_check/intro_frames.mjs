// Records the intro (1 Nov) as a screencast of frames with timestamps, desktop or phone, and reports console errors.
// Run (map server on 8791 up; nothing else rendering): node tools/map_check/intro_frames.mjs OUTDIR desktop|phone
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync, writeFileSync } from "node:fs";
const [, , OUT, kind = "desktop"] = process.argv;
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(`${OUT}/${kind}`, { recursive: true });
const vp = kind === "phone" ? { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true } : { width: 1440, height: 900 };
const b = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal"] });
const p = await b.newPage(); await p.setViewport(vp);
const errors = []; p.on("pageerror", (e) => errors.push(e.message)); p.on("console", (m) => { if (["error", "warning"].includes(m.type())) errors.push(m.text()); });
const cdp = await p.createCDPSession(); const frames = []; let t0 = null;
cdp.on("Page.screencastFrame", async (f) => { const t = f.metadata.timestamp; t0 ??= t; const n = frames.length;
  writeFileSync(`${OUT}/${kind}/f${String(n).padStart(4, "0")}.jpg`, Buffer.from(f.data, "base64")); frames.push(+(t - t0).toFixed(3));
  await cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {}); });
await cdp.send("Page.startScreencast", { format: "jpeg", quality: 85, everyNthFrame: 1 });
await p.goto(`http://127.0.0.1:8791/index.html?intro&t=${Date.now()}`, { waitUntil: "domcontentloaded" });
await new Promise((r) => setTimeout(r, +(process.env.WAIT || 5000))); // WAIT=9000 for the card entrance
await cdp.send("Page.stopScreencast");
const state = await p.evaluate(() => ({ introGone: !document.getElementById("th-intro"), logoVisible: getComputedStyle(document.querySelector(".brand-logo")).visibility, ready: document.documentElement.dataset.mapReady }));
writeFileSync(`${OUT}/${kind}/frames.json`, JSON.stringify({ frames, errors, state }));
console.log(kind, frames.length, "frames", JSON.stringify({ errors, state, last: frames.at(-1) }));
await b.close();
