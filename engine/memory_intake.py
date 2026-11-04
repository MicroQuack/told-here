"""A shared memory, from the map's "Share a memory" page or a WhatsApp voice note, made ready for the editor.

Usage: .venv/bin/python engine/memory_intake.py <inbox item dir>      (normally run by the editor when a memory arrives)

1. A voice note is made into 16 kHz mono WAV if it is not one already (ffmpeg, only when no render is running).
2. Muse Voice Transcribe (Meta) writes it down. A typed memory skips this step.
3. Muse Spark (Meta's paid API: real people's words never go to the contributor tier) suggests a faithful tidy of
   the words and the place on the map. For each tidied line it returns the exact stretch of the transcript it came
   from.
4. Code checks every line: its source is word for word in the transcript, in order; every name, place and number in
   the tidy comes from what they said; only a few ordinary words are added (plan_film.check_edit). A refused answer
   goes back to the model with the reasons, up to three times. The place must be on the map and named in their words
   (or chosen by the person on the form).
5. Muse Wonder (a different Meta model) judges whether each tidied line keeps the meaning, as for films.
Everything, including the cost of each call, is saved in item.json. Nothing here publishes anything.
"""
import json, os, re, subprocess, sys, time, wave
from pathlib import Path

from openai import OpenAI

sys.path.insert(0, str(Path(__file__).parent))
from pick_lines import words  # noqa: E402
from plan_film import check_edit  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.meta.ai/v1"
SPARK, JUDGE, ASR = "muse-spark-1.3", "muse-wonder-1.0", "muse-voice-transcribe-1.0"
# US dollars, from dev.meta.ai pricing (research/LIVING-MEMORY-RESEARCH.md): per 1M tokens in / out, per hour of audio.
PRICE = {SPARK: (1.25, 4.25), JUDGE: (4.0, 20.0), ASR: 0.18}


def env():
    e = dict(os.environ)
    for f in (ROOT.parent / ".env", ROOT / ".env"):
        if f.exists():
            for line in f.read_text().splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    e.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return e


def load(p):
    return json.loads(Path(p).read_text())


def save(p, data):
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    tmp.replace(p)


def gazetteer():
    """Every place a memory can go: the story places, plus the factories that have a pin of their own."""
    out = {}
    for p in load(ROOT / "map/data/places.json")["places"]:
        out[p["id"]] = {"id": p["id"], "name": p.get("short") or p["name"], "address": p.get("address", "")}
    for m in load(ROOT / "map/data/models.json")["models"]:
        if m.get("pin") and not m.get("place"):
            out[f"works-{m['id']}"] = {"id": f"works-{m['id']}", "name": m["pin"]["name"], "address": m["pin"].get("address", "")}
    return out


# ---------- 1. Audio ----------

def wav_ok(path):
    try:
        with wave.open(str(path)) as w:
            return w.getnchannels() == 1 and w.getsampwidth() == 2 and w.getframerate() in (16000, 24000)
    except (wave.Error, EOFError):
        return False


def render_running():
    r = subprocess.run(["pgrep", "-lf", "chrome-headless-shell|ffmpeg|[Bb]lender|hyperframes render"],
                       capture_output=True, text=True)
    return r.stdout.strip()


def to_wav(src, dst, wait_s=3600):
    """Steve's rule: one render at a time on this Mac. A short conversion still waits for any render to finish."""
    t0 = time.time()
    while render_running():
        if time.time() - t0 > wait_s:
            raise RuntimeError("another render has run for an hour; the voice note was not converted")
        time.sleep(30)
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", str(src), "-ac", "1", "-ar", "16000",
                    "-sample_fmt", "s16", str(dst)], check=True)


