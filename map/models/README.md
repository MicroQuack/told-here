# Map models

All compressed with meshopt (`npx @gltf-transform/cli@4.1.1 meshopt <in> <out>`) so they load fast on a phone.
Placement, labels and credits for every model: `../data/models.json`. Sources and what is estimated: each model's
`NOTES.md` in `out/reconstruction/`. Placement is on OpenStreetMap data, © OpenStreetMap contributors, ODbL 1.0.

| File | From | Size |
|---|---|---|
| `barratt-model-v2-web.glb` | `out/reconstruction/barratt-model-v2.glb` (Codex, 28 Oct) | 7.36 MB -> 1.19 MB |
| `huttons-model-v1-web.glb` (St James' Works) | `out/reconstruction/huttons/huttons-model-v1.glb` (Codex, 29 Oct) | 1.90 MB -> 0.34 MB |
| `hawkins-model-v1-web.glb` | `out/reconstruction/hawkins/` | 2.56 MB -> 0.49 MB |
| `trickers-model-v1-web.glb` | `out/reconstruction/trickers/` | 0.55 MB -> 0.11 MB |
| `crockett-jones-model-v1-web.glb` | `out/reconstruction/crockett-jones/` | 1.60 MB -> 0.29 MB |
| `true-form-model-v1-web.glb` | `out/reconstruction/true-form/` | 1.11 MB -> 0.20 MB |
| `manfield-model-v1-web.glb` | `out/reconstruction/manfield/` | 1.04 MB -> 0.19 MB |

## Landmarks (29 Oct, build session 3)

They stand all the time, to help people find their way; they do not rise. Placement and credits: the `landmarks`
list in `../data/models.json`. Each model's `NOTES.md` is in `out/reconstruction/landmarks/<name>/` (Codex, 29 Oct).

| File | From | Size |
|---|---|---|
| `guildhall-model-v1-web.glb` | `out/reconstruction/landmarks/guildhall/` | 0.98 MB -> 0.24 MB |
| `all-saints-model-v1-web.glb` | `out/reconstruction/landmarks/all-saints/` | 0.42 MB -> 0.13 MB |
| `lift-tower-model-v1-web.glb` | `out/reconstruction/landmarks/lift-tower/` | 0.09 MB -> 0.03 MB |
| `railway-station-model-v1-web.glb` | `out/reconstruction/landmarks/railway-station/` | 0.13 MB -> 0.04 MB |

Checked from above against the map's streets: the Guildhall front is on St Giles' Square, All Saints sits between
Mercers Row and George Row with its columns facing west, the Lift Tower stands inside the Tower Square ring, and the
station front faces Black Lion Hill. Not checked against a survey.

## Alignment check (29 Oct, build session 2)

Each model's ground outline was drawn over the map's OpenStreetMap buildings, seen from above.

- Barratt's, Hawkins, Tricker's, Crockett & Jones, Manfield: front edges sit on the mapped building fronts; no change.
- True-Form: factory front on Stimpson Avenue as mapped; Sears House front on Adnitt Road matches the Geograph
  photo's subject point (52.245337, -0.875834). The HER point is about 26 m further north, inside the site. No change.
- St James' Works: moved 13 m north-east along Vicarage Road (origin -0.915982, 52.243324; was -0.91613,
  52.24325). The works is demolished and no building is mapped, but OSM still holds its plot (way 113952834,
  landuse=industrial, traced from Bing in 2011): 80 m along Vicarage Road by 53 m deep, at the Baring Road corner.
  The model's front already matched the plot's front; it now starts at the plot's west edge, and its centre matches
  the HER centre along the road. Which part of the plot the 61 m building filled is still a guess.

## St James' Works v2 (31 Oct, Claude)

| `huttons-model-v2-web.glb` | `out/reconstruction/huttons/huttons-model-v2.glb` (`build_huttons_v2.py`) | 0.92 MB -> 0.18 MB |

