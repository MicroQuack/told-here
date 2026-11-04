// Run: npm test   (no network: the model is a fake that plays a script of replies)
import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { ask, check, search, sentences, NOT_COVERED, OFF_TOPIC, MAX_ROUNDS, PACK } from "../lib/ask.js";
import { build, memoryPassages } from "../scripts/build-search-pack.mjs";
import { findPrivate, privateNames, readPrivateNames } from "../lib/private-names.js";

// The tests use made-up private names, never the real ones (those stay in web/private-names.json on the Mac).
process.env.PRIVATE_NAMES = JSON.stringify(["Testy Madeupname", "Testy's gran", "Zoë Notarealname"]);

const pack = {
  places: {
    a: { name: "Miller's", full: "Miller Last Works", kind: "factory", address: "Bunting Road", pictures: [{ id: "model", caption: "3D" }] },
    b: { name: "Vulcan", full: "Vulcan Works", kind: "factory", address: "Guildhall Road", pictures: [{ id: "photo", caption: "2024" }, { id: "plan", caption: "1888 plan" }] },
  },
  alias: { "old-a": "a" },
  passages: [
    { id: "S1", place: "a", name: "Miller Last Works", text: "Built in 1896 to make shoe lasts.", sources: ["https://example.org/miller"], reported: false },
    { id: "S2", place: "b", name: "Vulcan Works", text: "Reopened in 2023.", sources: ["https://example.org/vulcan"], reported: false },
    { id: "S3", place: "b", name: "Vulcan Works", text: "About 300 people worked here.", sources: ["https://example.org/vulcan2"], reported: true },
  ],
};
const P = (id) => pack.passages.find((p) => p.id === id);
const tool = (name, args) => ({ id: `c${Math.random()}`, type: "function", function: { name, arguments: JSON.stringify(args) } });
// A fake model: each call returns the next reply. A reply is a list of tool calls, or the final JSON answer.
function script(...replies) {
  const calls = [];
  const callModel = async (provider, key, messages, toolChoice) => {
    calls.push({ provider: provider.name, toolChoice, messages: messages.length });
    const r = replies[Math.min(calls.length - 1, replies.length - 1)];
    if (r instanceof Error) throw r;
    return { message: Array.isArray(r) ? { role: "assistant", content: "", tool_calls: r } : { role: "assistant", content: JSON.stringify(r) }, tin: 1000, tout: 200 };
  };
  return { callModel, calls };
}
const opts = (s) => ({ key: "k", pack, callModel: s.callModel });

test("search finds passages by keyword, ignoring apostrophes and plurals", () => {
  assert.deepEqual(search("Miller's lasts", pack).map((p) => p.id), ["S1"]);
  assert.equal(search("Testy's gran", pack).length, 0);
});

test("a good answer: the tools run, links come from the cited passages, the page gets the actions", async () => {
  const s = script([tool("search_sources", { query: "Miller lasts" })],
    [tool("fly_to", { place_id: "a" }), tool("open_card", { place_id: "a" }), tool("show_picture", { place_id: "a", picture: "model" })],
    { covered: true, answer: "It was built in 1896 to make lasts.", sources: ["S1"] });
  const r = await ask("When was Miller's built?", null, opts(s));
  assert.equal(r.covered, true);
  assert.deepEqual(r.sources.map((x) => x.url), ["https://example.org/miller"]);
  assert.deepEqual(r.actions, [{ do: "fly_to", place: "a" }, { do: "open_card", place: "a" }, { do: "show_picture", place: "a", picture: "model" }]);
  assert.equal(r.rounds, 2);
  assert.equal(r.trail[0].step, "search");
});

test("citing a passage the tools never returned is rejected", () => {
  assert.match(check(JSON.stringify({ covered: true, answer: "Reopened.", sources: ["S2"] }), [P("S1")], "q")[1], /did not return/);
});

test("a number not in the cited passages is rejected", () => {
  assert.match(check(JSON.stringify({ covered: true, answer: "In 1897.", sources: ["S1"] }), [P("S1")], "q")[1], /numbers/);
});

test("a link that is not a cited passage's source is rejected", () => {
  assert.match(check(JSON.stringify({ covered: true, answer: "See https://made.up/x", sources: ["S1"] }), [P("S1")], "q")[1], /links/);
  assert.match(check(JSON.stringify({ covered: true, answer: "See https://example.org/vulcan", sources: ["S1"] }), [P("S1"), P("S2")], "q")[1], /links/);
});