def seconds(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


# ---------- 2. Muse Voice Transcribe ----------

def transcribe(wav, key, session):
    import requests
    # PUSH_TO_TALK (one speaker) punctuates well; DIARIZATION repeated words in our tests (26 and 29 Oct).
    req = {"mode": "PUSH_TO_TALK", "model": ASR, "audioEncoding": "WAV"}
    with open(wav, "rb") as f:
        r = requests.post(f"{API}/asr/transcribe", params={"sessionId": session}, timeout=300,
                          headers={"Authorization": f"Bearer {key}"},
                          files={"request": (None, json.dumps(req), "application/json"), "audio": ("audio.wav", f, "audio/wav")})
    if r.status_code != 200:
        raise RuntimeError(f"Muse Voice Transcribe answered {r.status_code}: {r.text[:300]}")
    out = r.json()
    text = " ".join((out.get("transcript") or "").split()).rstrip(".") + "."
    text = re.sub(r"\.\.+$", ".", text)
    ms = out.get("audioDurationMs") or 0
    return {"model": ASR, "mode": req["mode"], "text": text if text != "." else "", "audio_ms": ms,
            "cost_usd": round(ms / 3_600_000 * PRICE[ASR], 6)}


# ---------- 3 and 4. Muse Spark suggests; code checks ----------

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["title", "lines", "place_id", "place_words", "place_reason"],
    "properties": {
        "title": {"type": "string", "description": "a short title for the memory, 3 to 8 words, from their own words"},
        "lines": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["said", "tidy"],
            "properties": {
                "said": {"type": "string", "description": "one continuous stretch copied exactly from the transcript"},
                "tidy": {"type": "string", "description": "the same stretch as clear first-person sentences"}}}},
        "place_id": {"type": "string", "description": "id from the list of places, or 'none'"},
        "place_words": {"type": "string", "description": "the exact words in the transcript that name the place, or ''"},
        "place_reason": {"type": "string"},
    },
}


def prompt(transcript, places, chosen):
    plist = "\n".join(f"- {p['id']}: {p['name']} ({p['address']})" for p in places.values())
    hint = f"\nOn the form they chose this place: {places[chosen]['name']} ({chosen})." if chosen in places else ""
    return f"""Someone has shared a memory of working in Northampton's shoe trade, for a public map of the factories.
Make a faithful tidy of their words, to show on the map once they have checked it and said yes.

Rules, checked by code afterwards:
- Split the memory into lines. For each line, "said" is one continuous stretch copied exactly, word for word, from
  the transcript, and "tidy" is that stretch as clear first-person sentences.
- Keep everything that is part of the memory, in the order they said it. Leave out only fillers (um, er, you know),
  false starts, words said twice, and remarks to the recorder (for example "is it recording?").
- In "tidy" you may fix grammar, order and repetition and add a few small joining words. Never add a fact, name, place,
  date, number, feeling or detail they did not say. Every name, place and number must be in their own words.
- Write names of people, firms and streets with capital letters, as on the list of places when it is the same place.
- Keep their voice: "I", their way of putting things, their dialect words. Do not make it sound grand.
- "title": 3 to 8 words, taken from their own words.
- "place_id": the place on this list that the memory is about, or "none" if they name none of them. Do not guess.
  "place_words": the exact words in the transcript that name it.{hint}

Places:
{plist}

Transcript:
{transcript}

Answer with JSON only."""


def check(sug, transcript, places, chosen):
    """Code checks on Muse Spark's suggestion. Returns (errors, coverage of the transcript's words)."""
    errors = []
    flat = " " + " ".join(words(transcript)) + " "
    pos, covered = 0, 0
    # The name of the place as the map writes it ("Tricker's" for "trickers") may be used too.
    memory = names_allowed(places, chosen, sug.get("place_id"))
    if not sug.get("lines"):
        errors.append("there are no lines")
    for n, line in enumerate(sug.get("lines") or [], 1):
        src = " ".join(words(line["said"]))
        at = flat.find(" " + src + " ", pos) if src else -1
        if at < 0:
            errors.append(f"line {n}: 'said' is not word for word in the transcript, or is out of order")
            continue
        pos = at + len(src) + 1
        covered += len(src.split())
        err = check_edit(line["said"], line["tidy"], memory)
        if err:
            errors.append(f"line {n}: {err}")
    terr = check_edit(transcript, sug.get("title", ""), memory)
    if terr or not 1 <= len(words(sug.get("title", ""))) <= 10:
        errors.append(f"title: {terr or 'keep it to 3-8 words'}")
    pid = sug.get("place_id")
    if pid != "none":
        if pid not in places:
            errors.append(f"place_id '{pid}' is not on the list")
        elif pid != chosen:
            pw = " ".join(words(sug.get("place_words", "")))
            if not pw or (" " + pw + " ") not in flat:
                errors.append("place_words must be the exact words in the transcript that name the place")
    total = len(flat.split()) or 1
    return errors, round(covered / total, 2)


