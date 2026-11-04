"""Crockett & Jones, Magee Street / Perry Street / Turner Street: model v3 (Claude, 1 Nov 2026). A rebuild of Codex's v2
to the Church's v3 standard with the shared kit (real window openings, brick joints, separate dressings).
Run: blender -b -P build_crockett_jones_v3.py

Read from Steve's Google Earth 10-14, Street View 15-23 and Magee Street photos (13 Oct), Codex's 3 pictures, Geograph
4127399 and Historic England 1391018. No OSM building outline exists here, so the plan is measured from the Google Earth
top views against the OSM street centre lines (Magee 56906819, Perry 30956894, Turner 56906812). See NOTES.md, V3.
  Magee Street range (1889-90): two storeys; a north wing of five wide bays, a raised five-bay centre (lettered stone
     frieze, former doorcase at its right, three attic windows under a pediment with scroll shoulders), a south wing of
     four wide bays that returns four bays along Perry Street. Hipped slate roofs, a glazed lantern on the north wing.
  Turner Street: the Magee range end (two windows and a roller door), a grey rendered link, the 1896 range with four
     tall arched recesses round eight windows, north-light sheds behind it, and the four-storey 1910 range of seven bays.
  Perry Street: the three-storey 1935 range, an Art Deco doorcase and seven broad bays between piers, white bands.
  Behind: a two-storey block, the water tower with its green roof, a chimney, the yard and the goods gate.
Coordinates: metres; same origin and axes as v1/v2 (the map entry). +X runs along Magee Street from Turner Street to
Perry Street, +Y into the works, Z up. The Magee front is Y = 0; Turner Street front X = -21.2; Perry Street X = 22.6.
"""
import bpy, math, sys
from pathlib import Path
P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from lm_build import *

s = reset_scene()
M = materials({
    'brick': ('C&J - orange red brick 1889', (.56, .245, .13)),
    'brick2': ('C&J - red brick 1896-1935', (.46, .205, .135)),
    'mortar': ('C&J - brick joints', (.33, .19, .12)),
    'stone': ('Pale stone bands and dressings', (.74, .65, .50)),
    'paint': ('White painted bands, fascias and doorcase', (.82, .82, .79)),
    'frame': ('Painted window frames - white', (.82, .82, .80)),
    'steel': ('Steel window frames - pale grey', (.66, .68, .66)),
    'glass': ('Window glass - matt grey', (.20, .235, .235), .5),
    'sill': ('Concrete sills - grey', (.36, .35, .33)),
    'render': ('Grey render', (.52, .52, .50)),
    'door': ('Timber door - stained', (.30, .17, .09)),
    'shutter': ('Roller shutter - grey green', (.33, .37, .34)),
    'gate': ('Goods gate - green', (.16, .33, .25), .6),
    'roof': ('Welsh slate roof', (.20, .215, .225)),
    'sheet': ('Shed roof sheeting - grey', (.30, .32, .33)),
    'ridge': ('Lead ridges and hips', (.29, .30, .30), .6),
    'lead': ('Flat roof - dark felt', (.17, .17, .17)),
    'sedum': ('Water tower roof - sedum', (.27, .33, .17)),
    'gutter': ('Cast iron gutters and pipes', (.06, .06, .06), .5),
    'iron': ('Black railings', (.04, .045, .045), .5),
})
B = Builder()
root = bpy.data.objects.new('CROCKETT AND JONES - ARTISTS IMPRESSION V3', None); bpy.context.collection.objects.link(root)
root['label'] = "Artist's impression: modelled from photos"
root['source'] = ('Historic England 1391018; John Sutton Geograph 4127399; Steve Hodges photos 13 Oct 2026 and Google Street '
                  'View and Earth views 31 Oct 2026 (private reference, not copied); OSM street centre lines')

# ---- plan --------------------------------------------------------------------------------------------------------------
XT, XP = -21.2, 22.6          # Turner Street and Perry Street building lines
XC0, XC1 = -3.8, 6.4          # the raised centre
DM, DS = 14.0, 17.3           # depth of the north wing and centre; of the south wing
NB = 8; SW = (12.5 - XT) / NB # north-light sheds: eight bays from Turner Street to the 1935 range
XQ = XT + NB * SW             # 12.5: back of the 1935 range
XB = XT + 4 * SW              # -4.35: back of the 1910 range (on a shed bay line)
YT0, YT1 = 36.5, 83.0         # 1910 range ends
YP1 = 58.0                    # east end of the 1935 range
YL1 = 50.0                    # east wall of the block round the water tower
YG = 61.5                     # yard boundary wall
ZW = 8.3                      # wing eaves; top of the 1896 wall, link and low block
ZC = 8.45                     # top of the centre's front wall (level with the wing eaves: Geograph)
ZCE = 9.9                     # eaves of the centre block behind it (its brick sides show above the wing roofs)
ZT = 15.0                     # 1910 range
ZQ = 10.5                     # 1935 range


def win(F, sec, c, w, zz, cols=3, rows=4, head='seg', rise=.25, arch='brick', sill='stone', frame='frame'):
    o = Opening(c - w / 2, c + w / 2, zz[0], zz[1], head, rise if head != 'flat' else 0)
    F.window(sec + ' windows', o, R=.24, cols=cols, rows=rows, frame=frame, sill=sill)
    if arch: F.arch_ring(sec + ' brick arches', arch, o, depth=.24, proj=.025)
    return o


def arch_cov(ops): return [(o.u0 - .25, o.u1 + .25, o.z1 - (.3 if o.rise == 0 else 0), o.top + .3) for o in ops]


def bands(F, u0, u1, cov, zs, m='stone', proj=.08, name='stone bands'):
    for z0, z1 in zs:
        F.box(name, m, u0, u1, -proj, .02, z0, z1); cov.append((u0, u1, z0, z1))


