"""Editor page for Living Memory: the editor sees every memory as it was sent and as the engine tidied it, checks
each beat of the film plan (their words, the edit, the picture and the model's reason), fixes or approves, and makes
the film. Everything is recorded in the story's story.json with who, when and what changed.

Usage: .venv/bin/python editor/server.py [--port 8771]   then open http://127.0.0.1:8771/

Local only (127.0.0.1). Story data stays in private/stories. Rules kept in code:
- An approval is tied to the exact words approved; change a word and the approval is void.
- A rewrite must pass the engine's own checks (names, places and numbers from what they said; exact memories keep
  their own words). The person who approves is recorded; the model is never the approver.
- Fixing a transcript correction changes the memory text, carries the fix into the plan's beats, voids approvals of
  that memory, and is logged with the old and new text.
- A film is made only from a plan that passes the checks, and only when no other render is running.
- Sharing a film makes one private link per person whose words are in it. Their "yes" is tied to the film's
  SHA-256: if the file changes, the yes no longer counts. A film goes on the map only when everyone in it said yes
  to that exact file and their words were approved before the film was made. Anyone in the film can take it off the
  map from their link at any time, with no questions.
- Memories people share from the map or by WhatsApp arrive in the inbox (editor/inbox.py), go through Meta's models
  (engine/memory_intake.py), and follow the same rules: the editor's approval and the person's yes are tied to the
  exact card, and nothing reaches the map without both.
"""
import datetime, hashlib, json, os, re, secrets, shutil, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
STORIES = ROOT / "private" / "stories"
PUBLISHED = ROOT / "map" / "data" / "published.json"  # what the map shows; written only by publish and unpublish
FILMS = ROOT / "map" / "films"
sys.path.insert(0, str(ROOT / "engine"))
from plan_film import verify  # noqa: E402
import inbox  # noqa: E402
import ask_map  # noqa: E402

ASK_PER_HOUR = 60  # "Ask the map": each answer is a paid Muse Spark Open call (about 1 US cent)
asked = []  # times of recent questions
CORS_PATHS = ("/api/memory", "/api/ask")  # the map pages (8790/8791) may call these

LOCK = inbox.LOCK  # one lock for both kinds of release: they write the same published.json
# The map pages on this Mac (static servers on 8790 and 8791) may send a shared memory here.
SHARE_ORIGINS = {f"http://{h}:{p}" for h in ("127.0.0.1", "localhost") for p in (8790, 8791)}


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def load(p):
    return json.loads(Path(p).read_text())


def save(p, data):
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    tmp.replace(p)


def story_dir(sid):
    if not re.fullmatch(r"[a-z0-9-]+", sid or ""):
        raise ValueError("bad story id")
    d = STORIES / sid
    if not (d / "story.json").exists():
        raise ValueError("no such story")
    return d


def latest_plan(sdir):
    plans = []
    for p in (sdir / "plans").glob("plan-v*.json"):
        m = re.fullmatch(r"plan-v(\d+)\.json", p.name)
        if m:
            plans.append((int(m.group(1)), p))
    passed = [(n, p) for n, p in plans if load(p).get("passed")]
    return max(passed)[1] if passed else None


def editor_state(story):
    return story.setdefault("editor", {"plan": None, "beats": {}})


def current_beats(story, plan_path):
    """The plan's beats with the editor's changes applied (rewrites and carried-over transcript fixes)."""
    plan = load(plan_path)["plan"]
    ed = editor_state(story)
    changes = ed["beats"] if ed.get("plan") == plan_path.name else {}
    beats = []
    for i, b in enumerate(plan["beats"]):
        b = dict(b)
        c = changes.get(str(i), {})
        if "source" in c:
            b["source"] = c["source"]
        if "place_id" in c:
            b["place_id"] = c["place_id"]
        if "words" in c:
            b["words"] = c["words"]
            b["rewritten_by"] = c.get("by")
        b["changes"] = c.get("log", [])
        beats.append(b)
    return beats


def library(sdir):
    return load(sdir / "library.json")


def places():
    return {p["id"]: p for p in load(ROOT / "map/data/places.json")["places"]}