def names_allowed(places, *ids):
    return {"spelling": [], "corrections": [{"said": places[i]["name"]} for i in ids if i in places]}


def said_names(said, places):
    """Map place names the person said, spelt the way speech-to-text can't: "churches" -> "Church's". A name counts
    only when every word of it matches a word they said, apart from an apostrophe or a plural/possessive ending."""
    stem = lambda w: re.sub(r"(?:'s|es|s)$", "", w.replace("\u2019", "'").lower())
    heard = {stem(w) for w in words(said)}
    out = []
    for p in places.values():
        firm = p.get("name", "").split(",")[0]  # "Church's, St James" -> "Church's"
        ws = re.findall(r"[A-Za-z']+", firm)
        if ws and all(stem(w) in heard for w in ws):
            out.append({"said": firm})
    return out


def check_line(said, tidy, places, *place_ids, person_wrote=()):
    """The editor's own rewrites pass the same check as the model's. person_wrote: the person's own notes asking for a
    change (their private link), so a name speech-to-text got wrong ("Charles Bradshaw") can be put right in their words."""
    allowed = names_allowed(places, *place_ids)
    allowed["corrections"] += said_names(said, places) + [{"said": n} for n in person_wrote]
    return check_edit(said, tidy, allowed)


def usage_cost(model, usage):
    if not usage:
        return 0.0
    pin, pout = PRICE[model]
    return round((usage.prompt_tokens * pin + usage.completion_tokens * pout) / 1e6, 6)


def suggest(client, transcript, places, chosen):
    messages = [{"role": "user", "content": prompt(transcript, places, chosen)}]
    attempts, sug = [], None
    for _ in range(3):
        t = time.time()
        r = client.chat.completions.create(
            model=SPARK, messages=messages, max_tokens=16000,
            response_format={"type": "json_schema", "json_schema": {"name": "memory_tidy", "strict": True, "schema": SCHEMA}})
        text = r.choices[0].message.content or ""
        cost = usage_cost(SPARK, r.usage)
        try:
            sug = json.loads(text)
        except json.JSONDecodeError:
            attempts.append({"error": "not JSON", "cost_usd": cost, "text": text[:300]})
            sug = None
            continue
        errors, coverage = check(sug, transcript, places, chosen)
        attempts.append({"errors": errors, "coverage": coverage, "seconds": round(time.time() - t, 1), "cost_usd": cost,
                         "tokens": r.usage and {"in": r.usage.prompt_tokens, "out": r.usage.completion_tokens}})
        if not errors:
            break
        messages += [{"role": "assistant", "content": text},
                     {"role": "user", "content": "The checker refused this:\n- " + "\n- ".join(errors) + "\nFix it and answer again."}]
    passed = bool(attempts) and attempts[-1].get("errors") == []
    return {"model": SPARK, "passed": passed, "attempts": attempts, "suggestion": sug if passed else None,
            "last_refused": None if passed else sug}


# ---------- 5. Muse Wonder judges the meaning ----------

