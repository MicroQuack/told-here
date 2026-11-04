"""Manfield's, Wellingborough Road: model v4 (Claude, 31 Oct 2026, evening). A full rebuild to the Church's v3 standard
with the shared kit (../lm_build.py): real window openings with reveals, brick joints as geometry on every brick face,
stone mullion-and-transom windows with stone surrounds, separate dressings. Run: blender -b -P build_manfield_v4.py

Massing corrected against the OSM outline (13-15 m deep) and Steve's Google Earth views 01, 02, 05: a single-storey
front range runs the whole 96 m with gabled bays; only the 8 m entrance block stands on the street at two storeys; the
two-storey block (36 m) stands behind a 3.5 m lean-to, with steep gables at its ends and a taller gable behind the
entrance (v3 put the whole two-storey block on the street). From the pavement the lean-to hardly shows, so the upper
windows read as a first floor (Street View 08, 09). Hipped outer ends; wall gables along the wings' backs. Also:
- each wing has four gabled bays to the street, in two pairs with a longer plain stretch between (Google Earth 01, 02;
  v3 had three, evenly spaced); the gabled bays are pediment gables with a stone band across the foot (Street View 10);
- the entrance (Street View 08): round-arched double door between square stone pilasters, a carved band of six figures
  in niches with a centre bracket, an entablature, a curved oriel over it with a round-headed window and side lights,
  gate piers with ball finials and railings in front;
- windows are stone mullion-and-transom windows set in stone surrounds (Street View 07-10).
Origin and axes as v1-v3: the street front faces -Y (Wellingborough Road), +X along the road, origin at the middle.
"""
import bpy, math, sys
from pathlib import Path
P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from lm_build import *

reset_scene()
materials({
    'brick': ('Manfield warm red brick', (.42, .155, .10)),
    'mortar': ('Manfield brick joints', (.26, .095, .062)),
    'stone': ('Bath stone dressings', (.74, .66, .52)),
    'dstone': ('Stone - carved shadow', (.50, .42, .31)),
    'frame': ('White window frames', (.82, .82, .79)),
    'glass': ('Window glass - matt grey', (.20, .235, .235), .5),
    'slate': ('Westmorland slate - green grey', (.13, .145, .14)),
    'ridge': ('Lead and ridge tiles', (.29, .25, .22), .7),
    'door': ('Oak doors', (.20, .11, .06)),
    'iron': ('Black railings', (.07, .07, .07), .5),
    'gutter': ('Cast iron gutters', (.08, .08, .08), .5),
})
B = Builder()
root = bpy.data.objects.new('MANFIELD WELLINGBOROUGH ROAD - ARTISTS IMPRESSION V4', None); bpy.context.collection.objects.link(root)
root['label'] = "Artist's impression: modelled from photos"
root['source'] = 'Historic England 1372229; Northamptonshire HER MNN106440; Steve Hodges Google Earth and Street View views, 31 Oct 2026'
root['note'] = 'Front building only (the sheds behind are demolished); dimensions and roof pitches estimated'


def surround(F, sec, o, w=.17, proj=.07):
    """A stone architrave round an opening, with a deeper sill."""
    F.box(sec + ' stone surrounds', 'stone', o.u0 - w, o.u0, -proj, .02, o.z0, o.top)
    F.box(sec + ' stone surrounds', 'stone', o.u1, o.u1 + w, -proj, .02, o.z0, o.top)
    F.box(sec + ' stone surrounds', 'stone', o.u0 - w, o.u1 + w, -proj, .02, o.top, o.top + w + .05)
    F.box(sec + ' stone sills', 'stone', o.u0 - w - .06, o.u1 + w + .06, -proj - .06, .1, o.z0 - .16, o.z0)
    return (o.u0 - w - .06, o.u1 + w + .06, o.z0 - .16, o.top + w + .05)