def check(story, sdir, beats):
    plan = {"beats": [{k: v for k, v in b.items() if k not in ("changes", "rewritten_by")} for b in beats]}
    lo, hi = 0, 10_000  # word count is the planner's target, not a reason to refuse a person's own edit
    return verify(plan, story, library(sdir), places(), lo, hi), plan


def approval_valid(m, beats):
    a = m.get("approval") or {}
    mine = [b["words"] for b in beats if b["memory_id"] == m["id"]]
    return a.get("status") == "approved" and a.get("words") == mine and bool(mine)


def sync_edit_approved(story, beats):
    for m in story["memories"]:
        m["edit_approved"] = approval_valid(m, beats)


def log(story, entry):
    story.setdefault("history", []).append({"at": now(), **entry})


def snapshot(sid, base=""):
    sdir = story_dir(sid)
    story = load(sdir / "story.json")
    lib = {p["id"]: p for p in library(sdir)["pictures"]}
    pp = latest_plan(sdir)
    beats = current_beats(story, pp) if pp else []
    errors, _ = check(story, sdir, beats) if beats else ([], None)
    pl = places()
    out_beats = []
    for i, b in enumerate(beats):
        p = lib.get(b["picture_id"])
        out_beats.append({**b, "index": i, "picture": p and {"id": p["id"], "url": f"/pic/{sid}/{p['id']}",
                          "label": p["label"], "shows": p.get("shows"), "kind": p["kind"]}})
    mems = []
    for m in story["memories"]:
        mems.append({**m, "approval_valid": approval_valid(m, beats),
                     "beats": [b["index"] for b in out_beats if b["memory_id"] == m["id"]]})
    builds = []
    for bd in sorted((sdir / "builds").glob("*/build.json")) if (sdir / "builds").exists() else []:
        b = load(bd)
        builds.append({"name": bd.parent.name, "plan": Path(b.get("plan", "")).name, "duration": b.get("duration"),
                       "film": (bd.parent / "film.mp4").exists(), "sha256": (b.get("sha256") or "")[:16]})
    job = load(sdir / "editor-job.json") if (sdir / "editor-job.json").exists() else None
    releases = [release_view(sid, story, sdir, r, base) for r in story.get("releases") or []]
    return {"story": {k: v for k, v in story.items() if k not in ("memories", "editor", "releases")},
            "releases": releases, "all_places": [{"id": k, "name": v.get("short") or v["name"]} for k, v in pl.items()],
            "places": [{**s, "place": pl.get(s["place_id"], {}).get("short")} for s in story["places"]],
            "memories": mems, "plan": pp and pp.name, "beats": out_beats, "errors": errors,
            "builds": builds, "job": job}


def set_beat(story, plan_name, i, **fields):
    ed = editor_state(story)
    if ed.get("plan") != plan_name:
        ed["plan"], ed["beats"] = plan_name, {}
    c = ed["beats"].setdefault(str(i), {})
    c.update({k: v for k, v in fields.items() if k != "log"})
    if fields.get("log"):
        c.setdefault("log", []).append({"at": now(), **fields["log"]})