Front rebuilt from Steve's photo of 31 Oct; east block and yard from Google Earth (April 2017). Same origin as v1.
| `barratt-model-v4-web.glb` | `out/reconstruction/barratt-model-v4.glb` (`build_barratt_v4.py`, Claude, 31 Oct) | 8.12 MB -> 1.33 MB |

Barratt's v4: Codex's v3 front unchanged, plus the side, back, roof, painted north end and the parapet lettering, from
Steve's photos (31 Oct) and Google Earth views.
| `speedwell-works-model-v3-web.glb` | `out/reconstruction/speedwell-works/speedwell-works-model-v3.glb` (`build_speedwell_v3.py`, Claude, 31 Oct) | 8.77 MB -> 1.35 MB |
| `true-form-model-v2-web.glb` | `out/reconstruction/true-form/true-form-model-v2.glb` (`build_true_form_v2.py`, Claude, 31 Oct) | 2.08 MB -> 0.37 MB |
| `hawkins-model-v4-web.glb` | `out/reconstruction/hawkins/hawkins-model-v4.glb` (`build_hawkins_v4.py`, Claude, 31 Oct) | 4.08 MB -> 0.75 MB |
| `true-form-model-v3-web.glb` | `out/reconstruction/true-form/true-form-model-v3.glb` (`build_true_form_v3.py`, Claude, 31 Oct) | roof closed; Sears House back, ends and roof |
| `hawkins-model-v5-web.glb` | `out/reconstruction/hawkins/hawkins-model-v5.glb` (`build_hawkins_v5.py`, Claude, 31 Oct) | corner range matched to the card photo |
| `manfield-model-v3-web.glb` | `out/reconstruction/manfield/manfield-model-v3.glb` (`build_manfield_v3.py`, Claude, 31 Oct) | 3.2 MB -> 0.53 MB; front building only |

## Rebuilds to the Church's standard (31 Oct evening - 1 Nov, Claude; shared kit out/reconstruction/lm_build.py)

| File | From | Web size |
|---|---|---|
| `hawkins-model-v6-web.glb` | `out/reconstruction/hawkins/build_hawkins_v6.py` | 3.6 MB |
| `hawkins-model-v7-web.glb` | `out/reconstruction/hawkins/build_hawkins_v7.py` (Claude, 2 Nov) | 3.74 MB; Dunster end wall, doorcase, warrant plaque |
| `true-form-model-v4-web.glb` | `out/reconstruction/true-form/build_true_form_v4.py` | 1.2 MB |
| `manfield-model-v4-web.glb` | `out/reconstruction/manfield/build_manfield_v4.py` | 0.9 MB |
| `huttons-model-v3-web.glb` (St James' Works) | `out/reconstruction/huttons/build_huttons_v3.py` | 0.6 MB |
| `barratt-model-v5-web.glb` | `out/reconstruction/build_barratt_v5.py` | 1.7 MB |
| `speedwell-works-model-v4-web.glb` | `out/reconstruction/speedwell-works/build_speedwell_v4.py` | 1.3 MB |
| `churchs-model-v5-web.glb` | `out/reconstruction/churchs/build_churchs_v5.py` | 3.2 MB |
| `globe-leather-works-model-v4-web.glb` | `out/reconstruction/globe-leather-works/build_globe_v4.py` | 0.6 MB |
| `express-boot-model-v3-web.glb` | `out/reconstruction/express-boot/build_express_v3.py` (Codex v2 + Claude fixes) | 2.1 MB |
| `crockett-jones-model-v3-web.glb` | `out/reconstruction/crockett-jones/build_crockett_jones_v3.py` | 1.2 MB; rebuilt 1 Nov: corner roof hips no longer cross (flicker fix). |
| `trickers-model-v3-web.glb` | `out/reconstruction/trickers/build_trickers_v3.py` | 0.49 MB |

Each has side-by-side comparisons with its reference pictures in its work folder; older versions are kept.