def back_shell(F, sec, m, u0, u1, z0, z1, d, back=True):
    """Back plate and side faces behind a wall face that stands up on its own (no front: the wall face has holes)."""
    if back: F.poly(sec, m, [(u0, d, z0), (u1, d, z0), (u1, d, z1), (u0, d, z1)], (0, 1, 0))
    F.poly(sec, m, [(u0, 0, z0), (u0, d, z0), (u0, d, z1), (u0, 0, z1)], (-1, 0, 0))
    F.poly(sec, m, [(u1, 0, z0), (u1, d, z0), (u1, d, z1), (u1, 0, z1)], (1, 0, 0))


def fascia(F, sec, u0, u1, z=ZW):
    F.box(sec + ' fascia', 'paint', u0, u1, -.47, -.33, z - .5, z - .2)


# wing bands (Geograph and Steve's photos): ground sill course, a band just over the ground-floor arches, the first-floor sill band
GRD, FST = (1.12, 3.75), (5.25, 7.75)
WB = ((1.0, 1.12), (4.25, 4.45), (5.1, 5.25))

# ======================================================================================================================
# MAGEE STREET FRONT (u = X - XT)
F = Frame.along(B, (XT, 0), (XP, 0), inside='left')
U = lambda x: x - XT

# ---- north wing: five wide bays --------------------------------------------------------------------------------------
cs = [U(-18.975 + 3.2625 * i) for i in range(5)]
ops = [win(F, 'North wing', c, 2.45, GRD, cols=4, rows=5, sill=None) for c in cs]
ops += [win(F, 'North wing first floor', c, 2.45, FST, cols=4, rows=4, head='flat', arch=None, sill=None) for c in cs]
cov = arch_cov(ops[:5]); bands(F, 0, U(XC0), cov, WB)
F.wall('North wing wall face', 'brick', 0, U(XC0), 0, ZW, ops, covers=cov)
fascia(F, 'North wing', -.35, U(XC0))

# ---- south wing: four wide bays --------------------------------------------------------------------------------------
cs = [U(20.0 - 3.6 * i) for i in range(4)]
ops = [win(F, 'South wing', c, 2.5, GRD, cols=4, rows=5, sill=None) for c in cs]
ops += [win(F, 'South wing first floor', c, 2.5, FST, cols=4, rows=4, head='flat', arch=None, sill=None) for c in cs]
cov = arch_cov(ops[:4]); bands(F, U(XC1), U(XP), cov, WB)
F.wall('South wing wall face', 'brick', U(XC1), U(XP), 0, ZW, ops, covers=cov)
fascia(F, 'South wing', U(XC1), U(XP) + .35)
for x in (XC1 + .3,):
    F.box('Rainwater pipes', 'paint', U(x) - .06, U(x) + .06, -.3, -.18, 0, ZW - .2)

# ---- the raised centre -------------------------------------------------------------------------------------------------
c0, c1 = U(XC0), U(XC1); pw = .55; i0 = c0 + pw; bay = (c1 - c0 - 2 * pw) / 5
cc = [i0 + bay * (i + .5) for i in range(5)]
ops = [win(F, 'Centre ground floor', c, .95, (1.12, 3.6), cols=2, rows=5, rise=.24, sill='stone') for c in cc[:4]]
ops += [win(F, 'Centre first floor', c, .95, (5.2, 7.7), cols=2, rows=2, rise=.16, sill='stone') for c in cc]
cov = arch_cov(ops)
# former doorcase (bay 5): a window in the old doorway with a row of small lights over it, in a stone surround
dc = cc[4]
dw = Opening(dc - .55, dc + .55, 1.12, 3.05); dl = Opening(dc - .55, dc + .55, 3.15, 3.4)
F.window('Doorcase window', dw, R=.3, cols=2, rows=4, frame='frame', sill=None)
F.window('Doorcase top lights', dl, R=.3, cols=4, rows=1, frame='frame', sill=None)
ops += [dw, dl]
for u in (dc - 1.0, dc + .68):
    F.box('Doorcase pilasters', 'stone', u, u + .32, -.2, .02, .3, 3.45); cov.append((u, u + .32, .3, 3.45))
F.box('Doorcase lintel', 'stone', dc - .68, dc + .68, -.1, .02, 3.05, 3.15); cov.append((dc - .68, dc + .68, 3.05, 3.15))
F.box('Doorcase lintel', 'stone', dc - .68, dc + .68, -.1, .02, 3.4, 3.45)
F.box('Doorcase entablature', 'stone', dc - 1.06, dc + 1.06, -.26, .02, 3.45, 3.65); cov.append((dc - 1.06, dc + 1.06, 3.45, 4.15))
F.prism('Doorcase pediment', 'stone', [(dc - 1.1, 3.65), (dc + 1.1, 3.65), (dc, 4.12)], -.26, .02)
F.box('Centre plinth course', 'stone', c0, c1, -.08, .02, 1.0, 1.12); cov.append((c0, c1, 1.0, 1.12))
# lettered stone frieze (left plain: lettering not modelled) with a cornice and two roundels
F.box('Centre frieze', 'stone', c0, c1, -.1, .02, 4.2, 4.85); F.box('Centre frieze cornice', 'stone', c0 - .05, c1 + .05, -.24, .02, 4.85, 5.05)
cov.append((c0, c1, 4.2, 5.05))
for u in (i0 + .5, c1 - pw - .5):
    F.ring('Frieze roundels', 'stone', u, 4.52, .05, .13, -.14, -.09, n=12)
for k in range(1, 5):   # brick pilaster strips between the first-floor windows
    u = i0 + bay * k
    F.pier('Centre pilaster strips', 'brick', u - .15, u + .15, 5.05, ZC - .25, proj=.07); cov.append((u - .15, u + .15, 5.05, ZC - .25))
F.box('Centre cornice', 'stone', c0 - .05, c1 + .05, -.28, .02, ZC - .25, ZC); cov.append((c0, c1, ZC - .25, ZC))
F.wall('Centre wall face', 'brick', c0, c1, 0, ZC, ops, covers=cov)
for u0 in (c0, c1 - pw):  # edge pilasters, banded in stone
    F.pier('Centre edge pilasters', 'brick', u0, u0 + pw, 0, ZC - .25, proj=.14,
           covers=[(u0, u0 + pw, z0, z1) for z0, z1 in ((1.0, 1.12), (4.2, 5.05))])
    for z0, z1 in ((1.0, 1.12), (4.2, 5.05)):
        F.box('Centre edge pilaster bands', 'stone', u0 - .02, u0 + pw + .02, -.2, .02, z0, z1)

