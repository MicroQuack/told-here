"""Tricker's, 54-62 St Michael's Road: model v3 (Claude, 1 Nov 2026). A rebuild of Codex's v2 to the Church's v3
standard with the shared kit (real window openings, brick joints, separate dressings).
Run: blender -b -P build_trickers_v3.py [-- shot names]

Read from Steve's Google Earth 24-26, his St Michael's Road photos of 13 Oct, Codex's 4 pictures, Geograph 8417884 and
Historic England 1390673. Google Earth's place pin (52 14 28.0 N, 0 53 19.9 W) sits on the street front at the joint
between the glazed range and the c.1912 range; that fixes the plan along the street. Lengths are scaled from the
Google Earth top view (glazed range 17.5 m, c.1912 + 1930s front 26.1 m); the depth to the back of the wing (24 m)
matches the OSM block. See NOTES.md, V3.
  East to west (left to right from the street):
  Range 3 (1930s): three bays of iron-framed windows, pilasters and aprons, under the same cornice and slate roof as
     Range 2.
  Range 2 (c.1912): orange-red brick, seven bays: the moulded doorcase at the far left, five ground-floor windows,
     six windows on each upper floor, the taking-in doors at the far right; pilasters from the first floor to the
     cornice, brick aprons under the second-floor windows. Slate roof with a brick gable above the glazed range.
  Range 1 (1930s front): dark brown glazed brick, flat roof with a railing. Four bays between piers: cart doors,
     a 4-light window and the shop door, then two wide windows; 3- and 5-light leaded windows above; timber fascias,
     a broad grey band under the second floor.
  No. 54 (the house, now offices): painted red brick, two storeys, bracketed eaves, arched doorway, slate roof.
  Behind: a three-storey wing with white windows and a south gable (fire escape side), a white-walled shed with a
     pale sheet roof, two-storey flat-roofed back blocks behind Range 1 and the house, and a light well.
Coordinates: metres; same origin and axes as v1/v2 (the map entry). +X runs along St Michael's Road towards the west,
+Y into the works (south), Z up. The street front is Y = 0.
"""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector, Matrix
P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from lm_build import *

s = reset_scene()
M = materials({
    'glazed': ("Range 1 - dark brown glazed brick", (.17, .045, .035), .32),
    'gband': ('Glazed brick bands and copings - brown', (.22, .07, .045), .35),
    'grey': ('Broad band under the second floor - weathered grey', (.40, .37, .34)),
    'brick2': ('Range 2 - orange red brick c.1912', (.56, .25, .13)),
    'brick3': ('Range 3 - red brick 1930s', (.48, .20, .12)),
    'rear': ('Back ranges - red brick', (.43, .17, .11)),
    'house': ('No. 54 - painted red brick', (.43, .11, .10)),
    'mortar': ('Brick joints', (.33, .18, .12)),
    'mortarg': ('Glazed brick joints - buff', (.36, .27, .21)),
    'mortarh': ('No. 54 joints - dark red', (.30, .08, .07)),
    'paint': ('Painted stone and stucco dressings', (.76, .70, .58)),
    'white': ('White painted walls', (.80, .80, .77)),
    'frame': ('Window frames - dark brown timber', (.15, .10, .075)),
    'frame2': ('Range 2 window frames - dark painted', (.32, .27, .22)),
    'steel': ('Iron window frames - grey', (.40, .41, .40)),
    'wframe': ('White window frames', (.84, .84, .81)),
    'glass': ('Window glass - matt grey', (.20, .235, .235), .5),
    'sill': ('Stone sills', (.55, .50, .42)),
    'door': ('Timber doors and fascias - stained', (.16, .10, .065)),
    'roof': ('Welsh slate roof', (.20, .215, .225)),
    'ridge': ('Ridges', (.25, .25, .25), .6),
    'lead': ('Flat roofs - dark felt', (.17, .17, .17)),
    'sheet': ('Shed roof sheeting - pale grey', (.66, .67, .66)),
    'gutter': ('Cast iron pipes', (.30, .25, .25), .5),
    'iron': ('Roof railing - grey steel', (.25, .26, .26), .5),
})
B = Builder()
root = bpy.data.objects.new("TRICKERS ST MICHAELS ROAD - ARTISTS IMPRESSION V3", None); bpy.context.collection.objects.link(root)
root['label'] = "Artist's impression: modelled from photos"
root['source'] = ("Historic England 1390673; Chris Allen Geograph 8417884; Steve Hodges photos 13 Oct 2026 and Google Earth "
                  "views 31 Oct 2026 (private reference, not copied); OSM building outline 1285402891")