def mwin(F, sec, o, lights, rows, cov):
    """Stone mullion-and-transom window in a stone surround."""
    F.window(sec, o, R=.2, cols=lights, rows=rows, fw=.09, bw=.09, frame='stone', sill=None)
    for i in range(lights):   # white casements inside each light
        a = o.u0 + (o.u1 - o.u0) * i / lights; b = o.u0 + (o.u1 - o.u0) * (i + 1) / lights
        for j in range(rows):
            z0 = o.z0 + (o.z1 - o.z0) * j / rows; z1 = o.z0 + (o.z1 - o.z0) * (j + 1) / rows
            F.box(sec + ' casements', 'frame', a + .05, a + .085, .115, .13, z0 + .05, z1 - .05)
            F.box(sec + ' casements', 'frame', b - .085, b - .05, .115, .13, z0 + .05, z1 - .05)
            F.box(sec + ' casements', 'frame', a + .05, b - .05, .115, .13, (z0 + z1) / 2 - .015, (z0 + z1) / 2 + .015)
    cov.append(surround(F, sec, o))


def coped_gable(F, sec, u0, u1, base, peak, d=0.0, depth=.35, pediment=False, finial=True, kneel=True):
    """Brick gable in the wall plane with stone coping, kneelers and an optional stone band across its foot."""
    c = (u0 + u1) / 2; tri = [(u0, base), (u1, base), (c, peak)]
    Fg = Frame(B, F.P(0, d, 0)[:2], F.t, F.i)
    Fg.prism(sec + ' brick', 'brick', tri, -.0, depth)
    Fg.joints(sec + ' joints', u0, u1, base, peak, conv=tri, d=-.006, covers=[(c - .9, c + .9, base + .5, base + 2.0)])
    for a, b in (((u0 - .15, base + .3), (c, peak + .2)), ((c, peak + .2), (u1 + .15, base + .3))):
        Fg.bar(sec + ' stone coping', 'stone', a, b, .3, -.14, depth + .05)
    if kneel:
        for x in (u0 - .3, u1 - .15): Fg.box(sec + ' kneelers', 'stone', x, x + .45, -.18, depth, base - .1, base + .42)
    if pediment: Fg.box(sec + ' stone band', 'stone', u0 - .1, u1 + .1, -.16, depth, base - .05, base + .22)
    if finial:
        Fg.box(sec + ' finial', 'stone', c - .12, c + .12, -.1, .2, peak + .2, peak + .95)
        Fg.prism(sec + ' finial cap', 'stone', [(c - .2, peak + .93), (c + .2, peak + .93), (c, peak + 1.3)], -.1, .2)


def chimney(sec, x, y, z0, z1):
    F = Frame(B, (x - .55, y - .4), (1, 0), (0, 1))
    F.box(sec + ' stack', 'brick', 0, 1.1, 0, .8, z0, z1); F.joints(sec + ' joints', 0, 1.1, z0, z1, d=-.006)
    F.box(sec + ' cap', 'stone', -.13, 1.23, -.12, .92, z1, z1 + .22)
    F.box(sec + ' oversailing course', 'brick', -.07, 1.17, -.07, .87, z1 - .55, z1 - .35)
    for k in (.3, .8): F.box(sec + ' pots', 'ridge', k - .12, k + .12, .28, .52, z1 + .22, z1 + .75)


# ---- layout. v4 corrects v3's massing against the OSM outline (way 1513177995: the whole building is only 13-15 m deep)
# and Google Earth 01, 02, 05: one single-storey front range runs the whole length with gabled bays; only the entrance
# block (8 m wide, two storeys) stands on the street; the two-storey block stands BEHIND a 3.5 m lean-to of the front
# range, its upper windows showing above that roof, with steep gables at its ends and a taller gable behind the entrance.
WE, WR, WD = 4.8, 8.7, 12.0          # single-storey range: eaves, ridge, depth (wings)
PITCH = (WR - WE) / (WD / 2)
FD = 3.5; LT = WE + FD * PITCH       # lean-to in front of the two-storey block, and its top
MB0, MB1, ME = FD, 14.0, 9.6         # two-storey block: front, back, eaves
MRISE = 3.8; C1 = 18.0; EB = 4.0
BAYS = (11.2, 19.7, 33.3, 40.8)      # gabled bays: distance from the middle (GE 01, 02: two pairs each side)
GROUND = (.9, 3.5)

