"""True-Form: model v4 (Claude, 31 Oct 2026, evening). A full rebuild to the Church's v3 standard with the shared kit
(../lm_build.py): real window openings with reveals, brick joints as geometry on every brick face, separate dressings.
Run: blender -b -P build_true_form_v4.py

From Steve's Google Earth views (reference/steve-google-earth-31oct-01..09), Chris Allen's Geograph 8418813 (Sears House)
and the HER (MNN172422: 1920s, four storeys, blue-brick base, nine bays plus three; MNN172423: Sears House, 1913, three
storeys, nine bays).
- Stimpson Avenue block: twelve bays between brick piers, two windows a bay on each of four floors, stone sill bands,
  piers rising through the parapet to stone caps; today's tall slate roof with a row of dormers on each slope (GE 03,
  06, 07); on the back, open access galleries at each floor between three rendered stair towers with gabled tops (GE 04-07;
  v3 had two towers and no galleries); plain brick ends with windows.
- Sears House: nine bays between tall brick pilasters that rise above the cornice to stone caps, paired windows with
  pale spandrel panels between the floors, a stone centrepiece with banded piers, an arched doorway and a curved
  pediment (Geograph 8418813, GE 08); white-rendered ends and back with windows, slate roof with gable ends (GE 08, 09).
Same origin and axes as v1-v3: +X along Stimpson Avenue (south-south-east), +Y into the site, origin at the middle of
the Stimpson Avenue front. Sears House stands about 110 m away on Adnitt Road; the gap is estimated, as before.
"""
import bpy, math, sys
from pathlib import Path
P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from lm_build import *

reset_scene()
materials({
    'brick': ('1920s orange red brick', (.46, .19, .12)),
    'mortar': ('1920s brick joints', (.28, .115, .075)),
    'obrick': ('Sears House red brick', (.39, .13, .09)),
    'omortar': ('Sears House brick joints', (.24, .08, .055)),
    'blue': ('Blue brick base', (.17, .18, .18), .7),
    'stone': ('Pale stone dressings', (.76, .70, .58)),
    'cream': ('Cream faience panels', (.82, .78, .66)),
    'render': ('White render', (.80, .79, .75), .85),
    'prender': ('Stair towers - pale render', (.64, .58, .48), .85),
    'concrete': ('Gallery slabs - concrete', (.55, .54, .51)),
    'frame': ('White window frames', (.82, .82, .79)),
    'rail': ('Dark railings', (.10, .10, .10), .5),
    'glass': ('Window glass - matt grey', (.20, .235, .235), .5),
    'roof': ('Slate roof', (.19, .20, .205)),
    'ridge': ('Lead ridges', (.29, .30, .30), .6),
    'gutter': ('Cast iron gutters', (.08, .08, .08), .5),
    'door': ('Dark painted door', (.13, .14, .14)),
})
B = Builder()
root = bpy.data.objects.new('TRUE FORM FACTORY AND SEARS HOUSE - ARTISTS IMPRESSION V4', None); bpy.context.collection.objects.link(root)
root['label'] = "Artist's impression: modelled from photos"
root['source'] = 'Northamptonshire HER MNN172422, MNN172423; Chris Allen Geograph 8418813; Steve Hodges Google Earth views, 31 Oct 2026'

# ======================================================================================================================
# Stimpson Avenue block
L, R, DEP, TOP = -25.2, 25.2, 14.0, 14.3
W_ = R - L; bay = W_ / 12; PAR = TOP + .75
FZ = [(1.15, 3.6), (4.5, 6.95), (7.85, 10.3), (11.2, 13.65)]   # tall windows with a transom (GE 03)
Ff = Frame.along(B, (L, 0), (R, 0), inside='left')
ops = []; cov = []
for i in range(13):
    u = i * bay; a, b = max(0, u - .32), min(W_, u + .32)
    Ff.pier('Stimpson piers', 'brick', a, b, .9, PAR, proj=.24, covers=[(a, b, z, z + .12) for z in (4.03, 7.38, 10.73)] + [(a, b, TOP - .05, TOP + .17)])
    Ff.box('Stimpson pier caps', 'stone', a - .06, b + .06, -.31, .06, PAR, PAR + .18)
    cov.append((a, b, .9, PAR))
