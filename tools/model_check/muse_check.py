"""Meta model checks the model: Muse Spark Open (Baseten) compares each factory model's stills with its
private reference photos and lists concrete differences.

Writes only `<building>/MUSE-CHECK.md` (Barratt's, which has no folder: `barratt-MUSE-CHECK.md`) and the
summary `MUSE-CHECK-SUMMARY.md` in out/reconstruction/. Raw answers and token use go in this folder's runs/.
Reference photos go to Baseten only; reports name them by file name and never embed them.

  .venv/bin/python tools/model_check/muse_check.py huttons      # one building
  .venv/bin/python tools/model_check/muse_check.py              # every building without a report yet
  .venv/bin/python tools/model_check/muse_check.py --force      # redo all
  .venv/bin/python tools/model_check/muse_check.py --summary    # rebuild reports and summary from saved answers
"""
import base64
import io
import json
import os
import re
import sys
import time
from pathlib import Path

from openai import OpenAI
from PIL import Image

MODEL = "meta-models/muse-spark-open-1026"
HERE = Path(__file__).resolve().parent
LM = HERE.parents[1]
RECON = LM / "out" / "reconstruction"
RUNS = HERE / "runs"
ENV = LM.parent / ".env"
MAX_SIDE = 1280
NOT_BUILDINGS = {"attempts", "frames", "landmarks", "map-test", "qc-frames", "steve-photos", "v2-work"}