for side in (-1, 1):
    xa, xb = (-48.0, -EB) if side < 0 else (EB, 48.0)
    Fw = Frame.along(B, (xa, 0), (xb, 0), inside='left'); L = xb - xa
    U = lambda ax: (ax * side) - xa if side > 0 else (-ax) - xa        # |x| -> u along this front
    bays = sorted(U(b_) if side > 0 else (-b_) - xa for b_ in BAYS)
    ops = []; cov = [(0, L, 3.75, 3.95)] + [(g - 2.2, g + 2.2, 0, WE) for g in bays]
    Fw.box('Front range stone band', 'stone', 0, L, -.2, .02, 3.75, 3.95)
    Fw.box('Front range stone plinth', 'stone', 0, L, -.18, .02, 0, .55)
    cuts = [0] + [v for g in bays for v in (g - 2.2, g + 2.2)] + [L]
    for a, b in zip(cuts[::2], cuts[1::2]):
        n = max(1, int((b - a) / 3.3)) if b - a > 2.8 else 0
        for k in range(n):
            c = a + (k + .5) * (b - a) / n
            o = Opening(c - 1.1, c + 1.1, *GROUND); ops.append(o); mwin(Fw, 'Front range windows', o, 3, 2, cov)
    Fw.wall('Front range wall face', 'brick', 0, L, .55, WE - .15, ops, covers=cov)
    Fw.box('Front range eaves cornice', 'stone', 0, L, -.28, .02, WE - .15, WE + .08)
    Fw.box('Front range gutter', 'gutter', 0, L, -.42, -.28, WE - .1, WE + .08)
    # roofs: the wing (|x| 18..48) is a full pitched roof, hipped at the outer end; nearer the middle a lean-to.
    wa, wb = (-48.0, -C1) if side < 0 else (C1, 48.0)
    gable_roof(B, Frame(B, (wa, 0), (1, 0), (0, 1)), 'Wing roof', 0, wb - wa, 0, WD, WE, WR - WE, over=.35, end_over=0,
               m='slate', hip=(side < 0, side > 0))
    la, lb = (-C1, -EB) if side < 0 else (EB, C1)
    B.slab('Lean-to roof', 'slate', [(la, -.35, WE - .35 * PITCH), (lb, -.35, WE - .35 * PITCH), (lb, FD, LT), (la, FD, LT)], .12)
    for g in bays:   # gabled bays project 0.8 m: four-light window with transoms, pediment gable (Street View 10)
        Fb = Frame.along(B, Fw.P(g - 2.2, -.8, 0)[:2], Fw.P(g + 2.2, -.8, 0)[:2], inside='left')
        ops2 = []; cov2 = [(0, 4.4, 3.75, 3.95), (0, 4.4, WE - .05, WE + .22)]
        Fb.box('Bay stone band', 'stone', -.02, 4.42, -.2, .02, 3.75, 3.95); Fb.box('Bay plinth', 'stone', -.02, 4.42, -.18, .02, 0, .55)
        o = Opening(.55, 3.85, .9, 3.55); ops2.append(o); mwin(Fb, 'Bay windows', o, 4, 3, cov2)
        Fb.wall('Bay wall face', 'brick', 0, 4.4, .55, WE + 2.6, ops2, outline=[(0, .55), (4.4, .55), (4.4, WE), (2.2, WE + 2.6), (0, WE)], covers=cov2)
        Fb.box('Bay pediment band', 'stone', -.1, 4.5, -.18, .3, WE - .05, WE + .22)
        for a, b in (((-.15, WE + .25), (2.2, WE + 2.8)), ((2.2, WE + 2.8), (4.55, WE + .25))): Fb.bar('Bay coping', 'stone', a, b, .26, -.12, .35)
        for x in (-.3, 4.25): Fb.box('Bay kneelers', 'stone', x, x + .45, -.16, .35, WE - .1, WE + .35)
        for u0, ins in ((0, 'right'), (4.4, 'left')):
            Fr = Frame.along(B, Fb.P(u0, 0, 0)[:2], Fb.P(u0, .8, 0)[:2], inside=ins); Fr.wall('Bay returns', 'brick', 0, .8, .55, WE)
        gable_roof(B, Frame(B, Fb.P(2.2, 0, 0)[:2], (0, 1), (1, 0)), 'Bay roofs', 0, 4.8, -2.2, 2.2, WE, 2.6, over=.3, end_over=0, m='slate')
    for xc in (wa + (wb - wa) * .33, wa + (wb - wa) * .67): chimney('Wing chimneys', xc, 7.5, WR - 1.2, WR + 1.6)
    xe = -48.0 if side < 0 else 48.0   # outer end under the hip
    Fend = Frame.along(B, (xe, WD if side < 0 else 0), (xe, 0 if side < 0 else WD), inside='left')
    ops = [Opening(c - .9, c + .9, .9, 3.5) for c in (3.5, 8.5)]; cov = []
    for o in ops: mwin(Fend, 'Wing end windows', o, 2, 2, cov)
    Fend.wall('Wing end wall face', 'brick', 0, WD, 0, WE, ops, covers=cov)
    # wing back: seven wall gables rising from the eaves, two windows in each (GE 03, 04)
    Fk = Frame.along(B, (wb, WD), (wa, WD), inside='left'); LK = wb - wa
    ops = []; cov = []
    for k in range(7):
        c = (k + .5) * LK / 7
        for dx in (-.85, .85):
            o = Opening(c + dx - .62, c + dx + .62, 1.0, 3.3); ops.append(o); mwin(Fk, 'Wing back windows', o, 2, 2, cov)
    Fk.wall('Wing back wall face', 'brick', 0, LK, 0, WE, ops, covers=cov)
    for k in range(7):
        c = (k + .5) * LK / 7; gw = 3.2
        F2 = Frame(B, Fk.P(c - gw / 2, 0, 0)[:2], Fk.t, Fk.i); ops2 = []; cov2 = []
        for dx in (-.7, .7):
            o = Opening(gw / 2 + dx - .45, gw / 2 + dx + .45, WE + .15, WE + 1.4); ops2.append(o); mwin(F2, 'Wing back gable windows', o, 1, 2, cov2)
        F2.wall('Wing back gables', 'brick', 0, gw, WE, WE + 3.3, ops2, outline=[(0, WE), (gw, WE), (gw, WE + 1.5), (gw / 2, WE + 3.3), (0, WE + 1.5)], covers=cov2)
        for a, b in (((-.15, WE + 1.4), (gw / 2, WE + 3.4)), ((gw / 2, WE + 3.4), (gw + .15, WE + 1.4))): F2.bar('Wing back gable coping', 'stone', a, b, .2, -.08, .2)
        gable_roof(B, Frame(B, Fk.P(c, 0, 0)[:2], (-Fk.i[0], -Fk.i[1]), Fk.t), 'Wing back gable roofs', -2.8, 0, -gw / 2, gw / 2, WE + 1.5, 1.8, over=.15, end_over=0, m='slate')
        for u0, ins in ((0, 'right'), (gw, 'left')):
            Fr = Frame.along(B, F2.P(u0, 0, 0)[:2], F2.P(u0, 2.6, 0)[:2], inside=ins); Fr.wall('Wing back gable cheeks', 'brick', 0, 2.6, WE, WE + 1.5, joints=False)

