"""G. T. Hawkins: model v7 (Claude, 2 Nov 2026). v6 plus fixes from Steve's photos of 2 Nov (steve-photos-2nov/).
Run: blender -b -P build_hawkins_v7.py

v7 changes (details in NOTES.md, "v7"):
- The Dunster Street range had no west end wall (v6 switched it off), so from the yard the map looked into the range
  under its roof (Steve's photo 1). Built, with its gable.
- Three walls faced into the building (inside-out): both courtyard walls of the corner range and the south end of the
  Overstone range. Turned round, so windows and joints sit on the yard side.
- The Waukerz doorcase rebuilt from Steve's photo 4, measured against the brick courses (about 260 px a metre).
- The corner door bay as Steve saw it every day in 2014-2018 (older Google Street View, his photo 2): a ground-floor
  window, the G. T. HAWKINS LIMITED panel, the royal warrant plaque, then the windows. Since then the plaque has gone
  and a tall door replaced the window (Steve's photo of 13 Oct 2026).
- Lettering faces out of the wall on every frame (v6's doorcase lettering read backwards from the street).
- St Michael's range entrance: the door sits next to the corner range with a narrow window beside it (Street View 17).

v6 notes follow.

What changed from v5, and why (details and sources in NOTES.md, "v6"):
- The plan now follows the Goad insurance plan of April 1899 (sheet 13) for where each range starts and stops, fitted to
  the OpenStreetMap outline (the map's grey buildings), and the Historic England listing (1390677) for what each range is:
  1. Hornby & West corner range, c.1875, plus its 1890s extensions: three storeys over a basement, 10 bays on Overstone
     Road, 14 on St Michael's Road, two canted bays on the corner; massive piers rising to corbelled heads under a
     dentil cornice; hipped slate roof that turns the corner.
  2. Hawkins' Overstone Road range, late 1880s ("WAUKERZ BOOT FAC & WHSE OFFS" on Goad): three higher storeys, two
     ornamental gables, the stone doorcase lettered WAUKERZ BOOT FACTORY next to the corner range, a taking-in door in
     the middle, and the gable end on Dunster Street with its round-arched window.
  3. Dunster Street range, 1890s: three storeys over a basement, nine windows a floor (taking-in bay plus four pairs).
  4. St Michael's Road range, 1890s ("WAUKERZ BOOT FAC", 4&B on Goad): four storeys over a basement, ten windows a
     floor, two facing gables, round-arched ground-floor windows and an entrance doorway.
- v4/v5's "St Michael's Road" gables, banded gable and carriage arch were modelled from Street View shots that show the
  Globe Leather Works on Dunster Street (compare Chris Allen's Geograph photo of Globe); they are gone from Hawkins.
- Real wall openings with reveals, brick joints as geometry on every brick face, separate dressings (lm_build.py).
Coordinates: metres; origin = where the St Michael's Road and Overstone Road frontage lines meet; +X along St Michael's
Road (east-north-east), +Y north-north-west, as the map entry's axes. Same origin and axes as v1-v5.
"""
import bpy, math, sys
from pathlib import Path
P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from lm_build import *

s = reset_scene()
materials({
    'brick': ('Hornby and West - orange red brick', (.45, .19, .125)),
    'mortar': ('Hornby and West - brick joints', (.27, .11, .075)),
    'wbrick': ('Hawkins ranges - red brick', (.40, .16, .108)),
    'wmortar': ('Hawkins ranges - brick joints', (.245, .096, .066)),
    'blue': ('Blue engineering brick plinth', (.13, .13, .14), .7),
    'band': ('Dark brick stripes', (.17, .13, .12)),
    'buff': ('Buff brick bands and arches', (.62, .46, .30)),
    'stone': ('Pale stone dressings', (.74, .66, .52)),
    'sill': ('Dark brick sills', (.22, .19, .18)),
    'iron': ('Iron window frames - grey', (.34, .35, .33), .55, .1),
    'paint': ('Painted window frames - pale grey', (.74, .74, .70)),
    'grey': ('Painted frames and doors - mid grey', (.46, .48, .48)),
    'glass': ('Window glass - matt grey', (.20, .235, .235), .5),
    'roof': ('Welsh slate roof', (.19, .205, .21)),
    'ridge': ('Lead ridges and hips', (.29, .30, .30), .6),
    'gutter': ('Cast iron gutters', (.08, .08, .08), .5),
    'door': ('Dark painted door', (.12, .13, .13)),
    'lead': ('Flat roof - dark felt', (.16, .16, .16)),
    'letters': ('Raised lettering - weathered stone', (.30, .25, .19)),
    'plaque': ('Royal warrant plaque - white stone', (.86, .85, .81)),
    'gold': ('Royal arms - gold', (.72, .52, .14)),
    'hred': ('Royal arms - red', (.55, .06, .05)),
    'hblue': ('Royal arms - blue', (.07, .12, .40)),
    'ink': ('Plaque lettering - black', (.04, .04, .04)),
})
B = Builder()
root = bpy.data.objects.new('G T HAWKINS - ARTISTS IMPRESSION V7', None); bpy.context.collection.objects.link(root)
root['label'] = "Artist's impression: modelled from photos and the 1899 Goad plan"
root['source'] = ('Historic England 1390677; Goad insurance plan of Northampton, April 1899, sheet 13 (research copy, BL); '
                  'Chris Allen Geograph 8417643; Steve Hodges Google Street View and Earth views, 31 Oct 2026; OSM ways 1285402766-7; '
                  'royal warrant plaque: older Google Street View, as Steve Hodges saw it daily 2014-2018')
TEXTS = []   # (frame, body, u centre, z centre, width, height, d, material, raised): lettering made after B.finish


def unit(v):
    l = math.hypot(*v); return (v[0] / l, v[1] / l)


def add(a, b, k=1.0): return (a[0] + k * b[0], a[1] + k * b[1])


T_SM = unit((69.1, -1.1))            # St Michael's Road frontage (OSM)
T_OV = unit((0.646, 0.7635))         # Overstone Road frontage (OSM; the same angle as v1-v5)
N_SM = (-T_SM[1], T_SM[0])           # into the site from St Michael's Road
N_OV = (T_OV[1], -T_OV[0])           # into the site from Overstone Road
T_DN = unit((34.8, -0.5))            # Dunster Street frontage (OSM)
CUT = 5.216                          # the canted corner starts 5.2 m from the frontage lines' meeting point (Goad: 5.7)
P1, P3 = add((0, 0), T_OV, CUT), add((0, 0), T_SM, CUT)
a_in = math.atan2(-T_OV[1], -T_OV[0]); turn = (math.atan2(T_SM[1], T_SM[0]) - a_in) % (2 * math.pi)
P2 = add(P1, (math.cos(a_in + turn / 3), math.sin(a_in + turn / 3)), 2.4)
OV_PW, OV_TIP = 28.0, 43.57          # Overstone: H&W/Hawkins party wall; north tip (OSM 43.6, Goad scaled)
SM_EXT, SM_END = 37.6, 69.1          # St Michael's: end of H&W's extension; east end of Hawkins' range (OSM)
D_HW = 9.5                           # depth of the corner ranges (estimated from Goad and Google Earth)
TIP = add((0, 0), T_OV, OV_TIP); KD = add(TIP, N_OV, 8.9)   # Dunster gable end runs TIP -> KD (8.9 m; Goad 8.5)
DUN_LEN = 14.8                       # Dunster Street range (Goad 1899)

