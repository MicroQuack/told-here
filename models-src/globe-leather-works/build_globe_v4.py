"""Globe Leather Works, Dunster Street: model v4 (Claude, 1 Nov 2026; v3 with the centre ground floor fixed). A rebuild to the Church's v3 standard.
Run: blender -b -P build_globe_v4.py

Read from Steve's Street View 30 and 31 (the whole front with both neighbours), his Google Earth 27-29, Hawkins'
reference 21-23 (which show Globe) and Codex's 01-04; Historic England 1390678 for storeys and the carriage entrance
"at the far right". Seen from Dunster Street, east (left) to west (right):
  L  a lower east bay (two windows a floor, parapet just over the first floor);
  A  a plain gable with stepped kneelers: four windows on the upper floors, three on the ground floor;
  B  the ornate centre: canted brick piers banded in stone rising to pinnacles, banded pilasters between four windows,
     a shaped gable with four small attic lights, three ground-floor windows and a round window at its west end;
  C  a gable with kneelers over the columned stone doorcase: four windows a floor;
  W  the carriage arch, with a recessed modern balcony and a dark canopy above; it meets Hawkins' Dunster Street range.
Three storeys over a basement whose windows sit at pavement level; the doorcase stands at the top of steps.
Roofs (Google Earth 27): a slate roof behind each front gable, running back into one hipped range across the back;
timber roof deck over W. Depths and the back are estimated.
Coordinates: metres; same origin and axes as v1/v2 (the map entry, with its 31 Oct origin fix): +X along Dunster Street
to the west, +Y south into the works, Z up. The front is Y = 0 from X -17.47 (east end) to X 17.48 (Hawkins).
"""
import bpy, math, sys
from pathlib import Path
P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from lm_build import *

s = reset_scene()
M = materials({
    'brick': ('Globe - orange red brick', (.53, .235, .13)),
    'mortar': ('Globe - brick joints', (.29, .13, .08)),
    'stone': ('Pale stone bands and dressings', (.72, .63, .48)),
    'frame': ('Painted window frames - white', (.80, .80, .77)),
    'grey': ('Painted doors - grey', (.42, .44, .45)),
    'door': ('Dark painted door', (.08, .09, .09)),
    'glass': ('Window glass - matt grey', (.20, .235, .235), .5),
    'roof': ('Welsh slate roof', (.19, .205, .21)),
    'ridge': ('Lead ridges and hips', (.29, .30, .30), .6),
    'lead': ('Flat roof - dark felt', (.16, .16, .16)),
    'gutter': ('Cast iron gutters and pipes', (.06, .06, .06), .5),
    'timber': ('Balcony timber - weathered', (.36, .27, .19)),
    'canopy': ('Balcony canopy - dark grey', (.10, .10, .11)),
})
B = Builder()
root = bpy.data.objects.new('GLOBE LEATHER WORKS - ARTISTS IMPRESSION V4', None); bpy.context.collection.objects.link(root)
root['label'] = "Artist's impression: modelled from photos"
root['source'] = ('Historic England 1390678; Chris Allen Geograph 8417663; Steve Hodges Google Street View and Earth views, '
                  '31 Oct 2026 (private reference, not copied)')

X0, X1 = -17.47, 17.48
F = Frame.along(B, (X0, 0), (X1, 0), inside='left')   # u = X + 17.47, d = Y (into the works)
uL, uA, uB0, uB1, uC, uW, uE = 0, 4.0, 12.6, 21.0, 21.0, 30.3, X1 - X0
pw = .7                                               # B's canted piers
ZE = 11.6                                             # parapet line
BAS, GRD, FST, SND = (.3, 1.7), (2.6, 4.9), (5.9, 7.9), (8.9, 10.6)   # window sill and springing heights
SILLS = (2.45, 5.75, 8.75)
DF, DB = 9.5, 18.5                                    # front ranges' depth; back of the works


def win(sec, c, w, zz, cols=3, rows=4, head='seg', rise=.14, arch=True, sill='stone'):
    o = Opening(c - w / 2, c + w / 2, zz[0], zz[1], head, rise if head != 'flat' else 0)
    F.window(sec + ' windows', o, R=.24, cols=cols, rows=rows, frame='frame', sill=sill)
    if arch: F.arch_ring(sec + ' brick arches', 'brick', o, depth=.22, proj=.02)
    return o


