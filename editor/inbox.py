"""The editor's inbox: memories people share from the map ("Share a memory") or by WhatsApp voice note.

A memory arrives -> engine/memory_intake.py runs Meta's models (Muse Voice Transcribe, Muse Spark, Muse Wonder) ->
"New memory waiting" in the editor -> the editor checks the tidy and the place, and approves the words -> a private link
for the person -> they say yes to that exact card -> "Put on the map". The same rules as for films:
- An approval is tied to the exact card (title, words, place, how they are named). Change anything and it is void.
- Every tidied line must pass the engine's check against what they said (names, places and numbers from their words).
- The person's yes counts only for the card's SHA-256 at the time of sharing. If the card changes, it no longer counts.
- Put on the map needs: the consent tick on the form, Steve's approval made before sharing and still valid, the person's
  yes to this exact card, and a place on the map. TEST memories never go on the real map.
- "I'd like something changed" or "Please don't" from the person's link takes it off the map at once.
- Delete removes everything the person sent, including the recording.
Data stays in private/inbox/<id>/ (gitignored, never in map/). Everything is logged in item.json history.
"""
import datetime, hashlib, json, re, secrets, shutil, subprocess, sys, threading
from email.parser import BytesParser
from email.policy import HTTP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INBOX = ROOT / "private" / "inbox"
PUBLISHED = ROOT / "map" / "data" / "published.json"
sys.path.insert(0, str(ROOT / "engine"))
import memory_intake  # noqa: E402

LOCK = threading.Lock()  # shared with the film side, which writes the same published.json
ALLOW_TEST_PUBLISH = False  # tests only, on a throwaway published.json
CONSENT_TEXT = ("I'm happy for Told Here to contact me about this memory. Nothing goes on the map until I've seen it "
                "and said yes.")
NAMING = {"full": "full name", "first": "first name only", "former": "as \"a former worker\""}
MAX_AUDIO = 32 * 1024 * 1024  # Muse Voice Transcribe takes up to 32 MB and 10 minutes


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def load(p):
    return json.loads(Path(p).read_text())


def save(p, data):
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    tmp.replace(p)


def item_dir(mid):
    if not re.fullmatch(r"m[0-9]{8}-[0-9]{6}-[0-9a-f]{6}", mid or ""):
        raise ValueError("bad memory id")
    d = INBOX / mid
    if not (d / "submission.json").exists():
        raise ValueError("no such memory")
    return d


def log(item, entry):
    item.setdefault("history", []).append({"at": now(), **entry})


# ---------- Arrival ----------

def parse_multipart(ctype, body):
    msg = BytesParser(policy=HTTP).parsebytes(b"Content-Type: " + ctype.encode() + b"\r\n\r\n" + body)
    fields, files = {}, {}
    for part in msg.iter_parts():
        name = part.get_param("name", header="content-disposition")
        data = part.get_payload(decode=True) or b""
        if part.get_filename() is not None:
            files[name] = (data, part.get_content_type())
        else:
            fields[name] = data.decode("utf-8", "replace")
    return fields, files


def clean(s, n):
    return " ".join((s or "").split())[:n]