# ---- the two-storey block behind the lean-to
Fm = Frame.along(B, (-C1, MB0), (C1, MB0), inside='left')   # u = x + 18
ops = []; cov = []
GAB = [(0, 7.0, 14.6), (15.4, 20.6, 14.2), (29.0, 36.0, 14.6)]   # end pavilion gables and the tall gable behind the entrance
for x in [4.9, 7.3, 9.7] :
    for u in (18 - x, 18 + x):
        o = Opening(u - .65, u + .65, 7.45, 9.15); ops.append(o); mwin(Fm, 'Upper block windows', o, 2, 2, cov)
for g0, g1, ap in GAB:
    gc = (g0 + g1) / 2
    for dx in ((-1.4, 1.4) if g1 - g0 > 6 else (0,)):
        o = Opening(gc + dx - .65, gc + dx + .65, 7.45, 9.15); ops.append(o); mwin(Fm, 'Upper block windows', o, 2, 2, cov)
    o = Opening(gc - .6, gc + .6, ME + 1.3, ME + 2.6); ops.append(o); mwin(Fm, 'Upper block gable lights', o, 2, 1, cov)
Fm.box('Upper block stone band', 'stone', 0, 36, -.18, .02, 7.2, 7.4); cov.append((0, 36, 7.2, 7.4))
Fm.wall('Upper block front wall face', 'brick', 0, 36, LT - .2, ME - .15, ops, covers=cov)
Fm.box('Upper block eaves cornice', 'stone', 0, 36, -.3, .02, ME - .15, ME + .1)
for g0, g1, ap in GAB:
    gc = (g0 + g1) / 2; tri = [(g0, ME - .15), (g1, ME - .15), (gc, ap)]
    o = [x for x in ops if g0 < x.c < g1 and x.z0 > ME][0]
    Fm.wall('Upper block gables', 'brick', g0, g1, ME - .15, ap, [o], outline=tri, covers=[(o.u0 - .25, o.u1 + .25, o.z0 - .2, o.top + .25)])
    for a, b in (((g0 - .15, ME + .2), (gc, ap + .2)), ((gc, ap + .2), (g1 + .15, ME + .2))): Fm.bar('Upper block gable coping', 'stone', a, b, .3, -.14, .4)
    for x in (g0 - .3, g1 - .15): Fm.box('Upper block kneelers', 'stone', x, x + .45, -.18, .4, ME - .25, ME + .3)
    Fm.box('Upper block finials', 'stone', gc - .12, gc + .12, -.1, .2, ap + .2, ap + .95)
    depth = (MB1 - MB0) if g1 - g0 > 6 else 5.5
    gable_roof(B, Frame(B, (gc - 18, MB0), (0, 1), (1, 0)), 'Upper block cross roofs', 0, depth, -(g1 - g0) / 2, (g1 - g0) / 2, ME - .15, ap - ME + .15, over=.3, end_over=0, m='slate')