for i in range(12):
    c = (i + .5) * bay
    for f, (z0, z1) in enumerate(FZ):
        for dx in (-bay / 4, bay / 4):
            o = Opening(c + dx - .72, c + dx + .72, z0, z1); ops.append(o)
            Ff.window('Stimpson window', o, R=.22, cols=2, rows=3, frame='frame', sill='stone', mullion_every=1)
            Ff.arch_ring('Stimpson brick heads', 'brick', o, depth=.23)
            cov.append((o.u0 - .11, o.u1 + .11, z1, z1 + .23))
for z in (4.03, 7.38, 10.73):
    Ff.box('Stimpson stone bands', 'stone', 0, W_, -.26, .02, z, z + .12); cov.append((0, W_, z, z + .12))
Ff.box('Stimpson blue base', 'blue', -.05, W_ + .05, -.12, .02, 0, .82)
Ff.box('Stimpson base course', 'stone', -.05, W_ + .05, -.2, .02, .82, .95)
Ff.box('Stimpson cornice band', 'stone', -.05, W_ + .05, -.28, .02, TOP - .05, TOP + .17); cov.append((0, W_, TOP - .05, TOP + .17))
Ff.wall('Stimpson front wall face', 'brick', 0, W_, .95, PAR, ops, covers=cov)
Ff.box('Stimpson parapet coping', 'stone', -.05, W_ + .05, -.08, .45, PAR - .02, PAR + .1)
# Ends: plain brick with three windows a floor.
for x0, inside in ((L, 'right'), (R, 'left')):
    Fe = Frame.along(B, (x0, 0), (x0, DEP), inside=inside)
    ops = []
    for f, (z0, z1) in enumerate(FZ):
        for c in (3.2, 7.0, 10.8):
            o = Opening(c - .65, c + .65, z0, z1); ops.append(o)
            Fe.window('Stimpson end windows', o, R=.22, cols=2, rows=3, frame='frame', sill='stone')
            Fe.arch_ring('Stimpson end heads', 'brick', o, depth=.23)
    Fe.box('Stimpson end base', 'blue', 0, DEP, -.1, .02, 0, .82)
    Fe.wall('Stimpson end wall face', 'brick', 0, DEP, .82, PAR, ops, covers=[(o.u0 - .11, o.u1 + .11, o.z1, o.z1 + .23) for o in ops])
# Roof: tall slate roof behind the parapet, dormers on both slopes; brick gable ends.
RID = 19.2; EZ = PAR - .2; RISE = RID - EZ
Fr = Frame(B, (L, 0), (1, 0), (0, 1))
gable_roof(B, Fr, 'Stimpson roof', 0, W_, .4, DEP - .4, EZ, RISE, over=.1, end_over=-.05)
for u0, u1, inside in ((0, .35, 'right'), (W_ - .35, W_, 'left')):
    Fg = Frame.along(B, (L + (u0 if inside == 'right' else u1), 0), (L + (u0 if inside == 'right' else u1), DEP), inside=inside)
    tri = [(0, PAR), (DEP, PAR), (DEP / 2, RID)]   # a coped parapet gable, standing just proud of the slates
    Fg.wall('Stimpson roof gable ends', 'brick', 0, DEP, PAR, RID, outline=tri)
    Fg.box('Stimpson gable coping', 'stone', -.05, DEP + .05, -.05, .38, PAR, PAR + .08) if False else None
    for a, b in (((.2, EZ + .1), (DEP / 2, RID + .1)), ((DEP / 2, RID + .1), (DEP - .2, EZ + .1))):
        Fg.bar('Stimpson gable coping', 'stone', a, b, .2, -.08, .38)
