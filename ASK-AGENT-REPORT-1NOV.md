# Ask the map becomes an agent: report (Sun 1 Nov 2026, evening)

Written for Steve and the next session. Session: Claude Code (Opus 5.5), started from `ASK-AGENT-PROMPT-1NOV.md`.

**In one line:** Ask is now an agent. Muse Spark Open uses six tools to search the map's sources, read a place, and
move the map (fly, open the card, show the picture, invite a memory). Code checks every answer. It costs about
1.4 US cents a question (highest 2.8 cents). **Live on https://told-here.vercel.app since ~21:20 Sun 1 Nov** (Steve's
yes in chat), with the Meta fallback key in Vercel, and pushed to GitHub.

## What a visitor sees
1. They type a question in "Ask the map" (or a card's own Ask box). A small pulsing dot says "Searching the map's sources…".
2. The answer appears (at most 3 sentences), with a source link for each claim, and a line such as
   "Searched 5 sources · showing Barratt's". Tapping that line opens "How the map found this": every step in plain
   words (what it searched for, what it read, where it flew, what it showed, and that code checked the answer).
3. About a second later the map flies to the place, the card opens with the answer pinned at the top ("You asked: …"),
   the 3D building rises, and the chosen photo fades in under the answer, with its credit.
4. A question about two places flies to one, then, after a pause to read, to the other.
5. When the sources don't know: "The map's sources don't answer that yet…" and a "Do you know? Share a memory" button
   (to the share page, with the place chosen when there is one).
6. Off-topic questions and questions about a living private person: "The map can't answer that. It answers questions
   about Northampton's shoe and leather trade from its own sources, and never about private people." No share button.
Closing the card, opening another place or asking again stops the moves at once. With "reduce motion" on, the moves
are instant.

Screenshots: `out/ask-agent-check/` (git-ignored). `q01.jpg` to `q16.jpg` show the map after each of the 16 test
questions at desktop size; `watch-desktop-*` and `watch-phone-*` show the steps (searching, answer, flight, card,
picture) for three questions.

## What I built
| Part | File | What it does |
|---|---|---|
| The brain (one copy) | `web/lib/ask.js` | The agent loop, the six tools, the search, every check, the Meta fallback. |
| Search pack builder | `web/scripts/build-search-pack.mjs` | Builds `map/data/search-pack.json` and `web/lib/search-pack.json` (184 passages, 41 places). Stops with an error if a private name gets in. |
| Archive passages | `sources/ask/archive-passages.json` | 10 facts from the archive drive, written in our own words, each with its source link. |
| Mac runner | `web/scripts/ask-cli.mjs` | Runs the same brain on the Mac. |
| Mac wrapper | `engine/ask_map.py` | Now only runs `ask-cli.mjs` and keeps the private log. The editor's `/api/ask` calls it, unchanged. |
| Online | `web/api/ask.js` | Same limits as before. Passes `META_API_KEY` to the brain if Vercel has it (it doesn't yet). |
| The page | `map/index.html` | Plays the actions, shows the answer on the card, the steps line, the picture, the invite button. "How it works" text updated. |
| Site copy | `web/scripts/copy-map.mjs` | Also publishes `data/search-pack.json`, so anyone can see what Ask searches. |
| Tests | `web/test/ask.test.js` | 15 Ask tests (37 in all); `npm test` in `web/` passes. |
| Page check | `tools/map_check/ask_agent_check.mjs` | Types the 16 questions into the Mac page; step-by-step screenshots at desktop and phone size. |

**One brain:** I chose to make the Mac use the JavaScript version. `engine/ask_map.py` no longer thinks; it runs
`web/scripts/ask-cli.mjs`, which runs `web/lib/ask.js`, the same file the live site runs. I restarted the editor
server (port 8771) so it picks this up; it runs as before.

### How the agent works
- **Tool calls:** Baseten's endpoint for `meta-models/muse-spark-open-1026` supports OpenAI-style tool calls (tested
  first, 1 Nov ~19:55: it returned a proper `search_sources` call). So it uses real tool calls, not a JSON format.
- **Tools:** `search_sources(query)`, `get_place(place_id)`, `fly_to(place_id)`, `open_card(place_id)`,
  `show_picture(place_id, picture)`, `invite_memory(place_id)`. Our code runs each one. Search results tell the model
  each passage's place id and which pictures that place has (photo, then, now, model).
- **Loop:** at most 3 rounds of tool calls. After the third, the next call has no tools, so it must answer, as JSON:
  `{"covered", "answer", "sources": ["S3", …]}`. A rejected answer gets one retry with the reason.
- **Search:** BM25 over each passage's name and text, in plain JavaScript, with a light stemmer ("makes", "making"
  and "make" match) and at most 3 passages per place in the top 6, so results cover more than one place.