# ======================================================================================================================
# 1. Hornby & West corner range
EZ = 11.95                           # top of the cornice
G1 = (1.45, 4.50); F1 = (5.90, 7.75, .36); F2 = (9.15, 10.75, .34)


def warrant_bay(F, name, ia, ib, c, ops, covers):
    """The corner door bay as in 2014-2018 (older Street View, Steve's photo 2; panel close-up, photo 3): a ground-floor
    window, the carved G. T. HAWKINS LIMITED panel, then the white royal warrant plaque under the first-floor window."""
    o = Opening(c - .62, c + .62, 1.45, 2.32); ops.append(o)
    F.window(name + ' ground window', o, R=.22, cols=4, rows=3, frame='paint', sill='sill', mullion_every=None)
    # Name panel: raised border, lettering on the upper half, plain below (photo 3); about 0.7 as tall as wide.
    p0, p1 = 2.45, 3.5
    F.box(name + ' name panel', 'stone', ia, ib, -.1, .02, p0, p1)
    for a, b, z0, z1 in ((ia, ib, p1 - .08, p1), (ia, ib, p0, p0 + .08), (ia, ia + .07, p0, p1), (ib - .07, ib, p0, p1)):
        F.box(name + ' name panel border', 'stone', a, b, -.13, -.09, z0, z1)
    TEXTS.append((F, 'G.T.HAWKINS', c, p1 - .3, (ib - ia) * .84, .25, -.1, 'letters', .025))
    TEXTS.append((F, '~ LIMITED. ~', c, p1 - .6, (ib - ia) * .58, .15, -.1, 'letters', .025))
    covers.append((ia, ib, p0, p1))
    # Royal warrant plaque: white stone, about 1.4 times as tall as wide (photo 2), the royal arms in colour on the
    # upper half, four lines of black lettering below.
    z0, z1 = 3.62, 5.74
    F.box(name + ' royal warrant plaque', 'plaque', ia + .06, ib - .06, -.08, .02, z0, z1)
    for a, b, za, zb in ((ia + .06, ib - .06, z1 - .05, z1), (ia + .06, ib - .06, z0, z0 + .05),
                         (ia + .06, ia + .11, z0, z1), (ib - .11, ib - .06, z0, z1)):
        F.box(name + ' royal warrant plaque border', 'plaque', a, b, -.1, -.07, za, zb)
    covers.append((ia + .06, ib - .06, z0, z1))
    sz = 4.95; d0, d1 = -.11, -.08; kx, kz = .9, 1.25         # arms centre; relief depth; drawn 0.9 wide, 1.25 tall
    A = lambda pts: [(c + du * kx, sz + dz * kz) for du, dz in pts]
    F.prism(name + ' royal arms shield', 'hred', A([(-.17, .2), (.17, .2), (.17, -.02), (0, -.22), (-.17, -.02)]), d0, d1)
    F.prism(name + ' royal arms Scotland', 'gold', A([(0, .2), (.17, .2), (.17, 0), (0, 0)]), d0 - .005, d1)
    F.prism(name + ' royal arms Ireland', 'hblue', A([(-.17, 0), (0, 0), (0, -.22), (-.17, -.02)]), d0 - .005, d1)
    for k in range(20):                                   # the garter round the shield, an upright oval
        a0, a1 = 2 * math.pi * k / 20, 2 * math.pi * (k + 1) / 20
        F.prism(name + ' royal arms garter', 'hblue', A([(.25 * math.cos(a0), .25 * math.sin(a0)), (.3 * math.cos(a0), .3 * math.sin(a0)),
                                                          (.3 * math.cos(a1), .3 * math.sin(a1)), (.25 * math.cos(a1), .25 * math.sin(a1))]), d0, d1)
    F.prism(name + ' royal arms crown', 'gold', A([(-.13, .32), (.13, .32), (.13, .42), (0, .53), (-.13, .42)]), d0, d1)
    F.prism(name + ' royal arms lion', 'gold', A([(-.5, -.22), (-.31, -.22), (-.28, .12), (-.36, .3), (-.48, .26), (-.52, .05)]), d0, d1)
    F.prism(name + ' royal arms unicorn', 'paint', A([(.31, -.22), (.5, -.22), (.52, .05), (.48, .26), (.36, .3), (.28, .12)]), d0, d1)
    F.prism(name + ' royal arms motto ribbon', 'hblue', A([(-.42, -.33), (.42, -.33), (.42, -.27), (-.42, -.27)]), d0, d1)
    w = ib - ia - .36
    for k, line in enumerate(('BY APPOINTMENT TO', 'HER MAJESTY THE QUEEN', 'RIDING FOOTWEAR MANUFACTURERS',
                              'G. T. HAWKINS LTD.   NORTHAMPTON')):
        TEXTS.append((F, line, c, 4.34 - k * .14, w * (.6 if k < 2 else 1), .075, -.08, 'ink', .006))