test("no citation, too long, a private name, or a reported fact said as certain is rejected", () => {
  const read = [P("S1"), P("S3")];
  assert.match(check(JSON.stringify({ covered: true, answer: "Yes.", sources: [] }), read, "q")[1], /cite/);
  assert.match(check(JSON.stringify({ covered: true, answer: "x".repeat(701), sources: ["S1"] }), read, "q")[1], /too long/);
  assert.match(check(JSON.stringify({ covered: true, answer: "One. Two. Three. Four.", sources: ["S1"] }), read, "q")[1], /3 sentences/);
  assert.equal(sentences("W. Barratt & Co. built it in St. James. It still stands."), 2);
  assert.match(check(JSON.stringify({ covered: true, answer: "Testy's gran worked here.", sources: ["S1"] }), read, "q")[1], /private/);
  assert.match(check(JSON.stringify({ covered: true, answer: "Testys GRAN and ZOE notarealname worked here.", sources: ["S1"] }), read, "q")[1], /private/);
  assert.match(check(JSON.stringify({ covered: true, answer: "About 300 people worked here.", sources: ["S3"] }), read, "q")[1], /reported/);
  assert.equal(check(JSON.stringify({ covered: true, answer: "Reportedly about 300 people worked here.", sources: ["S3"] }), read, "q")[1], null);
});

test("twice rejected, or not covered, gives the plain answer and invites a memory", async () => {
  const bad = await ask("When did it close?", null, opts(script([tool("search_sources", { query: "Miller" })], { covered: true, answer: "In 1999.", sources: ["S1"] })));
  assert.equal(bad.answer, NOT_COVERED);
  assert.deepEqual(bad.actions, [{ do: "invite_memory", place: null }]);
  const none = await ask("Who was the manager?", "old-a", opts(script([tool("search_sources", { query: "manager" })], { covered: false, answer: "", sources: [] })));
  assert.equal(none.covered, false);
  assert.deepEqual(none.sources, []);
  assert.deepEqual(none.actions, [{ do: "invite_memory", place: "a" }]); // the card's own place, via its alias
});

test("off-topic or private questions, answered without a search, get a plain reply and no invitation", async () => {
  const r = await ask("How do I cook a steak?", null, opts(script({ covered: false, answer: "", sources: [] })));
  assert.equal(r.answer, OFF_TOPIC);
  assert.deepEqual(r.actions, []);
});

test("page actions name only real places and pictures, and only places the answer is about", async () => {
  const s = script([tool("search_sources", { query: "Miller Vulcan" }), tool("fly_to", { place_id: "made-up-works" }),
    tool("show_picture", { place_id: "a", picture: "photo" }), tool("fly_to", { place_id: "b" }), tool("open_card", { place_id: "a" })],
    { covered: true, answer: "It was built in 1896.", sources: ["S1"] });
  const r = await ask("When was Miller's built?", null, opts(s));
  assert.deepEqual(r.actions, [{ do: "open_card", place: "a" }]); // no made-up place, no missing photo, not Vulcan
});

test("an old plan is shown only for a place that has one", async () => {
  const s = script([tool("search_sources", { query: "Vulcan Miller" })],
    [tool("open_card", { place_id: "b" }), tool("show_picture", { place_id: "b", picture: "plan" }), tool("show_picture", { place_id: "a", picture: "plan" })],
    { covered: true, answer: "Vulcan reopened in 2023; Miller's was built in 1896.", sources: ["S2", "S1"] });
  const r = await ask("Show me the plan of Vulcan", null, opts(s));
  assert.ok(r.actions.some((a) => a.do === "show_picture" && a.place === "b" && a.picture === "plan"));
  assert.ok(!r.actions.some((a) => a.do === "show_picture" && a.place === "a"), "Miller's has no plan");
});

test("the plans in the pack are real pictures on real places", () => {
  const withPlan = Object.entries(PACK.places).filter(([, p]) => p.pictures.some((x) => x.id === "plan")).map(([id]) => id).sort();
  assert.deepEqual(withPlan, ["globe-leather-works-dunster-street", "vulcan-works-guildhall-road", "works-hawkins", "works-manfield"]);
  // Hawkins has two plans (1888 and 1899): one "plan" picture shows both, and each has its own passage
  assert.equal(PACK.places["works-hawkins"].pictures.filter((x) => x.id === "plan").length, 1);
  assert.equal(PACK.passages.filter((p) => p.place === "works-hawkins" && p.text.startsWith("Old plan")).length, 2);
});

test("two places: the map shows one, then the other", async () => {
  const s = script([tool("search_sources", { query: "Miller Vulcan" })],
    [tool("fly_to", { place_id: "a" }), tool("open_card", { place_id: "a" }), tool("fly_to", { place_id: "b" }), tool("open_card", { place_id: "b" })],
    { covered: true, answer: "Miller's was built in 1896; Vulcan reopened in 2023.", sources: ["S1", "S2"] });
  const r = await ask("Which is older?", null, opts(s));
  assert.deepEqual(r.actions.map((a) => `${a.do} ${a.place}`), ["fly_to a", "open_card a", "fly_to b", "open_card b"]);
});