def receive(fields, files, via="share page"):
    """Save a memory exactly as sent, then start Meta's models on it. Returns {ok, id} or {ok: False, error}."""
    typed = (fields.get("typed") or "").strip()[:20000]
    audio = files.get("audio")
    if audio and not audio[0]:
        audio = None
    name = clean(fields.get("name"), 120)
    naming = fields.get("naming") if fields.get("naming") in NAMING else "first"
    if fields.get("consent") != "yes":
        return {"ok": False, "error": "Please tick the box to say you're happy for Told Here to contact you."}
    if not name:
        return {"ok": False, "error": "Please write your name."}
    if not audio and not typed:
        return {"ok": False, "error": "Please record your memory, or type it."}
    if audio and len(audio[0]) > MAX_AUDIO:
        return {"ok": False, "error": "That recording is too long. Please keep it under 10 minutes."}
    places = memory_intake.gazetteer()
    mid = datetime.datetime.now().strftime("m%Y%m%d-%H%M%S-") + secrets.token_hex(3)
    d = INBOX / mid
    d.mkdir(parents=True)
    sub = {"id": mid, "received_at": now(), "via": via, "test": name.upper().startswith("TEST"),
           "name": name, "naming": naming, "whose": "family" if fields.get("whose") == "family" else "own",
           "about": clean(fields.get("about"), 120) or None,
           "place_id": fields.get("place_id") if fields.get("place_id") in places else None,
           "place_text": clean(fields.get("place_text"), 200) or None,
           "typed": typed or None, "contact": clean(fields.get("contact"), 200) or None,
           "consent": {"text": CONSENT_TEXT, "ticked": True, "at": now()}, "audio": None}
    if audio:
        ext = {"audio/wav": "wav", "audio/x-wav": "wav", "audio/wave": "wav", "audio/ogg": "ogg", "audio/webm": "webm",
               "audio/mp4": "m4a", "audio/mpeg": "mp3", "audio/aac": "aac"}.get(audio[1], "bin")
        (d / f"recording.{ext}").write_bytes(audio[0])
        sub["audio"] = {"file": f"recording.{ext}", "mime": audio[1], "bytes": len(audio[0]),
                        "sha256": hashlib.sha256(audio[0]).hexdigest()}
    save(d / "submission.json", sub)
    save(d / "item.json", {"id": mid, "state": "new", "history": [{"at": now(), "by": via, "what": "memory arrived"}]})
    start_processing(mid)
    return {"ok": True, "id": mid}


def receive_pulled(folder):
    """A memory pulled from the private Blob store (web/scripts/pull-inbox.mjs): the online share page, or a WhatsApp
    voice note or written message sent after the person said YES. Both go through the same models and rules."""
    folder = Path(folder)
    p = load(folder / "pulled.json")
    rec = p["record"]
    media = (folder / "media.bin").read_bytes() if (folder / "media.bin").exists() else None
    places = memory_intake.gazetteer()
    mid = datetime.datetime.now().strftime("m%Y%m%d-%H%M%S-") + secrets.token_hex(3)
    d = INBOX / mid
    d.mkdir(parents=True)
    if p["kind"] == "share":
        sub = {**rec, "id": mid, "online_id": rec["id"], "pulled_from": p["key"],
               "test": rec["name"].upper().startswith("TEST"),
               "place_id": rec.get("place_id") if rec.get("place_id") in places else None}
    else:
        c = rec.get("consent") or {}
        name = (rec.get("contributor") or "").strip() or "WhatsApp contributor"
        # They have not chosen how to be named yet: "a former worker" until they say otherwise.
        sub = {"id": mid, "received_at": rec.get("received_at") or now(), "via": "WhatsApp " + ("voice note" if media else "message"),
               "pulled_from": p["key"], "test": name.upper().startswith("TEST"), "name": name, "naming": "former",
               "naming_note": "not asked yet", "whose": "own", "about": None, "place_id": None, "place_text": None,
               "typed": rec.get("text") if rec.get("type") == "text" else None, "contact": "WhatsApp",
               "consent": {"text": c.get("how") or "YES on WhatsApp", "ticked": bool(c), "at": c.get("at"),
                           "version": c.get("version")}, "audio": None}
    if media:
        ext = {"audio/wav": "wav", "audio/ogg": "ogg", "audio/mpeg": "mp3", "audio/mp4": "m4a", "audio/aac": "aac",
               "audio/amr": "amr"}.get((p.get("media_mime") or "").split(";")[0].strip(), "bin")
        (d / f"recording.{ext}").write_bytes(media)
        sub["audio"] = {"file": f"recording.{ext}", "mime": p.get("media_mime"), "bytes": len(media),
                        "sha256": hashlib.sha256(media).hexdigest()}
    save(d / "submission.json", sub)
    save(d / "item.json", {"id": mid, "state": "new", "history": [{"at": now(), "by": sub["via"], "what": "memory arrived"}]})
    shutil.rmtree(folder)
    start_processing(mid)
    return mid


