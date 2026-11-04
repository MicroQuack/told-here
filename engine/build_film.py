"""Build a HyperFrames film project from a checked film plan, then render it.

Usage: python engine/build_film.py <story_dir> <plan.json> [--voice <elevenlabs_voice_id>] [--no-render]

- Narrator beats: one ElevenLabs line each (cached by text + voice), placed with breaths.
- On-screen beats: the family member's words as large text over the dimmed picture, held long enough to read.
- Pictures: 4:5 crops prepared 10% larger than the frame so the slow push never shows an edge; the crop centres on
  the person SAM 3.1 found. "light_on_person" beats get three layers (dimmed room, SAM cut-out, full photo fading).
- Labels on screen come from the picture library. End card facts come from story.json, never from the model.
- Output: <story_dir>/builds/v<plan>-<n>/ (a HyperFrames project) and film.mp4 with its SHA-256 in build.json.
"""
import base64, hashlib, html, json, os, shutil, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILM_W, FILM_H = 1080, 1350
PREP_W, PREP_H = 1188, 1485
JOSH = "JxfH70f7jvYhi0DKD8Xs"  # "Josh - Clear British Storyteller": Steve's earlier pick for a Midlands male voice
MUSIC = Path("/Volumes/steve2/documentarys/built-on-boots/project/film/assets/audio/score/4-still-here.wav")
SAM = ROOT / "tools/sam/sam_mask.py"
PY = ROOT / ".venv/bin/python"


def sh(*args, **kw):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True, text=True, **kw)


def duration(path):
    return float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path).stdout)


def size(path):
    out = sh("ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", path).stdout
    w, h = out.strip().split(",")[:2]
    return int(w), int(h)


def tts(text, voice, cache, prev=None, nxt=None):
    key = hashlib.sha256(json.dumps([text, voice, "eleven_v4", 0.6]).encode()).hexdigest()[:16]
    path = cache / f"{key}.mp3"
    if path.exists():
        return path
    body = {"text": text, "model_id": "eleven_v4",
            "voice_settings": {"stability": 0.6, "similarity_boost": 0.85, "style": 0.0}}
    if prev: body["previous_text"] = prev
    if nxt: body["next_text"] = nxt
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128",
        data=json.dumps(body).encode(),
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    path.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    return path


def person_box(src, cache, phrase="woman"):
    """SAM 3.1 box (and mask) for the person, cached per picture."""
    out = cache / f"sam-{Path(src).stem}"
    if not Path(f"{out}.json").exists():
        sh(PY, SAM, src, phrase, out, env={**os.environ})
    found = json.loads(Path(f"{out}.json").read_text())["found"]
    return found[0] if found else None


def crop_for(src, box):
    """4:5 crop rectangle (x, y, w, h) in source pixels, centred on the box when there is one."""
    w, h = size(src)
    if w / h > FILM_W / FILM_H:
        cw, ch = int(h * FILM_W / FILM_H), h
    else:
        cw, ch = w, int(w * FILM_H / FILM_W)
    cx, cy = (w / 2, h / 2)
    if box:
        x1, y1, x2, y2 = box["box"]
        cx, cy = (x1 + x2) / 2, y1 + (y2 - y1) * 0.35  # faces sit in the upper part of a person box
    x = int(min(max(cx - cw / 2, 0), w - cw))
    y = int(min(max(cy - ch / 2, 0), h - ch))
    return x, y, cw, ch