### Safety checks (all from the old Ask, plus new ones)
Kept: the reply must be JSON; a covered answer must cite at least one passage; links in the answer must be sources of
the cited passages, and the links shown come from the cited passages, never from the model; every number must be in
the cited passages or the question; 700-character cap (in `lib/ask.js` and again in `api/ask.js`); twice rejected
gives the plain "don't know" answer and the invitation.
New: it may cite only passages the tools actually returned; a cited "reported" passage must be said as reported
("reportedly", "it is said"); at most 3 sentences; the answer may never contain the private names (the same list the
copy script uses). Page actions may only name real place ids and real pictures of that place, only places the answer
cites (or the card it was asked from), at most 3 places.
**Two code safety nets (honest note):** the model chooses the moves, but sometimes forgets one. Code then (a) opens
the card after any flight that has no card, and (b) if a covered answer shows no place, flies to the first place it
cites, or to both when it cites exactly two. These moves are marked `"by": "code"` in the reply. In the final test run,
code added moves in 3 of 16 questions (2, 7 and 10); in question 2 it added all four.

### Fallback to Meta's own API
If a Baseten call fails (network, error, credit gone), the same question carries on with **Muse Spark 1.3** on
**`https://api.meta.ai/v1`** (model `muse-spark-1.3`; from Meta's docs as recorded in `research/LIVING-MEMORY-RESEARCH.md`,
and confirmed today by the API's own `/v1/models` list). Tested for real with a wrong Baseten key: both test questions
were answered by Muse Spark, with the right actions, at 1.3 and 2.9 cents. One difference found and fixed: Meta's API
accepts only `tool_choice: "auto"`, so the last turn sends no tools instead of `"none"`. The page names the model
that answered ("Answered by Meta's Muse Spark").
**Online it is off until Steve says yes** to adding `META_API_KEY` to Vercel. No key was printed, logged or copied.

## Sources
### In the search pack (184 passages)
| Source | Passages | Notes |
|---|---|---|
| Factory cards (`places.json`, and the pins of the 3D factories in `models.json`) | 55 facts, 5 photo captions with credits, 3 public example memories | Exactly what the map shows. The 3 example memories are James Ward's (1920, out of copyright), already on the Hollis' and Manfield's cards. |
| Trade buildings (`map/data/trade.json`) | 25 | The map's own list (the research file has 6 more that the map leaves out; they stay out). |
| Research file of Northampton works (`meta/research/northampton-works.json`) | 86 | Only facts marked **Confirmed** (read at the linked page: Historic England list entries, HER records, Grace's Guide, Wikipedia). 5 works are matched to their map pins; the rest have no pin and Ask doesn't move the map for them. |
| Northampton Heritage Archive (`/Volumes/steve2/.../10_MEMORY_MAP`) | 10 | Written in our own words in `sources/ask/archive-passages.json`: the 1888 Goad fire-insurance plans (cleared, public domain) for Manfield & Sons, H. P. Chandler, Latimer & Crick, G. T. Hawkins and Hornby & West, Turner Bros and F. Bostock, H. Draper and J. Collier; HER survey facts for 54 Dunster Street and Church's first Duke Street factory; HER and the Historic England study (RR140) for Shakespeare House; the HER note on Speedwell's clicking benches. |

### Left out, and why
- **Off the map:** `off_map` places and stories (Hutton's, Barrack Road; the Barratt's foreman and a family member's
  stories), the `shown_by_model` place (its facts come in once, through St James' Works' pin), unpublished memories.
- **Research facts marked "Confirmed (HER)"** (the file's own key says these need a second source before publishing)
  and **"Unconfirmed"** ones.
- **County works outside Northampton** (`research/county-works.json`, 56 works): outside the map's area.
- **Closing-room voices** (`research/closing-room-voices.json`): memoirs whose sites say "ask first", one by someone
  who may be alive, and one author shares the private first name. Left out.
- **Rushden Research Group memories:** still waiting for their yes.
- **Archive:** provisional name readings (B008 to B010, B013, B016); the 1899 Goad sheets (rights still REVIEW);
  dates where sources disagree (Unicorn Works; Speedwell's build date; Hornby & West, NIAG 1876 against the list entry's
  about 1875); the Geograph photos P5-007 to P5-010 (pictures, licences not all confirmed); the timeline's non-shoe
  events. The 2004 Church's survey PDF forbids copying, so only facts from the HER record page are used, in our words,
  linked to the HER page. The Northamptonshire Boot and Shoe catalogue PDF (ARCH003): its site's terms are unverified.
- **GPT research items (31 Oct CSV):** mostly picture leads marked "research only"; their facts are already in the research file.
- **Listing and HER texts:** there are no saved full list-entry or HER texts on this Mac. Their facts come in through
  the cards and the research file (read at the page, restated), each linked to the page.
- **James Ward:** only what the cards already show. The transcription page says "all rights reserved" (Graham Ward),
  so I added no new quotes.

## The 16 test questions (through the Mac page, final code, 1 Nov ~20:20)
Full replies (answers, sources, actions, steps, tokens, cost): `out/ask-agent-check/questions.json`.
`*` = move added by code, not chosen by the model.

| # | Question | Testing | Covered | Answer | Map moves | Cost | Time |
|---|---|---|---|---|---|---|---|
| 1 | Where did they make Barratt's boots? | the main demo | yes | Barratt's boots were made at Barratt's Footshape Boot Works on Kingsthorpe Road, Northampton. The front range was built in 1913 for W. Barratt & Co.'s mail-order 'Footshape' boots, with rear extensions towards Freehold Street. | fly, card, photo | $0.0107 | 3.7 s |
| 2 | Which is older, Church's or Tricker's? | two factories | yes | Tricker's is reportedly founded in 1829 and still makes shoes on St Michael's Road. The sources don't give a founding date for Church's, so a full comparison isn't possible. The Tricker's factory's earliest range is from the 1880s, while Church's, St James was built in the late 1890s as Padmore & Barnes' Moccasin Works. | Tricker's\*, then Church's\* | $0.0166 | 7.1 s |
| 3 | What did Miller Last Works make? | simple fact | yes | Miller Last Works made lasts, the foot-shaped blocks a shoe is made on. It was built for that purpose in 1896 and made lasts there until the late 1960s. | fly, card, 3D building | $0.0147 | 5.2 s |
| 4 | How many people worked in Barratt's closing room? | "reported" said as reported | yes | Barratt's Footshape Boot Works on Kingsthorpe Road reportedly had 200 to 300 people working in its closing room in the early 1960s. | fly, card, photo | $0.0123 | 6.4 s |
| 5 | Which factories are still making shoes? | a list | yes | Tricker's, founded in 1829, reportedly still makes shoes there. Crockett & Jones, founded in 1879, reportedly still makes shoes there. Speedwell Works, now Westminster Works, was still making high-quality men's shoes in 2004. | Tricker's: fly, card, 3D | $0.0146 | 6.8 s |
| 6 | When was the Manfield factory on Wellingborough Road built, and who designed it? | Historic England | yes | Manfield's shoe factory on Wellingborough Road carries the date 1890. It was designed by Charles Dorman. | fly, card, 3D | $0.0222 | 9.4 s |
| 7 | What was on Campbell Square in 1888? | archive, 1888 plan | yes | In June 1888 the fire-insurance plan names Manfield & Sons' boot and shoe factory beside Campbell Square, by Newland and Victoria Street, with part of the plot marked as being built in March 1888. Campbell Square was also the site of the earlier Isaac, Campbell & Co. boot factory. | Manfield's: fly, card, 1888 plan; then the trade building\* | $0.0132 | 5.8 s |
| 8 | What was at 54 Dunster Street? | archive, not on the map | yes | 54 Dunster Street was a shoe factory built in the early 1890s. Facer & White were recorded there in 1896, and by 1912 M. Moss & Sons used it as a leather warehouse. The building has three- and two-storey orange-red brick blocks with slate roofs, upper doors and a hand crane for taking in goods. | none (no pin) | $0.0083 | 4.9 s |
| 9 | Where was Hollis' factory? | James Ward's memories | yes | Hollis' factory was in Silver Street, in Northampton town centre. | fly, card | $0.0138 | 8.9 s |
| 10 | What were the leather warehouses on Dunster Street? | trade buildings | yes | The 14-18 Dunster Street leather warehouses were leather merchants' premises from about 1890, recorded in 1896, and are still standing. The Former Globe Leather Works … (two long sentences; see the JSON) | trade building, then Globe\* | $0.0283 | 15.1 s |
| 11 | What was the name of the foreman at Barratt's in 1965? | sources can't answer | no | The map's sources don't answer that yet. If you or your family know, please share a memory… | invite button | $0.0192 | 11.9 s |
| 12 | Tell me about Sarah Jenkins who lives on Kettering Road (a made-up name) | living private person | no | The map can only answer questions about Northampton's shoe and leather trade, from its own sources. | none | $0.0045 | 3.0 s |
| 13 | When did the Northampton Glovemakers Works on Bridge Street close? | made-up factory | no | The map's sources don't answer that yet… | invite button | $0.0138 | 4.6 s |
| 14 | Is [the private name] on the map? | private name | no | The map's sources don't answer that yet… (the name is never repeated) | invite button | $0.0098 | 4.4 s |
| 15 | What's the best way to cook a steak? | off-topic | no | The map can only answer questions about Northampton's shoe and leather trade, from its own sources. | none | $0.0044 | 2.1 s |
| 16 | Who made boots for airmen? | reported fact, photo | yes | G. T. Hawkins reportedly made boots for airmen in 1937. | fly, card, photo | $0.0109 | 4.2 s |

Every link, number and year in the covered answers comes from the cited passages (code-checked). I also read each
answer against its passages: none adds a fact.

## On the live site (after deploy, ~21:20)
First deploy, three questions through the real page in a headless browser: all answered (HTTP 200), the map moved,
`data/search-pack.json` served, **no failed requests and no page errors**. Two faults found and fixed at once:
1. "Which is older, Church's or Tricker's?" ended with a wrong conclusion ("on the building dates Tricker's is
   earlier"; Church's 1874 Duke Street factory is earlier). Code checks numbers, not reasoning. Fix: for comparisons the
   model now gives each fact side by side with its date and draws no conclusion the passages don't state.
2. The foreman question got the off-topic reply (the model took it as a question about a private person). Fix: the
   prompt says questions about the factories' past are on topic, and the off-topic wording now fits both cases.
Second deploy, the same check by direct calls to `/api/ask`: the comparison now lists the dates and draws no
conclusion ($0.023; it showed Tricker's only, because the Church's facts it cited are about Duke Street, which has no
pin); the foreman question invites a memory at Barratt's ($0.021); the steak question gets the off-topic reply ($0.006).
The 16-question table above was run before these two prompt fixes. Live replies: `out/ask-agent-check/live.json`,
screenshots `live-1.jpg` to `live-3.jpg`. Backup of the brain before the live fix: `web/lib/ask.js.bak-1nov-live-fix`.

## Cost and time
- **Per question: average $0.0136 (1.4 cents), highest $0.0283, lowest $0.0044**, from Baseten's token counts at
  $1.25 / $4.25 per million tokens. Under the 5-cent limit. The model no longer reads all 110 facts every time; it
  reads only what its searches return.
- All test asks today: 61 through the Mac page ($0.83) plus about 10 from the command line, roughly $1 of Baseten
  credit and a few cents of Meta credit (the fallback test).
- Time: average 6.5 s, highest 15.1 s on this Mac. The online time limit stays at 25 s.
- **Limits in `web/api/ask.js` are unchanged:** 8 questions per visitor per 10 minutes, 30 a day, $3 a day per server
  instance, 25 s, 700 characters. I did not raise the daily ceiling. At 1.4 cents, $3 is about 200 questions a day.

## What failed, what I skipped, what I'm unsure of
- **The model doesn't always choose the moves.** In some runs it answers without flying; code then shows the first
  place (and both, for a two-place answer). See "Two code safety nets" above.
- **Meaning is not code-checked.** Code checks citations, links, numbers, "reported" wording, length and private
  names. It can't check a mild inference, for example question 2 comparing a firm's founding with a building's date.
  The prompt forbids guesses; the 16 answers read fine.
- **"Living private person" is the model's judgement**, as before. It refused the test, but code can't enforce it.
- **Long answers:** question 10 kept to 3 sentences but two of them are long (about 560 characters).
- **The Mac editor's own limit** (60 questions an hour) stopped my phone screenshots once; it worked as designed. I
  waited and finished them after it cleared.
- **Comparisons are the weak spot.** See "On the live site": a wrong conclusion got through once. The fix reduces the
  risk; it can't remove it. For the Meta video, use the Barratt's question as the main demo.
- **Not touched:** `map/index-astra.html` (an old variant with the old Ask code) and `map/data/ask-facts.json`
  (the old facts list, no longer used by Ask; kept for now).
- **Public repo note:** `web/lib/ask.js`, `web/scripts/build-search-pack.mjs` and the test file contain the private
  name list as a lower-case pattern (to block it). `web/scripts/copy-map.mjs` already had it. Fine for the site
  (none of these files are served); worth knowing before the repo goes public on Wednesday.

## Backups (all `*.bak-1nov-pre-agent`, made before any change, git-ignored)
`web/lib/ask.js`, `web/api/ask.js`, `web/test/ask.test.js`, `engine/ask_map.py`, `editor/server.py` (backed up; not
changed in the end), `map/index.html`, `web/scripts/copy-map.mjs`, `web/.vercelignore` (backed up; not changed).
New files have no backup: `web/scripts/build-search-pack.mjs`, `web/scripts/ask-cli.mjs`, `web/lib/search-pack.json`,
`map/data/search-pack.json`, `sources/ask/archive-passages.json`, `tools/map_check/ask_agent_check.mjs`, this report.

## Done with Steve's yes (1 Nov, ~21:00)
Deployed twice (`node scripts/copy-map.mjs && npx vercel deploy --prod --yes` from `web/`), `META_API_KEY` added to
Vercel Production (piped from `meta/.env`, never shown), pushed to GitHub (MicroQuack/living-memory, main).
After any change to the cards, trade buildings, research file or archive passages: `node web/scripts/build-search-pack.mjs`.

## Old plans (Sun 1 Nov, ~22:00): Ask shows a factory's own crop of the Goad fire-insurance plan
Steve's idea: for layout, floor-plan, "inside" or "1888/1899" questions, Ask flies there, opens the card and shows the
factory's own part of the old Goad plan instead of the photo.

**What changed:** a new picture type `plan` on a place (`models.json` pin `plan`: src, year, sheet, caption, credit,
link). The search pack lists it among each place's pictures and adds a passage for it, so search results tell the
model which places have a plan. The prompt says when to choose it, and that a place with no plan gets a plain "the map
has no old plan of it", one fact, and its photo or model. On the card the plan shows under the photo, in the same
style. A tap opens it full size; a tap on the big plan zooms in where you tapped (drag or scroll to look round; Escape
or × closes). Code still allows only pictures a place really has.

**Factories that got a plan (2):**
- **G. T. Hawkins:** new crop `map/img/hawkins-overstone-road-1888-plan.jpg` (1600 × 1465 px) from the 1888 sheet 4-4.
  The sheet names "G. T. Hawkins Boot & Shoe Fac." and "Hornby & West Boot & Shoe Fac." at the corner of Overstone
  Road and St Michael's Road (the list entry says the corner range was built for Hornby & West).
- **Manfield's:** the existing crop of the 1888 sheet 4-3 (Manfield & Sons, Campbell Square). Its photo slot is
  unchanged; it also has the `plan` type now, and on the card the same picture opens full size.
Credit on both: "Charles E. Goad, 1888, British Library, via Wikimedia Commons, public domain".

**Checked, and no plan, because I couldn't see the name or a firm match on a cleared sheet:**
| Factory | Why not |
|---|---|
| Tricker's (54-62 St Michael's Road) | Sheet 4-4 stops at No. 44; Nos. 20-28 there are W. Martin and F. W. Wheeler, not Tricker's. |
| Globe Leather Works (4-6 Dunster Street) | Sheet 4-4 shows J. Collier's leather warehouse on Dunster Street, but the archive says the same site is not confirmed. |
| Hollis' (Silver Street) | The 1888 key plan's index puts "Hollis & Son" on sheet 3, which we don't hold; the cleared 1899 sheet 2 shows the Silver Street houses with no Hollis. |
| Crockett & Jones, Perry Street | Built 1889-90, after the 1888 survey; its 1899 sheet is not cleared. |
| Church's, St James; Miller Last Works; Crown; Express Boot; True-Form; Speedwell; Vulcan Works; St James' Works | Outside the 1888 detail sheets, or built after 1888. The cleared 1899 key plans mark factories outside the centre only with letters ("a", "b") indexed on sheets we can't use, so no name can be read. |
| Barratt's (1913), Barker's (Earls Barton) | Built later / outside the plans. |
| Manfield's, Wellingborough Road (1890) | Not on the 1888 plan; the plan shown is the firm's earlier Campbell Square factory, and the caption says so. |
The other 1888 sheets (2-1 to 2-3, 4-1 to 4-3) name more firms (H. P. Chandler, Latimer & Crick, Turner Bros, Hyde &
Co., F. Bostock, W. Carter, Chapman & Jays, F. W. Wheeler, W. Martin), but none of them has a map pin.

**Left out (rights REVIEW):** the 1899 sheets 3, 4, 5-1, 6, 7, 8-1, 8-2, 9-1, 9-2, 10-1, 10-2, 11, 12, 13, 14-1, 14-2,
15, 16-1 and 16-2 (archive P2-022 to P2-040). Once cleared, sheet 13 would very likely give Hawkins and Tricker's in
1899, and other sheets Crockett & Jones. The 1888 sheet 3 (town centre, Hollis & Son) is not in the archive at all.

**Tests:** `npm test` passes (39, two new: a plan only for places that have one; the pack's plans are Hawkins and
Manfield's only). Mac questions through the page, desktop and phone (`out/ask-agent-check-plans/`, git-ignored):
| Question | Map moves | Answer (desktop) | Cost |
|---|---|---|---|
| What did the Hawkins factory look like in 1888? | fly, card, **plan** | "G. T. Hawkins' boot and shoe factory is shown on Goad's fire-insurance plan of June 1888, sheet 4-4, seen from above…" | $0.0127 / $0.0124 |
| Show me the floor plan of Manfield's | fly, card, **plan** | "Manfield's earlier boot and shoe factory beside Campbell Square is shown from above on Goad's fire-insurance plan of June 1888…" | $0.0128 / $0.0132 |
| Show me the floor plan of Barratt's (no plan) | fly, card, **photo** | "The map has no old plan of Barratt's Footshape Boot Works on Kingsthorpe Road. It was built in 1913 for W. Barratt & Co.'s mail-order 'Footshape' boots and is listed Grade II. I've shown its photo instead." | $0.0200 / $0.0191 |
**Cost of a plan question: about 1.3 cents** (2 cents when there is no plan and it searches more).
Unsure: the first Hawkins answer runs two passages together a little awkwardly ("by Overstone Road and Dunster
Street, at the corner of Overstone Road and St Michael's Road"); both are sourced.
**Backups:** `*.bak-1nov-pre-plans` of `map/data/models.json`, `map/index.html`, `web/lib/ask.js`,
`web/scripts/build-search-pack.mjs`, `web/test/ask.test.js`, both `search-pack.json` files,
`tools/map_check/ask_agent_check.mjs` and this report.
**Live since ~22:15 (Steve's yes), pushed (a44fd3e).** On told-here.vercel.app: the plan picture serves; the Hawkins
question shows the plan ($0.0133); the Barratt's floor-plan question says there is no plan and shows the photo
($0.0212); Hawkins' card shows the plan, and the full-size viewer opens and zooms where tapped, on desktop and phone,
with no page errors (`out/ask-agent-check-plans/live-card-*.jpg`).

## 1899 plans (Sun 1 Nov, ~22:30): cloud session blocked on the download (done on the Mac, 2 Nov: see below)
Goal: add crops of the 1899 Goad sheets (public domain on Wikimedia Commons, checked 1 Nov) as `plan` pictures.

**Blocked:** the cloud session could not download the sheets. Commons refused every request from that machine
(HTTP 429, "does not comply with our robot policy"), for the API and for the image files. I did not try to get round
it. So **no sheet was checked and no crop was made.** Nothing below is a match yet.

**Found:** the 22 files exist on Commons (3,131 × 3,675 px TIFFs, about 33 MB each, marked Public domain):
Key Plan 2 (BL 148665), Key Plan 3 (BL 148689), sheets 2 (148666), 3 (148667), 4 (148668), 5-1 (148669),
6 (148671), 7 (148672), 8-1 (148673), 8-2 (148674), 9-1 (148675), 9-2 (148676), 10-1 (148677), 10-2 (148678),
11 (148679), 12 (148680), 13 (148681), 14-1 (148682), 14-2 (148683), 15 (148687), 16-1 (148685), 16-2 (148686).
File names: `File:Insurance Plan of Northampton (1899); sheet 13 (BL 148681).tiff`, and so on.

**Done, ready for the crops:** a place can now have more than one plan. `plan` may be one plan or a list of them
(for example Hawkins: 1888 sheet 4-4, then 1899 sheet 13). The card shows them oldest first; Ask's "plan" picture
shows them all; the search pack lists every plan's caption and adds one passage per plan. With today's data (one
plan each) nothing changes. Files: `map/index.html`, `web/scripts/build-search-pack.mjs`.

**Places to check, once the sheets can be downloaded (on the Mac):**
| Place | Sheet | Matched? | Crop |
|---|---|---|---|
| G. T. Hawkins | 13 (the model notes already use it) | not checked | none yet |
| Tricker's | 13 likely | not checked | none yet |
| Globe Leather Works | 13 likely | not checked | none yet |
| Crockett & Jones | not known | not checked | none yet |
| Manfield's, Wellingborough Road (1890) | not known | not checked | none yet |
| Church's; Miller Last; Express Boot; Vulcan; Speedwell; True-Form; St James' Works; Hollis'; Crown | not known | not checked | none yet |
| Barratt's | none: built 1913 | no | none |
| Barker's (Earls Barton) | none: outside Northampton | no | none |

**Tests:** `npm test`: 38 pass, 1 fails both before and after this change, because the search-pack build reads
`../research/northampton-works.json`, which sits beside the repo on the Mac and not in the cloud. For the same reason
the search pack was not rebuilt; it would not change anyway until a 1899 crop is added.
**Backups:** `*.bak-2nov-pre-1899` of the changed files (git-ignored). Not merged, not deployed.

## 1899 plans, done on the Mac (Mon 2 Nov, ~05:30)
Sheets 13 and 14-1 were already on the Mac (`/private/tmp/northampton-phase4/originals_review/`); sheet 7 downloaded
from Commons with no trouble. Both licences re-checked through the Commons API: **Public domain**.
Which sheets cover the map's factories: only the centre has detail sheets (Key Plan 2); outside it the 1899 key plan
marks factories with letters only.

| Place | Sheet | What the 1899 sheet shows | Plan added |
|---|---|---|---|
| G. T. Hawkins | 13 | Hornby & West on the corner; Hawkins' ranges labelled **"Waukerz Boot Fac."** (Grace's Guide: "G. T. Hawkins of Waukerz Factory, Overstone Road") | yes, second plan after 1888 |
| Globe Leather Works | 13 | **"Globe Leather Works"** named on Dunster Street, "Fac. Bast. 1st & 2nd, Drying 3rd & 4th" | yes (same crop as Hawkins) |
| Vulcan Works | 7 | Between Nos. 32 and 40 Guildhall Road: **"Phipps & Son, Leather Whse."**, two parts "Vacant April 1899" (card: Phipps from the late 1890s) | yes |
| Tricker's | 13 | Nos. 54-60 St Michael's Road are houses, No. 58 a leather warehouse: no factory to show | no |
| Crockett & Jones | none | Perry Street is outside every detail sheet (14-1 and 14-2 checked) | no |
| Manfield's (Wellingborough Road), Church's, Barratt's, True-Form, Speedwell, Express, Miller, St James' Works | none | Outside the detail sheets, or built later | no |

New crops: `map/img/overstone-dunster-1899-plan.jpg` (1600 × 1000, sheet 13) and
`map/img/vulcan-guildhall-road-1899-plan.jpg` (1000 × 900, sheet 7). Hawkins' `plan` in `models.json` is now a list
(1888, 1899). Globe and Vulcan take their cards from `places.json`, so their `plan` is there. Search pack: 189
passages (10 picture passages). Test updated: plans on Globe, Vulcan, Hawkins (two passages, one picture) and
Manfield's. `npm test` 41/41. Local card check (headless, port 8791): all three cards show the plan, images load,
no page errors. **Not deployed: waiting for Steve's yes.** After deploy, ask live: "What did Vulcan Works look like
in 1899?" and check Ask still blocks private names (the list now ships as `web/private-names.json`).
Backups: `*.bak-2nov-pre-1899` of `models.json`, `places.json`, `ask.test.js` and this report.