# ---- plan --------------------------------------------------------------------------------------------------------------
XE, X3, XJ, XH, XW = -27.0, -19.2, -0.9, 16.6, 22.1   # east end, Range 3 | Range 2, Range 2 | Range 1, Range 1 | house, west end
DR, DG, DH = 10.5, 8.0, 8.0                           # depth of the slate-roofed front range, of Range 1, of the house
XW0, XW1, YB = -14.2, -5.8, 24.0                      # the three-storey wing; back line of the works
ZR, RR = 12.0, 3.7                                    # Range 2/3 wall top (cornice top) and roof rise
ZG = 12.3                                             # Range 1 parapet (under its coping)
ZH, RH = 8.0, 2.2                                     # house eaves and roof rise
ZS, RS = 5.5, 0.9                                     # shed
ZB = 7.0                                              # back blocks behind Range 1 and the house
U = lambda x: x - XE                                  # street front u from the east end

F = Frame.along(B, (XE, 0), (XW, 0), inside='left')


def glazed_win(Fr, sec, u0, u1, z0, z1, lights, top=None, frame='frame', sill='gband', R=.2):
    """Leaded mullion-and-transom window: heavy mullions between lights, small leaded panes, a transom under the top lights."""
    o = Opening(u0, u1, z0, z1)
    Fr.window(sec, o, R=R, cols=lights * 2, rows=max(3, round((z1 - z0) / .32)), fw=.07, bw=.018, frame=frame,
              sill=sill, mullion_every=2)
    if top: Fr.box(sec + ' frame', frame, u0, u1, R - .12, R - .05, top - .045, top + .045)
    return o


def win(Fr, sec, c, w, z0, z1, cols=2, rows=3, frame='frame2', sill='paint', R=.22, lintel=None):
    o = Opening(c - w / 2, c + w / 2, z0, z1)
    Fr.window(sec + ' windows', o, R=R, cols=cols, rows=rows, frame=frame, sill=sill)
    if lintel: Fr.arch_ring(sec + ' brick lintels', lintel, o, depth=.2, proj=.02)
    return o


def lintel_cov(ops): return [(o.u0 - .11, o.u1 + .11, o.z1, o.z1 + .2) for o in ops]


def pipe(Fr, u, z0, z1, d=-.27):
    Fr.box('Downpipes', 'gutter', u - .05, u + .05, d - .05, d + .05, z0, z1)
    Fr.box('Downpipes', 'gutter', u - .09, u + .09, d - .07, d + .07, z1 - .25, z1)


# ---- Range 1: glazed brick front -----------------------------------------------------------------------------------------
u0g, u1g = U(XJ), U(XH)                                # 26.1 .. 43.6
PW = .55
bays = []
u = u0g
for w in (2.9, 3.95, 3.95, 3.95):
    bays.append((u + PW, u + PW + w)); u += PW + w
piers = [(b[0] - PW, b[0]) for b in bays] + [(bays[-1][1], bays[-1][1] + PW)]
ops, cov = [], []
# ground floor
a, b = bays[0]
cart = Opening(a + .2, b - .2, 0, 3.55); ops.append(cart)
F.door('Range 1 cart doors', cart, R=.2, m='door')
F.box('Range 1 cart doors centre rail', 'frame', (cart.u0 + cart.u1) / 2 - .03, (cart.u0 + cart.u1) / 2 + .03, .1, .14, 0, 3.55)
for k in range(2):     # glazed top panels of the cart doors
    g = Opening(cart.u0 + .15 + k * (cart.u1 - cart.u0) / 2, cart.u0 - .15 + (k + 1) * (cart.u1 - cart.u0) / 2, 2.75, 3.35)
    F.window('Range 1 cart door lights', g, R=.13, cols=2, rows=1, frame='door', sill=None)
a, b = bays[1]
ops.append(glazed_win(F, 'Range 1 ground windows', a + .25, b - 1.25, 1.25, 3.55, 4, top=3.0))
sd = Opening(b - 1.1, b - .2, 0, 3.55); ops.append(sd)
F.door('Range 1 shop door', Opening(sd.u0, sd.u1, .15, 2.75), R=.2, m='door', panels=False)
F.box('Range 1 shop door transom', 'door', sd.u0, sd.u1, .04, .14, 2.75, 2.85)
F.window('Range 1 shop door overlight', Opening(sd.u0, sd.u1, 2.85, 3.55), R=.2, cols=2, rows=2, frame='door', sill=None)
F.window('Range 1 shop door glazing', Opening(sd.u0 + .15, sd.u1 - .15, 1.2, 2.55), R=.15, cols=3, rows=4, frame='door', sill=None)
F.box('Range 1 shop door step', 'gband', sd.u0 - .05, sd.u1 + .05, -.25, .2, 0, .15)
for (a, b), n in zip(bays[2:], (5, 6)):
    ops.append(glazed_win(F, 'Range 1 ground windows', a + .25, b - .25, 1.25, 3.55, n, top=3.0))
