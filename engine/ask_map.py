"""Ask the map on the Mac (editor/server.py's /api/ask): a visitor's question, answered by the map's agent.

One brain (1 Nov 2026): the thinking and every check live in web/lib/ask.js, the same code the live site runs.
This file only runs it (web/scripts/ask-cli.mjs) and keeps a private log. How the agent works: Muse Spark Open
(Meta, on Baseten) searches the map's sourced passages with tools, chooses what the map shows (fly to a place, open
its card, show its picture, invite a memory), then answers; code checks the answer and its links before anyone sees
it. If Baseten fails, the same steps run on Muse Spark through Meta's own API.

The passages: web/scripts/build-search-pack.mjs builds map/data/search-pack.json and web/lib/search-pack.json from the
cards, the trade buildings, the research file of Northampton works and the archive passages. No inbox memory,
recording or unpublished story is ever in it. (map/data/ask-facts.json is the older list of facts, kept for now.)

Run a question from the command line:  python3 engine/ask_map.py "When did Hutton's close?" [place_id]
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "web" / "scripts" / "ask-cli.mjs"
BUILD = ROOT / "web" / "scripts" / "build-search-pack.mjs"
LOG = ROOT / "private" / "ask" / "log.jsonl"
MAX_QUESTION = 300


def build_pack():
    """Rebuild the search pack (stops with an error if a private name gets in)."""
    return subprocess.run(["node", str(BUILD)], check=True, capture_output=True, text=True).stdout.strip()


def ask(question, place_id=None):
    """The answer, its sources, the page's actions and the cost, from web/lib/ask.js. Raises if node fails."""
    question = " ".join(str(question or "").split())[:MAX_QUESTION]
    if len(question) < 3:
        return {"ok": False, "error": "Please type a question."}
    r = subprocess.run(["node", str(CLI)], input=json.dumps({"question": question, "place_id": place_id}),
                       capture_output=True, text=True, timeout=120)
    if r.stderr:
        print(r.stderr.strip()[:300], file=sys.stderr)  # error names only: the CLI never prints keys or questions there
    result = json.loads(r.stdout or "{}")
    if r.returncode:
        raise RuntimeError("ask-cli failed")
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:  # private (gitignored): questions may name people
        f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "q": question, "place": place_id, **result}, ensure_ascii=False) + "\n")
    return result


if __name__ == "__main__":
    print(json.dumps(ask(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None), ensure_ascii=False, indent=1))