slope = RISE / (DEP / 2 - .4)
for side in (-1, 1):
    n = 20 if side < 0 else 0   # the back slope has roof vents only (GE 06)
    for k in range(n):
        c = 1.6 + k * (W_ - 3.2) / (n - 1)
        d_face = 1.9 if side < 0 else DEP - 1.9; zf = EZ + (1.9 - .4) * slope
        Fd = Frame(B, Fr.P(c - .85, d_face, 0)[:2], (1, 0), (0, -side))   # dormer front faces out of its slope
        cheek_d = 2.0
        Fd.box('Stimpson dormer cheeks', 'brick', 0, .12, 0, cheek_d, zf - .3, zf + 1.45)
        Fd.box('Stimpson dormer cheeks', 'brick', 1.58, 1.7, 0, cheek_d, zf - .3, zf + 1.45)
        o = Opening(.12, 1.58, zf - .1, zf + 1.3)
        Fd.wall('Stimpson dormer faces', 'brick', 0, 1.7, zf - .3, zf + 1.45, [o], reveal=.1, joints=False)
        Fd.window('Stimpson dormer windows', o, R=.14, cols=2, rows=2, frame='frame', sill=None)
        Fd.box('Stimpson dormer roofs', 'ridge', -.1, 1.8, -.1, cheek_d + .1, zf + 1.45, zf + 1.57)
# The back: galleries at each floor between three rendered stair towers (Steve's Google Earth 04-07).
Fb = Frame.along(B, (R, DEP), (L, DEP), inside='left')
TW = [(0.0, 7.4), (21.5, 28.9), (36.0, 43.4)]
ops = []; cov = [(a, b, 0, PAR) for a, b in TW]
for i in range(12):
    c = (i + .5) * bay
    if any(a - .6 < c < b + .6 for a, b in TW): continue
    for f, (z0, z1) in enumerate(FZ):
        o = Opening(c - 1.1, c - .2, z0 - .7 if f else .15, z1); ops.append(o); Fb.door('Gallery doors', o, R=.18, m='door', panels=False)
        o = Opening(c + .15, c + 1.45, z0, z1); ops.append(o); Fb.window('Gallery windows', o, R=.2, cols=2, rows=3, frame='frame', sill='stone')
Fb.wall('Stimpson back wall face', 'brick', 0, W_, 0, PAR, ops, covers=cov + [(o.u0 - .1, o.u1 + .1, o.z1, o.z1 + .2) for o in ops])
for o in ops: Fb.box('Stimpson back heads', 'concrete', o.u0 - .1, o.u1 + .1, -.03, .02, o.z1, o.z1 + .2)
spans = []; x = 0.0
for a, b in TW: spans.append((x, a)); x = b
spans.append((x, W_))
for a, b in spans:
    if b - a < 1: continue
    for f in range(1, 4):
        z = FZ[f][0] - .75
        Fb.box('Gallery slabs', 'concrete', a, b, -1.6, 0, z - .22, z)
        Fb.box('Gallery parapet rails', 'rail', a, b, -1.62, -1.56, z + .95, z + 1.02)
        n = int((b - a) / .14)
        for k in range(n + 1): Fb.box('Gallery railings', 'rail', a + k * (b - a) / n - .012, a + k * (b - a) / n + .012, -1.6, -1.57, z, z + .95)
        for k in range(int((b - a) / 4.2) + 1):
            uu = a + .2 + k * (b - a - .4) / max(1, int((b - a) / 4.2))
            Fb.box('Gallery posts', 'concrete', uu - .15, uu + .15, -1.55, -1.25, 0 if f == 1 else z - 3.35, z - .22)