# upper floors
for (a, b), n1, n2 in zip(bays, (3, 5, 5, 6), (3, 5, 5, 5)):
    ops.append(glazed_win(F, 'Range 1 first floor windows', a + .25, b - .25, 4.95, 7.35, n1, top=6.6))
    ops.append(glazed_win(F, 'Range 1 second floor windows', a + .25, b - .25, 8.95, 11.2, n2, top=10.5, sill=None))
    for z0, z1, m in ((3.6, 4.2, 'door'), (7.4, 7.7, 'door'), (11.25, 11.5, 'gband')):   # fascias and window heads
        F.box('Range 1 fascias and heads', m, a, b, -.05, .02, z0, z1); cov.append((a, b, z0, z1))
for z0, z1, m, pr in ((0, .2, 'gband', .05), (4.2, 4.45, 'gband', .1), (8.05, 8.85, 'grey', .22)):
    F.box('Range 1 bands', m, u0g, u1g, -pr, .02, z0, z1); cov.append((u0g, u1g, z0, z1))
for a, b in piers:
    F.pier('Range 1 piers', 'glazed', a, b, 0, ZG, proj=.15, covers=[(a, b, 8.05, 8.85), (a, b, 0, .9)], mortar='mortarg')
    F.box('Range 1 pier bases', 'gband', a - .07, b + .07, -.26, .02, 0, .9)
    F.box('Range 1 pier bases', 'gband', a - .03, b + .03, -.21, .02, .9, 1.0)
    cov.append((a, b, 0, ZG))
F.wall('Range 1 front', 'glazed', u0g, u1g, 0, ZG, ops, covers=cov, mortar='mortarg')
F.box('Range 1 parapet coping', 'gband', u0g, u1g, -.12, .36, ZG, ZG + .15)
F.box('Range 1 parapet back', 'glazed', u0g, u1g, .02, .3, 11.95, ZG)
pipe(F, U(XJ) + .28, .1, ZG); pipe(F, piers[3][0] + .27, .1, ZG)

# ---- Range 2 (c.1912) and Range 3 (1930s): one cornice, one slate roof ---------------------------------------------------
u2, u3 = U(X3), U(XJ)                                  # 7.8 .. 26.1
pitch = (u3 - u2) / 7
bl = [u2 + k * pitch for k in range(8)]
pil2 = [(x - .225, x + .225) for x in bl[:-1]] + [(u3 - .45, u3)]
pil3 = [(0, .45), (2.6 - .225, 2.6 + .225), (5.2 - .225, 5.2 + .225)]
ops2, cov2, ops3, cov3 = [], [], [], []
spans2 = [(pil2[k][1], pil2[k + 1][0]) for k in range(7)]
for i, (a, b) in enumerate(spans2):
    c = (a + b) / 2
    if i == 0:          # moulded doorcase (far left)
        d = Opening(c - .8, c + .8, 0, 3.35); ops2.append(d)
        F.door('Range 2 doorcase doors', Opening(d.u0, d.u1, 0, 2.85), R=.25, m='door')
        F.box('Range 2 doorcase transom', 'paint', d.u0, d.u1, .1, .2, 2.85, 2.95)
        F.window('Range 2 doorcase fanlight', Opening(d.u0, d.u1, 2.95, 3.35), R=.25, cols=4, rows=1, frame='frame2', sill=None)
        for p0, p1 in ((d.u0 - .32, d.u0 - .02), (d.u1 + .02, d.u1 + .32)):
            F.box('Range 2 doorcase pilasters', 'paint', p0, p1, -.13, .02, 0, 3.35); cov2.append((p0, p1, 0, 3.35))
        F.box('Range 2 doorcase entablature', 'paint', d.u0 - .42, d.u1 + .42, -.2, .02, 3.35, 3.72)
        F.box('Range 2 doorcase entablature', 'paint', d.u0 - .5, d.u1 + .5, -.26, .02, 3.6, 3.72)
        cov2.append((d.u0 - .5, d.u1 + .5, 3.35, 3.72))
    elif i == 6:        # taking-in doors (far right), all three floors
        for z0, z1, w in ((0, 3.4, 1.5), (4.6, 7.25, 1.35), (8.3, 10.75, 1.35)):
            d = Opening(c - w / 2, c + w / 2, z0, z1); ops2.append(d)
            F.door('Range 2 taking-in doors', d, R=.22, m='door')
            F.arch_ring('Range 2 brick lintels', 'brick2', d, depth=.2, proj=.02)
            if z0 > 0: F.box('Range 2 taking-in sills', 'paint', d.u0 - .07, d.u1 + .07, -.08, .11, z0 - .1, z0)
    else:
        ops2.append(win(F, 'Range 2 ground', c, 1.2, .8, 3.4, rows=4, lintel='brick2'))
    if i < 6:
        ops2.append(win(F, 'Range 2 first floor', c, 1.35, 4.75, 7.25, rows=4, lintel='brick2'))
        ops2.append(win(F, 'Range 2 second floor', c, 1.35, 8.45, 10.75, rows=3, lintel='brick2'))
        F.box('Range 2 aprons', 'brick2', c - .8, c + .8, -.07, .02, 7.85, 8.33); cov2.append((c - .8, c + .8, 7.85, 8.33))
