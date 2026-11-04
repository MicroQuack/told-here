"""The grey town round the factories: OpenStreetMap building outlines with a height each, for the map (30 Oct).

Run: python3 tools/context/build_context.py out/context/osm-buildings.json
The input is an Overpass "out geom" answer for building ways in central Northampton (fetch command in
tools/context/README.md). Writes map/data/context-buildings.geojson.

Height: OSM `height`, else `building:levels` x 3.1 m + 1 m, else a sensible default for the building type.
Buildings standing where one of our 3D models stands (factories and landmarks, plus 3 m) are left out, so the model
rises on an empty plot instead of through an OSM box. Data © OpenStreetMap contributors, ODbL 1.0.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
MODELS = HERE / "map/data/models.json"
OUT = HERE / "map/data/context-buildings.geojson"

DEFAULT_H = {"house": 7.5, "semidetached_house": 7.5, "detached": 7.5, "terrace": 7.5, "residential": 7.5,
             "bungalow": 4.5, "apartments": 12, "flats": 12, "retail": 8, "commercial": 9, "office": 12,
             "industrial": 8, "warehouse": 8, "manufacture": 9, "garage": 2.8, "garages": 2.8, "shed": 2.8,
             "carport": 2.8, "roof": 4, "hut": 2.8, "church": 13, "chapel": 9, "school": 9, "hotel": 14,
             "hospital": 14, "public": 10, "civic": 10, "university": 12, "train_station": 8, "parking": 9}
MARGIN = 3.0  # metres round each model's outline


def number(v):
    try:
        return float(str(v).split(";")[0].replace("m", "").strip())
    except ValueError:
        return None


def height(tags):
    h = number(tags.get("height", ""))
    if h and 2 <= h <= 150:
        return h
    lv = number(tags.get("building:levels", ""))
    if lv and 0 < lv < 40:
        return lv * 3.1 + 1
    return DEFAULT_H.get(tags.get("building"), 7)


def model_outlines():
    """Each model's ground outline in lon/lat (from origin, axes and bounds in models.json), grown by MARGIN."""
    d = json.loads(MODELS.read_text())
    outs = []
    for m in d["models"] + d.get("landmarks", []):
        lon0, lat0 = m["origin"]
        a, b, c, dd = m["axes"]
        (x0, x1), (z0, z1) = m["bounds"]["x"], m["bounds"]["z"]
        pts = []
        for x, z in [(x0 - MARGIN, z0 - MARGIN), (x1 + MARGIN, z0 - MARGIN), (x1 + MARGIN, z1 + MARGIN), (x0 - MARGIN, z1 + MARGIN)]:
            east, north = a * x + b * z, -(c * x + dd * z)  # the map's model matrix: Mercator y grows southwards
            pts.append((lon0 + east / (111320 * math.cos(math.radians(lat0))), lat0 + north / 110540))
        outs.append((m["id"], pts))
    return outs


def inside(p, poly):
    x, y, hit = p[0], p[1], False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def crosses(p, q, r, s):
    def turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return turn(p, q, r) * turn(p, q, s) < 0 and turn(r, s, p) * turn(r, s, q) < 0


def overlaps(ring, outline):
    if any(inside(p, outline) for p in ring) or any(inside(p, ring) for p in outline):
        return True
    edges = list(zip(outline, outline[1:] + outline[:1]))
    return any(crosses(p, q, r, s) for p, q in zip(ring, ring[1:]) for r, s in edges)


def main(src):
    els = json.loads(Path(src).read_text())["elements"]
    outlines = model_outlines()
    feats, dropped = [], {}
    for e in els:
        tags = e.get("tags", {})
        if e["type"] != "way" or "building" not in tags or tags["building"] == "no" or len(e.get("geometry", [])) < 4:
            continue
        ring = [(round(g["lon"], 6), round(g["lat"], 6)) for g in e["geometry"]]
        hit = next((mid for mid, o in outlines if overlaps(ring, o)), None)
        if hit:
            dropped[hit] = dropped.get(hit, 0) + 1
            continue
        feats.append({"type": "Feature", "properties": {"h": round(height(tags), 1)},
                      "geometry": {"type": "Polygon", "coordinates": [[list(p) for p in ring]]}})
    OUT.write_text(json.dumps({"type": "FeatureCollection",
                               "attribution": "© OpenStreetMap contributors, ODbL 1.0", "features": feats},
                              separators=(",", ":")))
    print(f"{len(feats)} buildings written to {OUT.relative_to(HERE)} ({OUT.stat().st_size // 1024} KB);"
          f" left out under models: {dropped}")


if __name__ == "__main__":
    main(sys.argv[1])
