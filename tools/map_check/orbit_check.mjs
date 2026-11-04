// Tour camera check (30 Oct): every building raised, the camera placed as the tour places it, at desktop and phone size.
// Run (map server on 8791 up; check nothing else is rendering first):
//   node tools/map_check/orbit_check.mjs out/map-check/v5-orbit/before compare     (Church's and Barratt's: start, middle, end of the orbit)
//   node tools/map_check/orbit_check.mjs out/map-check/v5-orbit/survey survey      (every building from 8 sides, to find its best front)
// "compare" uses the map's own livingMap.tourCamera when the page has it, else the camera the tour used before 30 Oct.
import puppeteer from "~/.npm/_npx/6bf6050976e33bc9/node_modules/puppeteer-core/lib/puppeteer/puppeteer-core.js";
import { mkdirSync } from "node:fs";

const OUT = process.argv[2] || "out/map-check/v5-orbit/check";
const MODE = process.argv[3] || "compare";
const ONLY = process.argv[4] ? process.argv[4].split(",") : null;
const CHROME = "~/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7977.30/chrome-headless-shell-mac-arm64/chrome-headless-shell";
mkdirSync(OUT, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=metal"] });

async function open(viewport, tag) {
  const page = await browser.newPage();
  await page.setViewport(viewport);
  page.on("pageerror", (e) => console.log(tag, "page error:", e.message));
  await page.goto("http://127.0.0.1:8791/?orbit=" + Date.now(), { waitUntil: "networkidle2" });
  await page.waitForFunction(() => window.livingMap && !document.getElementById("loading"), { timeout: 30000 });
  // Every model loaded and standing, as at the end of the tour; the tour's look (top card hidden, name box on).
  await page.waitForFunction(() => Object.values(window.livingMap.MODELS).every((m) => m.load === "ready")
    && Object.values(window.livingMap.LANDMARKS).every((m) => m.load === "ready"), { timeout: 90000 });
  await page.evaluate(() => {
    for (const m of Object.values(window.livingMap.MODELS)) { m.value = 1; m.t0 = 0; }
    document.body.classList.add("touring");
    document.getElementById("tour").classList.add("on");
    window.livingMap.map.setMaxPitch(85);
  });
  // The grey town, in Mercator units, to check the camera is never inside a building and can see the factory.
  await page.evaluate(async () => {
    const d = await (await fetch("data/context-buildings.geojson")).json();
    window.__town = d.features.map((f) => {
      const r = f.geometry.coordinates[0].map((p) => { const c = maplibregl.MercatorCoordinate.fromLngLat(p, 0); return [c.x, c.y]; });
      const xs = r.map((p) => p[0]), ys = r.map((p) => p[1]);
      return { r, h: f.properties.h, b: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] };
    });
  });
  return page;
}

// The camera at fraction t (0 = arrival, 1 = end) of the orbit round building id.
async function place(page, id, t, bearingOverride) {
  await page.evaluate((id, t, bo) => {
    const L = window.livingMap, m = L.MODELS[id] || L.LANDMARKS[id];
    let cam;
    if (L.tourCamera && bo === null) {
      const street = L.streetCamera(m); // none for True-Form: the tour stays on its turn there
      cam = t === "street" ? street || L.tourCamera(m, 1) : L.tourCamera(m, t);
      document.body.classList.toggle("street-view", t === "street" && !!street);
      L.cutFor?.(m, [0, 0.25, 0.5, 0.75, 1].map((s) => L.tourCamera(m, s)).concat(street || [])); // as the tour does
    }
    else { // the tour before 30 Oct: buildingView(m, 0.25), pitch 58, a 64 degree turn centred on the front
      const pad = innerWidth <= 700 ? { top: 70, bottom: 90, left: 12, right: 12 } : { top: 80, bottom: 40, left: 30, right: 30 };
      const room = innerWidth - pad.left - pad.right;
      const zoom = 19.75 + Math.log2(41.5 / m.size) + Math.min(0, Math.log2(Math.max(260, room) / 1070)) + (innerWidth <= 700 ? 0.35 : 0) - 0.25;
      cam = { center: m.centre, zoom, pitch: bo === null ? 58 : 70, bearing: (bo === null ? m.bearing - 32 + 64 * t : bo), padding: pad };
    }
    const p = window.livingMap.places[m.pinId];
    document.getElementById("tour-name").textContent = p ? (innerWidth <= 700 ? (p.short || p.name).split(",")[0] : p.name) : id;
    L.map.jumpTo(cam);
  }, id, t, bearingOverride ?? null);
  await page.evaluate(() => new Promise((r) => window.livingMap.map.once("idle", r)));
  await pause(300);
}