cov2 += lintel_cov(ops2)
spans3 = [(pil3[k][1], (pil3 + [pil2[0]])[k + 1][0]) for k in range(3)]
for a, b in spans3:
    c = (a + b) / 2
    for z0, z1, r in ((.8, 3.4, 5), (4.75, 7.25, 5), (8.45, 10.75, 4)):
        ops3.append(win(F, 'Range 3 iron windows', c, 1.6, z0, z1, cols=4, rows=r, frame='steel', lintel='brick3'))
    F.box('Range 3 aprons', 'brick3', c - .95, c + .95, -.07, .02, 7.85, 8.33); cov3.append((c - .95, c + .95, 7.85, 8.33))
cov3 += lintel_cov(ops3)
for (p0, p1), m, cv in [(p, 'brick2', cov2) for p in pil2] + [(p, 'brick3', cov3) for p in pil3]:
    F.pier('Range 2 and 3 pilasters', m, p0, p1, 4.1, 11.3, proj=.12)
    F.box('Range 2 and 3 pilaster corbels', 'paint', p0 - .05, p1 + .05, -.18, .02, 4.1, 4.42)
    cv.append((p0, p1, 4.1, 11.3))
for z0, z1, pr in ((3.8, 4.1, .1), (11.3, 11.6, .1), (11.6, ZR, .3)):        # ground band, frieze, cornice
    F.box('Range 2 and 3 bands and cornice', 'paint', 0, u3, -pr, .02, z0, z1)
    cov2.append((u2, u3, z0, z1)); cov3.append((0, u2, z0, z1))
F.box('Range 2 and 3 cornice', 'paint', 0, u3, -.2, .02, 11.55, 11.6)
F.wall('Range 2 front', 'brick2', u2, u3, 0, 11.3, ops2, covers=cov2)
F.wall('Range 3 front', 'brick3', 0, u2, 0, 11.3, ops3, covers=cov3)
gable_roof(B, F, 'Range 2 and 3 slate roof', 0, u3, 0, DR, ZR, RR, over=.2, end_over=.12)

# end walls of the slate-roofed front range
Fe = Frame.along(B, (XE, DR), (XE, 0), inside='left')                 # east end (against the temple side)
Fe.wall('Range 3 east end', 'brick3', 0, DR, 0, ZR, step=0)
Fe.wall('Range 3 east gable', 'brick3', 0, DR, ZR, ZR + RR, outline=[(0, ZR), (DR, ZR), (DR / 2, ZR + RR)], step=0)
Fj = Frame.along(B, (XJ, 0), (XJ, DR), inside='left')                 # brick gable above the glazed range
Fj.wall('Range 2 west gable', 'brick2', 0, DR, 11.9, ZR + RR, outline=[(0, 11.9), (DR, 11.9), (DR / 2, ZR + RR)], step=0)
# back wall of the front range: the light well (beside the glazed range) and above the shed
Fb = Frame.along(B, (XJ, DR), (XW1, DR), inside='left')
ops = [win(Fb, 'Range 2 back', Fb.length / 2, 2.4, z0, z1, cols=4, rows=r, frame='steel', sill='sill')
       for z0, z1, r in ((1.0, 3.3, 4), (4.8, 7.2, 4), (8.45, 10.75, 4))]
Fb.wall('Range 2 back wall (light well)', 'brick2', 0, Fb.length, 0, ZR, ops, step=0)
Fb2 = Frame.along(B, (XW0, DR), (XE, DR), inside='left')
ops = [win(Fb2, 'Range 3 back', c, 1.8, 8.45, 10.75, cols=4, rows=4, frame='steel', sill='sill') for c in (1.6, 4.6, 7.6, 10.4)]
Fb2.wall('Range 3 back wall (above the shed)', 'brick3', 0, Fb2.length, 0, ZR, ops, step=0)