gable_roof(B, Frame(B, (-C1, 0), (1, 0), (0, 1)), 'Upper block roof', 0, 36, MB0, MB1, ME, MRISE, over=.3, end_over=0, m='slate')
for xe, ins in ((-C1, 'right'), (C1, 'left')):
    Fx = Frame.along(B, (xe, MB0), (xe, MB1), inside=ins)
    Fx.wall('Upper block end walls', 'brick', 0, MB1 - MB0, 0, ME)
for xc in (-C1 + .8, C1 - .8): chimney('Upper block chimneys', xc, 9.0, ME, ME + MRISE + 2.2)
# back wall: two storeys of windows; the pavilions' back gables
Fbk = Frame.along(B, (C1, MB1), (-C1, MB1), inside='left')
ops = []; cov = []
for k in range(12):
    c = (k + .5) * 3.0
    for z0, z1 in ((1.0, 3.3), (5.4, 7.7)):
        if abs(c - 18) < 1 and z0 < 2:
            o = Opening(c - .9, c + .9, .1, 2.9); ops.append(o); Fbk.door('Back door', o, R=.2, m='door'); continue
        o = Opening(c - .7, c + .7, z0, z1); ops.append(o); mwin(Fbk, 'Upper block back windows', o, 2, 2, cov)
Fbk.box('Upper block back band', 'stone', 0, 36, -.18, .02, 4.6, 4.8); cov.append((0, 36, 4.6, 4.8))
Fbk.wall('Upper block back wall face', 'brick', 0, 36, 0, ME - .15, ops, covers=cov)
Fbk.box('Upper block back eaves', 'stone', 0, 36, -.3, .02, ME - .15, ME + .1)
for pc in (3.5, 32.5):
    tri = [(pc - 3.5, ME - .15), (pc + 3.5, ME - .15), (pc, 14.6)]; o = Opening(pc - .6, pc + .6, ME + 1.3, ME + 2.6); cov = []
    mwin(Fbk, 'Upper block back gable lights', o, 2, 1, cov)
    Fbk.wall('Upper block back gables', 'brick', pc - 3.5, pc + 3.5, ME - .15, 14.6, [o], outline=tri, covers=cov)
    for a, b in (((pc - 3.65, ME + .2), (pc, 14.8)), ((pc, 14.8), (pc + 3.65, ME + .2))): Fbk.bar('Upper block back gable coping', 'stone', a, b, .3, -.14, .4)