# attic over the middle three bays, scroll shoulders, pediment and finial
a0, a1 = i0 + bay - .2, i0 + bay * 4 + .2; ZA = ZC + 2.55; ac = (a0 + a1) / 2
ops = [win(F, 'Attic', c, .84, (ZC + .4, ZC + 1.85), cols=2, rows=2, rise=.2) for c in cc[1:4]]
F.wall('Attic wall face', 'brick', a0, a1, ZC, ZA, ops, covers=arch_cov(ops))
back_shell(F, 'Attic sides', 'brick', a0, a1, ZC, ZA, .45, back=False)
F.box('Attic cornice', 'stone', a0 - .2, a1 + .2, -.28, .5, ZA, ZA + .2)
pd = [(a0 - .2, ZA + .2), (a1 + .2, ZA + .2), (ac, ZA + 2.3)]
F.prism('Pediment', 'stone', pd, -.22, .45)
for p, q in ((pd[0], pd[2]), (pd[2], pd[1])):
    F.bar('Pediment raking cornice', 'stone', (p[0], p[1] + .08), (q[0], q[1] + .08), .2, -.3, .45)
F.box('Pediment finial base', 'stone', ac - .16, ac + .16, -.1, .25, ZA + 2.25, ZA + 2.5)
F.prism('Pediment finial', 'stone', [(ac - .13, ZA + 2.5), (ac + .13, ZA + 2.5), (ac, ZA + 3.0)], -.06, .2)
for side in (-1, 1):
    ue, ui = (c0, a0) if side < 0 else (c1, a1)
    pts = [(ue, ZC), (ui, ZC)] + [(ui - (ui - ue) * math.sin(t * math.pi / 2 / 10), ZC + 2.05 * math.cos(t * math.pi / 2 / 10)) for t in range(0, 10)]
    F.prism('Attic scroll shoulders', 'brick', pts, 0, .4)
    F.joints('Attic scroll shoulder joints', min(ue, ui), max(ue, ui), ZC, ZC + 2.05, conv=pts, d=-.006, step=.38)
    cv = pts[2:] + [(ue, ZC)]
    for p, q in zip(cv, cv[1:]):
        F.bar('Attic shoulder coping', 'stone', p, q, .22, -.08, .45)
    F.ring('Attic shoulder scrolls', 'stone', ue - side * .4, ZC + .45, .12, .3, -.16, .05, n=16)

# ---- Magee range roofs ---------------------------------------------------------------------------------------------------
Fn = Frame.along(B, (XT, 0), (XC0, 0), inside='left')
gable_roof(B, Fn, 'North wing roof', 0, XC0 - XT, 0, DM, ZW, 4.0, over=.35, end_over=0, hip=(True, True))
sl = 4.0 / 7                                            # lantern on the north wing's front slope (Google Earth 11)
lan = [Fn.P(u, d, ZW + sl * d + .45) for u, d in ((5.0, 2.3), (11.5, 2.3), (11.5, 4.6), (5.0, 4.6))]
B.slab('North wing lantern', 'paint', lan, .45)
B.slab('North wing lantern glass', 'glass', [Fn.P(u, d, ZW + sl * d + .5) for u, d in ((5.15, 2.45), (11.35, 2.45), (11.35, 4.45), (5.15, 4.45))], .05)
for k in range(11):
    u = 5.15 + k * .62
    B.beam('North wing lantern bars', 'paint', Fn.P(u, 2.45, ZW + sl * 2.45 + .5), Fn.P(u, 4.45, ZW + sl * 4.45 + .5), w=.05, h=.04, lift=.02)
Frc = Frame.along(B, (XC0, 0), (XC0, DM), inside='right')
gable_roof(B, Frc, 'Centre roof', .45, DM, 0, XC1 - XC0, ZCE, 2.6, over=.25, end_over=0)
wc = XC1 - XC0; gab = [(0, ZC), (wc, ZC), (wc, ZCE - .14), (wc / 2, ZCE + 2.6 - .14), (0, ZCE - .14)]
Ff = Frame.along(B, (XC0, .45), (XC1, .45), inside='left')    # centre block front gable, behind the attic and shoulders
Ff.wall('Centre front gable', 'brick', 0, wc, ZC, ZCE + 2.6 - .14, outline=gab, step=0)
# the south wing is deeper (17.3) than wide (16.2): its ridge runs along Perry Street. With the ridge along Magee Street
# the two hips crossed and the slopes overlapped, which flickered on the map (fixed 1 Nov)
Fs = Frame.along(B, (XC1, 0), (XC1, DS), inside='right')
gable_roof(B, Fs, 'South wing roof', 0, DS, 0, XP - XC1, ZW, 4.6, over=.35, end_over=0, hip=(True, True))
# where the wing roofs meet the taller centre: the wings' gable ends above the centre wall, the centre's sides above the wings
Fb = Frame.along(B, (XC0, 0), (XC0, DM), inside='right')      # centre side, faces the north wing
Fb.wall('Centre north side', 'brick', 0, DM, ZW, ZCE, step=0)
Fb.box('Centre north eaves course', 'stone', 0, DM, -.12, .02, ZCE - .2, ZCE)
Fd = Frame.along(B, (XC1, 0), (XC1, DM), inside='left')       # centre side, faces the south wing
Fd.wall('Centre south side', 'brick', 0, DM, ZW, ZCE, step=0)
Fd.box('Centre south eaves course', 'stone', 0, DM, -.12, .02, ZCE - .2, ZCE)
Fe = Frame.along(B, (XC0, DM), (XC1, DM), inside='right')     # centre back gable over the link roof
Fe.wall('Centre back gable', 'brick', 0, wc, ZW, ZCE + 2.6 - .14,
        outline=[(0, ZW), (wc, ZW), (wc, ZCE - .14), (wc / 2, ZCE + 2.6 - .14), (0, ZCE - .14)], step=0)