# ---- Range 1: sides, back, roof, railing ----------------------------------------------------------------------------------
Fgw = Frame.along(B, (XH, 0), (XH, DG), inside='left')                # west side, against the house
Fgw.wall('Range 1 west wall', 'glazed', 0, DG, 0, ZG, step=0, mortar='mortarg')
Fgw.box('Range 1 parapet coping', 'gband', -.12, DG, -.12, .36, ZG, ZG + .15)
Fgw.box('Range 1 parapet back', 'glazed', .3, DG - .3, .02, .3, 11.95, ZG)
Fgb = Frame.along(B, (XH, DG), (XJ, DG), inside='left')               # back, above the back block
ops = [win(Fgb, 'Range 1 back', c, 2.6, 8.95, 11.2, cols=4, rows=4, frame='steel', sill='sill')
       for c in (2.4, 6.9, 11.4, 15.3)]
Fgb.wall('Range 1 back wall', 'rear', 0, Fgb.length, ZB - .1, ZG, ops, step=0)
Fgb.box('Range 1 parapet coping', 'gband', -.12, Fgb.length + .12, -.12, .36, ZG, ZG + .15)
Fgb.box('Range 1 parapet back', 'rear', .3, Fgb.length, .02, .3, 11.95, ZG)
Fgs = Frame.along(B, (XJ, DG), (XJ, DR), inside='left')               # Range 2's side above the back block
Fgs.wall('Range 2 west wall above the back block', 'brick2', 0, Fgs.length, ZB - .1, 11.9, step=0)
B.slab('Range 1 flat roof', 'lead', [(XJ, .1, 11.95), (XH, .1, 11.95), (XH, DG, 11.95), (XJ, DG, 11.95)], .15)
Fr = Frame.along(B, (4.0, 5.2), (6.6, 5.2), inside='left')            # stair and lift housing on the roof
ops = [Opening(.9, 1.7, 11.95, 13.9)]
Fr.door('Roof stair door', ops[0], R=.15, m='door')
Fr.wall('Roof stair housing', 'rear', 0, 2.6, 11.95, 14.2, ops, step=0)
for a, b in (((6.6, 5.2), (6.6, 7.6)), ((6.6, 7.6), (4.0, 7.6)), ((4.0, 7.6), (4.0, 5.2))):
    Fx = Frame.along(B, a, b, inside='left'); Fx.wall('Roof stair housing', 'rear', 0, Fx.length, 11.95, 14.2, step=0)
B.slab('Roof stair housing roof', 'lead', [(3.9, 5.1, 14.35), (6.7, 5.1, 14.35), (6.7, 7.7, 14.35), (3.9, 7.7, 14.35)], .15)
RT, RB = ZG + .15, ZG + 1.1
xs = [XJ + .25 + k * (XH - XJ - .5) / 8 for k in range(9)]
for x in xs:
    B.beam('Roof railing', 'iron', (x, .12, RT - .05), (x, .12, RB), w=.05, h=.05, lift=0)
for z in (RT + .5, RB):
    B.beam('Roof railing', 'iron', (XJ + .25, .12, z), (XH - .25, .12, z), w=.045, h=.045, lift=0)
for x in (XJ + .25, XH - .25):
    for y in (2.6, 5.2, DG - .3):
        B.beam('Roof railing', 'iron', (x, y, 11.9), (x, y, RB), w=.05, h=.05, lift=0)
    for z in (RT + .5, RB):
        B.beam('Roof railing', 'iron', (x, .12, z), (x, DG - .3, z), w=.045, h=.045, lift=0)

# ---- No. 54, the house ---------------------------------------------------------------------------------------------------
uh0, uh1 = U(XH), U(XW)                                # 43.6 .. 49.1
opsh, covh = [], []
o = Opening(uh0 + .45, uh0 + 2.95, .8, 2.95); opsh.append(o)
F.window('House ground window', o, R=.18, cols=3, rows=2, frame='wframe', sill='paint')
F.arch_ring('House brick arches', 'house', o, depth=.2, proj=.02)
dr = Opening(uh1 - 1.55, uh1 - .5, 0, 2.45, 'round'); opsh.append(dr)
F.door('House doorway', Opening(dr.u0, dr.u1, 0, 2.3), R=.35, m='door', panels=True)
F.window('House doorway fanlight', Opening(dr.u0, dr.u1, 2.35, 2.45, 'round'), R=.35, cols=2, rows=1, frame='wframe', sill=None)
F.box('House doorway fanlight', 'wframe', dr.u0, dr.u1, .22, .3, 2.3, 2.38)
F.arch_ring('House doorway arch', 'house', dr, depth=.24, proj=.03)
o = Opening(uh0 + .55, uh1 - .9, 4.1, 6.35); opsh.append(o)
F.window('House first floor window', o, R=.18, cols=4, rows=2, frame='wframe', sill='paint')
F.arch_ring('House brick arches', 'house', o, depth=.2, proj=.02)
covh += [(x.u0 - .11, x.u1 + .11, x.z1, x.top + .25) for x in opsh]
for z0, z1, pr in ((3.35, 3.55, .06), (7.55, ZH, .32)):
    F.box('House band and eaves cornice', 'paint', uh0, uh1, -pr, .02, z0, z1); covh.append((uh0, uh1, z0, z1))