def hw_face(F, L, bays, name, door_bay=None, end_piers=(True, True), wide=1.5, warrant=False):
    """One street face of the corner range: piers, three tiers of windows, bands, corbelled pier heads and cornice."""
    p = L / bays; pw = .80; ops = []; covers = []; mor = 'mortar'
    F.box(name + ' blue brick plinth', 'blue', -.2 if end_piers[0] else 0, L + (.2 if end_piers[1] else 0), -.2, .05, 0, 1.05)
    F.box(name + ' plinth cap', 'buff', -.2 if end_piers[0] else 0, L + (.2 if end_piers[1] else 0), -.22, .05, 1.05, 1.16)
    piers = []
    for k in range(bays + 1):
        u = k * p; a, b = u - pw / 2, u + pw / 2
        if k == 0: a = 0.0 if end_piers[0] else u - pw / 2
        if k == bays: b = L if end_piers[1] else u + pw / 2
        piers.append((max(a, 0), min(b, L)))
    stripes = [2.55, 3.55, 6.65, 9.75]
    for a, b in piers:
        pc = [(a, b, z, z + .15) for z in stripes] + [(a, b, 5.05, 5.2), (a, b, 7.62, 7.78), (a, b, 10.62, 10.78)]
        F.pier(name + ' piers', 'brick', a, b, 1.16, 10.9, proj=.22, covers=pc, mortar=mor)
        for z in stripes: F.box(name + ' dark stripes', 'band', a, b, -.23, 0, z, z + .15)
        for k, (z0, z1, pr) in enumerate(((10.9, 11.1, .19), (11.1, 11.28, .25), (11.28, 11.45, .31))):
            F.box(name + ' corbelled pier heads', 'brick', a - .03 * (k + 1), b + .03 * (k + 1), -pr, 0, z0, z1)
            F.box(name + ' corbel shadow course', 'band', a - .03 * (k + 1), b + .03 * (k + 1), -pr - .005, -pr + .03, z0, z0 + .04)
        covers.append((a, b, 1.16, 11.45))
    for i in range(bays):
        c = (i + .5) * p; ia, ib = piers[i][1], piers[i + 1][0]
        if door_bay == i and warrant:
            warrant_bay(F, name, ia, ib, c, ops, covers)
        elif door_bay == i:
            o = Opening(c - .62, c + .62, 1.16, 4.05); ops.append(o)
            F.door(name + ' corner door', o, R=.2, m='door')
            F.box(name + ' door fanlight bar', 'iron', o.u0, o.u1, .1, .14, 3.35, 3.42)
            F.window(name + ' corner door fanlight', Opening(c - .58, c + .58, 3.42, 4.0), R=.2, cols=4, rows=1, frame='iron', sill=None)
        else:
            o = Opening(c - wide / 2, c + wide / 2, *G1); ops.append(o)
            F.window(name + ' ground window', o, R=.22, cols=5, rows=6, frame='iron', sill='sill', mullion_every=None)
        if not (warrant and door_bay == i):
            F.box(name + ' stone lintel panels', 'stone', ia, ib, -.04, .02, 4.55, 4.95); covers.append((ia, ib, 4.55, 4.95))
        for (z0, z1, rise), wd in ((F1, 1.32), (F2, 1.26)):
            o = Opening(c - wd / 2, c + wd / 2, z0, z1, 'seg', rise); ops.append(o)
            F.window(name + ' arched window', o, R=.22, cols=4, rows=5, frame='iron', sill='sill', arch_rows=2)
            F.arch_ring(name + ' buff brick arches', 'buff', o, depth=.24, proj=.03)
            covers.append((o.u0 - .3, o.u1 + .3, o.z1, o.top + .27))
            F.box(name + ' buff springing bands', 'buff', ia, o.u0 - .26, -.03, .02, z1 - .13, z1 + .03)
            F.box(name + ' buff springing bands', 'buff', o.u1 + .26, ib, -.03, .02, z1 - .13, z1 + .03)
            covers += [(ia, o.u0 - .26, z1 - .13, z1 + .03), (o.u1 + .26, ib, z1 - .13, z1 + .03)]
    for z0, z1 in ((5.05, 5.2), (1.30, 1.40)):
        runs = [(0, L)]
        if warrant and z0 > 2: runs = [(0, piers[door_bay][1] + .05), (piers[door_bay + 1][0] - .05, L)]   # stops at the plaque
        for a, b in runs:
            F.box(name + ' buff bands', 'buff', a, b, -.25 if z0 > 2 else -.04, .02, z0, z1); covers.append((a, b, z0, z1))
    F.wall(name + ' wall face', 'brick', 0, L, 1.16, 11.45, ops, covers=covers, mortar=mor)
    # Frieze, dentils and cornice over the pier heads.
    F.box(name + ' frieze', 'brick', -.05, L + .05, -.31, .02, 11.45, 11.62)
    F.joints(name + ' frieze joints', 0, L, 11.45, 11.62, d=-.316, mortar=mor)
    n = int(L / .23)
    for k in range(n):
        u = (k + .5) * L / n; F.box(name + ' dentils', 'brick', u - .055, u + .055, -.39, -.3, 11.62, 11.78)
    F.box(name + ' dentil course shadow', 'band', -.05, L + .05, -.31, -.25, 11.62, 11.78)
    F.box(name + ' oversailing cornice', 'brick', -.08, L + .08, -.47, .02, 11.78, EZ)
    F.box(name + ' gutter', 'gutter', -.08, L + .08, -.62, -.46, 11.84, 12.04)


def back_face(F, L, bays, name, z_top, floors, mat_='brick', mor='mortar', wd=1.2, z_bot=0.0):
    """Plain courtyard wall: brick, segmental-headed windows, stone sills."""
    p = L / bays; ops = []
    for i in range(bays):
        c = (i + .5) * p
        for z0, z1 in floors:
            o = Opening(c - wd / 2, c + wd / 2, z0, z1, 'seg', .14); ops.append(o)
            F.window(name + ' window', o, R=.22, cols=3, rows=4, frame='iron', sill='stone')
            F.arch_ring(name + ' brick arches', mat_, o, depth=.22, proj=.02, joint_mat=mor)
    F.wall(name + ' wall face', mat_, 0, L, z_bot, z_top, ops, mortar=mor,
           covers=[(o.u0 - .25, o.u1 + .25, o.z1, o.top + .25) for o in ops])
    F.box(name + ' eaves course', mat_, -.05, L + .05, -.2, .02, z_top - .2, z_top)
    F.box(name + ' gutter', 'gutter', -.05, L + .05, -.35, -.2, z_top - .15, z_top + .05)


F_ov = Frame.along(B, P1, add((0, 0), T_OV, OV_PW), inside='right')     # Overstone face, south to north
F_A = Frame.along(B, P1, P2, inside='left')
F_B = Frame.along(B, P2, P3, inside='left')
F_sm = Frame.along(B, P3, add((0, 0), T_SM, SM_EXT), inside='left')    # St Michael's face, west to east
hw_face(F_ov, OV_PW - CUT, 10, 'H&W Overstone face', end_piers=(True, False))
hw_face(F_A, 2.4, 1, 'H&W canted bay A', door_bay=0, warrant=True)
hw_face(F_B, 2.4, 1, 'H&W canted bay B', wide=1.55)
hw_face(F_sm, SM_EXT - CUT, 14, 'H&W St Michaels face', end_piers=(True, False))

# Courtyard walls of the corner range (seen from above and from the yard): the two back walls meet at I.
def meet(p, d, q, e):
    den = d[0] * e[1] - d[1] * e[0]; t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den; return add(p, d, t)
I = meet(add((0, 0), N_SM, D_HW), T_SM, add((0, 0), N_OV, D_HW), T_OV)
OVB = add(add((0, 0), T_OV, OV_PW), N_OV, D_HW); SMB = add(add((0, 0), T_SM, SM_EXT), N_SM, D_HW)
F_ovb = Frame.along(B, OVB, I, inside='right'); F_smb = Frame.along(B, I, SMB, inside='right')   # v6 had 'left': inside-out
FLOORS3 = [(1.6, 3.9), (5.9, 7.9), (9.15, 11.0)]
back_face(F_ovb, F_ovb.length, 6, 'H&W Overstone back', EZ, FLOORS3)
back_face(F_smb, F_smb.length, 8, 'H&W St Michaels back', EZ, FLOORS3)

# Hipped roof that turns the corner: each street slope rises to one ridge line; the canted bays get hips.
RISE_HW = 3.5; ZR = EZ + RISE_HW; OV_E = .5; slope = RISE_HW / (D_HW / 2)
outer = [add((0, 0), T_OV, OV_PW), P1, P2, P3, add((0, 0), T_SM, SM_EXT)]


def offset_line(pts, dist):
    """Mitred offset of an open polyline (dist > 0 = to the right of travel = out of the site here)."""
    res = []
    for k, p in enumerate(pts):
        ns = []
        for a, b in ((pts[k - 1], p) if k > 0 else (None, None), (p, pts[k + 1]) if k < len(pts) - 1 else (None, None)):
            if a is None: continue
            t = unit((b[0] - a[0], b[1] - a[1])); ns.append((t[1], -t[0]))
        if len(ns) == 1: n = ns[0]; res.append(add(p, n, dist)); continue
        m = unit((ns[0][0] + ns[1][0], ns[0][1] + ns[1][1])); c = m[0] * ns[0][0] + m[1] * ns[0][1]
        res.append(add(p, m, dist / c))
    return res