def load_key():
    if os.environ.get("BASETEN_API_KEY"):
        return os.environ["BASETEN_API_KEY"]
    for line in ENV.read_text().splitlines():
        if line.startswith("BASETEN_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("BASETEN_API_KEY not found in meta/.env")


def latest_still(folder, prefix, view):
    """Highest-version `<prefix>-model-vN-<view>.png` in folder."""
    best = None
    for p in folder.glob(f"{prefix}-model-v*-{view}.png"):
        m = re.search(r"-model-v(\d+)-", p.name)
        if m and (best is None or int(m.group(1)) > best[0]):
            best = (int(m.group(1)), p)
    return best[1] if best else None


def buildings():
    """name -> dict(stills, refs, sources text, report path). Folders appear as Codex adds them."""
    out = {}
    barratt_refs = [RECON / "source-bearas-2024.jpg", RECON / "source-wright-1922-plate46.jpg"]
    out["barratt"] = dict(
        stills=[RECON / "barratt-model-v2-three-quarter.png", RECON / "barratt-model-v2-front.png"],
        refs=[p for p in barratt_refs if p.exists()],
        sources="source-bearas-2024.jpg: 2024 photo of the 1913 front on Barrack Road (modern fencing, lamppost, "
                "signage are present-day). source-wright-1922-plate46.jpg: 1922 drawing of the factory "
                "(front plus former rear works). Historic England: three storeys, nine bays, central porch, "
                "circular clock, arched ground-floor openings, parapet lettering.",
        report=RECON / "barratt-MUSE-CHECK.md")
    for d in sorted(p for p in RECON.iterdir() if p.is_dir()):
        if d.name in NOT_BUILDINGS:
            continue
        ref_dir = d / "reference"
        if not ref_dir.is_dir():
            continue
        prefix = d.name
        tq, fr = latest_still(d, prefix, "three-quarter"), latest_still(d, prefix, "front")
        if not (tq and fr) or not (d / "NOTES.md").exists():  # NOTES.md is written last: model finished
            continue
        refs = sorted(p for p in ref_dir.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
        src = ref_dir / "SOURCES.md"
        out[d.name] = dict(stills=[tq, fr], refs=refs, sources=src.read_text()[:3000] if src.exists() else "",
                           report=d / "MUSE-CHECK.md")
    return out


# Claude looked at the stills and photos itself (30 Oct, models as they were then) to test Muse's "sure" points.
# Kept here so a rerun keeps them; delete a note once that building's model changes.
SPOT_CHECKS = {
    "barratt": "Muse is wrong on its top two points: the photo has four gables and no middle gable, and the clock sits "
               "between the two inner gables, as the model has it. Point 4 is right: the far-right ground-floor arch "
               "is an open carriage arch in the photo. The right oculus only looks bigger because it is nearer the camera.",
    "hawkins": "Muse saw the right problem but the wrong fix: in the photo the corner block and both wings are all four "
               "storeys. The model's corner is only three, so raise the corner, do not cut the wings. Its points on "
               "arched window heads and yellow-brick bands are right.",
    "crockett-jones": "Mostly right: the brick is brighter orange-red, windows are taller with white frames, and the "
                      "middle gable is taller and more ornate in the photo. The 'flat roof' point is less sure: the "
                      "street range roof is hidden behind its eaves in the photo.",
    "manfield": "Right: the photo's main block has a plain eaves line with no front gables, pale stone bands, a stone "
                "doorway and dark slate. Muse says the Burlington Complex photo is a different building; the sources "
                "file says it is Manfield's. Check that one by eye.",
    "true-form": "Muse says the Sears House photo is not this building. Sears House is True-Form's office range, which "
                 "the model has as its office still, so treat that photo as valid and the 'no fix' verdict as too cautious.",
}

SPOT_SHORT = {
    "barratt": "fix-first is WRONG (model's gables and clock match the photo). Do the far-right carriage arch instead.",
    "hawkins": "fix is backwards: raise the corner to four storeys, keep the wings.",
    "crockett-jones": "agree on brick, windows, gable; roof point less sure.",
    "manfield": "agree; check whether the Burlington photo is Manfield's.",
    "true-form": "Sears House photo does show True-Form (office range); verdict too cautious.",
}

def data_url(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


PROMPT = """You are checking a 3D architectural model of a Northampton shoe factory against reference photos.
Building: {name}

Images, in order:
{listing}

What the project knows about the reference photos (some may NOT show this building; say so if so):
{sources}

Compare the MODEL stills with the REFERENCE photos. List concrete, visible differences only. Look for:
missing or extra gables, bays, storeys, chimneys, a water tower; wrong roof shape or pitch; wrong window
rhythm, count or shape; wrong materials or colours (brick, render, stone, slate); and anything modern or out of
period on the model (the map shows these buildings as they were, roughly 1900 to 1970).
Ignore the plain studio plinth, background, lighting and the text panels on the stills. Do not invent details you cannot see in a photo.
A part of the model that no photo shows (a rear block, a far side) is NOT a difference: only report what a photo actually contradicts.
For each difference say where it is (which side, which part, left/right/centre) and how sure you are.

Think briefly, then answer with one JSON object only (no other text), in this shape:
{{
  "reference_photos": [{{"file": "...", "shows_this_building": true, "side_shown": "e.g. main street front, from the south-east",
                        "useful_for": "what it shows clearly"}}],
  "best_front": {{"photo": "file name", "side": "which side of the building the photos show best", "why": "..."}},
  "overall_match": "1-10, how well the model matches the photos",
  "differences": [{{"what": "short description", "category": "gables|bays|storeys|chimney|water tower|roof|windows|materials|colour|modern|other",
                   "where": "...", "model_shows": "...", "photo_shows": "...", "photo": "file name",
                   "confidence": "high|medium|low", "fix": "one plain instruction for the modeller"}}],
  "matches_well": ["things the model gets right"],
  "fix_first": "the single most important fix, one sentence"
}}
"""


def check(client, name, b):
    content, listing = [], []
    for i, p in enumerate(b["stills"] + b["refs"], 1):
        kind = "MODEL still" if p in b["stills"] else "REFERENCE photo"
        listing.append(f"{i}. {kind}: {p.name}")
    content.append({"type": "text", "text": PROMPT.format(name=name, listing="\n".join(listing),
                                                         sources=b["sources"] or "(no notes)")})
    for i, p in enumerate(b["stills"] + b["refs"], 1):
        content.append({"type": "text", "text": f"Image {i}: {p.name}"})
        content.append({"type": "image_url", "image_url": {"url": data_url(p)}})
    t0 = time.time()
    last = None
    for attempt in range(3):
        try:
            r = client.chat.completions.create(
                model=MODEL, messages=[{"role": "user", "content": content}],
                max_tokens=16000, temperature=0.2)
            # No response_format: with json_object and several images it came back empty or off-task (30 Oct).
            text = r.choices[0].message.content or ""
            data = json.loads(text[text.find("{"):text.rfind("}") + 1])
            break
        except json.JSONDecodeError as e:
            last = f"{e}; finish={r.choices[0].finish_reason}; usage={r.usage}"
    else:
        raise RuntimeError(f"{name}: no valid JSON after 3 tries: {last}")
    usage = r.usage.model_dump() if r.usage else {}
    RUNS.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    (RUNS / f"{name}-{stamp}.json").write_text(json.dumps(
        {"building": name, "model": MODEL, "seconds": round(time.time() - t0, 1), "usage": usage,
         "images": [p.name for p in b["stills"] + b["refs"]], "answer": data}, indent=2))
    with open(RUNS / "usage.log", "a") as f:
        f.write(f"{stamp}\t{name}\t{usage.get('prompt_tokens')}\t{usage.get('completion_tokens')}\n")
    return data, usage


def as_list(x):
    return x if isinstance(x, list) else []


def report(name, b, data):
    order = {"high": 0, "medium": 1, "low": 2}
    diffs = sorted(as_list(data.get("differences")), key=lambda d: order.get(str(d.get("confidence")).lower(), 3))
    bf = data.get("best_front") or {}
    lines = [f"# Muse check: {name}", "",
             f"Muse Spark Open (Meta, open weights, on Baseten) compared the model stills with the private "
             f"reference photos on {time.strftime('%d %b %Y')}. Its answer, tidied into a table. It can be wrong: "
             f"check each point against the photo before changing the model.", "",
             f"- **Fix first:** {data.get('fix_first', '-')}",
             f"- **Best front in the photos:** {bf.get('side', '-')} ({bf.get('photo', '-')}). {bf.get('why', '')}",
             f"- **Overall match:** {data.get('overall_match', '-')} out of 10",
             f"- **Model stills:** {', '.join(p.name for p in b['stills'])}",
             f"- **Reference photos (private, not reproduced):** {', '.join(p.name for p in b['refs']) or 'none'}", "",
             "## What the photos show", "",
             "| Photo | Shows this building? | Side | Useful for |", "|---|---|---|---|"]
    for r in as_list(data.get("reference_photos")):
        lines.append(f"| {r.get('file', '')} | {'yes' if r.get('shows_this_building') else 'no'} | "
                     f"{r.get('side_shown', '')} | {r.get('useful_for', '')} |")
    lines += ["", "## Differences (surest first)", "",
              "| # | Sure? | Type | What | Where | Model | Photo | Fix |", "|---|---|---|---|---|---|---|---|"]
    for i, d in enumerate(diffs, 1):
        cell = lambda k: str(d.get(k, "")).replace("|", "/").replace("\n", " ")
        lines.append(f"| {i} | {cell('confidence')} | {cell('category')} | {cell('what')} | {cell('where')} | "
                     f"{cell('model_shows')} | {cell('photo_shows')} ({cell('photo')}) | {cell('fix')} |")
    if name in SPOT_CHECKS:
        lines += ["", "## Claude's spot check", "", SPOT_CHECKS[name]]
    good = as_list(data.get("matches_well"))
    if good:
        lines += ["", "## What it gets right", ""] + [f"- {g}" for g in good]
    lines += ["", "Rerun: `.venv/bin/python tools/model_check/muse_check.py " + name + " --force` from `living-memory/`.", ""]
    b["report"].write_text("\n".join(lines))


def summary():
    rows = []
    for name, b in buildings().items():
        runs = sorted(RUNS.glob(f"{name}-2*.json"))
        if not runs:
            rows.append(f"| {name} | not checked yet | | | | |")
            continue
        data = json.loads(runs[-1].read_text())["answer"]
        diffs = as_list(data.get("differences"))
        high = sum(1 for d in diffs if str(d.get("confidence")).lower() == "high")
        bf = data.get("best_front") or {}
        no_show = [r.get("file") for r in as_list(data.get("reference_photos")) if r.get("shows_this_building") is False]
        note = f"Muse: photo does not show it: {', '.join(no_show)}. " if no_show else ""
        if name in SPOT_SHORT:
            note += "**Claude:** " + SPOT_SHORT[name]
        cell = lambda s: str(s).replace("|", "/").replace("\n", " ")
        report_link = b["report"].relative_to(RECON)
        rows.append(f"| [{name}]({report_link}) | {cell(data.get('fix_first', '-'))} | {cell(bf.get('side', '-'))} | "
                    f"{data.get('overall_match', '-')} | {len(diffs)} ({high} sure) | {cell(note)} |")
    text = ["# Muse check summary", "",
            "Muse Spark Open (Meta's open-weights model, run on Baseten with the hackathon credit) looked at each "
            "factory model's stills next to its private reference photos and listed the differences. "
            "Each building's report has the full list. Treat it as a second pair of eyes, not the truth.", "",
            "| Building | Fix first (Muse) | Best front in the photos | Match /10 | Differences | Note |",
            "|---|---|---|---|---|---|"] + rows + ["",
            "Rerun all: `.venv/bin/python tools/model_check/muse_check.py --force` from `living-memory/`. "
            "New Codex folders are picked up automatically when they have a `reference/` folder and front and "
            "three-quarter stills.", ""]
    (RECON / "MUSE-CHECK-SUMMARY.md").write_text("\n".join(text))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    if "--summary" in sys.argv:  # rebuild reports and summary from saved answers, no API calls
        for name, b in buildings().items():
            runs = sorted(RUNS.glob(f"{name}-2*.json"))
            if runs:
                report(name, b, json.loads(runs[-1].read_text())["answer"])
        summary()
        return
    all_b = buildings()
    names = args or [n for n, b in all_b.items() if force or not b["report"].exists()]
    client = OpenAI(base_url="https://inference.baseten.co/v1", api_key=load_key())
    for name in names:
        b = all_b.get(name)
        if not b:
            print(f"{name}: no folder with reference/ and stills; skipped")
            continue
        if not b["refs"]:
            print(f"{name}: no reference photos; skipped")
            continue
        print(f"{name}: {len(b['stills'])} stills + {len(b['refs'])} photos ...", flush=True)
        try:
            data, usage = check(client, name, b)
        except Exception as e:  # keep going; the error is printed without the key
            print(f"{name}: FAILED {type(e).__name__}: {e}")
            continue
        report(name, b, data)
        print(f"{name}: done, tokens in {usage.get('prompt_tokens')} out {usage.get('completion_tokens')}")
    summary()


if __name__ == "__main__":
    main()