for k in range(9):
    u = uh0 + .3 + k * (uh1 - uh0 - .6) / 8
    F.box('House eaves brackets', 'paint', u - .07, u + .07, -.26, .02, 7.15, 7.55); covh.append((u - .07, u + .07, 7.15, 7.55))
F.wall('House front', 'house', uh0, uh1, 0, ZH, opsh, covers=covh, mortar='mortarh')
gable_roof(B, F, 'House slate roof', uh0, uh1, 0, DH, ZH, RH, over=.3, end_over=.15)
Fhw = Frame.along(B, (XW, DH), (XW, 0), inside='right')
Fhw.wall('House west wall', 'house', 0, DH, 0, ZH, step=0, mortar='mortarh')
Fhw.wall('House west gable', 'house', 0, DH, ZH, ZH + RH, outline=[(0, ZH), (DH, ZH), (DH / 2, ZH + RH)], step=0, mortar='mortarh')
Fhb = Frame.along(B, (XW, DH), (XH, DH), inside='left')
Fhb.wall('House back wall', 'house', 0, Fhb.length, ZB - .1, ZH, step=0, mortar='mortarh')
F.box('House chimney', 'house', uh1 - .9, uh1 - .1, 3.8, 4.8, ZH + RH - .8, ZH + RH + 1.3)
F.box('House chimney cap', 'paint', uh1 - 1.0, uh1, 3.7, 4.9, ZH + RH + 1.3, ZH + RH + 1.45)

# ---- back blocks behind Range 1 and the house (two storeys, flat roofs) ---------------------------------------------------
def back_wall(a, b, inside, name, wins, z1=ZB, m='rear'):
    Fx = Frame.along(B, a, b, inside=inside); ops = []
    for c in wins:
        for z0, zz in ((1.0, 2.9), (4.2, 6.1)):
            ops.append(win(Fx, name, c, 1.8, z0, zz, cols=3, rows=3, frame='wframe', sill='sill'))
    Fx.wall(name, m, 0, Fx.length, 0, z1, ops, step=0)
    Fx.box(name + ' coping', 'gband', -.1, Fx.length + .1, -.1, .3, z1 - .05, z1 + .12)
    return Fx


back_wall((XJ, YB), (XJ, DR), 'left', 'Back block east wall (light well)', (3.0, 9.0))
back_wall((XH, YB), (XJ, YB), 'left', 'Back block south wall', (2.0, 5.5, 9.0, 12.5, 15.8))
back_wall((XH, 16.0), (XH, YB), 'left', 'Back block west wall', (2.5, 5.5))
back_wall((XW, 16.0), (XW, DH), 'right', 'House back block west wall', (3.5,))
back_wall((XH, 16.0), (XW, 16.0), 'right', 'House back block south wall', (2.75,))
B.slab('Back blocks flat roof', 'lead', [(XJ, DG, ZB), (XH, DG, ZB), (XH, YB, ZB), (XJ, YB, ZB)], .15)
B.slab('Back blocks flat roof', 'lead', [(XH, DH, ZB), (XW, DH, ZB), (XW, 16.0, ZB), (XH, 16.0, ZB)], .15)

# ---- the three-storey wing behind Range 2 -------------------------------------------------------------------------------
Fw = Frame.along(B, (XW1, DR), (XW1, YB), inside='left')              # west side, facing the light well and yard
ops = []
for c in (1.75, 5.1, 8.45, 11.8):
    for z0, z1 in ((1.0, 3.2), (4.8, 7.0), (8.5, 10.8)):
        ops.append(win(Fw, 'Wing west', c, 2.3, z0, z1, cols=4, rows=3, frame='wframe', sill='sill'))
Fw.wall('Wing west wall', 'rear', 0, Fw.length, 0, ZR, ops, step=0)
Fws = Frame.along(B, (XW1, YB), (XW0, YB), inside='left')             # south gable (fire escape side)
ops = []
for c in (2.0, 4.6):           # windows clear of the fire escape
    for z0, z1 in ((1.0, 3.2), (4.8, 7.0), (8.5, 10.8)):
        ops.append(win(Fws, 'Wing south', c, 1.6, z0, z1, cols=3, rows=3, frame='wframe', sill='sill'))
