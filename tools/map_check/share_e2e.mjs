// End-to-end check of "Share a memory" on this Mac, with a synthetic TEST voice as the microphone (never a real person).
// Records in the real share page, sends it to the editor (8771), waits for Meta's models, then walks the approval:
// editor approves, private link, the person says yes. A TEST memory can never be put on the map; the map card is
// checked by drawing it in the browser only.
// Run (map server on 8790 and editor on 8771 up; check nothing else is rendering first):
//   node tools/map_check/share_e2e.mjs out/map-check/v4-share <test.wav>
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const OUT = process.argv[2] || "out/map-check/v4-share";
const VOICE = process.argv[3];
const MAP = "http://127.0.0.1:8790/map/";
const EDITOR = "http://127.0.0.1:8771";
// Full Chrome, headless, with a throwaway profile: the cut-down headless shell never answers a microphone request.
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const PROFILE = mkdtempSync(join(tmpdir(), "lm-e2e-"));
mkdirSync(OUT, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const api = async (path, body) => (await fetch(EDITOR + path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {})).json();

const browser = await puppeteer.launch({ executablePath: CHROME, headless: "new", userDataDir: PROFILE, protocolTimeout: 120000,
  args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${VOICE}`,
    "--disable-features=AudioServiceOutOfProcess,AudioServiceSandbox",
    "--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal", "--autoplay-policy=no-user-gesture-required"] });
await browser.defaultBrowserContext().overridePermissions("http://127.0.0.1:8790", ["microphone"]);
const DESK = { width: 1440, height: 900, deviceScaleFactor: 1 };
const PHONE = { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true };

async function page(viewport, tag) {
  const p = await browser.newPage();
  await p.setViewport(viewport);
  p.on("pageerror", (e) => console.log(tag, "page error:", e.message));
  p.on("console", (m) => m.type() === "error" && console.log(tag, "console:", m.text()));
  return p;
}
const shot = async (p, name, full = false) => { await p.bringToFront(); await p.screenshot({ path: `${OUT}/${name}.jpg`, quality: 85, fullPage: full }); console.log("saved", name); };

// 1. The share page at phone size: record, listen back, fill in, send.
const ph = await page(PHONE, "phone");
await ph.goto(MAP + "share.html?place=works-trickers", { waitUntil: "networkidle2" });
await shot(ph, "phone-1-share-start");
await ph.click("#rec-btn");
await pause(23000); // the test voice is 21 s; Chrome loops it, so stop just after
await shot(ph, "phone-2-recording");
await ph.click("#rec-btn");
await pause(500);
await shot(ph, "phone-3-recorded");
await ph.type("#name", "TEST Jean Example");
await ph.click("input[name=whose][value=family]");
await ph.type("#about", "my nan");
await ph.click("#consent");
await ph.evaluate(() => document.querySelector("#s2").scrollIntoView());
await shot(ph, "phone-4-about-you");
await ph.evaluate(() => document.querySelector("#s3").scrollIntoView());
await shot(ph, "phone-5-your-say");
await ph.click("#send");
await ph.waitForFunction(() => !document.getElementById("done-view").hidden, { timeout: 30000 });
await shot(ph, "phone-6-thank-you");

// 2. The desktop share page, empty, for the record.
const dk = await page(DESK, "desktop");
await dk.goto(MAP + "share.html?place=works-trickers", { waitUntil: "networkidle2" });
await shot(dk, "desktop-1-share-start");

// 3. Meta's models, then the editor's inbox.
const list = await api("/api/inbox");
const mid = list.find((x) => x.name === "TEST Jean Example").id;
console.log("memory", mid);
const t0 = Date.now();
while (!["waiting", "needs-editor", "failed"].includes((await api(`/api/inbox/${mid}`)).item.state)) {
  if (Date.now() - t0 > 240000) throw new Error("Meta's models took over 4 minutes");
  await pause(3000);
}
const v = await api(`/api/inbox/${mid}`);
console.log("state", v.item.state, "cost", v.item.cost_usd, "seconds", Math.round((Date.now() - t0) / 1000));
console.log("transcript:", v.item.transcript?.text);
for (const l of v.item.card?.lines || []) console.log("  tidy:", l.tidy);
console.log("place:", v.item.card?.place_id, "|", v.item.place_note);
await dk.bringToFront();
await dk.goto(EDITOR + "/", { waitUntil: "networkidle2" });
await pause(800);
await shot(dk, "desktop-2-editor-inbox");
await dk.goto(EDITOR + `/?memory=${mid}`, { waitUntil: "networkidle2" });
await pause(800);
await shot(dk, "desktop-3-editor-memory", true);

// 4. The editor approves and makes the private link; the person opens it and says yes.
console.log("approve", JSON.stringify(await api(`/api/inbox/${mid}/act`, { action: "approve", by: "Claude (test)", how: "TEST run" })));
console.log("share", JSON.stringify(await api(`/api/inbox/${mid}/act`, { action: "share", by: "Claude (test)" })));
const link = (await api(`/api/inbox/${mid}`)).releases.at(-1).link;
await ph.bringToFront();
await ph.goto(link, { waitUntil: "networkidle2" });
await shot(ph, "phone-7-private-link", true);
await ph.click("#yes");
await pause(800);
await ph.evaluate(() => document.querySelector(".state")?.scrollIntoView({ block: "center" }));
await shot(ph, "phone-8-said-yes");
const pub = await api(`/api/inbox/${mid}/act`, { action: "publish", by: "Claude (test)" });
console.log("publish (must be refused for TEST):", JSON.stringify(pub));
await dk.goto(EDITOR + `/?memory=${mid}`, { waitUntil: "networkidle2" });
await pause(800);
await dk.evaluate(() => document.querySelector("#publish")?.scrollIntoView({ block: "center" }));
await shot(dk, "desktop-4-editor-checks");

// 5. How the card looks on the map: drawn in the browser only, never saved.
const card = v.item.card;
for (const [p, tag] of [[dk, "desktop"], [ph, "phone"]]) {
  await p.bringToFront();
  await p.goto(MAP + "?e2e=" + Date.now(), { waitUntil: "networkidle2" });
  await p.waitForFunction(() => window.livingMap && !document.getElementById("loading"), { timeout: 30000 });
  await p.evaluate((c, who) => {
    const L = window.livingMap;
    L.places["works-trickers"].stories.unshift({ id: "test", status: "memory", title: c.title, words: c.lines.map((l) => l.tidy),
      who, label: "TEST: drawn in the browser for a layout check only, never saved." });
    L.open("works-trickers");
  }, card, v.who);
  await pause(7000);
  await p.evaluate(() => { const el = document.querySelector(".story.memory"); document.getElementById("panel").scrollTop = el.offsetTop - 70; });
  await pause(400);
  await shot(p, `${tag}-9-map-card`);
}
await browser.close();
rmSync(PROFILE, { recursive: true, force: true });