def prepare_picture(src, out_dir, name, box, light):
    x, y, cw, ch = crop_for(src, box)
    vf = f"crop={cw}:{ch}:{x}:{y},scale={PREP_W}:{PREP_H}:flags=lanczos,unsharp=5:5:0.4"
    files = {"full": f"{name}.jpg"}
    sh("ffmpeg", "-loglevel", "error", "-y", "-i", src, "-vf", vf, "-q:v", "2", out_dir / files["full"])
    if light and box:
        files["dim"] = f"{name}-dim.jpg"
        files["lit"] = f"{name}-lit.png"
        sh("ffmpeg", "-loglevel", "error", "-y", "-i", src, "-vf",
           f"crop={cw}:{ch}:{x}:{y},scale={PREP_W}:{PREP_H}:flags=lanczos,eq=brightness=-0.12:contrast=0.92:saturation=0.6,"
           "colorchannelmixer=rr=0.6:gg=0.6:bb=0.6", "-q:v", "2", out_dir / files["dim"])
        sh("ffmpeg", "-loglevel", "error", "-y", "-i", src, "-i", box["mask_png"], "-filter_complex",
           f"[0]crop={cw}:{ch}:{x}:{y},scale={PREP_W}:{PREP_H}:flags=lanczos,unsharp=5:5:0.4,format=rgba[c];"
           f"[1]format=gray,crop={cw}:{ch}:{x}:{y},scale={PREP_W}:{PREP_H}:flags=bicubic,gblur=sigma=7[m];[c][m]alphamerge",
           out_dir / files["lit"])
    return files


def music_bed(total, out):
    """Natural ending: the last 20 s of 'Still Here' land on the end; longer films open on its quiet piano intro."""
    if total <= 20.5:
        f = f"atrim={231 - total}:231,asetpts=PTS-STARTPTS"
        graph = f"[0]{f},afade=t=in:d=0.4[m]"
    else:
        head = total - 20 + 2
        graph = (f"[0]atrim=0:{head},asetpts=PTS-STARTPTS,afade=t=in:d=0.4[a];"
                 f"[0]atrim=211:231,asetpts=PTS-STARTPTS[b];[a][b]acrossfade=d=2:c1=tri:c2=tri[m]")
    sh("ffmpeg", "-loglevel", "error", "-y", "-i", MUSIC, "-filter_complex",
       graph + f";[m]volume='if(lt(t,{total - 5:.2f}),0.34,0.34+min(1,(t-{total - 5:.2f})/1.2)*0.45)':eval=frame[o]",
       "-map", "[o]", "-ar", "48000", "-c:a", "pcm_s16le", out)


SCENE = """<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; }}
    #{id}-fade {{ position: absolute; inset: 0; }}
    #{id}-cam {{ position: absolute; inset: 0; transform-origin: 50% 32%; }}
    .{id}-layer {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; object-fit: cover; }}
    #{id}-shade {{ position: absolute; inset: 0; background: #0d0b09; opacity: 0; }}
    #{id}-label {{ position: absolute; left: 60px; right: 60px; top: 96px; text-align: center; color: #f6f1e7;
      font-family: "Lato"; font-weight: 700; font-size: 28px; text-shadow: 0 2px 10px rgba(0,0,0,.8); opacity: 0; }}
    #{id}-quote {{ position: absolute; left: 110px; right: 110px; top: 400px; text-align: center; color: #f6f1e7; opacity: 0; }}
    #{id}-quote p {{ font-family: "EB Garamond"; font-weight: 700; font-size: 60px; line-height: 1.2; text-wrap: balance; margin: 0; }}
    #{id}-quote div {{ font-family: "Lato"; font-size: 32px; margin-top: 34px; }}
  </style>
  <div id="root" data-composition-id="{id}" data-width="{W}" data-height="{H}">
    <div id="{id}-fade"><div id="{id}-cam">{layers}</div><div id="{id}-shade"></div></div>
    {label}{quote}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#{id}-fade", {{ opacity: {fade_from} }}, {{ opacity: 1, duration: {fade}, ease: "power2.inOut" }}, 0);
    tl.fromTo("#{id}-cam", {{ scale: 1.03 }}, {{ scale: 1.1, duration: {dur}, ease: "none" }}, 0);
    {extra}
    window.__timelines["{id}"] = tl;
  </script>
</template>
"""