def act(sid, body):
    sdir = story_dir(sid)
    with LOCK:
        story = load(sdir / "story.json")
        pp = latest_plan(sdir)
        if not pp:
            return {"ok": False, "error": "no plan has passed the checks yet"}
        beats = current_beats(story, pp)
        mem = {m["id"]: m for m in story["memories"]}
        a, who = body.get("action"), (body.get("by") or "").strip()
        if a in ("approve", "rewrite", "fix_correction", "consent", "move_place") and not who:
            return {"ok": False, "error": "say who is doing this (the 'You are' box)"}

        if a == "rewrite":
            i, new = int(body["beat"]), " ".join((body.get("words") or "").split())
            old = beats[i]["words"]
            trial = [dict(b) for b in beats]
            trial[i]["words"] = new
            errors, _ = check(story, sdir, trial)
            mine = [e for e in errors if e.startswith(f"beat {i + 1}:")]
            if mine:
                return {"ok": False, "error": "; ".join(e.split(": ", 1)[1] for e in mine)}
            set_beat(story, pp.name, i, words=new, by=who, log={"by": who, "field": "words", "old": old, "new": new})
            log(story, {"by": who, "what": f"rewrote beat {i + 1}", "old": old, "new": new})

        elif a == "approve":
            m = mem[body["memory"]]
            mine = [b["words"] for b in beats if b["memory_id"] == m["id"]]
            m["approval"] = {"status": "approved", "by": who, "at": now(), "plan": pp.name, "words": mine,
                             "how": (body.get("how") or "").strip() or None}
            log(story, {"by": who, "what": f"approved the words of {m['id']}", "words": mine, "how": m["approval"]["how"]})

        elif a == "unapprove":
            m = mem[body["memory"]]
            m["approval"] = None
            log(story, {"by": who or "editor", "what": f"withdrew approval of {m['id']}"})

        elif a == "fix_correction":
            m, k = mem[body["memory"]], int(body["correction"])
            c = m["corrections"][k]
            old, new = c["said"], (body.get("said") or "").strip()
            if not new or new == old:
                return {"ok": False, "error": "type the corrected words"}
            if old not in m["text"]:
                return {"ok": False, "error": f"'{old}' is not in the tidied text; edit it by hand"}
            before = m["text"]
            m["text"] = before.replace(old, new, 1)
            c.update({"said": new, "kind": (body.get("kind") or c.get("kind") or "").strip(),
                      "fixed": {"by": who, "at": now(), "was": old}})
            for i, b in enumerate(beats):
                if b["memory_id"] == m["id"] and (old in b["source"] or old in b["words"]):
                    set_beat(story, pp.name, i, source=b["source"].replace(old, new), words=b["words"].replace(old, new),
                             by=who, log={"by": who, "field": "transcript fix", "old": old, "new": new})
            if m.get("approval"):
                m["approval"] = None
            log(story, {"by": who, "what": f"fixed a transcript correction in {m['id']}", "old": old, "new": new,
                        "text_before": before, "text_after": m["text"]})

        elif a == "move_place":
            # A corrected place (e.g. Hutton's was on Baring Road, not Barrack Road): the story, the plan's beats, the
            # next film's end card and its map pin all follow. Films made before keep the old place.
            old, new = body.get("from"), body.get("to")
            why = " ".join((body.get("why") or "").split())
            pl = places()
            entry = next((s for s in story["places"] if s["place_id"] == old), None)
            if not entry:
                return {"ok": False, "error": "that place is not in this story"}
            if entry["status"] == "disputed":
                return {"ok": False, "error": "a disputed place cannot be moved; settle it first"}
            if new not in pl or new == old:
                return {"ok": False, "error": "choose the corrected place"}
            if any(s["place_id"] == new for s in story["places"]):
                return {"ok": False, "error": "that place is already in this story"}
            if not why:
                return {"ok": False, "error": "say why the place is being corrected"}
            entry["place_id"] = new
            entry.setdefault("moves", []).append({"by": who, "at": now(), "from": old, "to": new, "why": why})
            for i, b in enumerate(beats):
                if b.get("place_id") == old:
                    set_beat(story, pp.name, i, place_id=new, by=who,
                             log={"by": who, "field": "place", "old": old, "new": new})
            log(story, {"by": who, "what": f"moved a place: {old} -> {new}", "old": old, "new": new, "why": why})

        elif a == "consent":
            m = mem[body["memory"]]
            field, value = body["field"], (body.get("value") or "").strip()
            if field not in ("film_private", "public") or not value:
                return {"ok": False, "error": "say what they agreed to"}
            old = m.setdefault("consent", {}).get(field)
            m["consent"][field] = value
            log(story, {"by": who, "what": f"recorded consent ({field}) for {m['id']}", "old": old, "new": value})
        else:
            return {"ok": False, "error": "unknown action"}

        beats = current_beats(story, pp)
        sync_edit_approved(story, beats)
        save(sdir / "story.json", story)
    return {"ok": True}


# ---------- Sharing, approval of the exact film, the map ----------

def sha256_file(f):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_info(sdir, name):
    if not re.fullmatch(r"v[0-9a-z]+-\d+", name or ""):
        raise ValueError("bad film name")
    bd = sdir / "builds" / name
    if not (bd / "build.json").exists():
        raise ValueError("no such film")
    return bd, load(bd / "build.json")


