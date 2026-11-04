"""Speedwell Works, Oliver Street: model v4 (Claude, 31 Oct 2026, evening). A full rebuild to the Church's v3 standard
with the shared kit (../lm_build.py): real window openings with reveals, brick joints as geometry on every brick face,
separate dressings. Run: blender -b -P build_speedwell_v4.py

From Steve's Google Earth views (photo-walk/google-earth-31-oct/speedwell-01..05) and John Sutton's 2017 photo:
- Front, three storeys, eleven bays, every window under a shallow arched head, two pale painted bands at the sill levels
  of the upper floors. NOTE: the map placement of this model is mirrored (its axes have determinant -1), so seen from
  Oliver Street the chapel (south-east) end is the model's +X end. From that end (GE 05, zoomed): the entrance door, two
  windows, the wide goods door over about one and a half bays, then windows; on the top floor the taking-in door is the
  second bay from the north-west end. v2/v3 had these mirrored.
- The south-east end is hipped; the north-west end is a gable with a chimney breast rising up its middle through the
  ridge (Sutton 2017, GE 05).
- The rear wing (six bays a side, three storeys) with the long glazed roof light along its ridge (GE 01, 02); a lower,
  two-storey hipped block at its far end (GE 01, 02); the single-storey yard block on its south-east side with a sloping
  glass roof down from the wing (GE 02; v3 had a two-way glass roof).
Origin and axes as v1-v3. Depths, heights and the backs' window counts are estimated.
"""
import bpy, math, sys
from pathlib import Path
P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from lm_build import *

reset_scene()
materials({
    'brick': ('Brick - warm red', (.39, .145, .105)),
    'mortar': ('Brick joints - muted warm clay', (.245, .093, .067)),
    'band': ('Painted pale bands and window heads', (.84, .80, .71)),
    'stone': ('Pale stone sills and lintels', (.73, .66, .55)),
    'frame': ('Painted white window frames', (.83, .82, .76)),
    'glass': ('Window glass - matt grey', (.20, .235, .235), .5),
    'roof': ('Dark slate roof', (.13, .145, .14)),
    'ridge': ('Lead ridges and hips', (.29, .30, .30), .6),
    'rooflight': ('Roof light glass', (.40, .47, .47), .35),
    'bars': ('Roof light bars - grey metal', (.45, .46, .44), .5, .1),
    'gutter': ('Cast iron gutters', (.08, .08, .08), .5),
    'door': ('Dark timber doors', (.17, .105, .065)),
    'grey': ('Painted goods door - grey', (.52, .53, .52)),
})
B = Builder()
root = bpy.data.objects.new('SPEEDWELL WORKS - ARTISTS IMPRESSION V4', None); bpy.context.collection.objects.link(root)
root['label'] = "Artist's impression: modelled from photos"
root['origin'] = 'Approximate Oliver Street front midpoint: -0.87998, 52.25177'

FL = [(.62, 3.5), (4.48, 7.2), (8.24, 10.75)]
EZ, RZ, DEP = 11.25, 13.5, 10.0
xs = [-12.55 + 2.51 * i for i in range(11)]


def heads(F, sec, o, cov):
    F.arch_ring(sec + ' painted arched heads', 'band', o, depth=.2, proj=.03)
    cov.append((o.u0 - .25, o.u1 + .25, o.z1, o.top + .25))


# ---- front (faces -Y); u = x + 14
Ff = Frame.along(B, (-14, 0), (14, 0), inside='left')
ops = []; cov = []
for z in (4.05, 7.8):
    Ff.box('Front pale bands', 'band', -.08, 28.08, -.19, .02, z, z + .29); cov.append((0, 28, z, z + .29))