def arch_cov(ops): return [(o.u0 - .25, o.u1 + .25, o.z1, o.top + .25) for o in ops if o.rise > 0]


def bands(u0, u1, cov, zs=SILLS, h=.14, proj=.1, name='stone sill bands'):
    for z in zs:
        F.box(name, 'stone', u0, u1, -proj, .02, z - h, z); cov.append((u0, u1, z - h, z))


def coping(sec, pts, w=.3):
    for a, b in zip(pts, pts[1:]):
        F.bar(sec + ' coping', 'stone', (a[0], a[1] + .12), (b[0], b[1] + .12), w, -.16, .4)


# ---- L: lower east bay --------------------------------------------------------------------------------------------
ZL = 9.8
ops = [win('East bay', 2.2, 1.3, FST, rows=3), win('East bay', 2.2, 1.3, BAS, rows=2)]
cov = arch_cov(ops); bands(uL, uA, cov, zs=(5.75,))
F.box('East bay stone panel', 'stone', 1.2, 3.2, -.06, .02, 3.0, 3.9); cov.append((1.2, 3.2, 3.0, 3.9))
F.wall('East bay wall face', 'brick', uL, uA, 0, ZL, ops, covers=cov)
coping('East bay', [(uL, ZL), (uA, ZL)])

# ---- A: plain gable -----------------------------------------------------------------------------------------------
aA = 15.6; cA = (uA + uB0) / 2; bay = (uB0 - uA) / 4
cs = [uA + bay * (i + .5) for i in range(4)]
ops = [win('Gable A', c, 1.25, SND, rows=3) for c in cs] + [win('Gable A', c, 1.3, FST, rows=4) for c in cs]
ops += [win('Gable A', cs[i], 1.45, GRD, cols=4, rows=5) for i in (0, 1, 3)]
ops += [win('Gable A', cs[i], 1.45, BAS, cols=4, rows=3) for i in (0, 1, 3)]
ops.append(win('Gable A attic', cA, .6, (12.9, 13.6), cols=2, rows=2, head='flat', arch=False))
cov = arch_cov(ops); bands(uA, uB0, cov)
outA = [(uA, 0), (uB0, 0), (uB0, ZE), (cA, aA), (uA, ZE)]
F.wall('Gable A wall face', 'brick', uA, uB0, 0, aA, ops, outline=outA, covers=cov)
coping('Gable A', [(uA + .45, ZE + .35), (cA, aA), (uB0 - .45, ZE + .35)])
for u in (uA, uB0 - .6):
    F.box('Gable A kneelers', 'stone', u, u + .6, -.18, .4, ZE - .2, ZE + .45)
    F.box('Gable A kneeler steps', 'brick', u + (.15 if u == uA else 0), u + (.6 if u == uA else .45), -.12, .4, ZE + .45, ZE + 1.1)

# ---- B: the ornate centre -----------------------------------------------------------------------------------------
b0, b1 = uB0 + pw, uB1 - pw; bayB = (b1 - b0) / 4; csB = [b0 + bayB * (i + .5) for i in range(4)]
ZG = 13.6; aB = 16.3
ops = [win('Centre', c, 1.15, SND, rows=3, head='flat', arch=False) for c in csB]
ops += [win('Centre', c, 1.2, FST, rows=4, head='flat', arch=False) for c in csB]
ops += [win('Centre', c, .5, (12.2, 12.95), cols=2, rows=2, head='flat', arch=False) for c in csB]
gB = csB[:3]   # v4: ground floor and basement in the first three bays; the round window has the fourth (SV 31)
ops += [win('Centre', c, 1.25, GRD, cols=4, rows=5, head='flat', arch=False) for c in gB]
ops += [win('Centre', c, 1.25, BAS, cols=4, rows=3) for c in gB]
cov = arch_cov(ops)
for o in ops:   # stone lintels with a keystone over each flat head
    if o.rise == 0 and o.z1 < 12:
        F.box('Centre stone lintels', 'stone', o.u0 - .12, o.u1 + .12, -.1, .02, o.z1, o.z1 + .3); cov.append((o.u0 - .12, o.u1 + .12, o.z1, o.z1 + .3))
        c = (o.u0 + o.u1) / 2; F.box('Centre keystones', 'stone', c - .12, c + .12, -.14, .02, o.z1, o.z1 + .42)