for a, b in TW:  # stair towers: brick base, pale render above, gabled top with a round window
    Ft = Frame.along(B, Fb.P(a, -4.0, 0)[:2], Fb.P(b, -4.0, 0)[:2], inside='left')
    tw = b - a; TT = 18.2
    ops = [Opening(tw / 2 - .45, tw / 2 + .45, z, z + 1.3) for z in (2.0, 5.35, 8.7, 12.05, 15.0)]
    for o in ops: Ft.window('Tower windows', o, R=.15, cols=2, rows=2, frame='frame', sill='concrete')
    Ft.wall('Tower render base', 'prender', 0, tw, 0, 3.6, [o for o in ops if o.z1 < 3.6], joints=False)
    Ft.wall('Tower render', 'prender', 0, tw, 3.6, TT + 2.2, [o for o in ops if o.z0 > 3.6], outline=[(0, 3.6), (tw, 3.6), (tw, TT), (tw / 2, TT + 2.2), (0, TT)], joints=False)
    Ft.ring('Tower round windows', 'concrete', tw / 2, TT + .7, .32, .45, -.08, 0, n=16)
    Ft.prism('Tower round windows glass', 'glass', [(tw / 2 + .32 * math.cos(2 * math.pi * j / 16), TT + .7 + .32 * math.sin(2 * math.pi * j / 16)) for j in range(16)], .02, .05)
    for s_, (p, q) in ((1, (a, -4.0)), (-1, (b, -4.0))):
        Fs = Frame.along(B, Fb.P(p, 0, 0)[:2], Fb.P(p, -4.0, 0)[:2], inside='left' if s_ > 0 else 'right')
        Fs.wall('Tower sides', 'prender', 0, 4.0, 3.6, TT, joints=False)
        Fs.wall('Tower sides base', 'prender', 0, 4.0, 0, 3.6, joints=False)
    Frt = Frame(B, Fb.P(a, 0, 0)[:2], Fb.t, Fb.i)
    gable_roof(B, Frame(B, Fb.P(a + tw / 2, 0, 0)[:2], (-Fb.i[0], -Fb.i[1]), Fb.t), 'Tower roofs', -.3, 4.3, -tw / 2, tw / 2, TT, 2.2, over=.25, end_over=0)
B.beam('Stimpson ridge chimney', 'brick', Fr.P(W_ / 2, DEP / 2, RID - 1), Fr.P(W_ / 2, DEP / 2, RID + 1.4), w=1.1, h=1.1, lift=0) if False else None
Fr.box('Stimpson chimney', 'brick', W_ / 2 - .6, W_ / 2 + .6, DEP / 2 - .9, DEP / 2 + .9, RID - 1, RID + 1.4)
Fr.box('Stimpson chimney cap', 'stone', W_ / 2 - .7, W_ / 2 + .7, DEP / 2 - 1.0, DEP / 2 + 1.0, RID + 1.4, RID + 1.55)

# ======================================================================================================================
# Sears House (1913), Adnitt Road. Front faces +X at x = 87, from y = 40.25 to 71.75.
FRONT, BACK, Y0, Y1 = 87.0, 74.0, 40.25, 71.75
SW = Y1 - Y0; sb = SW / 9; SEZ = 11.4; SDEP = FRONT - BACK
Fs = Frame.along(B, (FRONT, Y0), (FRONT, Y1), inside='left')
SF = [(1.05, 3.45), (4.55, 6.95), (8.05, 10.45)]
ops = []; cov = []
for i in range(10):  # tall pilasters rising above the cornice to stone caps
    u = i * sb; a, b = max(0, u - .3), min(SW, u + .3)
    if i in (4, 5): continue   # the stone centrepiece takes their place
    Fs.pier('Sears pilasters', 'obrick', a, b, .75, SEZ + 1.0, proj=.3, mortar='omortar', covers=[(a, b, SEZ - .3, SEZ + .02)])
    Fs.box('Sears pilaster caps', 'stone', a - .06, b + .06, -.38, .05, SEZ + 1.0, SEZ + 1.25)
    Fs.box('Sears pilaster cap tops', 'stone', a + .04, b - .04, -.3, -.02, SEZ + 1.25, SEZ + 1.45)
    cov.append((a, b, .75, SEZ + 1.0))