eav = offset_line(outer, OV_E); ze = EZ - OV_E * slope
R_ov = add(outer[0], N_OV, D_HW / 2); R_sm = add(outer[-1], N_SM, D_HW / 2)
R = meet(R_ov, T_OV, R_sm, T_SM)
bk = OV_E + D_HW
B_ov = add(outer[0], N_OV, bk); B_sm = add(outer[-1], N_SM, bk); BI = meet(B_ov, T_OV, B_sm, T_SM)
W = lambda p, z: (p[0], p[1], z)
B.slab('H&W roof', 'roof', [W(eav[0], ze), W(eav[1], ze), W(R, ZR), W(R_ov, ZR)])
B.slab('H&W roof', 'roof', [W(eav[1], ze), W(eav[2], ze), W(R, ZR)])
B.slab('H&W roof', 'roof', [W(eav[2], ze), W(eav[3], ze), W(R, ZR)])
B.slab('H&W roof', 'roof', [W(eav[3], ze), W(eav[4], ze), W(R_sm, ZR), W(R, ZR)])
B.slab('H&W roof', 'roof', [W(R_ov, ZR), W(R, ZR), W(BI, ze), W(B_ov, ze)])
B.slab('H&W roof', 'roof', [W(R, ZR), W(R_sm, ZR), W(B_sm, ze), W(BI, ze)])
for a, b in ((R_ov, R), (R, R_sm)):
    F = Frame.along(B, a, b); F.box('H&W ridge', 'ridge', 0, F.length, -.13, .13, ZR - .02, ZR + .12)
for k in (1, 2, 3):
    B.beam('H&W hips', 'ridge', W(eav[k], ze), W(R, ZR))
B.beam('H&W valley', 'ridge', W(R, ZR), W(BI, ze), w=.3, h=.06, lift=.02)
# Close the two roof ends (they stand against the taller Hawkins ranges).
for p, nrm in ((outer[0], N_OV), (outer[-1], N_SM)):
    F = Frame(B, p, nrm, (0, 0))  if False else Frame.along(B, p, add(p, nrm, D_HW))
    F.prism('H&W roof end walls', 'brick', [(0, EZ), (D_HW, EZ), (D_HW / 2, ZR)], -.1, .1)
    F.box('H&W end wall below eaves', 'brick', 0, D_HW, -.1, .1, 0, EZ)

# Single-storey workshop inside the wedge, with top lights (Goad 1899 shows glazed roof strips here).
WS = [I, SMB, add(add((0, 0), T_SM, SM_EXT), N_SM, 13.0), OVB]
Fw = Frame.along(B, WS[2], WS[3], inside='left')
back_face(Fw, Fw.length, 4, 'Workshop yard wall', 4.6, [(1.2, 3.4)])
B.slab('Workshop flat roof', 'lead', [W(p, 4.62) for p in WS], .12)
cx = sum(p[0] for p in WS) / 4; cy = sum(p[1] for p in WS) / 4
for k in (-1, 0, 1):
    c = add((cx, cy), T_SM, 4.2 * k); Fl = Frame(B, add(c, T_OV, -2.8), T_OV, N_OV)
    gable_roof(B, Fl, 'Workshop top lights', 0, 5.6, -.9, .9, 4.7, .75, over=.05, end_over=0, m='glass', thick=.05, ridge_m='ridge')
    Fl.prism('Workshop top light ends', 'paint', [(-.9, 4.62), (.9, 4.62), (0, 5.45)], 0, .04) if False else None
    for u in (0, 5.6):
        Fe = Frame(B, Fl.P(u, 0, 0)[:2], N_OV, T_OV)
        Fe.prism('Workshop top light ends', 'paint', [(-.9, 4.62), (.9, 4.62), (0, 5.45)], -.03, .03)

# ======================================================================================================================
# 2. Hawkins' Overstone Road range (late 1880s): three higher storeys, gables, doorcase, taking-in doors.
OEZ = 14.0; D_OV = 8.9
F_wo = Frame.along(B, add((0, 0), T_OV, OV_PW), TIP, inside='right')
LW = OV_TIP - OV_PW                  # 15.57 m
segs = [('doorcase', 2.4), ('gable', 4.6), ('taking-in', 2.0), ('gable', 4.6), ('end', LW - 13.6)]


def string_courses(F, L, name, mor, z_band=4.70, z_band2=9.15):
    F.box(name + ' stone string course', 'stone', -.02, L + .02, -.16, .02, z_band, z_band + .34)
    F.box(name + ' stone string course', 'stone', -.02, L + .02, -.20, .02, z_band + .26, z_band + .34)
    for k in range(int(L / .22)):
        u = (k + .5) * L / int(L / .22); F.box(name + ' brick dentil course', 'wbrick', u - .05, u + .05, -.12, 0, z_band - .16, z_band)
    F.box(name + ' brick band', 'wbrick', -.02, L + .02, -.07, .02, z_band2, z_band2 + .16)
    F.box(name + ' stone sill band', 'stone', -.02, L + .02, -.09, .02, z_band2 + .16, z_band2 + .28)
    return [(0, L, z_band - .16, z_band + .34), (0, L, z_band2, z_band2 + .28)]


