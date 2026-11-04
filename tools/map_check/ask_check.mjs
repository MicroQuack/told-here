// "Ask the map" check: five questions through the real map page (8790, which asks the editor on 8771), at phone size.
// Each answer is a paid Muse Spark Open call (about 1 US cent). Check nothing else is rendering first.
//   node tools/map_check/ask_check.mjs out/map-check/v6/ask [2,4]
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
const OUT = process.argv[2] || "out/map-check/v6/ask";
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
const QUESTIONS = [ // [place card or null for the map's own box, question]
  [null, "When did Hutton's close?"],
  ["miller-last-works-bunting-road", "What was made here?"],
  [null, "Where did the shoe workers' union have its offices?"],
  [null, "Who was the manager at Church's in 1960?"],          // not in the facts
  ["barratt-footshape-kingsthorpe-road", "How many people worked here?"], // not in the facts
];
const b = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal"] });
const p = await b.newPage();
await p.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
p.on("pageerror", (e) => console.log("page error:", e.message));
await p.goto("http://127.0.0.1:8790/map/?ask=" + Date.now(), { waitUntil: "networkidle2" });
await p.waitForFunction(() => window.livingMap?.places["barratt-footshape-kingsthorpe-road"], { timeout: 30000 });
const PICK = process.argv[3] ? process.argv[3].split(",").map(Number) : [1, 2, 3, 4, 5]; // e.g. "2,4": only those (each costs)
for (const [i, [place, q]] of QUESTIONS.entries()) {
  if (!PICK.includes(i + 1)) continue;
  await p.evaluate((place) => (place ? window.livingMap.open(place) : window.livingMap.openAsk()), place);
  await new Promise((r) => setTimeout(r, 1500));
  const box = await p.$(".ask-box");
  await box.$eval("input", (el, q) => (el.value = q), q);
  await box.$eval("form", (f) => f.requestSubmit());
  await p.waitForFunction(() => { const o = document.querySelector(".ask-out"); return o && !o.textContent.includes("Looking through"); }, { timeout: 90000 });
  await p.evaluate(() => document.querySelector(".ask-box").scrollIntoView({ block: "start" }));
  await new Promise((r) => setTimeout(r, 300));
  await p.screenshot({ path: `${OUT}/phone-${i + 1}.jpg`, quality: 82 });
  console.log(`Q${i + 1}${place ? ` (card: ${place})` : ""}: ${q}\n  A: ${await p.$eval(".ask-out", (o) => o.innerText.replace(/\s+/g, " ").trim())}`);
}
await b.close();