B.slab('Link flat roof', 'lead', [(XT + .05, DM, ZW), (XC1 - .05, DM, ZW), (XC1 - .05, DS - .05, ZW), (XT + .05, DS - .05, ZW)], .15)

# ======================================================================================================================
# TURNER STREET (u = Y)
Ft = Frame.along(B, (XT, 0), (XT, YT1), inside='right')
# Magee range end: two windows and a roller door, three first-floor windows (Street View 17)
ops = [win(Ft, 'Turner end', c, 1.6, GRD, cols=3, rows=5, sill=None) for c in (2.7, 11.3)]
ops += [win(Ft, 'Turner end first floor', c, 1.9, FST, cols=3, rows=4, head='flat', arch=None, sill=None) for c in (2.7, 7.0, 11.3)]
rd = Opening(6.0, 8.0, 0, 3.6, 'seg', .3); ops.append(rd); Ft.arch_ring('Turner end brick arches', 'brick', rd, depth=.24, proj=.025)
Ft.door('Turner end roller shutter', rd, R=.3, m='shutter')
for k in range(1, 18):
    Ft.box('Turner end roller shutter slats', 'gutter', 6.0, 8.0, .19, .2, k * .2, k * .2 + .02)
cov = arch_cov(ops[:2] + [rd]); bands(Ft, 0, 5.9, cov, WB); bands(Ft, 8.1, DM, cov, WB); bands(Ft, 5.9, 8.1, cov, WB[1:])
Ft.wall('Turner end wall face', 'brick', 0, DM, 0, ZW, ops, covers=cov)
fascia(Ft, 'Turner end', -.35, DM)
# grey rendered link with a door (Street View 17)
ld = Opening(14.9, 16.0, 0, 2.3); Ft.door('Link door', ld, R=.15, m='gate')
Ft.wall('Link rendered face', 'render', DM, DS, 0, 4.4, [ld], joints=False)
Ft.box('Link render top', 'render', DM, DS, -.04, .02, 4.4, 4.5)
lo = win(Ft, 'Link first floor', (DM + DS) / 2, 1.5, FST, cols=3, rows=4, head='flat', arch=None, sill='stone')
Ft.wall('Link brick face', 'brick', DM, DS, 4.4, ZW, [lo], covers=[(DM, DS, 4.4, 4.5)])
Ft.box('Link coping', 'stone', DM, DS, -.1, .3, ZW - .1, ZW + .05)
# 1896 range: four tall arched recesses, two windows in each (Street View 16, HE)
a0 = DS; aw = (YT0 - DS) / 4; ops = []; cov = []
for k in range(4):
    c = a0 + aw * (k + .5)
    ops += [win(Ft, '1896 range', c + s_ * .95, 1.4, (1.0, 3.7), cols=3, rows=5, rise=.2, arch='brick2', sill='stone') for s_ in (-1, 1)]
    rec = Opening(c - aw / 2 + .35, c + aw / 2 - .35, 0, 5.7, 'seg', 1.1)
    Ft.arch_ring('1896 recess arches', 'brick2', rec, depth=.34, proj=.12, back=0)
    cov.append((rec.u0 - .4, rec.u1 + .4, 5.6, rec.top + .4))
for k in range(5):
    u = a0 + aw * k; u0, u1 = (u, u + .35) if k == 0 else ((u - .35, u) if k == 4 else (u - .35, u + .35))
    Ft.pier('1896 piers', 'brick2', u0, u1, .2, 7.6, proj=.12); cov.append((u0, u1, .2, 7.6))
cov += arch_cov(ops)
Ft.box('1896 eaves course', 'brick2', a0, YT0, -.14, .02, 7.6, 7.85); cov.append((a0, YT0, 7.6, 7.85))
Ft.wall('1896 range wall face', 'brick2', a0, YT0, 0, ZW, ops, covers=cov)
Ft.box('1896 gutter', 'gutter', a0, YT0, -.3, -.05, ZW - .12, ZW + .05)
# 1910 range: four storeys, seven bays between piers, two broad windows a bay a floor, bracketed eaves (SV 15, GE 14)
pT = (YT1 - YT0) / 7; ops = []; cov = []
FL = ((.25, 3.3), (4.3, 6.9), (7.9, 10.5), (11.5, 14.1))
for k in range(7):
    bc = YT0 + pT * (k + .5)
    for j, zz in enumerate(FL):
        for s_ in (-1, 1):
            c = bc + s_ * 1.45
            o = Opening(c - 1.3, c + 1.3, zz[0], zz[1]); ops.append(o)
            Ft.window('1910 range windows', o, R=.2, cols=6, rows=6 if j == 0 else 4, frame='frame' if j == 0 else 'steel', sill='sill')
    Ft.box('1910 ground floor lintel bands', 'paint', bc - pT / 2 + .3, bc + pT / 2 - .3, -.06, .02, 3.3, 3.7)
    cov.append((bc - pT / 2, bc + pT / 2, 3.3, 3.7))
for k in range(8):
    u = YT0 + pT * k; u0, u1 = (u, u + .45) if k == 0 else ((u - .45, u) if k == 7 else (u - .3, u + .3))
    Ft.pier('1910 piers', 'brick2', u0, u1, 0, 14.4, proj=.15); cov.append((u0, u1, 0, 14.4))
    Ft.box('1910 eaves brackets', 'paint', (u0 + u1) / 2 - .14, (u0 + u1) / 2 + .14, -.6, -.15, 13.9, 14.5)
cov += [(o.u0 - .1, o.u1 + .1, o.z0 - .12, o.z1) for o in ops] + [(YT0, YT1, 14.5, ZT)]
Ft.wall('1910 range wall face', 'brick2', YT0, YT1, 0, ZT, ops, covers=cov)
Ft.box('1910 eaves', 'paint', YT0, YT1, -.7, .3, 14.5, ZT)
# basement railings in front of the 1910 range (Street View 15)
for z0, z1 in ((.1, .16), (1.0, 1.06)):
    Ft.box('1910 railings', 'iron', YT0, YT1, -1.42, -1.38, z0, z1)