const DESK = { width: 1440, height: 900, deviceScaleFactor: 1 };
const PHONE = { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true };

if (MODE === "compare") {
  for (const [tag, vp] of [["desktop", DESK], ["phone", PHONE]]) {
    const page = await open(vp, tag);
    for (const id of ONLY || ["churchs", "barratt"]) for (const [t, name] of [[0, "a-start"], [0.5, "b-middle"], [1, "c-end"], ["street", "d-street"]]) {
      await place(page, id, t);
      await page.screenshot({ path: `${OUT}/${tag}-${id}-${name}.jpg`, quality: 82 });
      // How high the camera is, and how near the middle of any other standing building (to catch it inside one).
      console.log(tag, id, name, await page.evaluate((id) => {
        // MapLibre 4 has no free camera: work it out from the view (distance in pixels, metres per pixel at the centre).
        const L = window.livingMap, map = L.map, c0 = map.getCenter(), pr = (map.getPitch() * Math.PI) / 180, br = (map.getBearing() * Math.PI) / 180;
        const mpp = (40075016.686 * Math.cos((c0.lat * Math.PI) / 180)) / (512 * 2 ** map.getZoom());
        const dist = map.transform.cameraToCenterDistance * mpp, back = dist * Math.sin(pr);
        const cc = maplibregl.MercatorCoordinate.fromLngLat(c0, 0), u = cc.meterInMercatorCoordinateUnits();
        const pos = { x: cc.x - Math.sin(br) * back * u, y: cc.y + Math.cos(br) * back * u, z: dist * Math.cos(pr) * u };
        let near = 1e9, who = "";
        for (const o of [...Object.values(L.MODELS), ...Object.values(L.LANDMARKS)]) {
          const c = maplibregl.MercatorCoordinate.fromLngLat(o.centre, 0), d = Math.hypot(c.x - pos.x, c.y - pos.y) / u;
          if (d < near) [near, who] = [d, o.id];
        }
        // A grey building taller than this point, with the point inside its outline?
        const hit = (x, y, z) => window.__town.some((t, id) => !map.getFeatureState({ source: "town", id }).cut && x >= t.b[0] && x <= t.b[2] && y >= t.b[1] && y <= t.b[3] && t.h > z / u && (() => {
          let inside = false;
          for (let i = 0, j = t.r.length - 1; i < t.r.length; j = i++) {
            const [xi, yi] = t.r[i], [xj, yj] = t.r[j];
            if ((yi > y) !== (yj > y) && x < xi + ((y - yi) * (xj - xi)) / (yj - yi)) inside = !inside;
          }
          return inside;
        })());
        const m = L.MODELS[id] || L.LANDMARKS[id], tc = maplibregl.MercatorCoordinate.fromLngLat(m.centre, 0), tz = (m.bounds.height / 2) * u;
        let blocked = 0;
        for (let k = 1; k < 40; k++) { const f = k / 40; if (hit(pos.x + (tc.x - pos.x) * f, pos.y + (tc.y - pos.y) * f, pos.z + (tz - pos.z) * f)) blocked++; }
        return `camera ${Math.round(pos.z / u)} m up${hit(pos.x, pos.y, pos.z) ? " INSIDE A GREY BUILDING" : ""}; view to the factory blocked ${blocked}/39; nearest model middle ${Math.round(near)} m (${who})`;
      }, id));
      console.log("saved", `${tag}-${id}-${name}`);
    }
    await page.close();
  }
} else {
  // Survey: 8 sides, 45 degrees apart, starting from the side the map calls the front.
  const page = await open({ width: 960, height: 600, deviceScaleFactor: 1 }, "survey");
  const ids = ONLY || await page.evaluate(() => [...Object.keys(window.livingMap.MODELS), ...Object.keys(window.livingMap.LANDMARKS)]);
  for (const id of ids) {
    const b0 = await page.evaluate((id) => Math.round((window.livingMap.MODELS[id] || window.livingMap.LANDMARKS[id]).bearing), id);
    for (let k = 0; k < 8; k++) {
      await place(page, id, 0, b0 + 45 * k);
      await page.screenshot({ path: `${OUT}/${id}-${k}.jpg`, quality: 75 });
    }
    console.log("surveyed", id, "front bearing", b0);
  }
}
await browser.close();