for z0, z1 in ((0, 2.2), (4.6, 6.7), (8.3, 10.4)):   # fire exits onto the escape
    d = Opening(6.7, 7.6, z0, z1); ops.append(d); Fws.door('Wing fire exits', d, R=.15, m='door')
Fws.wall('Wing south wall', 'rear', 0, Fws.length, 0, ZR, ops, step=0)
WR = 3.2
Fws.wall('Wing south gable', 'rear', 0, Fws.length, ZR, ZR + WR, outline=[(0, ZR), (Fws.length, ZR), (Fws.length / 2, ZR + WR)], step=0)
for z in (4.55, 8.25):          # fire escape landings and stairs (Google Earth 25)
    Fws.box('Fire escape', 'iron', 6.1, 8.3, -1.2, 0, z - .08, z)
    Fws.box('Fire escape rails', 'iron', 6.1, 8.3, -1.22, -1.17, z, z + 1.0)
B.beam('Fire escape', 'iron', (XW0 + .2, YB + .75, 0), (XW0 + 2.0, YB + .75, 4.5), w=.9, h=.1, lift=0)
B.beam('Fire escape', 'iron', (XW0 + 2.0, YB + .75, 4.5), (XW0 + .2, YB + .75, 8.2), w=.9, h=.1, lift=0)
Fwe = Frame.along(B, (XW0, YB), (XW0, DR), inside='left')             # east side, above the shed roof
ops = [win(Fwe, 'Wing east', c, 2.3, 8.5, 10.8, cols=4, rows=3, frame='wframe', sill='sill') for c in (1.75, 5.1, 8.45, 11.8)]
Fwe.wall('Wing east wall', 'rear', 0, Fwe.length, 0, ZR, ops, step=0)
Fwr = Frame.along(B, (XW0, YB), (XW0, 5.5), inside='left')            # roof ridge runs back from the street range
gable_roof(B, Fwr, 'Wing slate roof', 0, Fwr.length, 0, XW1 - XW0, ZR, WR, over=.25, end_over=.2)

# ---- the white shed east of the wing --------------------------------------------------------------------------------------
Fss = Frame.along(B, (XW0, YB), (XE, YB), inside='left')
ops = [Opening(2.5, 6.5, 0, 4.0)]
Fss.door('Shed roller door', ops[0], R=.15, m='sheet', panels=False)
for k in range(1, 16):
    Fss.box('Shed roller door slats', 'gutter', 2.5, 6.5, .05, .07, k * .25, k * .25 + .03)
ops.append(win(Fss, 'Shed', 9.2, 1.8, 1.4, 3.0, cols=3, rows=2, frame='wframe', sill='sill'))
Fss.wall('Shed south wall', 'white', 0, Fss.length, 0, ZS, ops, joints=False)
Fss.wall('Shed south gable', 'white', 0, Fss.length, ZS, ZS + RS, outline=[(0, ZS), (Fss.length, ZS), (Fss.length / 2, ZS + RS)], joints=False)
Fse = Frame.along(B, (XE, YB), (XE, DR), inside='left')
ops = [win(Fse, 'Shed', c, 1.8, 1.4, 3.0, cols=3, rows=2, frame='wframe', sill='sill') for c in (3.5, 9.5)]
Fse.wall('Shed east wall', 'white', 0, Fse.length, 0, ZS, ops, joints=False)
gable_roof(B, Fse, 'Shed sheet roof', 0, Fse.length, 0, XW0 - XE, ZS, RS, over=.25, end_over=.2, m='sheet')
for k in range(3):              # roof lights (Google Earth 24)
    y = YB - 2.5 - k * 4.0
    zr = lambda x: ZS + RS * (x - XE) / ((XW0 - XE) / 2) + .05
    B.slab('Shed roof lights', 'glass', [(XE + 2.0, y, zr(XE + 2.0)), (XE + 4.5, y, zr(XE + 4.5)), (XE + 4.5, y - 1.0, zr(XE + 4.5)), (XE + 2.0, y - 1.0, zr(XE + 2.0))], .05)

objects = B.finish(root, bevel={'paint', 'gband', 'grey'})
W = P / 'work-v3'; W.mkdir(exist_ok=True)
tris = export_glb(objects, root, P / 'trickers-model-v3.glb')
print('TR_V3_POLYS', tris)
cam = studio((0, 10, 6))
cam.data.type = 'PERSP'
NORTH = Vector((-.194, -.981, 0))       # plan direction of north (map axes), for the Google Earth views


def shot_up(loc, tgt, lens, path, res, up=NORTH):
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    f = (Vector(tgt) - Vector(loc)).normalized(); r = f.cross(Vector(up)).normalized(); u = r.cross(f)
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()
    sc.render.filepath = str(path); bpy.ops.render.render(write_still=True)