n = int((YT1 - YT0) / .25)
for k in range(n + 1):
    u = YT0 + k * (YT1 - YT0) / n
    Ft.box('1910 railings', 'iron', u - .018, u + .018, -1.42, -1.38, .1, 1.2)
# 1910 east end (faces the Turner Street houses), west end above the sheds, back above the low block and to the gardens
Fte = Frame.along(B, (XT, YT1), (XB, YT1), inside='right')
ops = []
for zz in FL:
    for c in (4.3, 12.5):
        o = Opening(c - 1.9, c + 1.9, *zz); ops.append(o); Fte.window('1910 east end windows', o, R=.2, cols=6, rows=4, frame='steel', sill='sill')
Fte.wall('1910 east end wall', 'brick2', 0, XB - XT, 0, ZT, ops, step=0)
Fte.box('1910 east end coping', 'paint', -.7, XB - XT + .3, -.3, .3, ZT - .3, ZT)
Ftw = Frame.along(B, (XB, YT0), (XT, YT0), inside='right')
ops = []
for c in (3.2, 8.4, 13.6):
    o = Opening(c - 1.5, c + 1.5, *FL[3]); ops.append(o); Ftw.window('1910 west end windows', o, R=.2, cols=5, rows=4, frame='steel', sill='sill')
Ftw.wall('1910 west end wall', 'brick2', 0, XB - XT, ZW, ZT, ops, step=0)
Ftw.box('1910 west end coping', 'paint', -.3, XB - XT + .7, -.3, .3, ZT - .3, ZT)
Ftb = Frame.along(B, (XB, YT1), (XB, YT0), inside='right')       # u = YT1 - Y
ops_full, ops_up = [], []
for k in range(7):
    bc = YT1 - (YT0 + pT * (k + .5))
    for s_ in (-1, 1):
        c = bc + s_ * 1.45
        if 7.5 < c < 13.5: continue                              # the stair tower stands here
        for j, zz in enumerate(FL):
            o = Opening(c - 1.2, c + 1.2, *zz)
            if c + 1.2 < YT1 - YL1: ops_full.append(o)
            elif c - 1.2 > YT1 - YL1 and zz[0] > ZW: ops_up.append(o)
            else: continue
            Ftb.window('1910 back windows', o, R=.2, cols=5, rows=4, frame='steel', sill='sill')
Ftb.wall('1910 back wall', 'brick2', 0, YT1 - YL1, 0, ZT, ops_full, step=0)
Ftb.wall('1910 back wall above the low block', 'brick2', YT1 - YL1, YT1 - YT0, ZW, ZT, ops_up, step=0)
Ftb.box('1910 back coping', 'paint', -.3, YT1 - YT0 + .3, -.3, .3, ZT - .3, ZT)
B.slab('1910 flat roof', 'lead', [(XT + .05, YT0 + .05, ZT - .05), (XB - .05, YT0 + .05, ZT - .05), (XB - .05, YT1 - .05, ZT - .05), (XT + .05, YT1 - .05, ZT - .05)], .2)
Flift = Frame.along(B, (-15.5, 51.0), (-11.5, 51.0), inside='left')
Flift.box('1910 roof lift room', 'brick2', 0, 4.0, 0, 3.4, ZT - .05, ZT + 2.2); Flift.box('1910 roof lift room cap', 'stone', -.15, 4.15, -.15, 3.55, ZT + 2.2, ZT + 2.35)
# stair tower on the back of the 1910 range (Google Earth 11 and 12)
Y0s, Y1s, Xs = 70.0, 75.5, -0.85
for a, b in (((XB, Y0s), (Xs, Y0s)), ((Xs, Y0s), (Xs, Y1s)), ((Xs, Y1s), (XB, Y1s))):
    Fx = Frame.along(B, a, b, inside='left'); L = Fx.length; ops = []
    if abs(a[0] - b[0]) < .01:
        for z in (2.0, 5.6, 9.2, 12.8):
            o = Opening(L / 2 - .5, L / 2 + .5, z, z + 1.6); ops.append(o); Fx.window('Stair tower windows', o, R=.2, cols=2, rows=3, frame='steel', sill='sill')
    Fx.wall('Stair tower walls', 'brick2', 0, L, 0, 17.6, ops, step=0)
Fx = Frame.along(B, (XB, Y1s), (XB, Y0s), inside='left')
Fx.wall('Stair tower walls', 'brick2', 0, Y1s - Y0s, ZT, 17.6, step=0)
B.slab('Stair tower roof', 'lead', [(XB + .05, Y0s + .05, 17.6), (Xs - .05, Y0s + .05, 17.6), (Xs - .05, Y1s - .05, 17.6), (XB + .05, Y1s - .05, 17.6)], .2)
Fx = Frame.along(B, (XB, Y0s), (Xs, Y0s), inside='left'); L, D = Xs - XB, Y1s - Y0s
for u0, u1, d0, d1 in ((-.15, L + .15, -.15, .2), (-.15, L + .15, D - .2, D + .15), (-.15, .2, .2, D - .2), (L - .2, L + .15, .2, D - .2)):
    Fx.box('Stair tower coping', 'stone', u0, u1, d0, d1, 17.5, 17.8)

# ======================================================================================================================
# NORTH-LIGHT SHEDS behind the 1896 range: steep glazed faces to the north, slate slopes to the south (GE 10-14)
ZR = 10.9; rX = .9
for k in range(NB):
    xa = XT + k * SW; xr = xa + rX; xb = xa + SW; y0 = DS - .1; y1 = YT0 + .1
    zm = ZW + .7; xm = xa + rX * .7 / (ZR - ZW)
    B.slab('Shed roofs - north faces', 'sheet', [(xa, y0, ZW), (xa, y1, ZW), (xm, y1, zm), (xm, y0, zm)], .1)
    B.slab('Shed roofs - glazing', 'glass', [(xm, y0, zm), (xm, y1, zm), (xr, y1, ZR), (xr, y0, ZR)], .06)
    B.slab('Shed roofs - south slopes', 'roof', [(xr, y0, ZR), (xr, y1, ZR), (xb, y1, ZW), (xb, y0, ZW)], .12)
    for j in range(int((y1 - y0) / 1.2) + 1):
        y = y0 + .3 + j * 1.2
        if y < y1 - .2: B.beam('Shed roofs - glazing bars', 'steel', (xm, y, zm), (xr, y, ZR), w=.06, h=.05, lift=.03)
    B.beam('Shed roofs - ridges', 'ridge', (xr, y0, ZR), (xr, y1, ZR), w=.2, h=.1, lift=.0)