def approvals_at_make(build):
    """Memory ids whose words were approved before this film was made (recorded by make_film in the plan)."""
    plan = ROOT / build.get("plan", "")
    if not build.get("plan") or not plan.exists():
        return {}
    return (load(plan).get("editor") or {}).get("approvals") or {}


def last_answer(person):
    return (person.get("answers") or [None])[-1]


def said_yes(person, sha):
    a = last_answer(person)
    return bool(a) and a["answer"] == "yes" and a["sha256"] == sha


def published():
    return load(PUBLISHED) if PUBLISHED.exists() else {"stories": []}


def release_checks(story, sdir, rel):
    """Everything that must be true before this film goes on the map. Returns a list of (ok, text)."""
    bd, build = build_info(sdir, rel["build"])
    f = bd / "film.mp4"
    mem = {m["id"]: m for m in story["memories"]}
    in_film = sorted({b["memory_id"] for b in build["beats"]})
    approved = approvals_at_make(build)
    pl = places()
    disputed = {s["place_id"] for s in story["places"] if s["status"] == "disputed"}
    out = [(f.exists() and sha256_file(f) == rel["sha256"], "The film file is exactly the one that was shared")]
    for person in rel["people"]:
        a = last_answer(person)
        if said_yes(person, rel["sha256"]):
            out.append((True, f"{person['name']} said yes to this film"))
        elif a and a["answer"] == "change":
            out.append((False, f"{person['name']} asked for a change: {a.get('note') or '(no note)'}"))
        elif a and a["answer"] == "remove":
            out.append((False, f"{person['name']} does not want this film on the map"))
        else:
            out.append((False, f"{person['name']} has not answered yet"))
    for mid in in_film:
        who = mem.get(mid, {}).get("by", mid)
        out.append((mid in approved, f"{who}'s words were approved before the film was made"
                    + ("" if mid in approved else " (approve the words, then make the film again)")))
    chosen = rel.get("places") or []
    out.append((bool(chosen) and all(p in pl and p not in disputed for p in chosen),
                "At least one place is chosen, and none is disputed"))
    return out


def release_view(sid, story, sdir, rel, base):
    checks = release_checks(story, sdir, rel)
    pub = rel.get("published") and not rel.get("removed")
    return {**{k: v for k, v in rel.items() if k != "people"},
            "people": [{"name": p["name"], "memories": p["memories"], "link": f"{base}/p/{p['token']}",
                        "answer": last_answer(p), "yes": said_yes(p, rel["sha256"])} for p in rel["people"]],
            "checks": [{"ok": ok, "text": t} for ok, t in checks], "ready": all(ok for ok, _ in checks),
            "on_map": bool(pub)}


def share(story, sdir, name, who):
    bd, build = build_info(sdir, name)
    f = bd / "film.mp4"
    if not f.exists():
        return {"ok": False, "error": "this film was not rendered"}
    sha = sha256_file(f)
    if build.get("sha256") and build["sha256"] != sha:
        return {"ok": False, "error": "the film file changed after it was made; make it again"}
    mem = {m["id"]: m for m in story["memories"]}
    people = {}
    for b in build["beats"]:
        by = mem.get(b["memory_id"], {}).get("by", b["memory_id"])
        if b["memory_id"] not in people.setdefault(by, []):
            people[by].append(b["memory_id"])
    rels = story.setdefault("releases", [])
    default_places = [s["place_id"] for s in story["places"] if s["status"] != "disputed"]
    rel = {"id": f"share-{len(rels) + 1}", "build": name, "sha256": sha, "created": now(), "by": who,
           "places": default_places,
           "people": [{"name": n, "memories": ids, "token": secrets.token_urlsafe(16), "answers": []}
                      for n, ids in people.items()]}
    rels.append(rel)
    log(story, {"by": who, "what": f"shared film {name} for approval ({rel['id']})", "sha256": sha,
                "people": list(people)})
    return {"ok": True, "release": rel["id"]}


def find_release(story, rid):
    for r in story.get("releases") or []:
        if r["id"] == rid:
            return r
    raise ValueError("no such share")


