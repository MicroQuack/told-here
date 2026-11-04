"""Eleanor's lines for the map tour (31 Oct), from the table in tour/TOUR-SCRIPT.md, saved as map/sounds/tour/<id>.mp3.

Usage: python3 tools/make_tour_voice.py st-james-works      (one or more stop ids; "all" for every line)
Voice and model as in the Built on Boots narration (ElevenLabs eleven_v4, Eleanor, default settings). Each line is sent
with the lines before and after it, so it sounds like one read. An existing file is not made again (delete it to redo).
Needs ELEVENLABS_API_KEY in meta/.env. Spends ElevenLabs credits: about one per character.
"""
import json, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOICE, MODEL = "DcADU5DwsQtYalQf4OwN", "eleven_v4"
IDS = ["intro", "st-james-works", "churchs", "barratt", "express-boot", "speedwell-works", "manfield", "true-form",
       "crockett-jones", "trickers", "globe-leather-works", "hawkins", "end"]  # script rows 0-12, in tour order
OUT = ROOT / "map/sounds/tour"


def key():
    for line in (ROOT.parent / ".env").read_text().splitlines():
        if line.startswith("ELEVENLABS_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def lines():
    rows = [r.split("|")[3].strip() for r in (ROOT / "tour/TOUR-SCRIPT.md").read_text().splitlines()
            if re.match(r"\| \d+ \|", r)]
    assert len(rows) == len(IDS), f"{len(rows)} script rows, {len(IDS)} ids"
    return rows


def main(want):
    k, text = key(), lines()
    if not k:
        sys.exit("No ELEVENLABS_API_KEY in meta/.env")
    OUT.mkdir(parents=True, exist_ok=True)
    for i, sid in enumerate(IDS):
        if want != ["all"] and sid not in want:
            continue
        path = OUT / f"{sid}.mp3"
        if path.exists():
            print("kept", path.name)
            continue
        body = {"text": text[i], "model_id": MODEL}
        if i > 0: body["previous_text"] = text[i - 1]
        if i + 1 < len(text): body["next_text"] = text[i + 1]
        req = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128",
            data=json.dumps(body).encode(), headers={"xi-api-key": k, "Content-Type": "application/json"})
        path.write_bytes(urllib.request.urlopen(req, timeout=120).read())
        print("made", path.name, len(text[i]), "characters")


if __name__ == "__main__":
    main(sys.argv[1:] or ["st-james-works"])