# ---- the entrance block (8 m, two storeys, on the street; Street View 08)
el = -.9; EW = 2 * EB; ec = EB; CE = 8.4; EAP = 12.6
Fe = Frame.along(B, (-EB, el), (EB, el), inside='left')
ops = []; cov = []
door = Opening(ec - 1.1, ec + 1.1, .45, 3.0, 'round'); ops.append(door)
Fe.door('Entrance doors', door, R=.45, m='door', panels=True)
Fe.arch_ring('Entrance arch', 'stone', door, depth=.35, proj=.12, joint_mat='dstone')
for x in (ec - 1.55, ec + 1.15):  # square stone pilasters with capitals
    Fe.box('Entrance pilasters', 'stone', x, x + .4, -.3, .02, .2, 4.4)
    Fe.box('Entrance pilaster capitals', 'stone', x - .06, x + .46, -.38, .02, 4.4, 4.62)
Fe.box('Entrance carved band', 'stone', ec - 1.6, ec + 1.6, -.2, .02, 4.62, 5.35)
for k in range(6):   # six carved figures in niches, three each side of a centre bracket
    x = ec + (-1.25 + k * .42 + (.16 if k > 2 else -.04))
    o = Opening(x - .14, x + .14, 4.72, 5.1, 'round')
    Fe.prism('Entrance niches', 'dstone', o.outline(10), -.21, -.19)
    Fe.box('Entrance carved figures', 'stone', x - .07, x + .07, -.3, -.2, 4.75, 5.08)
    Fe.box('Entrance carved figure heads', 'stone', x - .05, x + .05, -.3, -.2, 5.08, 5.2)
Fe.box('Entrance centre bracket', 'stone', ec - .12, ec + .12, -.4, -.18, 4.62, 5.35)
Fe.box('Entrance entablature', 'stone', ec - 1.75, ec + 1.75, -.45, .02, 5.35, 5.62)
pts = [(ec + 1.5 * math.cos(math.pi * (1 - j / 16)), -.25 - .55 * math.sin(math.pi * j / 16)) for j in range(17)]
for z0, z1 in ((5.62, 5.85), (7.65, 7.9)):   # curved oriel over the door
    for a, b in zip(pts, pts[1:]):
        Fe.poly('Oriel slabs', 'stone', [(a[0], a[1], z1), (b[0], b[1], z1), (b[0], 0, z1), (a[0], 0, z1)], (0, 0, 1))
        Fe.poly('Oriel slabs', 'stone', [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], 0, z0), (a[0], 0, z0)], (0, 0, -1))
        Fe.poly('Oriel slabs', 'stone', [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], ((a[0] + b[0]) / 2 - ec, (a[1] + b[1]) / 2, 0))
for a, b in zip(pts, pts[1:]):
    Fe.poly('Oriel glass', 'glass', [(a[0], a[1] + .06, 5.85), (b[0], b[1] + .06, 5.85), (b[0], b[1] + .06, 7.65), (a[0], a[1] + .06, 7.65)], (0, -1, 0))
for j in range(0, 17, 4):
    x, y = pts[j]; Fe.box('Oriel stone mullions', 'stone', x - .08, x + .08, y - .02, y + .12, 5.85, 7.65)
o = Opening(ec - .6, ec + .6, 9.0, 10.3, 'round'); ops.append(o); mwin(Fe, 'Entrance gable window', o, 2, 1, cov)
for x in (1.25, EW - 1.25):
    o = Opening(x - .8, x + .8, *GROUND); ops.append(o); mwin(Fe, 'Entrance block windows', o, 2, 3, cov)
    o = Opening(x - .8, x + .8, 5.0, 7.5); ops.append(o); mwin(Fe, 'Entrance block windows', o, 2, 2, cov)