def judge(client, lines):
    out, cost = [], 0.0
    for line in lines:
        r = client.chat.completions.create(model=JUDGE, max_tokens=4000, response_format={"type": "json_object"},
            messages=[{"role": "user", "content":
                f"You check edits of people's spoken memories. ORIGINAL (spoken): {line['said']}\nEDIT: {line['tidy']}\n"
                "Does the EDIT add, remove or change any fact, name, place, date, number, habit or feeling compared to the "
                "ORIGINAL? Fixing grammar, order and repetition is allowed. Answer JSON only: "
                '{"faithful": true|false, "problems": ["..."]}'}])
        cost += usage_cost(JUDGE, r.usage)
        try:
            v = json.loads(r.choices[0].message.content or "{}")
        except json.JSONDecodeError:
            v = {"faithful": False, "problems": ["the judge's answer could not be read"]}
        out.append({"faithful": bool(v.get("faithful")), "problems": v.get("problems") or []})
    return {"model": JUDGE, "lines": out, "cost_usd": round(cost, 6)}


# ---------- The whole step ----------

def process(item_dir):
    d = Path(item_dir)
    sub = load(d / "submission.json")
    item = load(d / "item.json") if (d / "item.json").exists() else {"id": sub["id"], "history": []}
    item.update({"state": "processing", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "error": None})
    save(d / "item.json", item)
    try:
        e = env()
        key = e["META_API_KEY"]
        cost = 0.0
        transcript = (sub.get("typed") or "").strip()
        if sub.get("audio"):
            src = d / sub["audio"]["file"]
            wav = src if wav_ok(src) else d / "audio-16k.wav"
            if wav != src:
                to_wav(src, wav)
            item["audio_seconds"] = round(seconds(wav), 1)
            tr = transcribe(wav, key, f"lm-{sub['id']}")
            item["transcript"] = tr
            cost += tr["cost_usd"]
            transcript = (tr["text"] + (" " + transcript if transcript else "")).strip()
        if not words(transcript):
            raise RuntimeError("there were no words to work with (the recording may be silent)")
        item["words_in"] = transcript
        client = OpenAI(base_url=API, api_key=key)
        places = gazetteer()
        chosen = sub.get("place_id")
        sg = suggest(client, transcript, places, chosen)
        cost += sum(a.get("cost_usd", 0) for a in sg["attempts"])
        item["spark"] = sg
        if sg["passed"]:
            j = judge(client, sg["suggestion"]["lines"])
            cost += j["cost_usd"]
            item["judge"] = j
            s = sg["suggestion"]
            # The editor's working copy starts as the suggestion. The person's own choice of place wins over the model's.
            item["card"] = {"title": s["title"], "lines": [{"said": l["said"], "tidy": l["tidy"]} for l in s["lines"]],
                            "place_id": chosen if chosen in places else (s["place_id"] if s["place_id"] in places else None)}
            item["place_note"] = place_note(chosen, s, places)
        item["cost_usd"] = round(cost, 6)
        item["state"] = "waiting" if sg["passed"] else "needs-editor"
        item["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    except Exception as ex:  # the editor shows this and can try again
        item.update({"state": "failed", "error": f"{type(ex).__name__}: {ex}"[:600]})
    save(d / "item.json", item)
    return item


def place_note(chosen, s, places):
    if chosen in places and s["place_id"] not in ("none", chosen) and s["place_id"] in places:
        return (f"They chose {places[chosen]['name']} on the form, but their words name {places[s['place_id']]['name']} "
                f"(\"{s['place_words']}\"). Check with them.")
    if chosen in places:
        return f"They chose {places[chosen]['name']} on the form."
    if s["place_id"] in places:
        return f"Muse Spark suggests {places[s['place_id']]['name']}: \"{s['place_words']}\". {s['place_reason']}"
    return "No place on the map is named. Choose one with them, or leave it off the map."


if __name__ == "__main__":
    it = process(sys.argv[1])
    print(it["state"], it.get("error") or "", f"cost ${it.get('cost_usd', 0):.4f}")
    for l in (it.get("card") or {}).get("lines", []):
        print("  said:", l["said"]); print("  tidy:", l["tidy"])
    print("  place:", (it.get("card") or {}).get("place_id"), "|", it.get("place_note"))