for i in range(9):
    c = (i + .5) * sb
    if i == 4:
        continue
    for f, (z0, z1) in enumerate(SF):
        o = Opening(c - .9, c + .9, z0, z1); ops.append(o)   # one wide window a bay (Geograph 8418813)
        Fs.window('Sears windows', o, R=.2, cols=3, rows=4, frame='frame', sill=None, mullion_every=None)
        if f < 2:
            Fs.box('Sears cream spandrel panels', 'cream', c - 1.0, c + 1.0, -.05, .02, z1 + .05, SF[f + 1][0] - .05)
            cov.append((c - 1.0, c + 1.0, z1 + .05, SF[f + 1][0] - .05))
        else:
            Fs.box('Sears window heads', 'cream', c - 1.0, c + 1.0, -.05, .02, z1, z1 + .3); cov.append((c - 1.0, c + 1.0, z1, z1 + .3))
    Fs.box('Sears sills', 'cream', c - 1.0, c + 1.0, -.08, .02, .85, 1.05)
    cov.append((c - 1.0, c + 1.0, .85, 1.05))
# Stone centrepiece: banded piers, arched doorway, windows over, curved pediment (Geograph 8418813, GE 08).
cc = 4.5 * sb; cw = 1.75
dO = Opening(cc - .85, cc + .85, .75, 2.9, 'round'); ops.append(dO)
Fs.door('Sears doorway', dO, R=.4, m='door', panels=False)
Fs.window('Sears doorway fanlight', Opening(cc - .8, cc + .8, 2.95, 2.95 + .0001, 'flat'), R=.38, cols=1, rows=1, sill=None) if False else None
Fs.arch_ring('Sears doorway arch', 'stone', dO, depth=.4, proj=.12, joint_mat='omortar')
Fs.box('Sears doorway keystone', 'stone', cc - .2, cc + .2, -.2, .02, dO.top + .1, dO.top + .65)
for f, (z0, z1) in enumerate(SF[1:]):
    o = Opening(cc - .65, cc + .65, z0, z1, 'round' if f == 1 else 'flat'); ops.append(o)
    Fs.window('Sears centre windows', o, R=.24, cols=2, rows=4, frame='frame', sill='stone', arch_rows=2)
    Fs.arch_ring('Sears centre window surrounds', 'stone', o, depth=.2, proj=.1)
for sgn in (-1, 1):
    a = cc + sgn * cw - .32; b = a + .64
    z = .75; k = 0
    while z < SEZ + .5:
        Fs.box('Sears centre banded piers', 'stone' if k % 2 == 0 else 'obrick', a, b, -.36, .02, z, z + .45); z += .45; k += 1
    Fs.box('Sears centre pier caps', 'stone', a - .08, b + .08, -.44, .05, SEZ + .5, SEZ + .75)