Ff.box('Front plinth', 'stone', -.1, 28.1, -.15, .02, 0, .4)
Ff.box('Front eaves course', 'stone', -.14, 28.14, -.18, .04, EZ - .1, EZ + .07)
GOODS = ((xs[6] + xs[7]) / 2 + 14, 3.1)
for i, x in enumerate(xs):
    u = x + 14
    for f, (z0, z1) in enumerate(FL):
        if f == 0 and i == 10:          # entrance door at the chapel end
            o = Opening(u - .62, u + .62, .4, 3.0, 'seg', .15); ops.append(o); Ff.door('Front entrance', o, R=.22, m='door')
            Ff.window('Front entrance fanlight', Opening(u - .58, u + .58, 2.45, 2.95), R=.2, cols=2, rows=1, sill=None)
            heads(Ff, 'Front entrance', o, cov); continue
        if f == 0 and i in (6, 7): continue
        if f == 2 and i == 1:           # taking-in door, top floor
            o = Opening(u - .7, u + .7, 8.24, 10.75); ops.append(o); Ff.door('Taking-in door', o, R=.15, m='grey')
            Ff.box('Taking-in door lintel', 'stone', o.u0 - .12, o.u1 + .12, -.05, .05, o.z1, o.z1 + .2); cov.append((o.u0 - .12, o.u1 + .12, o.z1, o.z1 + .2)); continue
        o = Opening(u - .8, u + .8, z0, z1, 'seg', .15); ops.append(o)
        Ff.window('Front windows', o, R=.22, cols=2, rows=4, frame='frame', sill='band', arch_rows=1)
        heads(Ff, 'Front windows', o, cov)
o = Opening(GOODS[0] - GOODS[1] / 2, GOODS[0] + GOODS[1] / 2, .4, 3.4); ops.append(o)
Ff.door('Goods entrance', o, R=.2, m='grey')
Ff.box('Goods entrance lintel', 'stone', o.u0 - .15, o.u1 + .15, -.06, .05, 3.4, 3.65); cov.append((o.u0 - .15, o.u1 + .15, 3.4, 3.65))
Ff.wall('Front wall face', 'brick', 0, 28, .4, EZ - .1, ops, covers=cov)
Ff.box('Front gutter', 'gutter', -.14, 28.14, -.36, -.18, EZ - .05, EZ + .1)
# Roof: hipped at the chapel (+X) end, gable at the north-west (-X) end.
gable_roof(B, Frame(B, (-14, 0), (1, 0), (0, 1)), 'Front range roof', 0, 28, 0, DEP, EZ, RZ - EZ, over=.3, end_over=.2, m='roof', hip=(False, True))
# North-west end: gable with a chimney breast up its middle through the ridge (Sutton 2017).
Fnw = Frame.along(B, (-14, DEP), (-14, 0), inside='left')
ops = []; cov = [(DEP / 2 - .7, DEP / 2 + .7, 6.5, RZ + 1)]
for c in (1.6, DEP - 1.6):
    for f, (z0, z1) in enumerate(FL[:2]):
        o = Opening(c - .7, c + .7, z0, z1, 'seg', .15); ops.append(o); Fnw.window('North-west end windows', o, R=.22, cols=2, rows=4, sill='band'); heads(Fnw, 'North-west end', o, cov)
Fnw.wall('North-west end wall', 'brick', 0, DEP, .4, RZ, ops, outline=[(0, .4), (DEP, .4), (DEP, EZ), (DEP / 2, RZ), (0, EZ)], covers=cov)
Fnw.box('North-west end plinth', 'stone', 0, DEP, -.15, .02, 0, .4)
for z in (4.05, 7.8): Fnw.box('North-west end pale bands', 'band', 0, DEP, -.19, .02, z, z + .29)
cb = Frame(B, Fnw.P(DEP / 2 - .7, 0, 0)[:2], Fnw.t, Fnw.i)
cb.pier('North-west chimney breast', 'brick', 0, 1.4, 6.5, RZ + 2.2, proj=.45)
cb.box('North-west chimney oversailing', 'brick', -.08, 1.48, -.53, .1, RZ + 1.6, RZ + 1.8)
for k in range(4): cb.box('North-west chimney pots', 'ridge', .15 + k * .32, .38 + k * .32, -.35, -.1, RZ + 2.2, RZ + 2.75)
# South-east end (hipped above; two windows a floor below; the chapel stands against its lower part)
Fse = Frame.along(B, (14, 0), (14, DEP), inside='left')
ops = []; cov = []
for c in (2.4, DEP - 2.4):
    for z0, z1 in FL:
        o = Opening(c - .7, c + .7, z0, z1, 'seg', .15); ops.append(o); Fse.window('South-east end windows', o, R=.22, cols=2, rows=4, sill='band'); heads(Fse, 'South-east end', o, cov)
