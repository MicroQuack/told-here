# The grey town round the factories

`map/data/context-buildings.geojson` holds OpenStreetMap building outlines with a height each, drawn as plain grey
blocks so the factory models stand in real streets. © OpenStreetMap contributors, ODbL 1.0 (credited on the map).

Rebuild (fetched 30 Oct 2026, 6,447 buildings in the box 52.232,-0.927 to 52.256,-0.866):

    curl -s -A "LivingMemory-map/1.0" --data-urlencode 'data=[out:json][timeout:150];(way["building"](52.2320,-0.9270,52.2560,-0.8660););out geom tags;' https://overpass-api.de/api/interpreter -o out/context/osm-buildings.json
    python3 tools/context/build_context.py out/context/osm-buildings.json

Run it again whenever a model is added or moved: buildings under a model's outline are left out.
