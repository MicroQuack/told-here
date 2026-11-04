# How the 3D factories are built

Each factory on the map is built in code, part by part, in Blender: walls with real window openings and reveals,
brick joints as geometry, stone dressings, roofs, chimneys and lettering. The shapes come from photos, Google Earth
views, Historic England list entries and old plans, as each script's notes say. Geometry and flat colours only: no
photo is copied onto a model. Every model is labelled "Artist's impression" on the map.

- `lm_build.py`: the shared kit (walls, openings, brick joints, frames).
- One script per factory, the version the map loads (`map/data/models.json`).

Run one (Blender 4 or later):

```bash
blender -b -P models-src/hawkins/build_hawkins_v7.py
```

It writes the model (`.glb`) and check renders beside the script. The map uses a smaller copy of each model,
compressed with meshopt (see `map/models/README.md`).
