// "Ask the map", online: a visitor's question, answered by the map's agent (lib/ask.js): Muse Spark Open searches the
// map's sourced passages with tools and chooses what the map shows. Live since 1 Nov 2026; an agent since 1 Nov late.
// Needs BASETEN_API_KEY in the Vercel project's settings; META_API_KEY (optional) turns on the fallback to Muse Spark.
// Open-web limits live here, around lib/ask.js (which decides how Ask thinks): a few questions per visitor, a daily
// spend ceiling, a time limit, a length cap on answers, and a polite reply whenever Baseten fails.
import { ask, MAX_QUESTION } from "../lib/ask.js";

export const config = { maxDuration: 30 };

const PER_10_MIN = 8, PER_DAY = 30; // per visitor (IP address)
const DAILY_USD = Number(process.env.ASK_DAILY_USD) || 3; // per server instance, per UTC day
const FAIL_COST = 0.03; // what a failed call may still have cost
const TIMEOUT_MS = 25000;
const MAX_ANSWER = 700;
const SORRY = "Sorry, the map couldn't answer just now. Please try again in a little while.";

const visitors = new Map(); // ip -> [timestamps today]
let day = "", spent = 0;

function today() {
  const d = new Date().toISOString().slice(0, 10);
  if (d !== day) { day = d; spent = 0; visitors.clear(); }
}

// null when this visitor may ask, otherwise the message to show them.
function limited(ip) {
  const now = Date.now(), times = visitors.get(ip) || [];
  if (times.length >= PER_DAY) return "You've asked a lot of questions today. Please come back tomorrow.";
  if (times.filter((t) => now - t < 600_000).length >= PER_10_MIN) return "That's a lot of questions at once. Please wait a few minutes and ask again.";
  times.push(now);
  visitors.set(ip, times);
  return null;
}

export default async function handler(req, res) {
  if (req.method !== "POST") return res.status(405).end();
  const { question, place_id: placeId } = req.body || {};
  if (typeof question !== "string" || question.length > MAX_QUESTION * 2) return res.status(400).json({ ok: false, error: "Please type a shorter question." });
  today();
  if (spent >= DAILY_USD) return res.status(503).json({ ok: false, error: "The map has answered all the questions it can for today. Please come back tomorrow." });
  const ip = String(req.headers["x-forwarded-for"] || req.headers["x-real-ip"] || "unknown").split(",")[0].trim();
  const busy = limited(ip);
  if (busy) return res.status(429).json({ ok: false, error: busy });
  try {
    const out = await Promise.race([
      ask(question, typeof placeId === "string" ? placeId : null, { key: process.env.BASETEN_API_KEY, metaKey: process.env.META_API_KEY }),
      new Promise((_, no) => setTimeout(() => no(new Error("timeout")), TIMEOUT_MS)),
    ]);
    spent += out.cost_usd || 0;
    if (typeof out.answer === "string" && out.answer.length > MAX_ANSWER) out.answer = out.answer.slice(0, MAX_ANSWER - 1).replace(/\s+\S*$/, "") + "…";
    return res.status(200).json(out);
  } catch (e) {
    spent += FAIL_COST;
    console.error("ask_failed", e?.message || "Error"); // never the question itself
    return res.status(502).json({ ok: false, error: SORRY });
  }
}