# gable ends: west over the link and south wing roof, east over the low block (the 1910 range hides the rest)
Fw = Frame.along(B, (XT, DS), (XQ, DS), inside='left')
Fe2 = Frame.along(B, (XT, YT0), (XQ, YT0), inside='right')
for k in range(NB):
    ua, ub = k * SW, (k + 1) * SW; tri = [(ua, ZW), (ub, ZW), (ua + rX, ZR)]
    Fw.wall('Shed west gable ends', 'brick2', ua, ub, ZW, ZR, outline=tri, step=0)
    if k >= 4: Fe2.wall('Shed east gable ends', 'brick2', ua, ub, ZW, ZR, outline=tri, step=0)

# ======================================================================================================================
# PERRY STREET (u = Y)
Fp = Frame.along(B, (XP, 0), (XP, YP1), inside='left')
# south wing return: four wide bays (Street View 20, Geograph)
cs = [2.6 + 3.6 * i for i in range(4)]
ops = [win(Fp, 'Perry return', c, 2.5, GRD, cols=4, rows=5, sill=None) for c in cs]
ops += [win(Fp, 'Perry return first floor', c, 2.5, FST, cols=4, rows=4, head='flat', arch=None, sill=None) for c in cs]
cov = arch_cov(ops[:4]); bands(Fp, 0, DS, cov, WB)
Fp.wall('Perry return wall face', 'brick', 0, DS, 0, ZW, ops, covers=cov)
fascia(Fp, 'Perry return', -.35, DS)
# 1935 range: Art Deco doorcase, then seven broad bays between piers, white bands over each floor (SV 21-23, GE 12)
ops = []; cov = []
FQ = ((.9, 2.9), (4.3, 6.3), (7.7, 9.7))
dcx = DS + 1.85
Fpd = Frame.along(B, (XP + .12, 0), (XP + .12, YP1), inside='left')   # the white doorcase face stands .12 proud
ddoor = Opening(dcx - .5, dcx + .5, 0, 2.6); Fpd.door('1935 entrance doors', ddoor, R=.35, m='door')
dfan = Opening(dcx - .5, dcx + .5, 2.72, 3.12); Fpd.window('1935 entrance fanlight', dfan, R=.35, cols=3, rows=1, frame='door', sill=None)
dops = [ddoor, dfan]
for u in (dcx - .78, dcx + .78):
    o = Opening(u - .14, u + .14, .9, 2.9); dops.append(o); Fpd.window('1935 entrance side lights', o, R=.25, cols=1, rows=4, frame='paint', sill=None)
Fpd.wall('1935 doorcase face', 'paint', dcx - 1.15, dcx + 1.15, 0, 4.3, dops, joints=False)
ops.append(Opening(dcx - 1.15, dcx + 1.15, 0, 4.3))
Fp.box('1935 doorcase surround', 'paint', dcx - 1.15, dcx - 1.0, -.3, .02, 0, 4.3)
Fp.box('1935 doorcase surround', 'paint', dcx + 1.0, dcx + 1.15, -.3, .02, 0, 4.3)
Fp.box('1935 doorcase surround', 'paint', dcx - 1.15, dcx + 1.15, -.3, .02, 3.6, 4.3)
Fp.box('1935 doorcase plinth', 'gutter', dcx - 1.2, dcx + 1.2, -.34, .02, 0, .35)
Fp.box('1935 doorcase top', 'paint', dcx - .7, dcx + .7, -.36, .02, 4.3, 4.75)
Fp.prism('1935 doorcase shell', 'paint', [(dcx - .2, 3.65), (dcx + .2, 3.65), (dcx + .12, 4.2), (dcx - .12, 4.2)], -.42, -.3)
cov.append((dcx - 1.2, dcx + 1.2, 0, 4.75))
for zz in FQ[1:]:
    o = Opening(dcx - .6, dcx + .6, *zz); ops.append(o); Fp.window('1935 entrance bay windows', o, R=.2, cols=3, rows=4, frame='steel', sill='sill')
    Fp.box('1935 white bands', 'paint', dcx - 1.2, dcx + 1.2, -.06, .02, zz[1] + .05, zz[1] + .5); cov.append((dcx - 1.2, dcx + 1.2, zz[1] + .05, zz[1] + .5))
q0 = DS + 3.7; pQ = (YP1 - q0) / 7
for k in range(7):
    bc = q0 + pQ * (k + .5)
    for zz in FQ:
        o = Opening(bc - 2.1, bc + 2.1, *zz); ops.append(o)
        Fp.window('1935 range windows', o, R=.2, cols=7, rows=4, frame='steel', sill='sill')
        Fp.box('1935 white bands', 'paint', bc - pQ / 2 + .25, bc + pQ / 2 - .25, -.06, .02, zz[1] + .05, zz[1] + .5)
        cov.append((bc - pQ / 2, bc + pQ / 2, zz[1] + .05, zz[1] + .5))
for k in range(8):
    u = q0 + pQ * k; u0, u1 = (u - .25, u + .25) if k < 7 else (u - .45, u)
    Fp.pier('1935 piers', 'brick2', u0, u1, 0, ZQ, proj=.15); cov.append((u0, u1, 0, ZQ))
