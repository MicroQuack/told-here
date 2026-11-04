"""Plan a short film from a story's memories and its picture library, then check the plan in code.

Usage: python engine/plan_film.py <story_dir> [--words 60-85] [--model muse-spark-1.3]

Muse Spark (Meta's paid API: real family data never goes to the contributor tier) sees every memory and every
eligible picture (the images themselves) and returns the film as beats. Code then checks every beat:
- the words are one exact stretch of that memory (after the editor's spelling corrections), in the order spoken,
  with only fillers and stumbles removed (engine/pick_lines.py rules);
- narrator memories are read aloud, written memories appear as on-screen text, never the other way round;
- the picture is in the library with rights ok, and a place photo only shows a place the story does not dispute;
- labels on screen come from the library, never from the model.
The plan is saved with the model's reasons, the checks, and a fingerprint of its inputs.
"""
import base64, hashlib, io, json, os, re, sys, time
from pathlib import Path

from openai import OpenAI

sys.path.insert(0, str(Path(__file__).parent))
from pick_lines import check_spoken, words  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def thumb_b64(path, max_side=768):
    """Small JPEG for the model to look at (sips ships with macOS; no Python imaging library needed)."""
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "t.jpg"
        subprocess.run(["sips", "-Z", str(max_side), "-s", "format", "jpeg", str(path), "--out", str(out)],
                       check=True, capture_output=True)
        return base64.b64encode(out.read_bytes()).decode()


SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["beats", "why"],
    "properties": {
        "why": {"type": "string"},
        "beats": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["memory_id", "source", "words", "picture_id", "picture_reason", "light_on_person", "place_id"],
            "properties": {
                "memory_id": {"type": "string"},
                "source": {"type": "string", "description": "exact stretch copied from that memory"},
                "words": {"type": "string", "description": "EDIT memories: a faithful clear edit of the stretch; EXACT memories: the stretch with only fillers and stumbles removed"},
                "picture_id": {"type": "string", "description": "a picture id from the list, or 'none'"},
                "picture_reason": {"type": "string"},
                "light_on_person": {"type": "boolean", "description": "true to dim the room around the person in the picture on this beat"},
                "place_id": {"type": "string", "description": "the workplace this beat is about, or 'none'"},
            }}},
    },
}


def prompt(story, pics, places, lo, hi):
    mems = "\n\n".join(
        f"MEMORY {m['id']} (by {m['by']}; {'read aloud by a narrator' if m['voice'] == 'narrator' else 'shown as on-screen text'}; "
        f"wording {m.get('wording', 'exact').upper()}):\n{m['text']}"
        for m in story["memories"] if m.get("text"))
    plist = "\n".join(f"- {p['id']} ({p['kind']}, {p['date']}): {p['shows']}" for p in pics)
    pl = "\n".join(f"- {s['place_id']}: {places[s['place_id']]['name']}, {places[s['place_id']]['address']} "
                   f"({s['status']}, source: {s['source']})" for s in story["places"])
    return f"""You plan a short documentary film (about 35-45 seconds) about {story['person']['name']}, a
Northampton shoe worker ({story['person']['job']}), made from her family's memories. The images attached are the
pictures listed below, in the same order.

Make {4}-{7} beats in a running order that tells her story: who she was to her family, then her work, ending on the
line that gives the film its point (often what was lost, or what the family never got to ask her). Each beat is one stretch from ONE memory, and one picture.

Rules, checked by code afterwards:
- "source" is copied exactly from that memory: one continuous stretch, never joined across sentences you skip.
- Wording EXACT: "words" is the same stretch with ONLY filler words (um, uh, like, yeah, so, obviously, just,
  really) and stumbled repeats removed. Add punctuation and capitals. Never add, change or reorder a word.
- Wording EDIT (spoken memories, said off the top of someone's head): "words" is a FAITHFUL EDIT of the stretch:
  clear, natural first-person sentences in the speaker's own voice and everyday vocabulary, as they would have
  said it if they had written it down. Fix grammar, order and repetition. Read each sentence back: it must make sense
  to a stranger (not "she was a big character in the living room"; put each detail where it belongs). Never add or change a fact, name, place,
  date, number, habit or feeling, and never make it grander than they said it. Keep it short and plain.
- Beats from the same memory keep that memory's order.
- Each beat reads as whole sentences: never start on "As", "And", "But", "So" or "Because".
- Narrator memories: {lo}-{hi} words in total. Written memories: at most one short stretch each, under 30 words.
- Choose the picture that truly fits the words, or "none". Say why in one sentence. The picture must not contradict
  the words: a Christmas memory never goes over a beach or summer photo. When no picture fits, choose a portrait of
  her rather than a wrong scene. A family photo of her fits
  memories of her as a person. The skiving picture fits her job. Never use a picture of a workplace the family
  disputes, and never suggest she worked somewhere the memories do not say.
- "light_on_person": true on at most one beat, where the words are about her character, and only on a picture
  where she is with other people (the light picks her out from them).
- Never use the same picture on two beats in a row. Her family photos (portrait, seafront, backyard, beach,
  laughing) all fit memories of her as a person: vary them.
- "place_id": the workplace the beat names (from the list), or "none". Do not guess.

PLACES IN THIS STORY:
{pl}

PICTURES (in attachment order):
{plist}

MEMORIES:
{mems}"""