test("a flight always ends with the card open, and a covered answer always shows its place", async () => {
  const flew = await ask("Which is older?", null, opts(script([tool("search_sources", { query: "Miller Vulcan" })],
    [tool("fly_to", { place_id: "a" }), tool("fly_to", { place_id: "b" }), tool("open_card", { place_id: "b" })],
    { covered: true, answer: "Miller's was built in 1896; Vulcan reopened in 2023.", sources: ["S1", "S2"] })));
  assert.deepEqual(flew.actions.map((a) => `${a.do} ${a.place}`), ["fly_to a", "open_card a", "fly_to b", "open_card b"]);
  const still = await ask("When was Miller's built?", null, opts(script([tool("search_sources", { query: "Miller" })],
    { covered: true, answer: "Built in 1896.", sources: ["S1"] })));
  assert.deepEqual(still.actions.map((a) => `${a.do} ${a.place} ${a.by}`), ["fly_to a code", "open_card a code"]);
});

test(`at most ${MAX_ROUNDS} rounds of tools, then it must answer`, async () => {
  const s = script([tool("search_sources", { query: "Miller" })], [tool("search_sources", { query: "lasts" })], [tool("get_place", { place_id: "a" })],
    { covered: true, answer: "Built in 1896.", sources: ["S1"] });
  const r = await ask("When was Miller's built?", null, opts(s));
  assert.equal(r.rounds, MAX_ROUNDS);
  assert.equal(s.calls[MAX_ROUNDS].toolChoice, "none");
  assert.equal(r.covered, true);
});

test("if Baseten fails, the same question goes to Muse Spark on Meta's API", async () => {
  const s = script(new Error("Muse Spark Open 402"), { covered: false, answer: "", sources: [] });
  const r = await ask("Who was the manager?", null, { key: "k", metaKey: "m", pack, callModel: s.callModel });
  assert.deepEqual(s.calls.map((c) => c.provider), ["Muse Spark Open", "Muse Spark"]);
  assert.equal(r.model, "Muse Spark");
});

test("the search pack: real places only, and no private names", () => {
  const text = readFileSync(new URL("../lib/search-pack.json", import.meta.url), "utf8");
  // the test names, plus the real ones when web/private-names.json is here (on the Mac)
  const real = existsSync(new URL("../private-names.json", import.meta.url)) ? readPrivateNames({}) : [];
  assert.equal(findPrivate(text, [...privateNames(), ...real]), null);
  for (const p of PACK.passages) assert.ok(p.place === null || PACK.places[p.place], `${p.id} has an unknown place`);
  assert.ok(!PACK.places["hutton-barrack-road"], "off_map places stay out");
});

// build() reads the research file in meta/research, which is outside this repo: only on the Mac.
const RESEARCH = new URL("../../../research/northampton-works.json", import.meta.url);
test("the search pack is up to date", { skip: !existsSync(RESEARCH) && "the research file (meta/research) is not here" }, () => {
  const sources = PACK.passages.filter((p) => !/^M\d+$/.test(p.id)); // shared memories come from memory-pack.json
  assert.equal(build().out.passages.length, sources.length, "lib/search-pack.json is up to date: run node scripts/build-search-pack.mjs");
});

test("shared memories: the person's own lines about the place, word for word, and never in the committed pack", () => {
  const places = { "works-x": { name: "Example Works", full: "Example Works, Example Street" } };
  const memory = { title: "By the works", who: "Ann", place_ids: ["works-x", "not-on-the-map"],
    words: ["I grew up nearby.", "We moved in 2014.", "The Example works stood opposite.", "Pigeons lived in it.", "Later I moved away."] };
  const out = memoryPassages(places, [memory]);
  assert.equal(out.length, 1, "a place that isn't on the map gets no passage");
  assert.equal(out[0].id, "M1");
  assert.equal(out[0].place, "works-x");
  for (const line of ["We moved in 2014.", "The Example works stood opposite.", "Pigeons lived in it."]) assert.ok(out[0].text.includes(`"${line}"`));
  assert.ok(!out[0].text.includes("I grew up nearby.") && !out[0].text.includes("Later I moved away."), "only the line that names the place, and one either side");
  assert.ok(!readFileSync(new URL("../lib/search-pack.json", import.meta.url), "utf8").includes("A shared memory"),
    "people's words stay out of search-pack.json, which is committed and goes public");
});

test("no private names list: everything that checks stops with an error instead of skipping the check", () => {
  assert.throws(() => readPrivateNames({}, new URL("./no-such-file.json", import.meta.url)), /No private names list/);
  assert.throws(() => readPrivateNames({ PRIVATE_NAMES: "[]" }), /no names/);
  assert.deepEqual(readPrivateNames({ PRIVATE_NAMES: "Ann Example, Bob's nan" }), ["Ann Example", "Bob's nan"]);
  assert.equal(findPrivate("BOBS NAN was here", ["Bob's nan"]), "Bob's nan");
  assert.equal(findPrivate("Nothing here", ["Bob's nan"]), null);
});