cops = [o for o in ops if cc - cw < o.c < cc + cw]
Fsc = Frame(B, Fs.P(0, -.12, 0)[:2], Fs.t, Fs.i)   # the stone face stands 12 cm proud, with the openings cut through
Fsc.wall('Sears centre stone face', 'stone', cc - cw + .32, cc + cw - .32, .75, SEZ + .5, cops, reveal=.12, joints=False)
cov.append((cc - cw - .4, cc + cw + .4, .75, SEZ + 3))
Fs.box('Sears cornice', 'stone', -.05, SW + .05, -.32, .02, SEZ - .3, SEZ + .02)
Fs.box('Sears cornice shadow', 'cream', -.05, SW + .05, -.2, .02, SEZ - .45, SEZ - .3)
cov += [(0, SW, SEZ - .45, SEZ + .02)]
Fs.box('Sears blue base', 'blue', -.05, SW + .05, -.1, .02, 0, .75)
Fs.wall('Sears front wall face', 'obrick', 0, SW, .75, SEZ + .6, ops, covers=cov, mortar='omortar')
Fs.box('Sears parapet coping', 'stone', -.05, SW + .05, -.1, .4, SEZ + .55, SEZ + .66)
# Curved pediment over the centre: a segmental top with scrolls, carried on the banded piers.
ped = Opening(cc - cw, cc + cw, SEZ + .75, SEZ + .75, 'seg', 1.4)
Fs.prism('Sears pediment face', 'stone', ped.outline(18), -.2, .05)
Fs.arch_ring('Sears pediment moulding', 'stone', ped, depth=.22, proj=.32)
Fs.box('Sears pediment base', 'stone', cc - cw - .2, cc + cw + .2, -.4, .05, SEZ + .62, SEZ + .82)
Fs.ring('Sears pediment roundel', 'cream', cc, SEZ + 1.55, .3, .45, -.28, -.18, n=18)
Fs.box('Sears pediment finial', 'stone', cc - .16, cc + .16, -.25, .05, ped.top + .2, ped.top + .75)
for sgn in (-1, 1):
    pts = []
    for j in range(30):
        t = j / 29; ang = sgn * (math.pi * .5 + math.pi * 2.6 * t); rad = .38 * (1 - t) + .06 * t
        pts.append((cc + sgn * (cw - .1) + rad * math.cos(ang), SEZ + 1.18 + rad * math.sin(ang)))
    for a, b in zip(pts, pts[1:]): Fs.bar('Sears pediment scrolls', 'stone', a, b, .09, -.36, -.18)
# Ends and back: white render with windows (GE 08, 09); slate roof with rendered gable ends.
RZ, RR = SEZ + .55, 15.6
for y, inside, n in ((Y0, 'right', 3), (Y1, 'left', 3)):
    Fe = Frame.along(B, (FRONT, y), (BACK, y), inside=inside)
    ops = [Opening(c - .55, c + .55, z0, z0 + 1.7) for c in (3.0, 6.5, 10.0) for z0, _ in SF]
    for o in ops: Fe.window('Sears end windows', o, R=.18, cols=2, rows=3, frame='frame', sill='render')
    Fe.wall('Sears rendered ends', 'render', 0, SDEP, 0, RR, ops, outline=[(0, 0), (SDEP, 0), (SDEP, RZ), (SDEP / 2, RR), (0, RZ)], joints=False)
Fbk = Frame.along(B, (BACK, Y1), (BACK, Y0), inside='left')
ops = [Opening(1.3 + k * (SW - 2.6) / 11 - .55, 1.3 + k * (SW - 2.6) / 11 + .55, z0, z0 + 1.7) for k in range(12) for z0, _ in SF]
for o in ops: Fbk.window('Sears back windows', o, R=.18, cols=2, rows=3, frame='frame', sill='render')
Fbk.wall('Sears rendered back', 'render', 0, SW, 0, RZ, ops, joints=False)
Fsr = Frame(B, (FRONT, Y0), (0, 1), (-1, 0))
gable_roof(B, Fsr, 'Sears roof', 0, SW, -.0, SDEP, RZ, RR - RZ, over=.3, end_over=.15)
Fsr.box('Sears gutter', 'gutter', 0, SW, -.45, -.3, RZ - .25, RZ - .05)

objects = B.finish(root, bevel={'stone', 'cream', 'blue'})
tris = export_glb(objects, root, P / 'true-form-model-v4.glb'); print('TRUE_FORM_V4_POLYS', tris)
cam = studio((30, 30, 6), key=(-60, -80, 90), fill=(140, -30, 80), rim=(40, 130, 100))
for name, loc, tgt, lens in (('front', (-75, -45, 30), (0, 7, 9), 40), ('back', (55, 75, 40), (0, 10, 9), 40),
                             ('sears-front', (125, 30, 25), (80, 56, 7), 40), ('sears-back', (40, 30, 30), (80, 56, 6), 40)):
    shot(cam, loc, tgt, lens, P / ('true-form-model-v4-%s.png' % name))
bpy.ops.wm.save_as_mainfile(filepath=str(P / 'true-form-model-v4.blend'))
print('TRUE_FORM_V4_READY', len(objects))