def pull_online():
    """The editor's "Check for new memories": fetch from the private Blob store, then process each one here."""
    out = ROOT / "private" / "inbox-pull"
    out.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["node", str(ROOT / "web/scripts/pull-inbox.mjs"), str(out), str(out / "seen.json")],
                       cwd=ROOT, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        return {"ok": False, "error": "could not reach the online store: " + (r.stderr.strip().splitlines() or ["?"])[-1][:300]}
    return {"ok": True, "new": [receive_pulled(line) for line in r.stdout.split("\n") if line.strip()]}


def start_processing(mid):
    d = INBOX / mid

    def run():
        with open(d / "intake.log", "w") as lf:
            subprocess.run([str(ROOT / ".venv/bin/python"), str(ROOT / "engine/memory_intake.py"), str(d)],
                           cwd=ROOT, stdout=lf, stderr=subprocess.STDOUT)
    threading.Thread(target=run, daemon=True).start()


# ---------- The card: what would go on the map ----------

def who_label(sub):
    name = sub["name"]
    shown = {"full": name, "first": name.split()[0] if name.split() else name, "former": "A former worker"}[sub["naming"]]
    if sub["naming"] == "former" and sub["whose"] == "family":
        shown = "A former worker's family"
    if sub["whose"] == "family":
        return shown + (f", remembering {sub['about']}" if sub.get("about") and sub["naming"] != "former" else "")
    return shown


def card_label(sub):
    if sub.get("card_label"):  # forwarded memories written up outside Told Here say so, in their own words
        return sub["card_label"]
    month = datetime.date.fromisoformat(sub["received_at"][:10]).strftime("%B %Y")
    how = "their voice note" if sub.get("audio") else "what they wrote"
    return (f"Shared on Told Here in {month}. Tidied from {how} with Meta's Muse AI, checked by the editor, "
            f"and approved for the map by the person who shared it.")


def card_content(sub, card):
    return {"title": card["title"], "words": [l["tidy"] for l in card["lines"]], "place_id": card["place_id"],
            "who": who_label(sub), "label": card_label(sub)}