def scene_html(sid, beat, files, dur, first, light_at):
    esc = html.escape
    layers = ""
    extra = []
    if "lit" in files:
        layers = (f'<img class="{sid}-layer" src="assets/{files["dim"]}" alt="" />'
                  f'<img class="{sid}-layer" src="assets/{files["lit"]}" alt="" />'
                  f'<img id="{sid}-full" class="{sid}-layer" src="assets/{files["full"]}" alt="" />')
        extra.append(f'tl.fromTo("#{sid}-full", {{ opacity: 1 }}, {{ opacity: 0, duration: 1.1, ease: "power2.inOut" }}, {light_at:.2f});')
    else:
        layers = f'<img class="{sid}-layer" src="assets/{files["full"]}" alt="" />'
    label = quote = ""
    if beat.get("show_label"):
        label = f'<div id="{sid}-label">{esc(beat["label"])}</div>'
        extra.append(f'tl.fromTo("#{sid}-label", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, 0.5);')
        extra.append(f'tl.to("#{sid}-label", {{ opacity: 0, duration: 0.2 }}, {dur - 0.4:.2f});')
    if beat["delivery"] == "onscreen":
        quote = (f'<div id="{sid}-quote"><p>“{esc(beat["words"])}”</p><div>{esc(beat["attribution"])}</div></div>')
        extra.append(f'tl.fromTo("#{sid}-shade", {{ opacity: 0 }}, {{ opacity: 0.58, duration: 0.6, ease: "power2.inOut" }}, 0.3);')
        extra.append(f'tl.fromTo("#{sid}-quote", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.5, ease: "power4.out" }}, 0.7);')
        extra.append(f'tl.to("#{sid}-quote", {{ opacity: 0, duration: 0.25, ease: "power2.in" }}, {dur - 0.3:.2f});')
    return SCENE.format(id=sid, W=FILM_W, H=FILM_H, layers=layers, label=label, quote=quote,
                        fade=0.35, fade_from=1 if first else 0, dur=f"{dur:.2f}", extra="\n    ".join(extra))


def edit_status(beats, mems):
    """Truthful wording for the label: approval is a recorded fact in story.json, never assumed."""
    edited = [mems[b["memory_id"]] for b in beats if b.get("wording") == "edit"]
    if not edited:
        return ""
    if all(m.get("edit_approved") for m in edited):
        whos = sorted({(m.get("approval") or {}).get("by", "") for m in edited} - {""})
        return f"edited with {' and '.join(whos)}'s approval," if whos else "edited with approval,"
    return "edited (draft, not yet approved),"