FUNCTION = set("""a an the and or but so as of to in on at by for with from into about that this these those it its
i me my we our us you your she her hers he him his they them their was were is are be been being had has have do did
does would could should will can just really always very much more most then there here when where what who which how
too also not no never used use get got go went going come came around round some any all every one ever""".split())


def check_edit(source, edit, memory):
    """A faithful edit may reword, but every name, place and number must come from what they said, and it may add
    only a few ordinary words. Meaning is judged separately by an outside model (judge_edits)."""
    allowed = set(words(source))
    for c in memory.get("spelling", []) + memory.get("corrections", []):
        allowed |= set(words(c["said"]))
    caps = [w for i, w in enumerate(edit.replace("\u2019", "'").split()) if i and w[:1].isupper() and w.strip(".,;:!?\"'") not in ("I",)]
    for w in caps:
        if not set(words(w)) <= allowed:
            return f"name or place '{w.strip('.,;:!?')}' is not in what they said"
    for w in words(edit):
        if any(ch.isdigit() for ch in w) and w not in allowed:
            return f"number '{w}' is not in what they said"
    added = [w for w in words(edit) if w not in allowed and w not in FUNCTION]
    if len(added) > 4:
        return f"adds too many new words ({', '.join(added)}); keep to their own words"
    return None


def judge_edits(plan, story):
    """Outside judge: a different Meta model (Muse Wonder) checks each edit against the original stretch."""
    mem = {m["id"]: m for m in story["memories"]}
    client = OpenAI(base_url="https://api.meta.ai/v1", api_key=os.environ["META_API_KEY"])
    problems = []
    for n, b in enumerate(plan["beats"], 1):
        if b.get("wording") != "edit":
            continue
        r = client.chat.completions.create(model="muse-wonder-1.0", max_tokens=4000, response_format={"type": "json_object"},
            messages=[{"role": "user", "content":
                f"You check edits of people's spoken memories. ORIGINAL (spoken): {b['source']}\nEDIT: {b['words']}\n"
                "Does the EDIT add, remove or change any fact, name, place, date, number, habit or feeling compared to the "
                "ORIGINAL? Fixing grammar, order and repetition is allowed. Answer JSON only: "
                '{"faithful": true|false, "problems": ["..."]}'}])
        verdict = json.loads(r.choices[0].message.content or "{}")
        b["judge"] = verdict
        if not verdict.get("faithful"):
            problems.append(f"beat {n}: the outside judge says the edit is not faithful: " + "; ".join(verdict.get("problems", [])))
    return problems


def verify(plan, story, lib, places, lo, hi):
    mem = {m["id"]: m for m in story["memories"] if m.get("text")}
    pics = {p["id"]: p for p in lib["pictures"]}
    disputed = {s["place_id"] for s in story["places"] if s["status"] == "disputed"}
    story_places = {s["place_id"] for s in story["places"]}
    errors, pos, narr_words = [], {}, 0
    for n, b in enumerate(plan["beats"], 1):
        m = mem.get(b["memory_id"])
        if not m:
            errors.append(f"beat {n}: unknown memory {b['memory_id']}"); continue
        flat = " ".join(words(m["text"]))
        src = " ".join(words(b["source"]))
        at = flat.find(src, pos.get(m["id"], -1) + 1)
        if not src or at < 0:
            errors.append(f"beat {n}: source is not word for word in memory {m['id']}, or is out of order"); continue
        pos[m["id"]] = at
        if m.get("wording") == "edit":
            err = check_edit(b["source"], b["words"], m)
            if err:
                errors.append(f"beat {n}: {err}")
            b["wording"] = "edit"
        else:
            removed, err = check_spoken(b["source"], b["words"])
            if err:
                errors.append(f"beat {n}: {err}")
            b["removed_words"] = removed
            b["wording"] = "exact"
        first = (words(b["words"]) or [""])[0]
        if first in {"as", "and", "but", "because", "so", "then", "which", "that"}:
            errors.append(f"beat {n}: words start mid-sentence with '{first}'; start where a sentence starts")
        b["delivery"] = "voice" if m["voice"] == "narrator" else "onscreen"
        if b["delivery"] == "voice":
            narr_words += len(words(b["words"]))
        elif len(words(b["words"])) > 30:
            errors.append(f"beat {n}: on-screen text over 30 words")
        if b["picture_id"] != "none":
            p = pics.get(b["picture_id"])
            if not p:
                errors.append(f"beat {n}: picture {b['picture_id']} is not in the library")
            elif not p["rights"]["ok"]:
                errors.append(f"beat {n}: picture {p['id']} has no rights record")
            elif p.get("place_id") and p["place_id"] in disputed:
                errors.append(f"beat {n}: picture {p['id']} shows a disputed workplace")
            else:
                b["label"] = p["label"]
        if b["place_id"] != "none":
            if b["place_id"] not in story_places:
                errors.append(f"beat {n}: place {b['place_id']} is not in this story")
            elif b["place_id"] in disputed:
                errors.append(f"beat {n}: place {b['place_id']} is disputed and cannot be pinned")
    if sum(b["light_on_person"] for b in plan["beats"]) > 1:
        errors.append("light_on_person is true on more than one beat")
    for n, b in enumerate(plan["beats"], 1):
        p = pics.get(b["picture_id"])
        if b["light_on_person"] and not (p and p.get("sam_person")):
            errors.append(f"beat {n}: light_on_person needs a picture with other people in it to dim ({', '.join(i for i, q in pics.items() if q.get('sam_person'))})")
        if n > 1 and b["picture_id"] != "none" and b["picture_id"] == plan["beats"][n - 2]["picture_id"]:
            errors.append(f"beat {n}: same picture as the beat before; vary the family photos or merge the beats")
    if not (lo <= narr_words <= hi):
        errors.append(f"narrator words {narr_words}, wanted {lo}-{hi}")
    return errors