Fse.wall('South-east end wall', 'brick', 0, DEP, .4, EZ, ops, covers=cov)
for z in (4.05, 7.8): Fse.box('South-east end pale bands', 'band', 0, DEP, -.19, .02, z, z + .29)
# Back of the front range either side of the rear wing.
for a, b in ((-14, -5.8), (5.8, 14)):
    Fb = Frame.along(B, (b, DEP), (a, DEP), inside='left'); L = b - a
    ops = []; cov = []
    n = max(1, int(L / 2.6))
    for k in range(n):
        c = (k + .5) * L / n
        for z0, z1 in FL:
            o = Opening(c - .7, c + .7, z0, z1, 'seg', .15); ops.append(o); Fb.window('Front range back windows', o, R=.22, cols=2, rows=4, sill='stone'); heads(Fb, 'Front range back', o, cov)
    Fb.wall('Front range back wall', 'brick', 0, L, 0, EZ, ops, covers=cov)

# ---- the rear wing, x -5.8..5.8, y 10..30: six bays a side, three storeys, long glazed roof light along the ridge
WE, WR = 10.9, 13.0
for x0, y0, y1, ins in ((-5.8, 30, DEP, 'left'), (5.8, DEP, 30, 'left')):
    Fw = Frame.along(B, (x0, y0), (x0, y1), inside=ins); L = Fw.length
    ops = []; cov = []
    for k in range(6):
        c = (k + .5) * L / 6
        for f, (z0, z1) in enumerate(((.65, 3.45), (4.2, 7.0), (7.75, 10.45))):
            if x0 > 0 and f == 0 and c > L - 11: continue      # the yard block stands against this side
            o = Opening(c - .9, c + .9, z0, z1, 'seg', .18); ops.append(o)
            Fw.window('Rear wing windows', o, R=.22, cols=3, rows=4, sill='stone', arch_rows=1); heads(Fw, 'Rear wing', o, cov)
    Fw.wall('Rear wing side walls', 'brick', 0, L, 0, WE, ops, covers=cov)
    Fw.box('Rear wing eaves', 'stone', 0, L, -.16, .02, WE - .12, WE + .05)
gable_roof(B, Frame(B, (0, DEP), (0, 1), (1, 0)), 'Rear wing roof', 0, 20, -5.8, 5.8, WE, WR - WE, over=.3, end_over=0, m='roof')
for sgn in (-1, 1):   # the glazed roof light along the ridge (v3, GE 01-02)
    Fl = Frame(B, (0, DEP), (0, 1), (1, 0)); slope = (WR - WE) / 5.8
    zz = lambda d: WR - abs(d) * slope + .06
    B.slab('Rear wing roof light', 'rooflight', [Fl.P(.6, 0, zz(0)), Fl.P(19.4, 0, zz(0)), Fl.P(19.4, sgn * 1.9, zz(1.9)), Fl.P(.6, sgn * 1.9, zz(1.9))], .03)
    for k in range(23):
        y = .6 + k * 18.8 / 22
        B.beam('Rear wing roof light bars', 'bars', Fl.P(y, 0, zz(0) + .03), Fl.P(y, sgn * 1.9, zz(1.9) + .03), w=.06, h=.05, lift=0)
    B.beam('Rear wing roof light curbs', 'bars', Fl.P(.6, sgn * 1.9, zz(1.9)), Fl.P(19.4, sgn * 1.9, zz(1.9)), w=.12, h=.14, lift=0)