def main():
    sdir, plan_path = Path(sys.argv[1]), Path(sys.argv[2])
    voice = sys.argv[sys.argv.index("--voice") + 1] if "--voice" in sys.argv else JOSH
    story = json.loads((sdir / "story.json").read_text())
    lib = {p["id"]: p for p in json.loads((sdir / "library.json").read_text())["pictures"]}
    places = {p["id"]: p for p in json.loads((ROOT / "map/data/places.json").read_text())["places"]}
    planf = json.loads(plan_path.read_text())
    assert planf["passed"], "only a plan that passed the checks can be built"
    beats = planf["plan"]["beats"]
    mems = {m["id"]: m for m in story["memories"]}

    builds = sdir / "builds"
    n = len(list(builds.glob(f"v{planf['version']}-*"))) + 1 if builds.exists() else 1
    out = (builds / f"v{planf['version']}-{n}").resolve()
    assets = out / "assets"
    (out / "compositions").mkdir(parents=True)
    assets.mkdir()
    cache = sdir / "cache"
    cache.mkdir(exist_ok=True)

    # Voice for narrator beats, with neighbouring lines as context so the reads join up.
    voiced = [b for b in beats if b["delivery"] == "voice"]
    for i, b in enumerate(voiced):
        b["audio"] = tts(b["words"], voice, cache, voiced[i - 1]["words"] if i else None,
                         voiced[i + 1]["words"] if i + 1 < len(voiced) else None)

    # Timeline: the voice is the clock; on-screen words hold 0.5 s + 0.3 s a word + 1.2 s settle.
    t, timeline = 0.0, []
    for i, b in enumerate(beats):
        if b["delivery"] == "voice":
            d = 0.5 + duration(b["audio"]) + 0.7
            b["voice_start"] = t + 0.5
        else:
            b["attribution"] = f"{mems[b['memory_id']]['by'].capitalize()}, {mems[b['memory_id']]['via'].split(',')[0]}"
            d = 0.5 + 0.3 * len(b["words"].split()) + 1.8
        timeline.append((t, d))
        t += d
    end_start, total = t, t + 5.5

    # Pictures.
    scenes = []
    for i, (b, (start, d)) in enumerate(zip(beats, timeline)):
        p = lib[b["picture_id"]] if b["picture_id"] != "none" else lib["fam-01-portrait"]
        src = ROOT / p["src"]
        box = person_box(src, cache, p.get("sam_person", "woman")) if p["kind"] == "family" else None
        files = prepare_picture(src, assets, f"beat{i + 1}", box, b["light_on_person"])
        b["label"] = p["label"]
        b["show_label"] = p["kind"] != "family"
        if i == 0 and b["delivery"] == "voice":
            # The plan requires the AI voice to be labelled on screen while it speaks.
            who = mems[b["memory_id"]]["by"].split(" (")[0]
            b["label"] = f"{who}'s words, {edit_status(beats, mems)} read by an AI narrator"
            b["show_label"] = True
        sid = f"beat{i + 1}"
        overlap = 0.6 if i + 1 < len(beats) else 5.5
        dur = d + overlap
        light_at = 1.2 if b["delivery"] == "voice" else 0.5
        (out / "compositions" / f"{sid}.html").write_text(scene_html(sid, b, files, dur, i == 0, light_at))
        scenes.append((sid, start, dur))
        if b["delivery"] == "voice":
            shutil.copy(b["audio"], assets / f"{sid}-voice.mp3")
        if p.get("sound"):
            # The picture's own sound (a real machine of that job), faded in and out under this scene only.
            sd = d + 0.3
            sh("ffmpeg", "-loglevel", "error", "-y", "-i", ROOT / p["sound"]["src"], "-t", f"{sd:.2f}", "-af",
               f"afade=t=in:d=0.8,afade=t=out:st={sd - 0.9:.2f}:d=0.9,volume={p['sound'].get('volume', 0.5)}",
               "-ar", "48000", "-ac", "2", assets / f"{sid}-sfx.wav")
            b["sfx"] = {"start": start + 0.2, "dur": sd, "credit": p["sound"]["credit"]}

    # End card from story facts only.
    pr = story["person"]
    jobs = [places[s["place_id"]] for s in story["places"] if s["status"] != "disputed"]
    where = " and ".join(p["short"] for p in jobs)
    credits = [f"Steve's words, {edit_status(beats, mems)} read by an AI narrator."]
    if any(b["delivery"] == "onscreen" for b in beats):
        credits.append("Her daughter's words, from a message.")
    credits.append("Family photographs.")
    for b in beats:
        if b.get("sfx") and b["sfx"]["credit"] not in credits:
            credits.append(b["sfx"]["credit"])
        if b["show_label"] and b["label"] not in credits and "AI narrator" not in b["label"]:
            credits.append(b["label"])
    end = f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; }}
    #end-shade {{ position: absolute; inset: 0; background: #0d0b09; opacity: 0; }}
    #end-text {{ position: absolute; left: 100px; right: 100px; top: 430px; text-align: center; color: #f6f1e7; }}
    #end-name {{ font-family: "EB Garamond"; font-weight: 700; font-size: 84px; line-height: 1.05; opacity: 0; }}
    #end-born {{ font-family: "Lato"; font-size: 40px; margin-top: 26px; opacity: 0; }}
    #end-job {{ font-family: "Lato"; font-size: 36px; line-height: 1.35; margin-top: 40px; opacity: 0; text-wrap: balance; }}
    #end-credit {{ position: absolute; left: 90px; right: 90px; bottom: 120px; text-align: center; color: #f6f1e7;
      font-family: "Lato"; font-size: 28px; line-height: 1.4; opacity: 0; text-wrap: balance; }}
  </style>
  <div id="root" data-composition-id="endcard" data-width="{FILM_W}" data-height="{FILM_H}">
    <div id="end-shade"></div>
    <div id="end-text"><div id="end-name">{html.escape(pr['name'])}</div>
      <div id="end-born">née {html.escape(pr['maiden_name'])} · born {html.escape(pr['born'])}</div>
      <div id="end-job">A {html.escape(pr['job'])} at {html.escape(where)}</div></div>
    <div id="end-credit">{'<br />'.join(html.escape(c) for c in credits)}<br />Living Memory</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#end-shade", {{ opacity: 0 }}, {{ opacity: 0.62, duration: 0.9, ease: "power2.inOut" }}, 0);
    ["#end-name", "#end-born", "#end-job", "#end-credit"].forEach((s, i) =>
      tl.fromTo(s, {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.4, ease: "power4.out" }}, 0.5 + i * 0.3));
    window.__timelines["endcard"] = tl;
  </script>