ops = []; cov = string_courses(F_wo, LW, 'Overstone range', 'wmortar')
u = 0.0; gables = []
for kind, w in segs:
    c = u + w / 2
    if kind == 'doorcase':
        # The stone doorcase lettered WAUKERZ BOOT FACTORY, measured from Steve's photo 4 against the brick courses
        # (about 260 px a metre; the pilaster base mouldings top out at 1.15 m, the window heads beside it at 4.3 m).
        # u runs north from the party wall, so the photo's right-hand side is the low-u side.
        c = 1.12; dc = 'Waukerz doorcase'
        for a, b in ((.0, .62), (1.74, 2.2)):        # pilaster plinths, with a moulded top
            F_wo.box(dc + ' plinths', 'stone', a, b, -.26, .02, 0, .95)
            F_wo.box(dc + ' plinth mouldings', 'stone', a - .02, b + .02, -.3, .02, .95, 1.15)
        for a, b in ((.13, .47), (1.78, 2.12)):      # plain pilasters with moulded capitals
            F_wo.box(dc + ' pilasters', 'stone', a, b, -.2, .02, 1.15, 3.47)
            F_wo.box(dc + ' pilaster capitals', 'stone', a - .03, b + .03, -.26, .02, 3.47, 3.75)
        F_wo.box(dc + ' jamb', 'stone', .47, .76, -.12, .02, 0, 2.53)   # the stone jamb beside the door, fluted low down
        for k in range(4):
            u0 = .52 + k * .06; F_wo.box(dc + ' jamb flutes', 'letters', u0, u0 + .025, -.125, -.115, 1.05, 2.05)
        o = Opening(.76, 1.76, .12, 2.53); ops.append(o)   # modern glazed door with a transom light
        F_wo.door(dc + ' door', o, R=.3, m='grey', panels=False)
        F_wo.window(dc + ' door glazing', Opening(.8, 1.72, .2, 1.98), R=.28, cols=3, rows=3, frame='grey', sill=None)
        F_wo.window(dc + ' transom light', Opening(.8, 1.72, 2.06, 2.49), R=.28, cols=3, rows=2, frame='grey', sill=None)
        F_wo.box(dc + ' transom bar', 'grey', .76, 1.76, .1, .2, 1.98, 2.06)
        F_wo.box(dc + ' step', 'stone', .7, 1.82, -.3, .1, 0, .12)
        F_wo.box(dc + ' lettered lintel', 'stone', .47, 1.78, -.14, .02, 2.53, 2.88)
        F_wo.box(dc + ' lintel moulding', 'stone', .47, 1.78, -.17, .02, 2.53, 2.58)
        TEXTS.append((F_wo, 'WAUKERZ·BOOT·FACTORY', c, 2.715, 1.18, .17, -.14, 'letters', .02))
        for a, b in ((.59, 1.05), (1.24, 1.74)):     # two small six-pane windows over the lintel
            o2 = Opening(a, b, 2.92, 3.45); ops.append(o2)
            F_wo.window(dc + ' upper lights', o2, R=.3, cols=3, rows=2, frame='grey', sill=None)
        for a, b in ((.47, .59), (1.05, 1.24), (1.74, 1.78)):
            F_wo.box(dc + ' window surround', 'stone', a, b, -.14, .02, 2.88, 3.47)
        F_wo.box(dc + ' window sill', 'stone', .47, 1.78, -.16, .02, 2.88, 2.93)
        F_wo.box(dc + ' architrave', 'stone', .1, 2.15, -.22, .02, 3.47, 3.6)
        F_wo.box(dc + ' frieze', 'stone', .13, 2.12, -.18, .02, 3.6, 3.8)
        F_wo.box(dc + ' cornice', 'stone', .05, 2.2, -.32, .02, 3.8, 3.94)
        F_wo.box(dc + ' cornice', 'stone', .02, 2.23, -.36, .02, 3.94, 3.99)
        F_wo.prism(dc + ' pediment', 'stone', [(.15, 3.99), (2.1, 3.99), (c, 4.44)], -.22, .02)
        for a, b in (((.02, 3.97), (c, 4.5)), ((c, 4.5), (2.23, 3.97))):
            F_wo.bar(dc + ' raking cornice', 'stone', a, b, .13, -.34, .02)
        cov.append((0, 2.23, 0, 4.52))
        for z0, z1 in ((5.45, 8.75), (9.75, 12.5)):
            o = Opening(c - .6, c + .6, z0, z1); ops.append(o)
            F_wo.window('Overstone range window', o, R=.24, cols=3, rows=5, frame='paint', sill='stone')
            F_wo.arch_ring('Overstone range gauged heads', 'wbrick', o, depth=.26, joint_mat='wmortar')
    elif kind == 'taking-in':
        o = Opening(c - .62, c + .62, .9, 3.6); ops.append(o)
        F_wo.door('Overstone side doorway', o, R=.25, m='door')
        F_wo.box('Overstone side doorway hood', 'stone', c - .8, c + .8, -.2, .02, 3.6, 3.82)
        for z0, z1 in ((5.45, 8.4), (9.75, 12.5)):
            o = Opening(c - .62, c + .62, z0, z1); ops.append(o)
            F_wo.door('Overstone taking-in door', o, R=.2, m='grey')
            F_wo.box('Overstone taking-in door sill', 'stone', o.u0 - .08, o.u1 + .08, -.08, .1, z0 - .12, z0)
            F_wo.box('Overstone taking-in door lintel', 'stone', o.u0 - .12, o.u1 + .12, -.05, .05, z1, z1 + .24)
            cov.append((o.u0 - .12, o.u1 + .12, z1, z1 + .24))
    else:
        cs = [c - 1.05, c + 1.05] if kind == 'gable' else [c]
        if kind == 'gable': gables.append((u, u + w))
        for cc in cs:
            for z0, z1, wd in ((1.3, 4.3, .9), (5.45, 8.75, .95), (9.75, 12.5 if kind != 'gable' else 13.6, .95)):
                o = Opening(cc - wd / 2, cc + wd / 2, z0, z1); ops.append(o)
                F_wo.window('Overstone range window', o, R=.24, cols=3, rows=6 if z1 - z0 > 3.2 else 5, frame='paint', sill='stone')
                F_wo.arch_ring('Overstone range gauged heads', 'wbrick', o, depth=.26, joint_mat='wmortar')
    u += w
cov += [(o.u0 - .11, o.u1 + .11, o.z1, o.z1 + .26) for o in ops]
F_wo.box('Overstone range plinth', 'sill', 2.2, LW, -.1, .02, 0, .9); cov.append((2.2, LW, 0, .9))   # the doorcase stands on the street
F_wo.wall('Overstone range wall face', 'wbrick', 0, LW, 0, OEZ - .25, ops, covers=cov, mortar='wmortar')
F_wo.box('Overstone range eaves cornice', 'stone', 0, LW, -.3, .02, OEZ - .25, OEZ)
F_wo.box('Overstone range gutter', 'gutter', 0, LW, -.45, -.3, OEZ - .2, OEZ)
for g0, g1 in gables:  # ornamental cross gables: brick, stone coping, kneelers, apex finial
    gc = (g0 + g1) / 2; ap = OEZ + 2.9
    tri = [(g0, OEZ), (g1, OEZ), (gc, ap)]
    F_wo.prism('Overstone range gables', 'wbrick', tri, -.02, .35)
    F_wo.joints('Overstone range gable joints', g0, g1, OEZ, ap, conv=tri, covers=[(gc - .5, gc + .5, OEZ + .3, OEZ + 1.5)], d=-.026, mortar='wmortar')
    for a, b in ((tri[0], tri[2]), (tri[2], tri[1])):
        F_wo.bar('Overstone range gable coping', 'stone', (a[0], a[1] + .1), (b[0], b[1] + .1), .22, -.12, .4)
    for x in (g0, g1 - .45):
        F_wo.box('Overstone range gable kneelers', 'stone', x, x + .45, -.14, .4, OEZ - .05, OEZ + .3)
    F_wo.box('Overstone range gable finials', 'stone', gc - .14, gc + .14, -.1, .2, ap + .1, ap + .6)
    o = Opening(gc - .45, gc + .45, OEZ + .3, OEZ + 1.3, 'round'); F_wo.prism('Overstone gable vent', 'glass', o.outline(), .05, .1)
    F_wo.arch_ring('Overstone gable vent arch', 'stone', o, depth=.15, proj=.05)

# Roof: main ridge along Overstone Road; cross roofs behind the two street gables; hipped nowhere.
ORISE = 3.1
Fr = Frame(B, add((0, 0), T_OV, OV_PW), T_OV, N_OV)
gable_roof(B, Fr, 'Overstone range roof', 0, LW, 0, D_OV, OEZ, ORISE, over=.4, end_over=0)
ms = ORISE / (D_OV / 2)
for g0, g1 in gables:
    gc = (g0 + g1) / 2; h = (g1 - g0) / 2; ap = OEZ + 2.9; dv = (ap - OEZ) / ms; cr = (ap - OEZ) / h; ov = .3
    for sgn in (-1, 1):
        ue = gc + sgn * (h + ov)
        B.slab('Overstone gable roofs', 'roof', [Fr.P(ue, -.4, OEZ - ov * cr), Fr.P(gc, -.4, ap), Fr.P(gc, dv, ap), Fr.P(gc + sgn * h, 0, OEZ)], .1)
    Fr.box('Overstone gable roof ridges', 'ridge', gc - .1, gc + .1, -.4, dv, ap - .02, ap + .1)