def publish(story, sdir, sid, rel, who, summary):
    checks = release_checks(story, sdir, rel)
    bad = [t for ok, t in checks if not ok]
    if bad:
        return {"ok": False, "error": "not ready for the map: " + "; ".join(bad)}
    FILMS.mkdir(parents=True, exist_ok=True)
    fname = f"{sid}-{rel['sha256'][:16]}.mp4"
    shutil.copyfile(sdir / "builds" / rel["build"] / "film.mp4", FILMS / fname)
    if sha256_file(FILMS / fname) != rel["sha256"]:
        (FILMS / fname).unlink()
        return {"ok": False, "error": "the copy for the map did not match the approved film"}
    pub = published()
    old = [e for e in pub["stories"] if e["story_id"] == sid]
    pub["stories"] = [e for e in pub["stories"] if e["story_id"] != sid]
    for e in old:  # one film per story on the map: the new one replaces the old
        if e["film"] != f"films/{fname}":
            (FILMS / Path(e["film"]).name).unlink(missing_ok=True)
        for r in story.get("releases") or []:
            if r["id"] == e.get("release") and r is not rel and r.get("published") and not r.get("removed"):
                r["removed"] = {"by": who, "at": now(), "via": f"replaced by {rel['id']}"}
    p = story.get("person") or {}
    names = [x["name"] for x in rel["people"]]
    pub["stories"].append({
        "story_id": sid, "release": rel["id"], "place_ids": rel["places"],
        "title": p.get("name", sid) + (f", née {p['maiden_name']}" if p.get("maiden_name") else "")
                 + (f", born {p['born'][-4:]}" if p.get("born") else ""),
        "summary": summary or None, "film": f"films/{fname}", "sha256": rel["sha256"],
        "film_label": f"Approved for the map by {', '.join(names)}.", "published_at": now()})
    pub["updated"] = now()
    PUBLISHED.parent.mkdir(parents=True, exist_ok=True)
    save(PUBLISHED, pub)
    rel.pop("removed", None)
    rel["published"] = {"by": who, "at": now(), "places": rel["places"], "file": f"films/{fname}"}
    log(story, {"by": who, "what": f"put film {rel['build']} on the map ({rel['id']})", "places": rel["places"],
                "sha256": rel["sha256"]})
    return {"ok": True}


def unpublish(story, sid, rel, who, via):
    pub = published()
    gone = [e for e in pub["stories"] if e["story_id"] == sid and e.get("release") == rel["id"]]
    pub["stories"] = [e for e in pub["stories"] if e not in gone]
    for e in gone:
        (FILMS / Path(e["film"]).name).unlink(missing_ok=True)
    if gone:
        pub["updated"] = now()
        save(PUBLISHED, pub)
    rel["removed"] = {"by": who, "at": now(), "via": via}
    log(story, {"by": who, "what": f"took film {rel['build']} off the map ({rel['id']})", "via": via})
    return bool(gone)


def release_act(sid, body, base):
    sdir = story_dir(sid)
    a, who = body.get("action"), (body.get("by") or "").strip()
    if not who:
        return {"ok": False, "error": "say who is doing this (the 'You are' box)"}
    with LOCK:
        story = load(sdir / "story.json")
        if a == "share":
            r = share(story, sdir, body.get("build"), who)
        else:
            rel = find_release(story, body.get("release"))
            if a == "places":
                pl = places()
                chosen = [p for p in body.get("places") or [] if p in pl]
                rel["places"] = chosen
                log(story, {"by": who, "what": f"chose map places for {rel['id']}", "places": chosen})
                r = {"ok": True}
            elif a == "publish":
                r = publish(story, sdir, sid, rel, who, (body.get("summary") or "").strip())
            elif a == "unpublish":
                unpublish(story, sid, rel, who, "editor page")
                r = {"ok": True}
            else:
                return {"ok": False, "error": "unknown action"}
        if r.get("ok"):
            save(sdir / "story.json", story)
    return r


def by_token(token):
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,64}", token or ""):
        raise ValueError("bad link")
    for d in STORIES.iterdir():
        if not (d / "story.json").exists():
            continue
        story = load(d / "story.json")
        for rel in story.get("releases") or []:
            for person in rel["people"]:
                if secrets.compare_digest(person["token"], token):
                    return d.name, d, story, rel, person
    raise ValueError("this link is not valid")