</template>
"""
    (out / "compositions" / "endcard.html").write_text(end)

    # Captions for narrator beats: one per sentence-ish chunk, split at commas when long.
    caps, cap_js = [], []
    k = 0
    for b in beats:
        if b["delivery"] != "voice":
            continue
        dur_v = duration(b["audio"])
        parts = [b["words"]]
        if len(b["words"].split()) > 11:
            bits = [x.strip() for x in b["words"].replace(".", ".|").replace(",", ",|").split("|") if x.strip()]
            parts, cur = [], ""
            for x in bits:
                if cur and len((cur + " " + x).split()) > 11:
                    parts.append(cur); cur = x
                else:
                    cur = (cur + " " + x).strip()
            parts.append(cur)
        nw = sum(len(p.split()) for p in parts)
        s = b["voice_start"] - 0.1
        for p in parts:
            e = s + dur_v * len(p.split()) / nw + (0.1 if p == parts[-1] else 0)
            k += 1
            caps.append(f'<div id="cap-{k}" class="cap clip" data-start="{s:.2f}" data-duration="{e - s:.2f}"><span class="cap-text">{html.escape(p)}</span></div>')
            cap_js.append(f'["#cap-{k}", {s:.2f}, {e:.2f}]')
            s = e
    (out / "compositions" / "captions.html").write_text(f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; }}
    .cap {{ position: absolute; left: 0; right: 0; bottom: 190px; text-align: center; }}
    .cap-text {{ display: inline-block; max-width: 940px; text-wrap: balance; padding: 10px 22px; border-radius: 8px;
      background: rgba(0,0,0,.35); color: #f6f1e7; font-family: "Lato"; font-weight: 700; font-size: 50px; line-height: 1.25; opacity: 0; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="{FILM_W}" data-height="{FILM_H}">
    {chr(10).join(caps)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    [{", ".join(cap_js)}].forEach(([sel, s, e]) => {{
      const t = sel + " .cap-text";
      tl.fromTo(t, {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25, ease: "power2.out" }}, s);
      tl.to(t, {{ opacity: 0, duration: 0.15, ease: "power2.in" }}, e - 0.15);
      tl.set(t, {{ opacity: 0 }}, e);
    }});
    window.__timelines["captions"] = tl;
  </script>
</template>
""")

    music_bed(total, assets / "music-bed.wav")
    hosts = [f'<div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{s:.2f}" '
             f'data-duration="{d:.2f}" data-track-index="{i + 1}" data-track-kind="graphics" data-width="{FILM_W}" '
             f'data-height="{FILM_H}" style="z-index: {i + 1}"></div>' for i, (sid, s, d) in enumerate(scenes)]
    hosts.append(f'<div id="endcard" data-composition-id="endcard" data-composition-src="compositions/endcard.html" '
                 f'data-start="{end_start:.2f}" data-duration="{total - end_start:.2f}" data-track-index="20" '
                 f'data-track-kind="graphics" data-width="{FILM_W}" data-height="{FILM_H}" style="z-index: 20"></div>')
    hosts.append(f'<div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" '
                 f'data-start="0" data-duration="{end_start:.2f}" data-track-index="21" data-track-kind="captions" '
                 f'data-width="{FILM_W}" data-height="{FILM_H}" style="z-index: 21"></div>')
    audio = [f'<audio id="{sid}-voice" class="clip" src="assets/{sid}-voice.mp3" data-start="{b["voice_start"]:.2f}" '
             f'data-duration="{duration(b["audio"]):.2f}" data-track-index="30" data-volume="1"></audio>'
             for (sid, _, _), b in zip(scenes, beats) if b["delivery"] == "voice"]
    audio += [f'<audio id="{sid}-sfx" class="clip" src="assets/{sid}-sfx.wav" data-start="{b["sfx"]["start"]:.2f}" '
              f'data-duration="{b["sfx"]["dur"]:.2f}" data-track-index="32" data-volume="1"></audio>'
              for (sid, _, _), b in zip(scenes, beats) if b.get("sfx")]
    audio.append(f'<audio id="music" class="clip" src="assets/music-bed.wav" data-start="0" data-duration="{total:.2f}" '
                 f'data-track-index="31" data-volume="1"></audio>')
    (out / "index.html").write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={FILM_W}, height={FILM_H}" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: {FILM_W}px; height: {FILM_H}px; overflow: hidden; background: #14110e; }}