cov += [(o.u0 - .1, o.u1 + .1, o.z0 - .12, o.z1) for o in ops]
Fp.wall('1935 range wall face', 'brick2', DS, YP1, 0, ZQ, ops, covers=cov)
Fp.box('1935 parapet coping', 'paint', DS, YP1, -.25, .35, ZQ, ZQ + .3)
Fp.box('1935 downpipes', 'gutter', q0 + pQ * 3 - .06, q0 + pQ * 3 + .06, -.35, -.23, 0, ZQ)
# 1935 east end (faces the gate), north wall (yard and over the low roofs), west strip over the south wing roof
Fqe = Frame.along(B, (XQ, YP1), (XP, YP1), inside='right')
ops = []
for zz in FQ:
    for c in (2.7, 7.3):
        o = Opening(c - 1.5, c + 1.5, *zz); ops.append(o); Fqe.window('1935 east end windows', o, R=.2, cols=5, rows=4, frame='steel', sill='sill')
Fqe.wall('1935 east end wall', 'brick2', 0, XP - XQ, 0, ZQ, ops, step=0)
Fqe.box('1935 east end coping', 'stone', -.3, XP - XQ + .25, -.3, .3, ZQ - .05, ZQ + .2)
Fqn = Frame.along(B, (XQ, YP1), (XQ, DS), inside='left')         # u = YP1 - Y
ops = []
for zz in FQ:
    o = Opening(2.2, 5.8, *zz); ops.append(o); Fqn.window('1935 north wall windows', o, R=.2, cols=6, rows=4, frame='steel', sill='sill')
o = Opening(6.3, 7.5, 0, 2.4); ops.append(o); Fqn.door('1935 yard door', o, R=.2, m='gate')
Fqn.wall('1935 north wall to the yard', 'brick2', 0, YP1 - YL1, 0, ZQ, ops, step=0)
Fqn.wall('1935 north wall over the low roofs', 'brick2', YP1 - YL1, YP1 - DS, ZW, ZQ, step=0)
Fqn.box('1935 north coping', 'stone', -.3, YP1 - DS, -.3, .3, ZQ - .05, ZQ + .2)
Fqw = Frame.along(B, (XQ, DS), (XP, DS), inside='left')
Fqw.wall('1935 west wall over the south wing roof', 'brick2', 0, XP - XQ, ZW, ZQ, step=0)
Fqw.box('1935 west coping', 'stone', -.3, XP - XQ, -.3, .3, ZQ - .05, ZQ + .2)
B.slab('1935 flat roof', 'lead', [(XQ + .05, DS + .05, ZQ - .05), (XP - .05, DS + .05, ZQ - .05), (XP - .05, YP1 - .05, ZQ - .05), (XQ + .05, YP1 - .05, ZQ - .05)], .2)
for x0, y0, x1, y1 in ((16.0, 20.0, 19.2, 23.2), (13.6, 37.0, 16.8, 40.2)):     # roof boxes (GE 12)
    Fr = Frame.along(B, (x0, y0), (x1, y0), inside='left')
    Fr.box('1935 roof boxes', 'brick2', 0, x1 - x0, 0, y1 - y0, ZQ - .05, ZQ + 1.8)
    Fr.box('1935 roof box caps', 'stone', -.12, x1 - x0 + .12, -.12, y1 - y0 + .12, ZQ + 1.8, ZQ + 1.95)

# ======================================================================================================================
# BACK: two-storey block, water tower, chimney, yard wall and goods gate
Fl = Frame.along(B, (XB, YL1), (XQ, YL1), inside='right')         # low block east wall, faces the yard
ops = []
for c in (3.0, 7.6, 12.2):
    for zz in ((1.0, 3.2), (4.6, 6.8)):
        o = Opening(c - 1.1, c + 1.1, *zz); ops.append(o); Fl.window('Low block windows', o, R=.2, cols=4, rows=4, frame='steel', sill='sill')
o = Opening(14.6, 16.2, 0, 2.6); ops.append(o); Fl.door('Low block door', o, R=.2, m='gate')
Fl.wall('Low block east wall', 'brick2', 0, XQ - XB, 0, ZW, ops, step=0)
Fl.box('Low block coping', 'stone', 0, XQ - XB, -.25, .25, ZW - .1, ZW + .1)
B.slab('Low block flat roof', 'lead', [(XB + .05, YT0 + .05, ZW), (XQ - .05, YT0 + .05, ZW), (XQ - .05, YL1 - .05, ZW), (XB + .05, YL1 - .05, ZW)], .15)
tx0, tx1, ty0, ty1, ZWT = 0.5, 7.0, 40.0, 48.0, 17.6
for a, b in (((tx0, ty0), (tx1, ty0)), ((tx1, ty0), (tx1, ty1)), ((tx1, ty1), (tx0, ty1)), ((tx0, ty1), (tx0, ty0))):
    Fx = Frame.along(B, a, b, inside='left'); L = Fx.length; ops = []
    for z in (10.0, 12.6, 15.2):
        for c in (L * .3, L * .7):
            o = Opening(c - .35, c + .35, z, z + 1.0, 'seg', .1); ops.append(o)
            Fx.window('Water tower windows', o, R=.2, cols=1, rows=2, frame='steel', sill='sill')
    Fx.wall('Water tower walls', 'brick2', 0, L, ZW, ZWT, ops, step=0)
    Fx.box('Water tower parapet coping', 'stone', -.1, L + .1, -.12, .35, ZWT, ZWT + .2)
B.slab('Water tower sedum roof', 'sedum', [(tx0 + .05, ty0 + .05, ZWT - .4), (tx1 - .05, ty0 + .05, ZWT - .4), (tx1 - .05, ty1 - .05, ZWT - .4), (tx0 + .05, ty1 - .05, ZWT - .4)], .2)
for a, b in (((tx1 - .35, ty0 + .35), (tx0 + .35, ty0 + .35)), ((tx1 - .35, ty1 - .35), (tx1 - .35, ty0 + .35)),
             ((tx0 + .35, ty1 - .35), (tx1 - .35, ty1 - .35)), ((tx0 + .35, ty0 + .35), (tx0 + .35, ty1 - .35))):
    Fx = Frame.along(B, a, b, inside='left'); Fx.wall('Water tower parapet inner faces', 'brick2', 0, Fx.length, ZWT - .4, ZWT, step=0)