# The Dunster Street gable end (Steve's Street View 19): three windows on each lower floor, a round-arched window in
# the middle of the top floor with square windows each side, stone bands, coped gable with kneelers.
Fg = Frame.along(B, KD, TIP, inside='left')   # NE face; u = 0 at the Dunster Street range
GW = Fg.length; gc = GW / 2; GAP = OEZ + ORISE
ops = []; cov = string_courses(Fg, GW, 'Dunster gable end', 'wmortar')
for k in range(3):
    c = GW * (k + .5) / 3
    o = Opening(c - .75, c + .75, 1.25, 4.3); ops.append(o)
    Fg.window('Dunster gable ground window', o, R=.24, cols=4, rows=6, frame='grey', sill='sill')
    o = Opening(c - .62, c + .62, 5.45, 8.85); ops.append(o)
    Fg.window('Dunster gable first floor window', o, R=.24, cols=4, rows=6, frame='paint', sill='stone')
    Fg.arch_ring('Dunster gable gauged heads', 'wbrick', o, depth=.26, joint_mat='wmortar'); cov.append((o.u0 - .11, o.u1 + .11, o.z1, o.z1 + .26))
for c, (z0, z1, head) in ((GW / 6, (9.85, 12.45, 'flat')), (GW * 5 / 6, (9.85, 12.45, 'flat')), (gc, (9.85, 12.2, 'round'))):
    wd = 1.2 if head == 'flat' else 1.3
    o = Opening(c - wd / 2, c + wd / 2, z0, z1, head); ops.append(o)
    Fg.window('Dunster gable top window', o, R=.24, cols=4, rows=5, frame='paint', sill='stone', arch_rows=2)
    Fg.arch_ring('Dunster gable arch', 'wbrick', o, depth=.3, joint_mat='wmortar')
    cov.append((o.u0 - .32, o.u1 + .32, o.z1, o.top + .32))
Fg.box('Dunster gable plinth', 'sill', 0, GW, -.1, .02, 0, .9)
gout = [(0, .9), (GW, .9), (GW, OEZ), (gc, GAP), (0, OEZ)]
Fg.wall('Dunster gable wall face', 'wbrick', 0, GW, .9, GAP, ops, outline=gout, covers=cov, mortar='wmortar')
for a, b in (((0, OEZ), (gc, GAP)), ((gc, GAP), (GW, OEZ))):
    Fg.bar('Dunster gable coping', 'stone', (a[0], a[1] + .12), (b[0], b[1] + .12), .26, -.2, .45)
for x in (-.1, GW - .55):
    Fg.box('Dunster gable kneelers', 'stone', x, x + .65, -.25, .45, OEZ - .3, OEZ + .25)
Fg.box('Dunster gable apex block', 'stone', gc - .2, gc + .2, -.15, .3, GAP + .1, GAP + .55)
# South end of the Overstone range, above the corner range's roof.
Fs = Frame.along(B, add((0, 0), T_OV, OV_PW), add(add((0, 0), T_OV, OV_PW), N_OV, D_OV), inside='left')   # v6: 'right', inside-out
sout = [(0, EZ), (D_OV, EZ), (D_OV, OEZ), (D_OV / 2, GAP), (0, OEZ)]
Fs.wall('Overstone range south end', 'wbrick', 0, D_OV, EZ, GAP, outline=sout, mortar='wmortar')
Fs.box('Overstone range south end below', 'wbrick', 0, D_OV, -.25, .0, 0, EZ)
# Back wall (yard side).
Fb = Frame.along(B, add(TIP, N_OV, D_OV), add(add((0, 0), T_OV, OV_PW), N_OV, D_OV), inside='right')
back_face(Fb, Fb.length, 5, 'Overstone range back', OEZ, [(1.3, 4.0), (5.45, 8.4), (9.75, 12.4)], mat_='wbrick', mor='wmortar')

# ======================================================================================================================
# 3. Dunster Street range (1890s): taking-in bay, then four pairs of windows, three storeys over a basement.
DEZ = 12.4; D_DN = 11.0
KD2 = add(KD, T_DN, DUN_LEN)
Fd = Frame.along(B, KD, KD2, inside='right')
ops = []; cov = []
# taking-in bay, set back 0.25 m (Steve's Street View 19-20): grey doors, a window, a balcony door
Fd.box('Dunster taking-in bay recess sides', 'wbrick', 2.6 - .02, 2.6 + .02, -.0, .25, 0, DEZ) if False else None
FdT = Frame(B, Fd.P(0, .25, 0)[:2], Fd.t, Fd.i)
tops = []
o = Opening(.3, 2.3, .15, 3.4); tops.append(o); FdT.door('Dunster taking-in doors', o, R=.12, m='grey')
FdT.box('Dunster taking-in doors lintel', 'stone', .2, 2.4, -.03, .05, 3.4, 3.62)
o = Opening(.65, 1.95, 4.6, 7.3); tops.append(o); FdT.window('Dunster taking-in bay window', o, R=.22, cols=3, rows=5, frame='grey')
o = Opening(.7, 1.9, 8.3, 10.9); tops.append(o); FdT.window('Dunster taking-in bay balcony door', o, R=.22, cols=2, rows=4, frame='grey', sill=None)
for k in range(9): FdT.box('Dunster balcony railing', 'gutter', .55 + k * .17, .57 + k * .17, -.3, -.28, 8.3, 9.3)
FdT.box('Dunster balcony rail', 'gutter', .5, 2.1, -.32, -.26, 9.25, 9.32)
for oo in tops[1:]: FdT.arch_ring('Dunster taking-in bay heads', 'wbrick', oo, depth=.22, joint_mat='wmortar')
FdT.wall('Dunster taking-in bay wall face', 'wbrick', 0, 2.6, 0, DEZ, tops, mortar='wmortar',
         covers=[(o.u0 - .11, o.u1 + .11, o.z1, o.z1 + .22) for o in tops])
for uu in (0, 2.6):
    Fq = Frame(B, Fd.P(uu, 0, 0)[:2], Fd.i, Fd.t); Fq.box('Dunster taking-in bay reveals', 'wbrick', -.0, .25, -.01, .01, 0, DEZ)
for i in range(4):
    pc = 2.6 + 3.05 * (i + .5)
    for j, cc in enumerate((pc - .78, pc + .78)):
        if i == 0 and j == 0:
            o = Opening(cc - .48, cc + .48, .3, 3.55); ops.append(o)
            Fd.door('Dunster range door', o, R=.2, m='grey', panels=False)
            Fd.window('Dunster range door glazing', Opening(cc - .44, cc + .44, 1.5, 3.5), R=.17, cols=2, rows=4, frame='grey', sill=None)
        else:
            o = Opening(cc - .6, cc + .6, 1.25, 3.6, 'seg', .12); ops.append(o)
            Fd.window('Dunster range ground window', o, R=.22, cols=4, rows=6, frame='grey', sill='sill')
        for z0, z1, hd in ((4.6, 7.3, 'seg'), (8.3, 10.9, 'flat')):
            o = Opening(cc - .6, cc + .6, z0, z1, hd, .1); ops.append(o)
            Fd.window('Dunster range window', o, R=.22, cols=3, rows=5, frame='grey', sill='sill')