bands(b0, b1, cov, zs=SILLS + (11.75,), h=.16)
for z in (5.25, 8.35):  # broad stone strings between floors
    F.box('Centre stone strings', 'stone', b0, b1, -.08, .02, z, z + .22); cov.append((b0, b1, z, z + .22))
for k in range(1, 4):  # banded pilasters between the windows
    u = b0 + bayB * k
    F.pier('Centre pilasters', 'brick', u - .17, u + .17, 5.47, 11.6, proj=.12); cov.append((u - .17, u + .17, 5.47, 11.6))
    F.box('Centre pilaster corbels', 'stone', u - .24, u + .24, -.2, .02, 4.2, 5.25); cov.append((u - .24, u + .24, 4.2, 5.25))
    for z in [5.6 + .55 * j for j in range(11)]:
        F.box('Centre pilaster bands', 'stone', u - .19, u + .19, -.15, .02, z, z + .16)
# round window on its own in the west bay of the ground floor, level with the top of the windows (SV 31)
rc, rz = csB[3], 4.0
F.ring('Centre round window', 'stone', rc, rz, .42, .6, -.12, .05, n=24)
F.prism('Centre round window glass', 'glass', [(rc + .42 * math.cos(2 * math.pi * j / 20), rz + .42 * math.sin(2 * math.pi * j / 20)) for j in range(20)], -.03, -.01)
cov.append((rc - .6, rc + .6, rz - .6, rz + .6))
outB = [(b0, 0), (b1, 0), (b1, ZG), (b1 - 1.3, ZG + 1.6), (b1 - 2.0, aB), (b0 + 2.0, aB), (b0 + 1.3, ZG + 1.6), (b0, ZG)]
F.wall('Centre wall face', 'brick', b0, b1, 0, aB, ops, outline=outB, covers=cov)
coping('Centre gable', [outB[7], outB[6], outB[5], outB[4], outB[3], outB[2]], w=.34)
F.box('Centre gable top', 'stone', b0 + 2.1, b1 - 2.1, -.2, .35, aB + .1, aB + .35)
F.prism('Centre gable crest', 'stone', [(b0 + 2.6, aB + .35), (b1 - 2.6, aB + .35), ((b0 + b1) / 2, aB + 1.05)], -.18, .3)
for z in (ZG - .1, ZG + 1.5):
    F.box('Centre gable bands', 'stone', b0, b1, -.08, .02, z, z + .16)
for u0, u1 in ((uB0, b0), (b1, uB1)):  # canted piers banded in stone, rising to pinnacles
    F.prism('Centre canted piers', 'brick', [(u0, 0), (u1, 0), (u1, ZG + .3), (u0, ZG + .3)], -.32, .3)
    F.joints('Centre pier joints', u0, u1, 0, ZG + .3, d=-.326)
    for z in [.6 + .62 * j for j in range(22)]:
        F.box('Centre pier stone bands', 'stone', u0 - .03, u1 + .03, -.36, .3, z, z + .2)
    F.box('Centre pinnacle shafts', 'stone', u0 + .1, u1 - .1, -.24, .22, ZG + .3, ZG + 1.4)
    uc = (u0 + u1) / 2
    F.prism('Centre pinnacle caps', 'stone', [(u0 + .05, ZG + 1.4), (u1 - .05, ZG + 1.4), (uc, ZG + 2.3)], -.28, .26)