# the lower two-storey hipped block at the far end of the wing (GE 01, 02)
EB0, EB1, EBH = 30.0, 36.5, 7.0
for a, b in (((-5.8, EB0), (-5.8, EB1)), ((-5.8, EB1), (5.8, EB1)), ((5.8, EB1), (5.8, EB0))):
    Fe = Frame.along(B, a, b, inside='right'); L = Fe.length
    ops = []; cov = []
    n = 2 if L < 8 else 3
    for k in range(n):
        c = (k + .5) * L / n
        for z0, z1 in ((.65, 3.0), (3.9, 6.2)):
            o = Opening(c - .75, c + .75, z0, z1, 'seg', .15); ops.append(o); Fe.window('End block windows', o, R=.22, cols=2, rows=3, sill='stone'); heads(Fe, 'End block', o, cov)
    Fe.wall('End block walls', 'brick', 0, L, 0, EBH, ops, covers=cov)
gable_roof(B, Frame(B, (0, EB0), (0, 1), (1, 0)), 'End block hipped roof', 0, EB1 - EB0, -5.8, 5.8, EBH, 2.6, over=.3, end_over=0, m='roof', hip=(False, True))
# the wing's end wall above the end block's roof
Fwe = Frame.along(B, (5.8, EB0), (-5.8, EB0), inside='left')
Fwe.wall('Rear wing end gable', 'brick', 0, 11.6, EBH, WR, outline=[(0, EBH), (11.6, EBH), (11.6, WE), (5.8, WR), (0, WE)])
# ---- the single-storey yard block on the wing's south-east side, glass roof sloping down from the wing (GE 02)
YB = (5.8, 12.5, 19.0, 29.0); YH = 4.6
for a, b in (((YB[0], YB[2]), (YB[1], YB[2])), ((YB[1], YB[2]), (YB[1], YB[3])), ((YB[1], YB[3]), (YB[0], YB[3]))):
    Fy = Frame.along(B, a, b, inside='left'); L = Fy.length
    ops = []; cov = []
    n = max(1, int(L / 3))
    for k in range(n):
        c = (k + .5) * L / n
        o = Opening(c - .8, c + .8, .8, 3.3, 'seg', .15); ops.append(o); Fy.window('Yard block windows', o, R=.22, cols=3, rows=3, sill='stone'); heads(Fy, 'Yard block', o, cov)
    Fy.wall('Yard block walls', 'brick', 0, L, 0, YH, ops, covers=cov)
B.slab('Yard block glass roof', 'rooflight', [(YB[0], YB[2], 7.3), (YB[0], YB[3], 7.3), (YB[1] + .2, YB[3], YH), (YB[1] + .2, YB[2], YH)], .04)
for k in range(13):
    y = YB[2] + .3 + k * (YB[3] - YB[2] - .6) / 12
    B.beam('Yard block roof bars', 'bars', (YB[0], y, 7.33), (YB[1] + .2, y, YH + .03), w=.06, h=.06, lift=0)
for y in (YB[2], YB[3]):   # triangular brick ends under the sloping glass
    Ft = Frame.along(B, (YB[0], y), (YB[1], y), inside='left' if y == YB[2] else 'right')
    Ft.prism('Yard block end cheeks', 'brick', [(0, YH), (YB[1] - YB[0], YH), (0, 7.3)], -.0, .3) if y == YB[2] else Ft.prism('Yard block end cheeks', 'brick', [(0, YH), (YB[1] - YB[0], YH), (0, 7.3)], 0, .3)

objects = B.finish(root, bevel={'stone', 'band'})
tris = export_glb(objects, root, P / 'speedwell-works-model-v4.glb'); print('SPEEDWELL_V4_POLYS', tris)
cam = studio((0, 15, 5), key=(-40, -60, 60), fill=(60, -30, 40), rim=(0, 70, 50))
for name, loc, tgt, lens in (('front', (10, -40, 18), (0, 5, 6), 32), ('rear', (40, 70, 35), (0, 18, 5), 32)):
    shot(cam, loc, tgt, lens, P / ('speedwell-works-model-v4-%s.png' % name))
bpy.ops.wm.save_as_mainfile(filepath=str(P / 'speedwell-works-model-v4.blend'))
print('SPEEDWELL_V4_READY', len(objects))
