"""The trade around the factories (30 Oct): tanneries, curriers, leather warehouses, machinery, the union, the college
and the railway, from cloud round 22A (meta/research/trade-buildings.json) to map/data/trade.json.

Run: python3 tools/trade/build_trade.py
Only the file's own facts and sources go on the map. Sites with no lat/lon are left out; "+-100 m" ones are marked
approximate. Ids are "trade-<n>" by order in the research file, the same ids Ask the map uses (engine/ask_map.py).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT.parent / "research" / "trade-buildings.json"
OUT = ROOT / "map" / "data" / "trade.json"

sites = []
for i, t in enumerate(json.loads(SRC.read_text())["sites"]):
    if not (t.get("lat") and t.get("lon")):
        continue
    approx = t.get("approx", "")
    known = lambda k: t.get(k) if t.get(k) and t.get(k) != "Unknown" else None  # noqa: E731
    sites.append({"id": f"trade-{i}", "name": t["name"], "kind": t.get("kind", ""), "address": t.get("address", ""),
                  "lat": t["lat"], "lon": t["lon"],
                  "approx": "Approximate pin: within about 100 m." if approx.startswith("+-") else
                            "The pin is at the station's centre." if approx else "",
                  "years": known("years"), "standing": known("standing"), "now": known("current_use"),
                  "note": known("note"), "reported": t.get("status") == "Reported",
                  "sources": [s for s in t.get("sources", []) if s.startswith("http")]})
OUT.write_text(json.dumps({"from": "meta/research/trade-buildings.json (cloud round 22A, 30 Oct 2026)", "sites": sites},
                          ensure_ascii=False, indent=1) + "\n")
print(f"{len(sites)} trade sites written to {OUT.relative_to(ROOT)}")