def preview(token):
    sid, sdir, story, rel, person = by_token(token)
    bd, build = build_info(sdir, rel["build"])
    pl = places()
    p = story.get("person") or {}
    mine = [{"said": b["source"], "film": b["words"],
             "how": "read by an AI narrator" if b.get("delivery") == "voice" else "shown as words on screen"}
            for b in build["beats"] if b["memory_id"] in person["memories"]]
    sent = [m.get("raw") or m.get("text") for m in story["memories"] if m["id"] in person["memories"]]
    others = sorted({x["name"] for x in rel["people"]} - {person["name"]})
    a = last_answer(person)
    return {"name": person["name"], "about": p.get("name", sid), "duration": build.get("duration"),
            "film": f"/pfilm/{token}", "mine": mine, "sent": sent, "others": others,
            "places": [pl[x].get("short") or pl[x]["name"] for x in rel.get("places") or [] if x in pl],
            "answer": a and {**a, "counts": a["sha256"] == rel["sha256"]},
            "on_map": bool(rel.get("published") and not rel.get("removed"))}


def preview_answer(token, body):
    with LOCK:
        sid, sdir, story, rel, person = by_token(token)
        ans, note = body.get("answer"), " ".join((body.get("note") or "").split())[:2000]
        if ans not in ("yes", "change", "remove"):
            return {"ok": False, "error": "unknown answer"}
        if ans == "change" and not note:
            return {"ok": False, "error": "Please say what you would like changed."}
        f = sdir / "builds" / rel["build"] / "film.mp4"
        if ans == "yes" and (not f.exists() or sha256_file(f) != rel["sha256"]):
            return {"ok": False, "error": "This film has changed since the link was made. Please ask for a new link."}
        person.setdefault("answers", []).append({"answer": ans, "note": note or None, "at": now(),
                                                 "sha256": rel["sha256"]})
        who = f"{person['name']} (own link)"
        log(story, {"by": who, "what": f"answered '{ans}' on {rel['id']} (film {rel['build']})", "note": note or None,
                    "sha256": rel["sha256"]})
        if ans == "yes":
            for mid in person["memories"]:
                m = next((m for m in story["memories"] if m["id"] == mid), None)
                if m is not None:
                    old = m.setdefault("consent", {}).get("public")
                    m["consent"]["public"] = f"yes, this film only ({rel['build']}, {rel['sha256'][:12]}), own link {now()[:10]}"
                    log(story, {"by": who, "what": f"recorded consent (public) for {mid}", "old": old,
                                "new": m["consent"]["public"]})
        removed = False
        if ans in ("change", "remove") and rel.get("published") and not rel.get("removed"):
            removed = unpublish(story, sid, rel, who, "their own link")
        save(sdir / "story.json", story)
    return {"ok": True, "removed": removed}


def env_from_dotenv():
    env = dict(os.environ)
    for f in (ROOT.parent / ".env", ROOT / ".env"):
        if f.exists():
            for line in f.read_text().splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return env


def busy():
    r = subprocess.run(["pgrep", "-lf", "chrome-headless-shell|ffmpeg|[Bb]lender|hyperframes render"],
                       capture_output=True, text=True)
    return r.stdout.strip()


