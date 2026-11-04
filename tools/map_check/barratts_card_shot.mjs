// Barratt's card screenshot at the demo video's size (1920x1044), for the Facebook post (1 Nov).
// Run (map server on 8791 up; check nothing else is rendering first): node tools/map_check/barratts_card_shot.mjs <out.png>
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const OUT = process.argv[2] || "out/demo-video-1nov/barratts-card-1920x1044.png";
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal"] });
const p = await browser.newPage();
await p.setViewport({ width: 1920, height: 1044 });
const errors = [];
p.on("pageerror", (e) => errors.push(e.message));
await p.goto(`http://127.0.0.1:8791/index.html?nointro&check=${Date.now()}`, { waitUntil: "networkidle2" });
await p.waitForFunction(() => window.livingMap && !document.getElementById("loading")?.offsetParent, { timeout: 30000 });
await pause(2000);
await p.click("#feature-btn");
await pause(9000); // camera flies in, then the model rises
await p.screenshot({ path: OUT });
console.log(JSON.stringify({ out: OUT, errors }));
await browser.close();