cov += [(ec - 1.75, ec + 1.75, .2, 5.62), (ec - 1.55, ec + 1.55, 5.62, 7.9)]
for z in (3.75, 7.9): Fe.box('Entrance stone bands', 'stone', -.02, EW + .02, -.2, .02, z, z + .2); cov.append((0, EW, z, z + .2))
Fe.box('Entrance plinth', 'stone', -.02, EW + .02, -.18, .02, 0, .5)
Fe.wall('Entrance block wall face', 'brick', 0, EW, .5, EAP, ops, outline=[(0, .5), (EW, .5), (EW, CE), (ec, EAP), (0, CE)], covers=cov)
for a, b in (((-.15, CE + .3), (ec, EAP + .2)), ((ec, EAP + .2), (EW + .15, CE + .3))): Fe.bar('Entrance gable coping', 'stone', a, b, .3, -.14, .4)
for x in (-.3, EW - .15): Fe.box('Entrance kneelers', 'stone', x, x + .45, -.18, .4, CE - .1, CE + .42)
Fe.box('Entrance finial', 'stone', ec - .12, ec + .12, -.1, .2, EAP + .2, EAP + .95)
for u0, ins in ((0, 'right'), (EW, 'left')):
    Fr = Frame.along(B, (-EB + u0, el), (-EB + u0, MB0), inside=ins)
    ops2 = [Opening(1.6, 2.8, 5.0, 7.5)]; cov2 = []; mwin(Fr, 'Entrance block side windows', ops2[0], 2, 2, cov2)
    Fr.wall('Entrance block sides', 'brick', 0, MB0 - el, .5, CE, ops2, covers=cov2)
gable_roof(B, Frame(B, (0, el), (0, 1), (1, 0)), 'Entrance block roof', 0, MB0 - el, -EB, EB, CE, EAP - CE, over=.3, end_over=0, m='slate')
for i in range(4): Fe.box('Entrance steps', 'stone', ec - 1.5, ec + 1.5, -1.25 + i * .28, -.97 + i * .28, 0, .12 + i * .11)
Fg = Frame.along(B, (-12, -4.2), (12, -4.2), inside='left')   # gate piers with ball finials and railings
for x in (12 - 1.9, 12 + 1.9):
    Fg.box('Gate piers', 'stone', x - .3, x + .3, -.3, .3, 0, 2.0); Fg.box('Gate pier caps', 'stone', x - .38, x + .38, -.38, .38, 2.0, 2.15)
    Fg.box('Gate pier balls', 'stone', x - .2, x + .2, -.2, .2, 2.25, 2.65)
for a, b in ((0, 12 - 2.2), (12 + 2.2, 24)):
    Fg.box('Railings dwarf wall', 'stone', a, b, -.15, .15, 0, .45)
    Fg.box('Railings top rail', 'iron', a, b, -.03, .03, 1.45, 1.5)
    n = int((b - a) / .14)
    for k in range(n + 1): Fg.box('Railings', 'iron', a + k * (b - a) / n - .012, a + k * (b - a) / n + .012, -.012, .012, .45, 1.55)

objects = B.finish(root, bevel={'stone'})
tris = export_glb(objects, root, P / 'manfield-model-v4.glb'); print('MANFIELD_V4_POLYS', tris)
cam = studio((0, 6, 4), key=(-40, -60, 60), fill=(60, -30, 40), rim=(0, 70, 50))
for name, loc, tgt, lens in (('street', (-14, -24, 1.7), (-6, 0, 6), 24), ('aerial-back', (10, 75, 40), (0, 6, 4), 32),
                             ('aerial-front', (-20, -70, 35), (0, 6, 4), 32), ('wing', (30, -14, 1.7), (36, 0, 4.5), 28)):
    shot(cam, loc, tgt, lens, P / ('manfield-model-v4-%s.png' % name))
bpy.ops.wm.save_as_mainfile(filepath=str(P / 'manfield-model-v4.blend'))
print('MANFIELD_V4_READY', len(objects))