for o in ops:
    Fd.arch_ring('Dunster range brick heads', 'wbrick', o, depth=.22, joint_mat='wmortar'); cov.append((o.u0 - .25, o.u1 + .25, o.z1, o.top + .25))
Fd.box('Dunster range plinth', 'blue', 2.6, DUN_LEN, -.06, .02, 0, .3)
Fd.wall('Dunster range wall face', 'wbrick', 2.6, DUN_LEN, .3, DEZ, ops, covers=cov, mortar='wmortar')
Fd.box('Dunster range eaves course', 'wbrick', 0, DUN_LEN, -.22, .02, DEZ - .22, DEZ)
Fd.box('Dunster range gutter', 'gutter', 0, DUN_LEN, -.4, -.22, DEZ - .16, DEZ + .04)
DRISE = 3.6
gable_roof(B, Fd, 'Dunster range roof', 0, DUN_LEN, 0, D_DN, DEZ, DRISE, over=.35, end_over=0)
for k in range(4):  # roof lights (Steve's Street View 19)
    uc = 2.6 + 3.05 * (k + .5); d0, d1 = 1.6, 2.6; zs_ = DEZ + d0 * DRISE / (D_DN / 2); ze_ = DEZ + d1 * DRISE / (D_DN / 2)
    B.slab('Dunster roof lights', 'glass', [Fd.P(uc - .4, d0, zs_ + .05), Fd.P(uc + .4, d0, zs_ + .05), Fd.P(uc + .4, d1, ze_ + .05), Fd.P(uc - .4, d1, ze_ + .05)], .04)
Fd.box('Dunster range chimney', 'wbrick', .4, 1.3, 4.2, 5.1, DEZ, DEZ + DRISE + 1.5)
Fd.box('Dunster range chimney cap', 'stone', .3, 1.4, 4.1, 5.2, DEZ + DRISE + 1.5, DEZ + DRISE + 1.7)
Fd.joints('Dunster chimney joints', .4, 1.3, DEZ + 1.5, DEZ + DRISE + 1.5, d=4.194, mortar='wmortar')
# back and east end
Fdb = Frame.along(B, add(KD2, Fd.i, D_DN), add(KD, Fd.i, D_DN), inside='right')
back_face(Fdb, Fdb.length, 5, 'Dunster range back', DEZ, [(1.3, 3.6), (4.6, 7.3), (8.3, 10.9)], mat_='wbrick', mor='wmortar')
Fde = Frame.along(B, KD2, add(KD2, Fd.i, D_DN), inside='right')
Fde.wall('Dunster range east end', 'wbrick', 0, D_DN, 0, DEZ + DRISE, outline=[(0, 0), (D_DN, 0), (D_DN, DEZ), (D_DN / 2, DEZ + DRISE), (0, DEZ)], mortar='wmortar')
# West end, facing the yard (v6 left it out, so the map looked into the range: Steve's photo 1 of 2 Nov). It meets the
# Overstone range only at KD; the yard opens between them. Two windows a floor, as on the range's back.
Fdw = Frame.along(B, add(KD, Fd.i, D_DN), KD, inside='right')
ops = []
for cc in (D_DN * .3, D_DN * .7):
    for z0, z1 in ((1.3, 3.6), (4.6, 7.3), (8.3, 10.9)):
        o = Opening(cc - .55, cc + .55, z0, z1, 'seg', .14); ops.append(o)
        Fdw.window('Dunster range west end window', o, R=.22, cols=3, rows=4, frame='iron', sill='stone')
        Fdw.arch_ring('Dunster range west end arches', 'wbrick', o, depth=.22, proj=.02, joint_mat='wmortar')
Fdw.wall('Dunster range west end', 'wbrick', 0, D_DN, 0, DEZ + DRISE, ops,
         outline=[(0, 0), (D_DN, 0), (D_DN, DEZ), (D_DN / 2, DEZ + DRISE), (0, DEZ)], mortar='wmortar', step=0,
         covers=[(o.u0 - .25, o.u1 + .25, o.z1, o.top + .25) for o in ops])

# ======================================================================================================================
# 4. Hawkins' St Michael's Road range (1890s): 4 storeys over a basement, 10 windows a floor, two facing gables.
SEZ = 15.8; D_SM = 13.0; SRISE = 4.2
Fm = Frame.along(B, add((0, 0), T_SM, SM_EXT), add((0, 0), T_SM, SM_END), inside='left')
LM = SM_END - SM_EXT     # 31.5 m
lay = [('entrance', 2.7), ('gable', 6.4)] + [('bay', 3.2)] * 5 + [('gable', 6.4)]
FLR = [(1.55, 3.7, 'round'), (5.25, 7.75, 'seg'), (8.85, 11.35, 'seg'), (12.45, 14.95, 'seg')]
ops = []; cov = []; u = 0.0; sg = []
pil = []
for kind, w in lay:
    pil.append(u)
    cs = [u + w / 2] if kind in ('entrance', 'bay') else [u + w / 2 - 1.55, u + w / 2 + 1.55]
    if kind == 'gable': sg.append((u, u + w))
    for cc in cs:
        for f, (z0, z1, hd) in enumerate(FLR):
            if kind == 'entrance' and f == 0:
                # Street View 17: the door stands next to the corner range, a narrow window beside it.
                o = Opening(.4, 1.4, 1.2, 3.75); ops.append(o)
                Fm.door('St Michaels range entrance', o, R=.25, m='door')
                Fm.box('St Michaels range entrance lintel', 'stone', o.u0 - .15, o.u1 + .15, -.06, .05, 3.75, 4.0)
                cov.append((o.u0 - .15, o.u1 + .15, 3.75, 4.0))
                o = Opening(1.75, 2.3, 1.55, 3.7); ops.append(o)
                Fm.window('St Michaels range entrance window', o, R=.24, cols=2, rows=5, frame='paint', sill='stone')
                Fm.arch_ring('St Michaels range brick arches', 'wbrick', o, depth=.25, joint_mat='wmortar')
                cov.append((o.u0 - .11, o.u1 + .11, o.z1, o.z1 + .25)); continue
            wd = (.9 if kind == 'entrance' else 1.6) if f else (.9 if kind == 'entrance' else 1.3)
            if kind == 'gable' and f == 3: z1 = 15.6
            o = Opening(cc - wd / 2, cc + wd / 2, z0, z1, hd, .2 if hd == 'seg' else 0); ops.append(o)
            Fm.window('St Michaels range window', o, R=.24, cols=4 if wd > 1.2 else 2, rows=6 if f else 4,
                      frame='paint', sill='stone', arch_rows=2, mullion_every=None)
            Fm.arch_ring('St Michaels range brick arches', 'wbrick', o, depth=.25, joint_mat='wmortar')
            cov.append((o.u0 - .3, o.u1 + .3, o.z1, o.top + .3))
    u += w
pil.append(LM)
for x in pil:  # tall pilaster strips (listing: the gables are carried on tall pilaster strips)
    a, b = max(0, x - .22), min(LM, x + .22)
    Fm.pier('St Michaels range pilaster strips', 'wbrick', a, b, 1.2, SEZ - .4, proj=.1, mortar='wmortar')
    cov.append((a, b, 1.2, SEZ - .4))