# ---- C: gable over the doorcase -----------------------------------------------------------------------------------
aC = 15.4; cC = (uC + uW) / 2; bayC = (uW - uC) / 4; csC = [uC + bayC * (i + .5) for i in range(4)]
ops = [win('Gable C', c, 1.2, SND, rows=3) for c in csC] + [win('Gable C', c, 1.25, FST, rows=4) for c in csC]
ops += [win('Gable C', csC[0], 1.3, (2.6, 4.55), cols=3, rows=4, head='flat', arch=False)]
ops += [win('Gable C', c, 1.05, (2.75, 4.55), cols=2, rows=4, head='flat', arch=False) for c in csC[2:]]
ops += [win('Gable C', c, 1.0, (.4, 1.3), cols=3, rows=2) for c in csC[2:]]
ops.append(win('Gable C attic', cC, .55, (12.8, 13.5), cols=2, rows=2, head='flat', arch=False))
dc = csC[1]; dop = Opening(dc - .62, dc + .62, .6, 4.4); ops.append(dop)
F.door('Doorcase door', Opening(dc - .62, dc + .62, .6, 2.9), R=.3, m='door', panels=False)
F.window('Doorcase door glazing', Opening(dc - .55, dc + .55, 1.6, 2.85), R=.26, cols=2, rows=3, frame='door', sill=None)
F.window('Doorcase fanlight', Opening(dc - .62, dc + .62, 2.95, 4.4), R=.26, cols=3, rows=2, frame='door', sill=None)
cov = arch_cov(ops); bands(uC, uW, cov, zs=(5.75, 8.75))
for u in (dc - 1.05, dc + .7):  # stone columns and the entablature
    F.box('Doorcase columns', 'stone', u, u + .35, -.32, .02, .6, 4.65); cov.append((u, u + .35, .6, 4.65))
F.box('Doorcase entablature', 'stone', uC, uW, -.18, .02, 4.65, 5.1); cov.append((uC, uW, 4.65, 5.1))
F.box('Doorcase cornice', 'stone', dc - 1.25, dc + 1.25, -.42, .02, 4.65, 5.3)
for c in (csC[0], csC[2], csC[3]):
    w = 1.3 if c == csC[0] else 1.05
    F.box('Gable C window surrounds', 'stone', c - w / 2 - .12, c + w / 2 + .12, -.06, .02, 2.45, 2.6)
for j in range(3):
    F.box('Doorcase steps', 'stone', dc - 1.0 + .0, dc + 1.0, -.95 + .3 * j, .02, .2 * j, .2 * (j + 1))
outC = [(uC, 0), (uW, 0), (uW, ZE), (cC, aC), (uC, ZE)]
F.wall('Gable C wall face', 'brick', uC, uW, 0, aC, ops, outline=outC, covers=cov)
coping('Gable C', [(uC + .45, ZE + .35), (cC, aC), (uW - .45, ZE + .35)])
for u in (uC, uW - .6):
    F.box('Gable C kneelers', 'stone', u, u + .6, -.18, .4, ZE - .2, ZE + .45)

# ---- W: carriage arch and the balcony bay --------------------------------------------------------------------------
ZW = 11.1; ca = Opening(uW + .7, uE - .6, 0, 3.4, 'seg', .45); rec = Opening(uW + .3, uE - .3, 5.4, 10.4)
F.wall('Carriage bay wall face', 'brick', uW, uE, 0, ZW, [ca, rec], reveal=1.4,
       covers=[(ca.u0 - .3, ca.u1 + .3, ca.z1, ca.top + .35)])
F.arch_ring('Carriage arch ring', 'brick', ca, depth=.34, proj=.03)
F.door('Carriage doors', ca, R=1.2, m='grey')
F.box('Carriage arch passage soffit', 'brick', ca.u0, ca.u1, 0, 1.2, ca.top, ca.top + .1)
F.box('Balcony back wall', 'brick', rec.u0, rec.u1, 1.35, 1.45, rec.z0, rec.z1)
F.window('Balcony doors', Opening(rec.u0 + .5, rec.u1 - .5, 5.5, 7.6), R=1.38, cols=3, rows=2, frame='canopy', sill=None)
F.window('Balcony doors', Opening(rec.u0 + .5, rec.u1 - .5, 8.3, 10.2), R=1.38, cols=3, rows=2, frame='canopy', sill=None)
F.box('Balcony deck', 'timber', rec.u0, rec.u1, -.35, 1.35, 7.85, 8.0)
F.box('Balcony rail', 'timber', rec.u0, rec.u1, -.35, -.25, 8.0, 9.0)
for k in range(13):
    u = rec.u0 + (rec.u1 - rec.u0) * k / 12; F.box('Balcony rail boards', 'timber', u - .04, u + .04, -.36, -.24, 8.0, 9.0)
F.box('Balcony canopy', 'canopy', uW + .1, uE, -.6, 1.4, 10.4, ZW + .1)
F.box('Carriage bay coping', 'stone', uW, uE, -.12, .4, ZW, ZW + .12)