def main():
    sdir = Path(sys.argv[1])
    lo, hi = 60, 85
    model = "muse-spark-1.3"
    if "--words" in sys.argv:
        lo, hi = map(int, sys.argv[sys.argv.index("--words") + 1].split("-"))
    if "--model" in sys.argv:
        model = sys.argv[sys.argv.index("--model") + 1]
    story = json.loads((sdir / "story.json").read_text())
    lib = json.loads((sdir / "library.json").read_text())
    places = {p["id"]: p for p in json.loads((ROOT / "map/data/places.json").read_text())["places"]}
    disputed = {s["place_id"] for s in story["places"] if s["status"] == "disputed"}
    # Code decides what the model may even see: rights ok, and no photos of disputed places.
    pics = [p for p in lib["pictures"] if p["rights"]["ok"] and p.get("place_id") not in disputed]

    content = [{"type": "text", "text": prompt(story, pics, places, lo, hi)}]
    for p in pics:
        content.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + thumb_b64(ROOT / p["src"])}})
    client = OpenAI(base_url="https://api.meta.ai/v1", api_key=os.environ["META_API_KEY"])
    messages = [{"role": "user", "content": content}]
    attempts, plan = [], None
    for _ in range(3):
        t = time.time()
        r = client.chat.completions.create(
            model=model, messages=messages, max_tokens=20000,
            response_format={"type": "json_schema", "json_schema": {"name": "film_plan", "strict": True, "schema": SCHEMA}})
        text = r.choices[0].message.content or ""
        try:
            plan = json.loads(text)
        except json.JSONDecodeError:
            attempts.append({"error": "not JSON", "text": text[:300]}); continue
        errors = verify(plan, story, lib, places, lo, hi)
        if not errors:
            errors = judge_edits(plan, story)
        attempts.append({"errors": errors, "seconds": round(time.time() - t, 1),
                         "usage": r.usage.model_dump() if r.usage else None})
        if not errors:
            break
        messages += [{"role": "assistant", "content": text},
                     {"role": "user", "content": "The checker refused this plan:\n- " + "\n- ".join(errors) + "\nFix it and answer again."}]

    fp = hashlib.sha256(json.dumps([story, lib], sort_keys=True).encode()).hexdigest()[:16]
    out_dir = sdir / "plans"
    out_dir.mkdir(exist_ok=True)
    n = len(list(out_dir.glob("plan-v*.json"))) + 1
    result = {"story_id": story["id"], "version": n, "model": model, "inputs_fingerprint": fp,
              "passed": bool(attempts and attempts[-1].get("errors") == []), "attempts": attempts,
              "pictures_offered": [p["id"] for p in pics], "plan": plan}
    path = out_dir / f"plan-v{n}.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(("PASSED " if result["passed"] else "FAILED ") + str(path), json.dumps(attempts[-1])[:300])
    if plan:
        for b in plan["beats"]:
            print(f"  [{b.get('delivery','?'):8}] {b['picture_id']:22} {'LIGHT ' if b['light_on_person'] else ''}{b['words']}")
            print(f"             why: {b['picture_reason']}")
            if b.get("wording") == "edit":
                print(f"             said: {b['source'][:150]}")


if __name__ == "__main__":
    main()