SHOTS = {
    'p114202': ((-5.0, -10.5, 1.6), (6.0, 0, 5.4), 24, (1200, 900)),
    'p114206': ((-4.0, -10.5, 1.6), (6.5, 0, 5.4), 24, (1200, 900)),
    'p114228': ((14.5, -1.4, 1.5), (2.0, 0, 4.2), 18, (1200, 900)),
    'geograph': ((27, -10.5, 1.6), (4, 0, 7.0), 28, (480, 640)),
    'codexsv01': ((12.0, -10.0, 2.4), (12.0, 0, 9.0), 17, (1400, 1120)),
    'codexsv02': ((17.0, -6.0, 1.8), (-15, 2, 7.0), 13, (1400, 846)),
    'ge24': ('top', (-10.1, 20.1, 0), 160, 68, 20, (637, 473)),
    'ge25': ('obl', (-6.0, 15.0, 5), 65, 50, 90, 40, (1280, 709)),
    'ge26': ('obl', (-2.0, 6.0, 6), 155, 50, 90, 40, (1280, 674)),
    'codex01': ('top', (-1.2, -6.2, 0), 230, 68, 22, (1400, 949)),
    'codex02': ('obl', (-5.0, 15.0, 0), 5, 55, 160, 35, (1400, 949)),
    'close-front-range1': ((7.8, -13.0, 5.5), (7.8, 0, 6.0), 32, (1500, 1000)),
    'close-front-range2': ((-10.0, -13.0, 5.5), (-10.0, 0, 6.0), 30, (1500, 1000)),
    'close-front-range3': ((-23.0, -11.0, 5.5), (-23.0, 0, 6.0), 30, (1100, 1000)),
    'close-front-house': ((19.5, -9.0, 4.5), (19.5, 0, 4.5), 30, (900, 1000)),
    'close-junction-roof': ((-0.9, -9.0, 17.0), (-0.9, 5, 12.5), 30, (1400, 1000)),
    'close-east-end': ((-40.0, 5.0, 8.0), (-27, 5.0, 8.0), 28, (1200, 1000)),
    'close-west-end': ((34.0, 8.0, 8.0), (22.1, 8.0, 6.0), 28, (1200, 1000)),
    'close-back-lightwell': ((-3.3, 40.0, 9.0), (-3.3, 14.0, 6.0), 30, (1200, 1000)),
    'close-back-wing': ((-25.0, 45.0, 12.0), (-10.0, 20.0, 7.0), 30, (1400, 1000)),
    'close-back-blocks': ((8.0, 45.0, 10.0), (8.0, 18.0, 6.0), 30, (1400, 1000)),
    'close-shed': ((-40.0, 40.0, 10.0), (-21.0, 18.0, 4.0), 30, (1400, 1000)),
    'close-roof-range1': ((7.8, 30.0, 24.0), (7.8, 6.0, 12.0), 30, (1400, 1000)),
    'corner-nw': ((50, -35, 30), (-3, 10, 5), 30, (1400, 900)),
    'corner-ne': ((-55, -35, 30), (-3, 10, 5), 30, (1400, 900)),
    'corner-se': ((-55, 60, 35), (-3, 10, 5), 30, (1400, 900)),
    'corner-sw': ((50, 60, 35), (-3, 10, 5), 30, (1400, 900)),
    'top': ('top', (-2.5, 11.0, 0), 140, 72, 0, (1400, 1000)),
}
only = [a for a in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else []
for name, spec in SHOTS.items():
    if only and name not in only: continue
    path = W / ('render-%s.png' % name)
    if spec[0] == 'top':
        _, tgt, h, lens, tilt, res = spec            # tilt: Google Earth's top views lean (camera south of the target)
        off = -NORTH * h * math.tan(math.radians(tilt))
        shot_up((tgt[0] + off[0], tgt[1] + off[1], h), tgt, lens, path, res)
    elif spec[0] == 'obl':          # Google Earth oblique: heading (deg, 0 = north), tilt from vertical, distance
        _, tgt, hd, tilt, dist, lens, res = spec
        east = Vector((-.981, .194, 0)); hv = (NORTH * math.cos(math.radians(hd)) + east * math.sin(math.radians(hd)))
        loc = Vector(tgt) - hv * dist * math.sin(math.radians(tilt)) + Vector((0, 0, dist * math.cos(math.radians(tilt))))
        shot_up(tuple(loc), tgt, lens, path, res, up=(0, 0, 1))
    else:
        loc, tgt, lens, res = spec; shot(cam, loc, tgt, lens, path, res)
bpy.ops.wm.save_as_mainfile(filepath=str(P / 'trickers-model-v3.blend'))
print('TR_V3_READY', len(objects))
