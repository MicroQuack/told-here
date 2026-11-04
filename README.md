# Told Here

**Every place has a voice.**

Live map: https://toldhere.co.uk
Demo video: https://youtu.be/-ZlaLJkM5cY

![G. T. Hawkins on the map in 3D, with the first shared memory on its card](map/img/og-told-here.jpg)

Told Here is a 3D map of Northampton's old shoe factories. The buildings carry sourced facts. The people who worked
in them, and their families, add their memories. Ask the map a question and an agent built on Meta's Muse Spark Open
finds the answer in the map's sources, flies you there and shows you the building.

Told Here (applied for as Living Memory) was built for Meta's Global AI Developer Hackathon, 26 October to
4 November 2026, by Steve Hodges.

## The problem

Northampton was a shoe town. By 1894 there were over 500 shoe factories in the town
([West Northamptonshire Council, Castle Park heritage timeline, part 13](https://www.westnorthants.gov.uk/castle-park-heritage-timeline/castle-park-heritage-part-13-shoe-industry)).

The people who worked in the last of them are now in their seventies, eighties and nineties. Their memories sit in
Facebook groups, where they are hard to find and cannot be exported. Oral history is slow to record and write down.
Almost none of it is tied to the building where it happened.

It started with my nan, a skiver in the factories (she pared the edges of the leather thin so they could be
stitched). When I asked the family, the story changed: it was Hutton's and Barker's, not Barratt's as I had always
thought.

## How it fits together

```mermaid
flowchart LR
  subgraph Ask["Ask the map (live)"]
    Q[Visitor's question] --> A[Muse Spark Open on Baseten<br/>with 6 tools]
    A -->|search, read| S[(Sourced passages<br/>and approved memories)]
    A --> C{Code checks:<br/>citations, links,<br/>numbers, reported facts}
    C -->|passes| M[Map flies there, opens the card,<br/>shows photo, model or old plan]
    C -->|fails twice| N[“The sources don't answer that yet”<br/>+ Share a memory]
  end
  subgraph Share["A memory (editor on the Mac)"]
    W[WhatsApp voice note<br/>after a YES] --> T[Muse Voice Transcribe]
    T --> P[Muse Spark 1.3:<br/>tidy + place]
    P --> K{Code: every line in their words,<br/>every name theirs}
    K -->|refused| P
    K --> X[Muse Wonder:<br/>meaning kept?]
    X --> Y[The person approves<br/>the exact words]
    Y --> Z[On the map]
  end
  Z -.->|their own lines| S
```

## What it does

- **A 3D map of the shoe town.** 13 factories stand as 3D models on today's map, with 4 landmarks to find your way.
  Tap a factory to see its facts, each with a link to its source.
- **Map in 1900.** The Ordnance Survey six-inch map of about 1900 fades in over today's streets.
- **A voice tour.** "Start the tour" flies to 11 of the 13 factories in about 3 minutes. A narrator, credited as an
  AI voice, reads facts from each card.
- **Ask the map.** Type a question. An agent searches the map's sources, answers with a link for each claim, then
  flies to the place, opens its card and shows a photo, the 3D model or an old fire-insurance plan.
- **Share a memory.** Record a voice note or type a few lines on the map's share page. People we invite can also
  send one by WhatsApp, after saying yes to a consent message. Memories are kept privately, and each visitor can send
  a few an hour.
- **An editor checks everything.** Nothing goes on the map until the person who shared it approves the exact words.
  They can take it down again at any time.

## How Ask works

All of it is in one file, `web/lib/ask.js`. The live site (`web/api/ask.js`) and the editor on Steve's Mac
(`engine/ask_map.py` runs `web/scripts/ask-cli.mjs`) both use it.

1. **Tools.** Muse Spark Open (on Baseten, `meta-models/muse-spark-open-1026`) gets six tools, run by our code:
   `search_sources`, `get_place`, `fly_to`, `open_card`, `show_picture` and `invite_memory`.
2. **Sources.** `search_sources` runs BM25 over 193 sourced passages about 41 places (`map/data/search-pack.json`,
   built by `web/scripts/build-search-pack.mjs`): the factory cards, trade buildings, confirmed Historic England and
   HER facts, archive facts and facts about the town's trade written in our own words
   (`sources/ask/archive-passages.json`, `sources/ask/town-passages.json`). The live site publishes the pack at
   https://toldhere.co.uk/data/search-pack.json.
   Ask also searches the memories people approved for the map: their own lines about the place, word for word. These
   sit in a separate, git-ignored file (`web/lib/memory-pack.json`), rebuilt before every deploy, so this public repo
   never holds anyone's words, and a memory taken down leaves Ask too.
3. **Loop.** At most 3 rounds of tool calls. Then the model gets no tools and must answer as JSON: covered or not, the
   answer, and the passages it used. A rejected answer gets one retry with the reason; rejected twice, the visitor
   gets "the map's sources don't answer that yet" and a button to share a memory.
4. **Checks.** Code rejects an answer that cites a passage the tools did not return, shows a link or number that is
   not in the cited passages (or the question), states a "reported" fact without saying so, runs past 3 sentences or
   700 characters, or names someone the map keeps private. Map moves must name real places and pictures, and only
   places the answer cites. The links shown come from the cited passages, never from the model.
5. **Old plans.** Some factories have a crop of Goad's fire-insurance plans (public domain): G. T. Hawkins has 1888
   and 1899, Manfield's 1888, and Globe Leather Works and Vulcan Works 1899. Ask shows them for layout, 1888 or 1899
   questions, with the plan of the year you name first.
6. **Fallback.** If Baseten fails, the same question carries on with Muse Spark 1.3 on Meta's own API
   (`https://api.meta.ai/v1`). The page says which model answered.
7. **Cost and limits.** About 1.4 US cents a question. 8 questions per visitor per 10 minutes, 30 a day, and a $3
   daily ceiling per server instance.

**Known limits.** Code checks links, numbers written in figures and wording, not reasoning, so comparisons ("which is
older?") are the weak spot; the prompt asks for facts side by side and no conclusion. A question that takes something
for granted ("why did Hawkins burn down?") gets "the sources don't say that" and one fact they do give. The model sometimes forgets to move the map;
code then opens the card or flies to the cited place, and marks those moves `"by": "code"`. The full test log is in
[`ASK-AGENT-REPORT-1NOV.md`](ASK-AGENT-REPORT-1NOV.md).

## Meta models, and where they are in the code

**Live on the website**

| Model | What it does | Code |
|---|---|---|
| Muse Spark Open (open weights, on Baseten) | The Ask agent: searches the sources with tools, answers, moves the map | `web/lib/ask.js`, `web/api/ask.js`. Model `meta-models/muse-spark-open-1026` |
| Muse Spark 1.3 (Meta's API) | Takes over Ask if Baseten fails | `web/lib/ask.js` (`PROVIDERS`). Model `muse-spark-1.3` |

**In the editor, on Steve's Mac (not on the website)**

| Model | What it does | Code |
|---|---|---|
| Muse Voice Transcribe | Writes down each voice note | `engine/memory_intake.py`, `transcribe()`. Model `muse-voice-transcribe-1.0` |
| Muse Spark 1.3 | Suggests a faithful tidy of the words and the place on the map. Plans short films from memories and photos | `engine/memory_intake.py`, `suggest()`; `engine/plan_film.py`. Model `muse-spark-1.3` |
| Muse Wonder | A second model that judges whether each tidied line keeps what the person meant | `engine/memory_intake.py`, `judge()`; `engine/plan_film.py`, `judge_edits()`. Model `muse-wonder-1.0` |
| SAM 3.1 | Finds the person in an old photo so a film can light them up | `tools/sam/sam_mask.py`, called by `engine/build_film.py`. Model `sam-3.1` |

**Used while building (offline tools)**

- Muse Spark Open compared 11 of the 3D factories with real photos and listed what looked wrong
  (`tools/model_check/muse_check.py`, saved runs in `tools/model_check/runs/`, 30 Oct).
- SAM 3D Objects made a test 3D model of Church's from one photo (`tools/sam3d/`). It is not on the map.

In the editor the models are never trusted alone either. Code checks that every tidied line appears word for word,
in order, in what the person said, and that every name, place and number came from them. The person approves; the
model never does.

## How it is built

- **The map.** A single page, `map/index.html`, using MapLibre GL. Places and facts are in `map/data/`
  (`places.json`, `models.json`, `trade.json`). The live site is a copy of `map/` made by `web/scripts/copy-map.mjs`,
  plus three small serverless functions in `web/api/` on Vercel (Ask, WhatsApp, Share).
- **3D models from photos.** Each factory is built in code, part by part, from photos, listing descriptions and old
  plans: Blender scripts in `models-src/` (about 4,800 lines: real window openings, brick joints as geometry, no photo
  textures). Placement uses OpenStreetMap outlines and, for Hawkins and Globe Leather Works, the 1899 Goad plan. Every
  model is labelled "Artist's impression" on the map. Files: `map/models/`; placement and credits:
  `map/data/models.json`.
- **Sourced facts with links.** Every fact on a card has a source link and is marked as a record or as reported.
- **Consent flow.** On WhatsApp nothing is stored until the person replies YES. STOP pauses; DELETE removes
  everything they sent (`web/lib/intake.js`). In the editor, an approval is tied to the exact words: change a word
  and it must be approved again. A film goes on the map only when everyone in it has said yes to that exact file,
  and anyone in it can take it down from their own link (`editor/server.py`).

## Repository map

| Folder | What is in it |
|---|---|
| `map/` | The map page, data, 3D models, sounds |
| `web/` | The live site: Vercel functions for Ask, WhatsApp and Share, the Ask brain, with tests |
| `sources/` | Archive passages for Ask, picture rights, sound credits |
| `engine/` | Memory intake, film planning and film building (runs on Steve's Mac) |
| `editor/` | The editor's inbox and approval screens (runs on Steve's Mac, 127.0.0.1 only) |
| `tools/` | Offline helpers: SAM masks, model checks, tour voice, screenshots |
| `models-src/` | The Blender scripts that build each 3D factory |
| `tests/` | Day-1 model tests and editor tests |

`BUILD-LOG.md` lists the private working repo's commits, 26 October to 4 November 2026.

## Run it locally

Look at the map (no keys needed; "Ask the map" will not answer):

```bash
cd map && python3 -m http.server 8000
```

Then open http://localhost:8000.

Run the website's tests (Node 20 or later):

```bash
cd web && npm ci && npm test
```

On a fresh clone, 41 of 42 pass and 1 is skipped. The skipped one rebuilds the search pack and needs Steve's
research file, which sits outside this repo; the built pack itself is committed.

Before running the site or Ask locally, make the private-names list. Ask and the copy step stop with an error
without it, rather than skip the check that keeps private names out of answers:

```bash
cp web/private-names.example.json web/private-names.json
```

Put the names the map must never say in it (the example names are fine for a test), or set `PRIVATE_NAMES` instead.
The real list stays on Steve's Mac and is never committed.

Run the live site locally, with Ask working (needs `BASETEN_API_KEY`; `META_API_KEY` is optional and turns on the
fallback):

```bash
cd web && node scripts/copy-map.mjs && npx vercel dev
```

Ask one question from the command line, with the same brain (keys from the environment):

```bash
cd web && node scripts/ask-cli.mjs "Where did they make Barratt's boots?"
```

Run the editor (needs Python 3, Node 20, `openai`, `requests`, ffmpeg, and `META_API_KEY` and `BASETEN_API_KEY` in
`.env`):

```bash
python3 -m venv .venv && .venv/bin/pip install openai requests
```

```bash
.venv/bin/python editor/server.py
```

Then open http://127.0.0.1:8771. Story data stays in `private/`, which is not in the repo.

## Credits and rights

The map's "How to use" panel credits the photos, maps, sounds and the AI voice. The records are in
`sources/pictures/RIGHTS.json` and `sources/sounds/CREDITS.json`, and each 3D model's credits are in
`map/data/models.json`. Map data © OpenStreetMap contributors (ODbL). The 1900 map is from the National Library of
Scotland. The 1888 and 1899 Goad plans are from the British Library, via Wikimedia Commons, public domain.

## Licence

The code is under the MIT licence ([`LICENSE`](LICENSE)). The licence covers the code only. The photos, sounds,
old maps, plans, texts and other sources keep their own terms, listed in the credits above and in the files they
point to.