#root {{ position: relative; width: 100%; height: 100%; }}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.2f}" data-width="{FILM_W}" data-height="{FILM_H}">
{chr(10).join(hosts)}
{chr(10).join(audio)}
</div>
<script>window.__timelines = window.__timelines || {{}}; window.__timelines["main"] = gsap.timeline({{ paused: true }});</script>
</body>
</html>
""")
    (out / "package.json").write_text(json.dumps({"name": f"film-{story['id']}", "private": True, "type": "module"}, indent=2))
    (out / "hyperframes.json").write_text(json.dumps({"paths": {"assets": "assets"}}, indent=2))
    build = {"story_id": story["id"], "plan": str(plan_path), "plan_version": planf["version"], "voice": voice,
             "duration": round(total, 2), "beats": [{k: v for k, v in b.items() if k != "audio"} for b in beats]}
    (out / "build.json").write_text(json.dumps(build, indent=2, ensure_ascii=False, default=str))
    print("built", out, f"{total:.1f} s")

    if "--no-render" in sys.argv:
        return
    busy = subprocess.run(["pgrep", "-f", "ffmpeg |[Bb]lender|hyperframes render|hyperframes@[0-9.]* render"], capture_output=True, text=True).stdout.strip()
    if busy:
        print("another render is running; not starting:", busy); return
    sh("npx", "hyperframes", "check", cwd=out)
    raw = out / "film-raw.mp4"
    sh("npx", "hyperframes", "render", "--output", raw, cwd=out)
    final = out / "film.mp4"
    sh("ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
       "-ar", "48000", "-c:a", "aac", "-b:a", "192k", final)
    raw.unlink()
    build["film"] = str(final)
    build["sha256"] = hashlib.sha256(final.read_bytes()).hexdigest()
    (out / "build.json").write_text(json.dumps(build, indent=2, ensure_ascii=False, default=str))
    print("rendered", final, build["sha256"][:16])


if __name__ == "__main__":
    main()