# ---- downpipes at the gable junctions --------------------------------------------------------------------------------
for u in (uA + .05, uB0 - .1, uB1 + .05, uW + .05):
    F.box('Rainwater pipes', 'gutter', u - .06, u + .06, -.4, -.28, 0, ZE)

# ---- roofs ------------------------------------------------------------------------------------------------------------
for u0, u1, apex in ((uA, uB0, aA), (b0, b1, ZG + 1.2), (uC, uW, aC)):
    Fr = Frame.along(B, (X0 + u0, 0), (X0 + u0, DF + 1.5), inside='right')
    gable_roof(B, Fr, 'Front range roofs', .35, DF + 1.5, 0, u1 - u0, ZE, apex - ZE - .35, over=.2, end_over=0)
Fb = Frame.along(B, (X0 + uA, DF), (X0 + uW, DF), inside='left')
gable_roof(B, Fb, 'Back range roof', 0, uW - uA, 0, DB - DF, ZE, 3.4, over=.3, hip=(True, True))
F.box('East bay flat roof', 'lead', uL, uA, 0, DB, ZL - .1, ZL)
F.box('Carriage bay roof deck', 'timber', uW, uE, 0, DB, ZW - .05, ZW + .05)
# v4: the west end was open from front to back (Steve, 1 Nov: you could see under the roofs from behind)
Fw = Frame.along(B, (X1, 0), (X1, DB), inside='left')
Fw.wall('West end wall', 'brick', 0, DB, 0, ZW, step=0)
Fw2 = Frame.along(B, (X0 + uW, DF), (X0 + uW, DB), inside='left')
Fw2.wall('Back range west side wall', 'brick', 0, DB - DF, ZW - .05, ZE, step=0)

# ---- ends and back (courses only) --------------------------------------------------------------------------------------
Fe = Frame.along(B, (X0, 0), (X0, DB), inside='right')
Fe.wall('East end wall', 'brick', 0, DB, 0, ZL, step=0)
Fe2 = Frame.along(B, (X0 + uA, 0), (X0 + uA, DB), inside='right')
Fe2.wall('East end upper wall', 'brick', 0, DB, ZL, ZE, step=0)
Fbk = Frame.along(B, (X1, DB), (X0, DB), inside='left')
ops = []
for k in range(14):
    c = (k + .5) * (uE / 14)
    for zz in (GRD, FST, SND):
        o = Opening(c - .6, c + .6, zz[0], zz[1], 'seg', .12); ops.append(o)
        Fbk.window('Back windows', o, R=.22, cols=3, rows=4, frame='frame', sill='stone')
Fbk.wall('Back wall', 'brick', 0, uE, 0, ZE, ops, step=0)
Fbk.box('Back gutter', 'gutter', 0, uE, -.3, -.1, ZE - .15, ZE + .05)

objects = B.finish(root, bevel={'stone'})
W = P / 'work-v4'; W.mkdir(exist_ok=True)
tris = export_glb(objects, root, P / 'globe-leather-works-model-v4.glb')
print('GLOBE_V4_POLYS', tris)
cam = studio((0, 8, 6))
for name, loc, tgt, lens, res in (
        ('sv30', (-5.5, -9.5, 2.4), (-5.5, 0, 8.4), 9.5, (1280, 551)),
        ('sv31', (1.5, -8.5, 2.2), (7.5, 0, 7.6), 10, (1280, 597)),
        ('ge29', (-2, -75, 52), (-1, 8, 6), 40, (1100, 451)),
        ('ge27', (0, 6, 140), (0, 7, 0), 30, (1100, 520)),
        ('ge28', (-30, 75, 55), (0, 9, 6), 35, (1100, 600)),
        ('close-centre', (-0.7, -10, 5.5), (-0.7, 0, 5.5), 22, (1200, 1000)),
        ('close-centre-oblique', (8, -7, 3), (-0.7, 0, 6), 22, (1200, 1000)),
        ('three-quarter', (-40, -42, 30), (0, 6, 7), 30, (1600, 900))):
    shot(cam, loc, tgt, lens, W / ('render-%s.png' % name), res)
bpy.ops.wm.save_as_mainfile(filepath=str(P / 'globe-leather-works-model-v4.blend'))
print('GLOBE_V4_READY', len(objects))