Fch = Frame.along(B, (-3.4, 38.2), (-2.0, 38.2), inside='left')
Fch.box('Chimney', 'brick2', 0, 1.4, 0, 1.4, ZW, 21.5)
Fch.box('Chimney cap', 'stone', -.15, 1.55, -.15, 1.55, 21.5, 21.8)
Fy = Frame.along(B, (XB, YG), (XP, YG), inside='left')
Fy.box('Yard boundary wall', 'brick2', 0, XP - .15 - XB, 0, .3, 0, 2.4)
Fy.box('Yard boundary wall coping', 'stone', 0, XP - .15 - XB, -.05, .35, 2.4, 2.5)
Fg = Frame.along(B, (XP, YP1), (XP, YG), inside='left')            # goods gate (Street View 23)
Fg.box('Goods gate posts', 'gate', 0, .15, -.05, .25, 0, 2.7); Fg.box('Goods gate posts', 'gate', YG - YP1 - .15, YG - YP1, -.05, .25, 0, 2.7)
Fg.box('Goods gate top panel', 'gate', .15, YG - YP1 - .15, 0, .05, 1.9, 2.6)
for z0 in (.05, 1.85):
    Fg.box('Goods gate rails', 'gate', .15, YG - YP1 - .15, -.02, .07, z0, z0 + .08)
for k in range(1, 24):
    u = .15 + k * (YG - YP1 - .3) / 24
    Fg.box('Goods gate mesh bars', 'gate', u - .015, u + .015, 0, .05, .05, 1.9)

objects = B.finish(root, bevel={'stone', 'paint'})
W = P / 'work-v3'; W.mkdir(exist_ok=True)
tris = export_glb(objects, root, P / 'crockett-jones-model-v3.glb')
print('CJ_V3_POLYS', tris)
cam = studio((0, 35, 6))
cam.data.type = 'PERSP'
SHOTS = {
    'p113118': ((1.0, -11.25, 1.5), (1.0, 0, 2.9), 27, (1200, 900)),
    'p113112': ((1.4, -12.5, 1.5), (1.4, 0, 3.0), 27, (1200, 900)),
    'p113142': ((11.0, -7.0, 1.5), (4.0, 0, 5.0), 27, (1400, 788)),
    'geograph': ((32, -10, 1.6), (8, 0, 5), 30, (640, 481)),
    'sv15': ((-27.5, 42, 2.0), (-21.2, 58, 7.0), 14, (1280, 777)),
    'sv16': ((-26, 42, 2.0), (-21.2, 20, 5.0), 24, (857, 898)),
    'sv17': ((-29, 21, 1.8), (-21.2, 9, 5.0), 24, (979, 1039)),
    'sv18': ((-25, -6.5, 2.0), (2, 0, 6.5), 24, (788, 965)),
    'sv19': ((-6, -6.0, 2.0), (5, 0, 8.0), 24, (840, 1076)),
    'sv20': ((27, -5.5, 2.0), (22.6, 14, 6.0), 24, (839, 955)),
    'sv21': ((28.5, 13.5, 2.0), (22.6, 20, 3.5), 18, (1280, 859)),
    'sv22': ((28, 38, 2.0), (22.6, 55, 6.0), 24, (607, 937)),
    'sv23': ((29.5, 56.5, 2.0), (22.6, 60, 4.0), 16, (1269, 1125)),
    'codexsv01': ((27.5, 22, 2.0), (22.6, 45, 7), 16, (1400, 846)),
    'ge10': ((0.7, 41.001, 230), (0.7, 41, 0), 40, (878, 520)),
    'ge11': ((62, -44, 60), (0, 26, 0), 32, (1187, 854)),
    'ge12': ((110, 35, 85), (5, 33, 0), 30, (1280, 658)),
    'ge13': ((8, 160, 90), (0, 35, 0), 30, (851, 597)),
    'ge14': ((-110, 60, 85), (0, 35, 0), 30, (1092, 547)),
    'codex02': ((100, -15, 80), (5, 35, 0), 30, (1400, 949)),
    'close-front-north': ((-12.5, -14, 4.5), (-12.5, 0, 4.5), 35, (1400, 800)),
    'close-front-centre': ((1.3, -12, 6.5), (1.3, 0, 7.0), 30, (1000, 1100)),
    'close-front-south': ((14.5, -14, 4.5), (14.5, 0, 4.5), 35, (1400, 800)),
    'close-turner-magee': ((-34, 8.5, 4.5), (-21.2, 8.5, 4.5), 30, (1300, 800)),
    'close-turner-1896': ((-36, 27, 5), (-21.2, 27, 5), 30, (1400, 800)),
    'close-turner-1910': ((-60, 60, 8), (-21.2, 60, 8), 30, (1600, 800)),
    'close-perry-wing': ((36, 9, 4.5), (22.6, 9, 4.5), 30, (1300, 800)),
    'close-perry-1935': ((60, 38, 6), (22.6, 38, 6), 30, (1600, 800)),
    'close-yard': ((25, 75, 14), (4, 52, 6), 26, (1400, 1000)),
    'close-back-tower': ((0, 95, 30), (2, 40, 10), 30, (1400, 1000)),
    'close-turner-back': ((25, 95, 12), (-4.35, 70, 8), 30, (1400, 1000)),
    'close-roofs-centre': ((1.3, 35, 25), (1.3, 8, 10), 30, (1400, 1000)),
    'corner-nw': ((-55, -35, 30), (0, 30, 5), 30, (1400, 900)),
    'corner-sw': ((60, -35, 30), (0, 30, 5), 30, (1400, 900)),
    'corner-se': ((70, 100, 35), (0, 30, 5), 30, (1400, 900)),
    'corner-ne': ((-60, 110, 35), (0, 30, 5), 30, (1400, 900)),
    'top': ((0.7, 41.001, 200), (0.7, 41, 0), 35, (1000, 1400)),
}
only = [a for a in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else []
for name, (loc, tgt, lens, res) in SHOTS.items():
    if only and name not in only: continue
    shot(cam, loc, tgt, lens, W / ('render-%s.png' % name), res)
bpy.ops.wm.save_as_mainfile(filepath=str(P / 'crockett-jones-model-v3.blend'))
print('CJ_V3_READY', len(objects))