Fm.box('St Michaels range blue plinth', 'blue', -.02, LM, -.14, .02, 0, 1.05)
Fm.box('St Michaels range plinth cap', 'buff', -.02, LM, -.16, .02, 1.05, 1.18)
for z in (5.02, 8.62, 12.22):
    Fm.box('St Michaels range sill bands', 'stone', 0, LM, -.12, .02, z, z + .12); cov.append((0, LM, z, z + .12))
Fm.wall('St Michaels range wall face', 'wbrick', 0, LM, 1.18, SEZ - .4, ops, covers=cov, mortar='wmortar')
for k in range(int(LM / .22)):
    uu = (k + .5) * LM / int(LM / .22); Fm.box('St Michaels range dentil cornice', 'wbrick', uu - .05, uu + .05, -.24, 0, SEZ - .4, SEZ - .25)
Fm.box('St Michaels range cornice', 'wbrick', -.02, LM, -.34, .02, SEZ - .25, SEZ)
Fm.box('St Michaels range gutter', 'gutter', -.02, LM, -.5, -.34, SEZ - .2, SEZ)
gable_roof(B, Fm, 'St Michaels range roof', 0, LM, 0, D_SM, SEZ, SRISE, over=.45, end_over=0)
ms = SRISE / (D_SM / 2)
for g0, g1 in sg:
    gc = (g0 + g1) / 2; h = (g1 - g0) / 2; ap = SEZ + 3.95
    tri = [(g0, SEZ), (g1, SEZ), (gc, ap)]
    Fm.prism('St Michaels range gables', 'wbrick', tri, -.1, .4)
    Fm.joints('St Michaels gable joints', g0, g1, SEZ, ap, conv=tri, covers=[(gc - .55, gc + .55, ap - 1.9, ap - .8)], d=-.106, mortar='wmortar')
    for a, b in ((tri[0], tri[2]), (tri[2], tri[1])):
        Fm.bar('St Michaels gable coping', 'stone', (a[0], a[1] + .1), (b[0], b[1] + .1), .2, -.18, .45)
        n = int(math.hypot(b[0] - a[0], b[1] - a[1]) / .25)
        for j in range(n):  # brick dentils under the coping (Steve's Street View 17)
            t = (j + .5) / n; px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - .22
            Fm.box('St Michaels gable dentils', 'wbrick', px - .05, px + .05, -.2, -.1, pz - .08, pz + .04)
    o = Opening(gc - .38, gc + .38, ap - 1.75, ap - 1.35, 'round')
    Fm.prism('St Michaels gable oculus', 'glass', [(gc + .38 * math.cos(2 * math.pi * j / 20), ap - 1.35 + .38 * math.sin(2 * math.pi * j / 20)) for j in range(20)], -.06, 0)
    Fm.ring('St Michaels gable oculus ring', 'stone', gc, ap - 1.35, .38, .55, -.16, -.08, n=20)
    for x in (g0, g1 - .5): Fm.box('St Michaels gable kneelers', 'stone', x, x + .5, -.2, .45, SEZ - .1, SEZ + .3)
    dv = (ap - SEZ) / ms; cr = (ap - SEZ) / h; ov = .3
    for sgn in (-1, 1):
        ue = gc + sgn * (h + ov)
        B.slab('St Michaels gable roofs', 'roof', [Fm.P(ue, -.4, SEZ - ov * cr), Fm.P(gc, -.4, ap), Fm.P(gc, dv, ap), Fm.P(gc + sgn * h, 0, SEZ)], .1)
    Fm.box('St Michaels gable roof ridges', 'ridge', gc - .1, gc + .1, -.4, dv, ap - .02, ap + .1)
# Ends and back.
ZRS = SEZ + SRISE
for p0, inside in ((add((0, 0), T_SM, SM_EXT), 'left'), (add((0, 0), T_SM, SM_END), 'right')):
    Fe = Frame.along(B, p0, add(p0, N_SM, D_SM), inside='right' if inside == 'left' else 'left')
    Fe.wall('St Michaels range end walls', 'wbrick', 0, D_SM, 0, ZRS, outline=[(0, 0), (D_SM, 0), (D_SM, SEZ), (D_SM / 2, ZRS), (0, SEZ)], mortar='wmortar')
    Fe.bar('St Michaels end coping', 'stone', (0, SEZ + .1), (D_SM / 2, ZRS + .1), .2, -.15, .1)
    Fe.bar('St Michaels end coping', 'stone', (D_SM / 2, ZRS + .1), (D_SM, SEZ + .1), .2, -.15, .1)
Fmb = Frame.along(B, add(add((0, 0), T_SM, SM_END), N_SM, D_SM), add(add((0, 0), T_SM, SM_EXT), N_SM, D_SM), inside='left')
back_face(Fmb, Fmb.length, 10, 'St Michaels range back', SEZ, [(1.5, 3.9), (5.25, 7.75), (8.85, 11.35), (12.45, 14.95)], mat_='wbrick', mor='wmortar')
Fm.box('St Michaels range chimney', 'wbrick', LM - 3.4, LM - 2.4, D_SM - 3.2, D_SM - 2.2, SEZ, ZRS + 1.6)
Fm.box('St Michaels range chimney cap', 'stone', LM - 3.5, LM - 2.3, D_SM - 3.3, D_SM - 2.1, ZRS + 1.6, ZRS + 1.8)

objects = B.finish(root, bevel={'stone', 'buff', 'blue'})

# Lettering as raised letters (doorcase: as carved, Steve's photo 4, and as Goad 1899 spells it; name panel and plaque:
# Steve's photos 2-3). The text's front faces out of the wall (-i) on any frame; v6 used the wall's direction, which
# turned it backwards on walls whose building lies to the right.
font = bpy.data.fonts.load(str(P / 'assets' / 'LiberationSans-Bold.ttf'))
for k, (F, body, uc, zc, wd, ht, d, m, raised) in enumerate(TEXTS):
    cu = bpy.data.curves.new('Lettering %d' % k, 'FONT'); cu.body = body; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.font = font; cu.size = 1; cu.extrude = .5; cu.resolution_u = 2   # few curve steps keep the web copy small
    ob = bpy.data.objects.new('Lettering - ' + body, cu); bpy.context.collection.objects.link(ob); ob.data.materials.append(M[m])
    bpy.context.view_layer.update()
    ob.scale = (wd / ob.dimensions.x, ht / ob.dimensions.y, raised / 1.0)
    ob.location = F.P(uc, d - raised / 2, zc)
    ob.rotation_euler = (math.pi / 2, 0, math.atan2(-F.i[0], F.i[1])); bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target='MESH'); ob = bpy.context.object; ob.parent = root; objects.append(ob)

tris = export_glb(objects, root, P / 'hawkins-model-v7.glb')
print('HAWKINS_V7_POLYS', tris)
cam = studio((35, 12, 6))
for name, loc, tgt, lens in (('three-quarter', (-45, -60, 50), (32, 12, 6), 35), ('corner', (-26, -14, 1.7), (4, 4, 6.5), 24)):
    shot(cam, loc, tgt, lens, P / ('hawkins-model-v7-%s.png' % name))
bpy.ops.wm.save_as_mainfile(filepath=str(P / 'hawkins-model-v7.blend'))
print('HAWKINS_V7_READY', len(objects))