def make_film(sid, who):
    sdir = story_dir(sid)
    with LOCK:
        story = load(sdir / "story.json")
        pp = latest_plan(sdir)
        beats = current_beats(story, pp)
        errors, plan = check(story, sdir, beats)
        if errors:
            return {"ok": False, "error": "the plan does not pass the checks: " + "; ".join(errors)}
        job = load(sdir / "editor-job.json") if (sdir / "editor-job.json").exists() else {}
        if job.get("state") == "running":
            return {"ok": False, "error": "a film is already being made"}
        b = busy()
        if b:
            return {"ok": False, "error": "another render is running on this Mac; try again when it finishes:\n" + b}
        src = load(pp)
        n = len(list((sdir / "plans").glob(f"{pp.stem}-e*.json"))) + 1
        out = sdir / "plans" / f"{pp.stem}-e{n}.json"
        approvals = {m["id"]: m.get("approval") for m in story["memories"] if m.get("edit_approved")}
        save(out, {**src, "version": f"{src['version']}e{n}", "passed": True, "edited_from": pp.name,
                   "editor": {"by": who, "at": now(), "approvals": approvals}, "plan": plan})
        log(story, {"by": who, "what": f"asked for a film from {out.name}",
                    "approved": sorted(approvals), "draft": sorted(m["id"] for m in story["memories"]
                                                              if not m.get("edit_approved") and any(b["memory_id"] == m["id"] for b in beats))})
        save(sdir / "story.json", story)
        logf = sdir / "editor-job.log"
        state = {"state": "running", "plan": out.name, "by": who, "started": now(), "log": logf.name}
        save(sdir / "editor-job.json", state)

    def run():
        with open(logf, "w") as lf:
            r = subprocess.run([str(ROOT / ".venv/bin/python"), str(ROOT / "engine/build_film.py"), str(sdir), str(out)],
                               cwd=ROOT, env=env_from_dotenv(), stdout=lf, stderr=subprocess.STDOUT)
        tail = logf.read_text()[-1500:]
        save(sdir / "editor-job.json", {**state, "state": "done" if r.returncode == 0 and "rendered" in tail else "failed",
                                         "finished": now(), "tail": tail})
    threading.Thread(target=run, daemon=True).start()
    return {"ok": True}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        if self.headers.get("Origin") in SHARE_ORIGINS and urlparse(self.path).path in CORS_PATHS:
            self.send_header("Access-Control-Allow-Origin", self.headers["Origin"])
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def file(self, path, ctype):
        size = path.stat().st_size
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        if rng and rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-")
            start = int(a) if a else 0
            end = int(b) if b else size - 1
        with open(path, "rb") as f:
            f.seek(start)
            data = f.read(end - start + 1)
        self.send_response(206 if rng else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(len(data)))
        if rng:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        self.wfile.write(data)

    def base(self):
        return "http://" + (self.headers.get("Host") or "127.0.0.1")

    def do_OPTIONS(self):
        if self.headers.get("Origin") in SHARE_ORIGINS and urlparse(self.path).path in CORS_PATHS:
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", self.headers["Origin"])
            self.send_header("Access-Control-Allow-Methods", "POST")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send(404, {"error": "not found"})

    def do_GET(self):
        parts = [unquote(p) for p in urlparse(self.path).path.strip("/").split("/") if p]
        try:
            if not parts:
                return self.send(200, (Path(__file__).parent / "index.html").read_bytes(), "text/html; charset=utf-8")
            if len(parts) == 2 and parts[0] == "p":
                if not inbox.by_token(parts[1]):
                    by_token(parts[1])
                return self.send(200, (Path(__file__).parent / "preview.html").read_bytes(), "text/html; charset=utf-8")
            if len(parts) == 3 and parts[:2] == ["api", "preview"]:
                return self.send(200, inbox.preview(parts[2]) if inbox.by_token(parts[2]) else preview(parts[2]))
            if len(parts) == 2 and parts[0] == "paudio":
                found = inbox.by_token(parts[1])
                if not found or not found[1].get("audio"):
                    return self.send(404, {"error": "no recording"})
                f, mime = inbox.audio_path(found[0].name)
                return self.file(f, mime)
            if parts == ["api", "inbox"]:
                return self.send(200, inbox.list_items())
            if len(parts) == 3 and parts[:2] == ["api", "inbox"]:
                return self.send(200, inbox.view(parts[2], self.base()))
            if len(parts) == 2 and parts[0] == "inbox-audio":
                f, mime = inbox.audio_path(parts[1])
                return self.file(f, mime)
            if len(parts) == 2 and parts[0] == "pfilm":
                sid, sdir, story, rel, person = by_token(parts[1])
                f = sdir / "builds" / rel["build"] / "film.mp4"
                return self.file(f, "video/mp4") if f.exists() else self.send(404, {"error": "no film"})
            if parts == ["api", "stories"]:
                return self.send(200, sorted(p.name for p in STORIES.iterdir() if (p / "story.json").exists()))
            if len(parts) == 3 and parts[:2] == ["api", "story"]:
                return self.send(200, snapshot(parts[2], self.base()))
            if len(parts) == 3 and parts[0] == "pic":
                sdir = story_dir(parts[1])
                p = {q["id"]: q for q in library(sdir)["pictures"]}.get(parts[2])
                f = (ROOT / p["src"]).resolve() if p else None
                if not f or ROOT not in f.parents or not f.exists():
                    return self.send(404, {"error": "no picture"})
                return self.file(f, "image/png" if f.suffix.lower() == ".png" else "image/jpeg")
            if len(parts) == 3 and parts[0] == "film":
                sdir = story_dir(parts[1])
                if not re.fullmatch(r"v[0-9a-z]+-\d+", parts[2]):
                    return self.send(404, {"error": "no film"})
                f = sdir / "builds" / parts[2] / "film.mp4"
                return self.file(f, "video/mp4") if f.exists() else self.send(404, {"error": "no film"})
        except ValueError as e:
            return self.send(400, {"error": str(e)})
        self.send(404, {"error": "not found"})

    def do_POST(self):
        parts = [unquote(p) for p in urlparse(self.path).path.strip("/").split("/") if p]
        size = int(self.headers.get("Content-Length") or 0)
        if parts == ["api", "memory"]:  # a memory shared from the map: a recording or typed words, and the form
            if not 0 < size <= inbox.MAX_AUDIO + 1_000_000:
                return self.send(413, {"ok": False, "error": "That recording is too long. Please keep it under 10 minutes."})
            ctype = self.headers.get("Content-Type") or ""
            if not ctype.startswith("multipart/form-data"):
                return self.send(400, {"ok": False, "error": "bad form"})
            fields, files = inbox.parse_multipart(ctype, self.rfile.read(size))
            return self.send(200, inbox.receive(fields, files))
        if parts == ["api", "ask"]:  # "Ask the map": answered only from the map's sourced facts
            if size > 4000:
                return self.send(413, {"ok": False, "error": "Please type a shorter question."})
            q = json.loads(self.rfile.read(size) or b"{}")
            t = datetime.datetime.now().timestamp()
            asked[:] = [x for x in asked if t - x < 3600]
            if len(asked) >= ASK_PER_HOUR:
                return self.send(429, {"ok": False, "error": "Lots of questions just now. Please try again in a while."})
            asked.append(t)
            try:
                return self.send(200, ask_map.ask(q.get("question"), q.get("place_id")))
            except Exception as e:  # network or Baseten trouble: never the key, never a traceback to the page
                print("ask failed:", type(e).__name__, file=sys.stderr)
                return self.send(502, {"ok": False, "error": "Sorry, the map couldn't answer just now. Please try again."})
        body = json.loads(self.rfile.read(size) or b"{}")
        try:
            if parts == ["api", "inbox-pull"]:
                return self.send(200, inbox.pull_online())
            if len(parts) == 4 and parts[:2] == ["api", "inbox"] and parts[3] == "act":
                return self.send(200, inbox.act(parts[2], body, self.base()))
            if len(parts) == 4 and parts[:2] == ["api", "story"] and parts[3] == "act":
                return self.send(200, act(parts[2], body))
            if len(parts) == 4 and parts[:2] == ["api", "story"] and parts[3] == "make-film":
                who = (body.get("by") or "").strip()
                if not who:
                    return self.send(200, {"ok": False, "error": "say who is doing this (the 'You are' box)"})
                return self.send(200, make_film(parts[2], who))
            if len(parts) == 4 and parts[:2] == ["api", "story"] and parts[3] == "release":
                return self.send(200, release_act(parts[2], body, self.base()))
            if len(parts) == 3 and parts[:2] == ["api", "preview"]:
                if inbox.by_token(parts[2]):
                    return self.send(200, inbox.preview_answer(parts[2], body))
                return self.send(200, preview_answer(parts[2], body))
        except (ValueError, KeyError, IndexError) as e:
            return self.send(400, {"ok": False, "error": f"{type(e).__name__}: {e}"})
        self.send(404, {"error": "not found"})


if __name__ == "__main__":
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8771
    print(f"Told Here editor: http://127.0.0.1:{port}/")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