def card_sha(sub, card):
    return hashlib.sha256(json.dumps(card_content(sub, card), sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def approval_valid(sub, item):
    a = item.get("approval") or {}
    return bool(item.get("card")) and a.get("sha256") == card_sha(sub, item["card"])


def change_notes(item):
    """What the person wrote when they asked for a change: their own words, so names in them count as said."""
    return [a["note"] for r in item.get("releases") or [] for a in r.get("answers") or [] if a["answer"] == "change" and a.get("note")]


def last_answer(person):
    return (person.get("answers") or [None])[-1]


def said_yes(rel):
    a = last_answer(rel)
    return bool(a) and a["answer"] == "yes" and a["sha256"] == rel["sha256"]


def current_release(item):
    rels = item.get("releases") or []
    return rels[-1] if rels else None


def publish_checks(sub, item):
    card, rel = item.get("card"), current_release(item)
    places = memory_intake.gazetteer()
    sha = card_sha(sub, card) if card else None
    out = [(bool(sub.get("consent", {}).get("ticked")), "They agreed to be contacted when they shared it"
            + ("" if sub["via"].startswith("share page") else f" ({sub['consent']['text']})")),
           (approval_valid(sub, item), "The editor approved this exact card"),
           (bool(rel), "A private link was made for them")]
    if rel:
        a = last_answer(rel)
        out.append((rel["sha256"] == sha, "The card is exactly the one they were shown"))
        if said_yes(rel):
            out.append((True, f"{sub['name']} said yes to this card"))
        elif a and a["answer"] == "change":
            out.append((False, f"{sub['name']} asked for a change: {a.get('note') or '(no note)'}"))
        elif a and a["answer"] == "remove":
            out.append((False, f"{sub['name']} does not want this on the map"))
        else:
            out.append((False, f"{sub['name']} has not answered yet"))
        out.append((bool(rel.get("approved_at_share")), "The editor approved it before the link was made"))
    out.append((bool(card) and card.get("place_id") in places, "A place on the map is chosen"))
    if sub.get("test") and not ALLOW_TEST_PUBLISH:
        out.append((False, "This is a TEST memory: it never goes on the real map"))
    return out


# ---------- Editor views ----------

def summary(mid):
    d = INBOX / mid
    sub, item = load(d / "submission.json"), load(d / "item.json")
    on_map = any(r.get("published") and not r.get("removed") for r in item.get("releases") or [])
    places = memory_intake.gazetteer()
    pid = (item.get("card") or {}).get("place_id") or sub.get("place_id")
    return {"id": mid, "received_at": sub["received_at"], "via": sub["via"], "name": sub["name"], "test": sub["test"],
            "state": item["state"], "title": (item.get("card") or {}).get("title"), "on_map": on_map,
            "place": places.get(pid, {}).get("name") if pid else None}


def list_items():
    if not INBOX.exists():
        return []
    ids = [p.name for p in INBOX.iterdir() if (p / "submission.json").exists()]
    return [summary(i) for i in sorted(ids, reverse=True)]


def view(mid, base=""):
    d = item_dir(mid)
    sub, item = load(d / "submission.json"), load(d / "item.json")
    places = memory_intake.gazetteer()
    card = item.get("card")
    rels = [{**{k: v for k, v in r.items() if k != "token"}, "link": f"{base}/p/{r['token']}", "answer": last_answer(r),
             "yes": said_yes(r), "on_map": bool(r.get("published") and not r.get("removed"))}
            for r in item.get("releases") or []]
    checks = publish_checks(sub, item)
    log_tail = (d / "intake.log").read_text()[-1200:] if (d / "intake.log").exists() else ""
    return {"submission": {k: v for k, v in sub.items()}, "item": {k: v for k, v in item.items() if k != "releases"},
            "audio": f"/inbox-audio/{mid}" if sub.get("audio") else None,
            "who": who_label(sub), "label": card_label(sub), "places": [{"id": k, "name": v["name"]} for k, v in places.items()],
            "approval_valid": approval_valid(sub, item), "card_sha": card_sha(sub, card)[:12] if card else None,
            "releases": rels, "checks": [{"ok": ok, "text": t} for ok, t in checks],
            "ready": all(ok for ok, _ in checks), "log": log_tail}


def audio_path(mid):
    d = item_dir(mid)
    sub = load(d / "submission.json")
    if not sub.get("audio"):
        raise ValueError("no recording")
    return d / sub["audio"]["file"], sub["audio"]["mime"]


# ---------- Editor actions ----------

def act(mid, body, base=""):
    d = item_dir(mid)
    a, who = body.get("action"), (body.get("by") or "").strip()
    if not who:
        return {"ok": False, "error": "say who is doing this (the 'You are' box)"}
    with LOCK:
        sub, item = load(d / "submission.json"), load(d / "item.json")
        places = memory_intake.gazetteer()
        card = item.get("card")
        if a == "reprocess":
            if item.get("state") == "processing":
                return {"ok": False, "error": "Meta's models are still working on it"}
            log(item, {"by": who, "what": "asked Meta's models to try again"})
            item["state"] = "new"
            save(d / "item.json", item)
            start_processing(mid)
            return {"ok": True}
        if a == "delete":
            if (body.get("confirm") or "").strip().lower() != "delete":
                return {"ok": False, "error": "type DELETE to confirm"}
            for r in item.get("releases") or []:
                if r.get("published") and not r.get("removed"):
                    unpublish(mid, item, r, who, "deleted")
            shutil.rmtree(d)
            return {"ok": True, "deleted": True}
        if a == "start_card" and not card:
            # When the models could not agree a tidy, the editor starts from the transcript, one line, unchanged.
            text = item.get("words_in") or sub.get("typed") or ""
            if not text:
                return {"ok": False, "error": "there are no words yet"}
            item["card"] = card = {"title": "", "lines": [{"said": text, "tidy": text}], "place_id": sub.get("place_id")}
            log(item, {"by": who, "what": "started the card from the transcript, unchanged"})
        elif not card:
            return {"ok": False, "error": "there is no card yet"}
        elif a == "edit":
            before = card_content(sub, card)
            new = json.loads(json.dumps(card))
            if "title" in body:
                new["title"] = clean(body["title"], 120)
                err = memory_intake.check_line(item.get("words_in") or "", new["title"], places, new["place_id"],
                                               person_wrote=change_notes(item))
                if err:
                    return {"ok": False, "error": f"title: {err}"}
            if "place_id" in body:
                pid = body["place_id"] or None
                if pid and pid not in places:
                    return {"ok": False, "error": "choose a place on the map"}
                new["place_id"] = pid
            if "lines" in body:
                tidy = body["lines"]
                if len(tidy) != len(new["lines"]):
                    return {"ok": False, "error": "the number of lines changed; leave a line empty to drop it"}
                for n, (line, t) in enumerate(zip(new["lines"], tidy), 1):
                    t = clean(t, 2000)
                    if t:
                        err = memory_intake.check_line(line["said"], t, places, new["place_id"], sub.get("place_id"),
                                                       person_wrote=change_notes(item))
                        if err:
                            return {"ok": False, "error": f"line {n}: {err}"}
                    line["tidy"] = t
                new["lines"] = [l for l in new["lines"] if l["tidy"]]
                if not new["lines"]:
                    return {"ok": False, "error": "keep at least one line"}
            if "naming" in body and body["naming"] in NAMING:
                sub["naming"] = body["naming"]
                save(d / "submission.json", sub)
            item["card"] = new
            log(item, {"by": who, "what": "edited the card", "old": before, "new": card_content(sub, new)})
        elif a == "approve":
            if not card.get("title") or not card.get("place_id"):
                return {"ok": False, "error": "give it a title and a place first"}
            item["approval"] = {"by": who, "at": now(), "how": clean(body.get("how"), 300) or None,
                                "sha256": card_sha(sub, card), "content": card_content(sub, card)}
            log(item, {"by": who, "what": "approved the card", "sha256": item["approval"]["sha256"]})
        elif a == "unapprove":
            item["approval"] = None
            log(item, {"by": who, "what": "withdrew approval"})
        elif a == "share":
            if not approval_valid(sub, item):
                return {"ok": False, "error": "approve this exact card first"}
            rel = {"id": f"share-{len(item.setdefault('releases', [])) + 1}", "sha256": card_sha(sub, card),
                   "content": card_content(sub, card), "created": now(), "by": who, "token": secrets.token_urlsafe(16),
                   "approved_at_share": item["approval"], "answers": []}
            item["releases"].append(rel)
            log(item, {"by": who, "what": f"made a private link for {sub['name']} ({rel['id']})", "sha256": rel["sha256"]})
        elif a == "publish":
            bad = [t for ok, t in publish_checks(sub, item) if not ok]
            if bad:
                return {"ok": False, "error": "not ready for the map: " + "; ".join(bad)}
            publish(mid, sub, item, current_release(item), who)
        elif a == "unpublish":
            for r in item.get("releases") or []:
                if r.get("published") and not r.get("removed"):
                    unpublish(mid, item, r, who, "editor page")
        else:
            return {"ok": False, "error": "unknown action"}
        if item.get("card") and item.get("approval") and not approval_valid(sub, item):
            log(item, {"by": "rule", "what": "approval no longer counts: the card changed"})
            item["approval"] = None
        item["state"] = "on the map" if any(r.get("published") and not r.get("removed") for r in item.get("releases") or []) \
            else item["state"] if item["state"] in ("processing", "failed", "new") else "waiting"
        save(d / "item.json", item)
    return {"ok": True}


def published():
    return load(PUBLISHED) if PUBLISHED.exists() else {"stories": []}


def publish(mid, sub, item, rel, who):
    pub = published()
    pub["memories"] = [e for e in pub.get("memories") or [] if e["memory_id"] != mid]
    c = rel["content"]
    pub["memories"].append({"memory_id": mid, "release": rel["id"], "place_ids": [c["place_id"]], "title": c["title"],
                            "words": c["words"], "who": c["who"], "label": c["label"], "sha256": rel["sha256"],
                            "published_at": now()})
    pub["updated"] = now()
    PUBLISHED.parent.mkdir(parents=True, exist_ok=True)
    save(PUBLISHED, pub)
    rel.pop("removed", None)
    rel["published"] = {"by": who, "at": now(), "place_id": c["place_id"]}
    log(item, {"by": who, "what": f"put the memory on the map ({rel['id']})", "sha256": rel["sha256"]})


def unpublish(mid, item, rel, who, via):
    pub = published()
    gone = [e for e in pub.get("memories") or [] if e["memory_id"] == mid]
    if gone:
        pub["memories"] = [e for e in pub["memories"] if e["memory_id"] != mid]
        pub["updated"] = now()
        save(PUBLISHED, pub)
    rel["removed"] = {"by": who, "at": now(), "via": via}
    log(item, {"by": who, "what": f"took the memory off the map ({rel['id']})", "via": via})
    return bool(gone)


# ---------- The person's private link ----------

def by_token(token):
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,64}", token or "") or not INBOX.exists():
        return None
    for d in INBOX.iterdir():
        if not (d / "item.json").exists():
            continue
        item = load(d / "item.json")
        for rel in item.get("releases") or []:
            if secrets.compare_digest(rel["token"], token):
                return d, load(d / "submission.json"), item, rel
    return None


def preview(token):
    d, sub, item, rel = by_token(token)
    places = memory_intake.gazetteer()
    c = rel["content"]
    a = last_answer(rel)
    return {"kind": "memory", "name": sub["name"], "title": c["title"], "words": c["words"], "who": c["who"],
            "label": c["label"], "place": places.get(c["place_id"], {}).get("name"),
            "sent": item.get("words_in") or sub.get("typed") or "", "audio": f"/paudio/{token}" if sub.get("audio") else None,
            "answer": a and {**a, "counts": a["sha256"] == rel["sha256"]},
            "on_map": bool(rel.get("published") and not rel.get("removed")),
            "outdated": rel is not current_release(item)}


def preview_answer(token, body):
    with LOCK:
        d, sub, item, rel = by_token(token)
        ans, note = body.get("answer"), " ".join((body.get("note") or "").split())[:2000]
        if ans not in ("yes", "change", "remove"):
            return {"ok": False, "error": "unknown answer"}
        if ans == "change" and not note:
            return {"ok": False, "error": "Please say what you would like changed."}
        if ans == "yes" and (rel is not current_release(item) or card_sha(sub, item["card"]) != rel["sha256"]):
            return {"ok": False, "error": "This memory has changed since the link was made. Please ask Steve for a new link."}
        rel["answers"].append({"answer": ans, "note": note or None, "at": now(), "sha256": rel["sha256"]})
        log(item, {"by": f"{sub['name']} (own link)", "what": f"answered '{ans}' on {rel['id']}", "note": note or None,
                   "sha256": rel["sha256"]})
        removed = False
        if ans in ("change", "remove"):
            for r in item.get("releases") or []:
                if r.get("published") and not r.get("removed"):
                    removed = unpublish(d.name, item, r, f"{sub['name']} (own link)", "their own link") or removed
            if item["state"] == "on the map":
                item["state"] = "waiting"
        save(d / "item.json", item)
    return {"ok": True, "removed": removed}
