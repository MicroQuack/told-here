"""St James' Works, Vicarage Road: model v3 (Claude, 31 Oct 2026, evening). v2 plus real brick joints as geometry on
every brick face (Steve: "look at the brick work on Church's"), laid with the shared kit (../lm_build.py). Shapes as v2.

v2 (Claude, 31 Oct 2026, at Steve's request: "make it look as good as Church's and Barratt's"):

What changed from v1 (Codex, 29 Oct):
- The front follows Steve's photo of 31 Oct 2026 (reference/steve-2026-10-31-front.jpg): orange-red brick ground storey,
  cream roughcast above, a tall front-facing gable at each end of the surviving block with blue-grey bargeboards, a
  tiled middle range with two dormers and a tall chimney, and the big rubbed-brick arch with the ST JAMES WORKS A.D.
  1900 cartouche in the eastern gable. v1 had three equal low gables and a flat brick front.
- The HER's third gable and the 1916 extension stand east of the surviving block (gone today; not photographed, so
  their detail is estimated from the HER description).
- The east block of short north-light roofs running to Baring Road, with gable ends on Baring Road, and the open yard
  at the corner by the junction, from Steve's Google Earth view of April 2017 (photo-walk/google-earth-31-oct/
  st-james-works-05-history-2017.jpg). Their sizes are estimated from that oblique view.
- The six north-light bays behind the front are kept from v1 (HER: six north-lit bays deep).

Blender X runs along Vicarage Road towards Baring Road (north-east), +Y into the works (north-west), Z up; the origin is
the same as v1's (middle of the v1 front), so the map placement in models.json does not change.
Run: blender -b -P build_huttons_v2.py
"""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector

P = Path(__file__).resolve().parent
X0, X1 = -30.5, 30.5      # main works along Vicarage Road (v1's 61 m HER envelope)
XB = 48.5                 # Baring Road frontage (v1 stopped about 18 m short of it)
D = 51.0                  # depth of the works
FD = 8.0                  # depth of the front range
BR, EV = 3.0, 3.9         # top of the brick ground storey; eaves of the front range
SHED_EAVE, SHED_HIGH = 4.54, 6.25
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for m in list(bpy.data.materials): bpy.data.materials.remove(m)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = 16
scene.render.resolution_x = 1600; scene.render.resolution_y = 900; scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new('Studio ambient'); scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.72, .70, .65, 1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .34


def mat(name, colour, rough=.75, metal=0):
    m = bpy.data.materials.new(name); m.diffuse_color = (*colour, 1); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*colour, 1)
    p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    return m


M = {
    'brick': mat('Brick - orange red', (.43, .155, .095)),
    'rubbed': mat('Rubbed brick - bright arch and dressings', (.55, .21, .105)),
    'extension': mat('1916 extension - deeper red brick', (.32, .11, .08)),
    'stone': mat('Stone - pale warm', (.73, .63, .49)),
    'stone_light': mat('Stone - raised moulding', (.85, .75, .61)),
    'stone_dark': mat('Stone - carved shadow', (.50, .40, .30)),
    'render': mat('Roughcast - warm cream', (.74, .67, .52)),
    'barge': mat('Bargeboards - painted blue grey', (.15, .21, .29)),
    'frame': mat('Window frames - painted pale grey', (.74, .73, .68), .6),
    'glass': mat('Period-neutral grey glass', (.22, .255, .235), .34, .12),
    'roof_glass': mat('Rooflight glass - subdued grey', (.31, .36, .34), .36, .08),
    'roof_frame': mat('Rooflight frames - warm grey metal', (.53, .53, .48), .58, .08),
    'door': mat('Door - stained dark wood', (.19, .115, .07)),
    'door_dark': mat('Door panel shadow', (.075, .054, .042)),
    'tile': mat('Front range roof - weathered clay tile', (.25, .145, .10)),
    'roof': mat('Workshop roofs - slate', (.19, .205, .195)),
    'lead': mat('Dormer roofs and flashings - lead', (.25, .26, .26), .6),
    'pipe': mat('Rainwater pipes - painted dark', (.12, .13, .13), .5),
    'mortar': mat('Brick joints - dark clay', (.26, .094, .058)),
    'mortar_ext': mat('1916 brick joints - dark clay', (.20, .07, .05)),
}


class Builder:
    def __init__(self): self.parts = {}

    def add(self, sec, material, verts, faces):
        v, f = self.parts.setdefault((sec, material), ([], [])); n = len(v); v.extend(verts)
        f.extend(tuple(n + i for i in face) for face in faces)

    def box(self, sec, m, x0, x1, y0, y1, z0, z1):
        if min(x1 - x0, y1 - y0, z1 - z0) <= 0: return
        self.add(sec, m, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
                 [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

    def prism(self, sec, m, poly, y0, y1):
        """A shape drawn in the front's plane (x, z), as deep as y0 to y1."""
        n = len(poly); v = [(x, y, z) for y in (y0, y1) for x, z in poly]
        self.add(sec, m, v, [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)])

    def prism_x(self, sec, m, poly, x0, x1):
        """A shape drawn in a side's plane (y, z), as long as x0 to x1."""
        n = len(poly); v = [(x, y, z) for x in (x0, x1) for y, z in poly]
        self.add(sec, m, v, [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)])

    def bar(self, sec, m, a, b, width, y0, y1):
        dx = b[0] - a[0]; dz = b[1] - a[1]; l = math.hypot(dx, dz)
        if not l: return
        nx = -dz * width / (2 * l); nz = dx * width / (2 * l)
        self.prism(sec, m, [(a[0] + nx, a[1] + nz), (a[0] - nx, a[1] - nz), (b[0] - nx, b[1] - nz), (b[0] + nx, b[1] + nz)], y0, y1)

    def slab_x(self, sec, m, a, b, thick, x0, x1):
        """A sloping slab between (y, z) points a and b, running x0 to x1."""
        dy = b[0] - a[0]; dz = b[1] - a[1]; l = math.hypot(dy, dz)
        ny = -dz * thick / l; nz = dy * thick / l
        self.prism_x(sec, m, [(a[0], a[1]), (b[0], b[1]), (b[0] + ny, b[1] + nz), (a[0] + ny, a[1] + nz)], x0, x1)

    def disc(self, sec, m, cx, cz, rx, rz, y0, y1, n=32):
        self.prism(sec, m, [(cx + rx * math.cos(2 * math.pi * i / n), cz + rz * math.sin(2 * math.pi * i / n)) for i in range(n)], y0, y1)

    def ring(self, sec, m, cx, cz, ri, ro, y0, y1, start=0, end=math.pi, n=24, gap=.012):
        for i in range(n):
            a = start + (end - start) * i / n + gap / 2; b = start + (end - start) * (i + 1) / n - gap / 2
            self.prism(sec, m, [(cx + ri * math.cos(a), cz + ri * math.sin(a)), (cx + ro * math.cos(a), cz + ro * math.sin(a)),
                                (cx + ro * math.cos(b), cz + ro * math.sin(b)), (cx + ri * math.cos(b), cz + ri * math.sin(b))], y0, y1)

    def finish(self, parent):
        out = []
        for (sec, m), (v, f) in self.parts.items():
            me = bpy.data.meshes.new(sec + ' mesh'); me.from_pydata(v, [], f); me.materials.append(M[m]); me.update()
            ob = bpy.data.objects.new(sec, me); bpy.context.collection.objects.link(ob); ob.parent = parent
            out.append(ob)
        return out


B = Builder()
root = bpy.data.objects.new('ST JAMES WORKS - ARTISTS IMPRESSION V3', None); bpy.context.collection.objects.link(root)
root['label'] = "Artist's impression: modelled from photos"
root['source'] = 'Northamptonshire HER MNN171327; Steve Hodges photo 31 Oct 2026; Google Earth April 2017 (viewed)'

# ---------------------------------------------------------------- front walls, section by section
GA, MID, GB, LOW, GC, EXT = (X0, -22.0), (-22.0, -10.5), (-10.5, -2.0), (-2.0, 6.0), (6.0, 14.0), (14.0, X1)
GATE, R_OPEN, SPRING, R_RING = -6.25, 1.7, 2.4, 2.2
PEAK = 7.7
# Openings: (x0, x1, sill, head, kind). Heads stay below the brick top, so the roughcast band runs unbroken.
OPEN = {
    GA: [(-29.2, -27.9, 1.65, 2.15, 'slit'), (-26.9, -25.6, 1.65, 2.15, 'slit')],
    MID: [(-21.3, -19.2, 1.0, 2.35, 'window'), (-17.7, -14.5, .75, 2.5, 'shop'), (-13.55, -12.65, .12, 2.45, 'door')],
    LOW: [(-0.9, 1.3, 1.0, 2.35, 'window'), (3.1, 5.3, 1.0, 2.35, 'window')],
    GC: [(7.2, 8.5, 1.65, 2.15, 'slit'), (11.5, 12.8, 1.65, 2.15, 'slit')],
    EXT: [(15.6, 18.0, 1.0, 2.75, 'window'), (19.9, 22.3, 1.0, 2.75, 'window'), (24.2, 26.6, 1.0, 2.75, 'window'), (28.0, 29.6, .12, 2.9, 'door')],
}


def segmental(sec, c, width, base, rise=.2, m='rubbed', y0=-.18, y1=.02):
    for j in range(12):
        a = -width / 2 + width * j / 12; b = -width / 2 + width * (j + 1) / 12
        za = base + rise * (1 - (2 * a / width) ** 2); zb = base + rise * (1 - (2 * b / width) ** 2)
        B.prism(sec + ' - brick arch blocks', m, [(c + a, za), (c + b, zb), (c + b, zb + .2), (c + a, za + .2)], y0, y1)


def window(sec, a, b, lo, hi, panes=3, arch=.2):
    """A window set in a hole in the wall: glass back in the opening, frames, stone sill, rubbed-brick arch."""
    c = (a + b) / 2
    B.box(sec + ' - recessed glass', 'glass', a, b, .30, .36, lo, hi)
    for i in range(panes + 1):
        x = a + (b - a) * i / panes
        B.box(sec + ' - frame', 'frame', x - .035, x + .035, .22, .30, lo, hi)
    for z in (lo, lo + (hi - lo) * .55, hi):
        B.box(sec + ' - frame', 'frame', a, b, .22, .30, z - .035, z + .035)
    B.box(sec + ' - stone sill', 'stone_light', a - .12, b + .12, -.14, .25, lo - .12, lo + .03)
    if arch: segmental(sec, c, b - a + .3, hi, arch)


def upper_window(sec, c, lo, hi, w, face):
    """A gable window on the face of the roughcast: brick-dressed surround, frames and glass."""
    a, b = c - w / 2, c + w / 2
    for x in (a - .32, b):
        for k, z in enumerate([lo + i * (hi - lo) / 5 for i in range(5)]):
            wide = .32 if k % 2 == 0 else .22
            B.box(sec + ' - brick quoins', 'rubbed', x if x > a else a - wide, x + wide if x > a else a, face - .12, face, z, z + (hi - lo) / 5 - .02)
    B.box(sec + ' - glass', 'glass', a, b, face - .05, face - .01, lo, hi)
    for x in (a, c, b): B.box(sec + ' - frame', 'frame', x - .04, x + .04, face - .09, face - .04, lo, hi)
    B.box(sec + ' - frame', 'frame', a, b, face - .09, face - .04, lo + (hi - lo) * .5 - .04, lo + (hi - lo) * .5 + .04)
    B.box(sec + ' - stone sill', 'stone_light', a - .4, b + .4, face - .2, face, lo - .14, lo)
    segmental(sec, c, w + .7, hi, .3, 'rubbed', face - .14, face)


def front_wall(sec, span, mat_low, top, mat_up=None, up_top=None):
    x0, x1 = span; ops = sorted(OPEN.get(span, []))
    prev = x0
    for a, b, lo, hi, kind in ops:
        B.box(sec + ' - masonry', mat_low, prev, a, 0, .6, 0, top)
        if lo > 0: B.box(sec + ' - masonry', mat_low, a, b, 0, .6, 0, lo)
        B.box(sec + ' - masonry', mat_low, a, b, 0, .6, hi + (.2 if kind not in ('slit', 'door') else 0), top)
        prev = b
    B.box(sec + ' - masonry', mat_low, prev, x1, 0, .6, 0, top)
    B.box(sec + ' - plinth', 'stone_dark', x0, x1, -.08, .62, 0, .25)
    if mat_up:
        B.box(sec + ' - roughcast band', mat_up, x0, x1, -.06, .6, top, up_top)
        B.box(sec + ' - string course', 'stone_light', x0, x1, -.16, .05, top - .05, top + .1)
    for a, b, lo, hi, kind in ops:
        s = '%s %s %.1f' % (sec, kind, a)
        if kind == 'window': window(s, a, b, lo, hi)
        elif kind == 'shop': window(s, a, b, lo, hi, panes=4, arch=.3)
        elif kind == 'slit':
            B.box(s + ' - glass', 'glass', a, b, .3, .36, lo, hi)
            B.box(s + ' - frame', 'frame', (a + b) / 2 - .03, (a + b) / 2 + .03, .22, .3, lo, hi)
            B.box(s + ' - stone sill', 'stone_light', a - .1, b + .1, -.12, .25, lo - .1, lo + .02)
            B.box(s + ' - stone lintel', 'stone_light', a - .1, b + .1, -.12, .25, hi, hi + .16)
        elif kind == 'door':
            c = (a + b) / 2
            B.box(s + ' - recess', 'door_dark', a, b, .3, .4, lo, hi)
            B.box(s + ' - door', 'door', a + .05, b - .05, .2, .3, lo, hi - .05)
            for z in (.75, 1.5): B.box(s + ' - panel', 'door_dark', a + .15, b - .15, .17, .2, z - .3, z + .3)
            B.box(s + ' - step', 'stone_light', a - .15, b + .15, -.3, .2, 0, .12)
            B.box(s + ' - pediment lintel', 'stone_light', a - .2, b + .2, -.22, .05, hi, hi + .16)
            B.prism(s + ' - pediment', 'stone_light', [(a - .28, hi + .16), (b + .28, hi + .16), (c, hi + .62)], -.24, .02)


front_wall('West gable', GA, 'brick', BR, 'render', EV)
front_wall('Middle range', MID, 'brick', BR, 'render', EV)
front_wall('Low range', LOW, 'brick', BR, 'render', EV)
front_wall('East gable', GC, 'brick', BR, 'render', EV)
front_wall('1916 extension front', EXT, 'extension', 4.3)
B.box('1916 extension - coping', 'stone', EXT[0], X1, -.12, .7, 4.3, 4.45)

# ---------------------------------------------------------------- the gateway gable (the arch and its cartouche)
ga, gb = GATE - R_OPEN, GATE + R_OPEN
B.box('Gateway gable - masonry', 'brick', GB[0], ga - .45, 0, .6, 0, BR)
B.box('Gateway gable - masonry', 'brick', gb + .45, GB[1], 0, .6, 0, BR)
B.box('Gateway gable - roughcast', 'render', GB[0], ga - .45, -.06, .6, BR, EV)
B.box('Gateway gable - roughcast', 'render', gb + .45, GB[1], -.06, .6, BR, EV)
B.box('Gateway gable - plinth', 'stone_dark', GB[0], GB[1], -.08, .62, 0, .25)
B.box('Gateway gable - string course', 'stone_light', GB[0], ga - .45, -.16, .05, BR - .05, BR + .1)
B.box('Gateway gable - string course', 'stone_light', gb + .45, GB[1], -.16, .05, BR - .05, BR + .1)
# Piers beside the opening up to the springing, then the wall between the arch and the gable, cut to the curve.
for x0, x1 in ((ga - .45, ga), (gb, gb + .45)):
    B.box('Gateway - rubbed brick jambs', 'rubbed', x0, x1, -.12, .6, 0, SPRING)
N = 28
for j in range(N):
    xa = ga - .45 + (gb - ga + .9) * j / N; xb = ga - .45 + (gb - ga + .9) * (j + 1) / N
    za = SPRING + math.sqrt(max(0, R_OPEN ** 2 - (min(max(xa, ga), gb) - GATE) ** 2)) if ga <= xa <= gb else SPRING
    zb = SPRING + math.sqrt(max(0, R_OPEN ** 2 - (min(max(xb, ga), gb) - GATE) ** 2)) if ga <= xb <= gb else SPRING
    if max(za, zb) < BR:  # brick up to the string course, roughcast above, flush with the faces either side
        B.prism('Gateway gable - brick beside the arch', 'brick', [(xa, za), (xb, zb), (xb, BR), (xa, BR)], 0, .6)
        B.prism('Gateway gable - wall over the arch', 'render', [(xa, BR), (xb, BR), (xb, EV + .01), (xa, EV + .01)], -.06, .6)
    else:
        B.prism('Gateway gable - wall over the arch', 'render', [(xa, za), (xb, zb), (xb, EV + .01), (xa, EV + .01)], -.06, .6)
arch = [(ga, 0), (gb, 0), (gb, SPRING)] + [(GATE + R_OPEN * math.cos(math.pi * k / 24), SPRING + R_OPEN * math.sin(math.pi * k / 24)) for k in range(1, 24)] + [(ga, SPRING)]
B.prism('Gateway - recess behind the doors', 'door_dark', arch, .5, .6)
B.box('Gateway - double timber doors', 'door', ga + .08, gb - .08, .38, .5, 0, SPRING)
B.box('Gateway - centre stile', 'door_dark', GATE - .06, GATE + .06, .34, .38, 0, SPRING)
for x in (GATE - .85, GATE + .85):
    for z in (.65, 1.3, 1.95):
        B.box('Gateway - door panels', 'door_dark', x - .62, x + .62, .34, .38, z - .26, z + .26)
fan = [(GATE + R_OPEN * math.cos(math.pi * k / 20), SPRING + R_OPEN * math.sin(math.pi * k / 20)) for k in range(21)]
B.prism('Gateway - glazed fanlight', 'glass', fan, .42, .48)
for k in range(1, 6):
    a = math.pi * k / 6
    B.bar('Gateway - fanlight glazing bars', 'frame', (GATE, SPRING), (GATE + R_OPEN * math.cos(a), SPRING + R_OPEN * math.sin(a)), .06, .36, .42)
B.box('Gateway - transom', 'frame', ga, gb, .36, .44, SPRING - .05, SPRING + .05)
B.ring('Gateway - rubbed brick arch', 'rubbed', GATE, SPRING, R_OPEN, R_RING, -.2, .05, 0, math.pi, 17)
B.box('Gateway - keystone', 'stone_light', GATE - .22, GATE + .22, -.28, .02, SPRING + R_OPEN - .05, SPRING + R_RING + .18)
for x0, x1 in ((ga - .65, ga + .05), (gb - .05, gb + .65)):
    B.box('Gateway - springing blocks', 'stone_light', x0, x1, -.24, .05, SPRING - .15, SPRING + .05)


# ---------------------------------------------------------------- gables: roughcast triangles, bargeboards, tiled roofs
def gable(sec, span, notch=False, window_c=None):
    x0, x1 = span; c = (x0 + x1) / 2
    if notch:  # the gateway arch rises into this gable: the roughcast stops at the arch ring
        h = EV - SPRING; dx = math.sqrt(R_RING ** 2 - h ** 2)
        start = math.atan2(h, -dx); end = math.atan2(h, dx)
        arc = [(GATE + R_RING * math.cos(start + (end - start) * k / 16), SPRING + R_RING * math.sin(start + (end - start) * k / 16)) for k in range(17)]
        poly = [(x0, EV), (GATE - dx, EV)] + arc[1:-1] + [(GATE + dx, EV), (x1, EV), (c, PEAK)]
    else:
        poly = [(x0, EV), (x1, EV), (c, PEAK)]
    B.prism(sec + ' - roughcast gable', 'render', poly, -.06, .6)
    for a, b in (((x0 - .3, EV - .15), (c, PEAK + .14)), ((c, PEAK + .14), (x1 + .3, EV - .15))):
        B.bar(sec + ' - bargeboard', 'barge', a, b, .3, -.5, -.3)
    B.box(sec + ' - finial', 'barge', c - .07, c + .07, -.52, -.28, PEAK + .1, PEAK + .7)
    for a, b in (((x0 - .3, EV - .15), (c, PEAK + .12)), ((c, PEAK + .12), (x1 + .3, EV - .15))):
        dx = b[0] - a[0]; dz = b[1] - a[1]; l = math.hypot(dx, dz); nx, nz = -dz / l * .16, dx / l * .16
        if a[1] > b[1]: nx, nz = -nx, -nz
        B.prism(sec + ' - tiled roof', 'tile', [a, b, (b[0] + nx, b[1] + nz), (a[0] + nx, a[1] + nz)], -.45, FD + .1)
    if window_c is not None: upper_window(sec + ' window', window_c, 4.45, 5.75, 1.25, -.06)


gable('West gable', GA, window_c=(GA[0] + GA[1]) / 2)
gable('Gateway gable', GB, notch=True)
gable('East gable', GC, window_c=(GC[0] + GC[1]) / 2)

# The cartouche: ST JAMES / WORKS / A.D. 1900 in a scrolled stone panel high in the gateway gable.
CZ = 5.8
B.disc('Cartouche - stone panel', 'stone', GATE, CZ, 1.15, .82, -.16, -.06, 40)
B.disc('Cartouche - raised field', 'stone_light', GATE, CZ, .98, .68, -.2, -.15, 40)
for s in (-1, 1):
    B.bar('Cartouche - scrolls', 'stone_dark', (GATE + s * 1.0, CZ + .35), (GATE + s * 1.55, CZ + .7), .14, -.22, -.12)
    B.bar('Cartouche - scrolls', 'stone_dark', (GATE + s * 1.0, CZ - .35), (GATE + s * 1.5, CZ - .75), .14, -.22, -.12)
    B.disc('Cartouche - scroll ends', 'stone', GATE + s * 1.6, CZ + .72, .16, .16, -.24, -.12, 12)
    B.disc('Cartouche - scroll ends', 'stone', GATE + s * 1.55, CZ - .78, .16, .16, -.24, -.12, 12)


# ---------------------------------------------------------------- roofs of the ranges between the gables
def range_roof(sec, span, ridge_z, dormers=()):
    x0, x1 = span
    front = ((-.45, EV - .1), (FD / 2, ridge_z)); back = ((FD / 2, ridge_z), (FD + .1, EV - .1))
    B.slab_x(sec + ' - tiled roof, front slope', 'tile', front[0], front[1], .16, x0, x1)
    B.slab_x(sec + ' - tiled roof, back slope', 'tile', back[0], back[1], .16, x0, x1)
    B.box(sec + ' - ridge tiles', 'tile', x0, x1, FD / 2 - .14, FD / 2 + .14, ridge_z - .02, ridge_z + .18)
    B.box(sec + ' - gutter', 'pipe', x0, x1, -.6, -.4, EV - .25, EV - .1)
    slope = (ridge_z - EV) / (FD / 2 + .45)
    for a, b in dormers:
        yf = 1.25; zf = EV - .1 + (yf + .45) * slope
        B.box(sec + ' dormer - cheeks', 'render', a, b, yf, yf + 2.0, zf - .1, zf + 1.0)
        B.box(sec + ' dormer - glass', 'glass', a + .12, b - .12, yf - .05, yf, zf + .05, zf + .85)
        for i in range(4):
            x = a + .12 + (b - a - .24) * i / 3
            B.box(sec + ' dormer - frame', 'frame', x - .04, x + .04, yf - .09, yf - .04, zf + .05, zf + .85)
        B.box(sec + ' dormer - frame', 'frame', a + .12, b - .12, yf - .09, yf - .04, zf + .41, zf + .49)
        B.box(sec + ' dormer - lead roof', 'lead', a - .12, b + .12, yf - .25, yf + 2.1, zf + 1.0, zf + 1.12)


range_roof('Middle range', MID, 6.3, dormers=((-19.6, -17.3), (-15.6, -13.9)))
range_roof('Low range', LOW, 5.9)
# 1916 extension: a low-pitched roof behind its parapet.
B.slab_x('1916 extension - roof', 'roof', (.6, 4.2), (FD, 5.0), .14, EXT[0], X1)
# The chimney between the middle range and the gateway gable (Steve's photo).
B.box('Chimney - stack', 'brick', -10.95, -10.15, 2.6, 3.4, EV, 8.4)
B.box('Chimney - oversailing courses', 'brick', -11.05, -10.05, 2.5, 3.5, 7.9, 8.15)
B.box('Chimney - pots', 'rubbed', -10.75, -10.35, 2.8, 3.2, 8.4, 8.85)
# Rainwater pipes down the front.
for x in (-22.25, -12.2, 5.8):
    B.box('Rainwater pipes', 'pipe', x - .06, x + .06, -.22, -.1, 0, EV - .15)
# The front range's back wall where it meets the taller workshop eaves behind.
B.box('Front range - back wall up to the workshop eaves', 'brick', X0, X1, FD - .1, FD + .1, 0, SHED_EAVE)

# ---------------------------------------------------------------- the workshops: six north-light bays (as v1)
B.box('West return wall', 'brick', X0, X0 + .55, .6, D, 0, SHED_EAVE)
B.box('Rear wall', 'brick', X0, XB, D - .55, D, 0, SHED_EAVE)
B.box('East wall, facing the yard', 'extension', X1 - .55, X1, FD, 24.0, 0, SHED_EAVE)
for y in (11.5, 17.5, 23.5, 29.5, 35.5, 41.5, 47.0):
    B.box('West return - workshop windows', 'glass', X0 - .04, X0 + .05, y - 1.0, y + 1.0, .95, 2.9)
    for yy in (y - 1, y, y + 1): B.box('West return - window frames', 'frame', X0 - .1, X0 - .03, yy - .035, yy + .035, .95, 2.9)
    B.box('West return - stone sills', 'stone_light', X0 - .16, X0 + .03, y - 1.1, y + 1.1, .83, .96)
    B.box('West return - window heads', 'rubbed', X0 - .14, X0 + .03, y - 1.15, y + 1.15, 2.9, 3.1)
for y in (11.0, 15.0, 19.0):
    B.box('Yard wall - workshop windows', 'glass', X1 - .05, X1 + .04, y - 1.0, y + 1.0, .95, 2.9)
    B.box('Yard wall - window heads', 'rubbed', X1 - .03, X1 + .14, y - 1.15, y + 1.15, 2.9, 3.1)
    B.box('Yard wall - stone sills', 'stone_light', X1 - .03, X1 + .16, y - 1.1, y + 1.1, .83, .96)


def north_lights(sec, x0, x1, y0, y1, n, eave, high, ends=()):
    for k in range(n):
        a = y0 + (y1 - y0) * k / n; b = y0 + (y1 - y0) * (k + 1) / n; ridge = b - (b - a) * .26
        B.slab_x('%s bay %d - slate slope' % (sec, k + 1), 'roof', (a, eave), (ridge, high), .12, x0, x1)
        for t in (.25, .5, .75):  # slate courses, so the long slopes don't read as one flat sheet
            yy, zz = a + (ridge - a) * t, eave + (high - eave) * t
            B.slab_x('%s bay %d - slate courses' % (sec, k + 1), 'lead', (yy, zz + .12), (yy + .12, zz + .12 + .12 * (high - eave) / (ridge - a)), .03, x0, x1)
        for xe, m in ends:  # the brick end walls, cut to the sawtooth
            B.prism_x('%s bay %d - end wall' % (sec, k + 1), m, [(a, eave - .05), (ridge, high), (b, eave - .05)], xe - .55 if xe > x0 else xe, xe if xe > x0 else xe + .55)
        B.prism_x('%s bay %d - glazing' % (sec, k + 1), 'roof_glass', [(ridge, high), (b, eave), (b - .05, eave), (ridge - .05, high)], x0, x1)
        for j in range(int((x1 - x0) / 3.2) + 1):
            x = x0 + j * (x1 - x0) / int((x1 - x0) / 3.2)
            B.prism_x('%s bay %d - glazing bars' % (sec, k + 1), 'roof_frame', [(ridge + .02, high + .02), (b + .02, eave + .02), (b - .07, eave + .02), (ridge - .07, high + .02)], x - .04, x + .04)
        B.box('%s bay %d - ridge' % (sec, k + 1), 'lead', x0, x1, ridge - .1, ridge + .05, high - .02, high + .08)
        B.box('%s bay %d - valley gutter' % (sec, k + 1), 'pipe', x0, x1, b - .15, b + .15, eave - .15, eave)
    return [(y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n) for k in range(n)]


north_lights('Workshop', X0, X1, FD, D, 6, SHED_EAVE, SHED_HIGH, ends=((X0, 'brick'), (X1, 'extension')))

# ---------------------------------------------------------------- the 1916 east block: short north-lights to Baring Road
EY0, EH, EE = 24.0, 5.9, 4.3
bays = north_lights('East block', X1, XB, EY0, D, 7, EE, EH)
B.box('East block - wall facing the yard', 'extension', X1, XB, EY0, EY0 + .5, 0, EE)
B.box('East block - Baring Road wall', 'extension', XB - .5, XB, EY0, D, 0, EE)
for a, b in bays:  # the small gable ends on Baring Road, one for each roof
    ridge = b - (b - a) * .26
    B.prism_x('East block - gable ends on Baring Road', 'extension', [(a, EE), (ridge, EH), (b, EE)], XB - .5, XB)
    c = (a + b) / 2
    B.box('East block - Baring Road windows', 'glass', XB, XB + .04, c - .8, c + .8, 1.0, 2.7)
    B.box('East block - Baring Road window heads', 'rubbed', XB - .02, XB + .12, c - .95, c + .95, 2.7, 2.9)
    B.box('East block - Baring Road sills', 'stone_light', XB - .02, XB + .14, c - .9, c + .9, .88, 1.0)
for x in (34.0, 41.0):
    B.box('East block - yard windows', 'glass', x - 1.0, x + 1.0, EY0 - .04, EY0, 1.0, 2.7)
    B.box('East block - yard window heads', 'rubbed', x - 1.15, x + 1.15, EY0 - .12, EY0 + .02, 2.7, 2.9)
B.box('East block - loading door', 'door', 44.6, 47.2, EY0 - .06, EY0, .1, 3.3)
B.box('East block - loading door lintel', 'stone', 44.4, 47.4, EY0 - .14, EY0 + .02, 3.3, 3.5)

# ---------------------------------------------------------------- the open yard at the corner, behind a brick wall
B.box('Yard - wall on Vicarage Road', 'extension', X1, 38.0, 0, .4, 0, 2.1)
B.box('Yard - wall on Vicarage Road', 'extension', 42.5, XB, 0, .4, 0, 2.1)
B.box('Yard - wall on Baring Road', 'extension', XB - .4, XB, 0, EY0, 0, 2.1)
for x0, x1, y0, y1 in ((X1, 38.0, -.05, .45), (42.5, XB, -.05, .45), (XB - .45, XB + .05, 0, EY0)):
    B.box('Yard - wall coping', 'stone', x0, x1, y0, y1, 2.1, 2.22)
for x in (37.6, 42.5):
    B.box('Yard - gate piers', 'extension', x - .45 if x > 40 else x, x if x > 40 else x + .45, -.1, .5, 0, 2.6)
    B.box('Yard - gate pier caps', 'stone', (x - .55 if x > 40 else x - .1), (x + .1 if x > 40 else x + .55), -.15, .55, 2.6, 2.75)

# ---------------------------------------------------------------- v3: brick joints as geometry on every brick face
sys.path.insert(0, str(P.parent))
import lm_build as K
KB = K.Builder()
def jf(a, b, inside): return K.Frame.along(KB, a, b, inside=inside)
def op_covers(ops):
    return [(a - .15, b + .15, lo - .14, hi + (.45 if kind in ('window', 'shop') else .2)) for a, b, lo, hi, kind in ops]
# front ground storey (orange brick), the gateway jambs and arch excluded
F = jf((X0, 0), (EXT[0], 0), 'left')
cov = op_covers([o for k in (GA, MID, LOW, GC) for o in OPEN.get(k, [])])
cov = [(a - X0, b - X0, lo, hi) for a, b, lo, hi in cov] + [(ga - .5 - X0, gb + .5 - X0, 0, BR)]
cov += [(x - .1 - X0, x + .1 - X0, 0, BR) for x in (-22.25, -12.2, 5.8)]
F.joints('Front brick joints', 0, EXT[0] - X0, .25, BR - .06, covers=cov, mortar='mortar')
F = jf((EXT[0], 0), (X1, 0), 'left')
cov = [(a - EXT[0], b - EXT[0], lo, hi) for a, b, lo, hi in op_covers(OPEN[EXT])]
F.joints('1916 front brick joints', 0, X1 - EXT[0], .25, 4.3, covers=cov, mortar='mortar_ext')
# west return (workshop windows) and its north-light gable tops
F = jf((X0, D), (X0, .6), 'left'); L = D - .6
cov = [(D - (y + 1.15), D - (y - 1.15), .83, 3.1) for y in (11.5, 17.5, 23.5, 29.5, 35.5, 41.5, 47.0)]
F.joints('West return brick joints', 0, L, 0, SHED_EAVE, covers=cov, mortar='mortar')
for k in range(6):
    a = FD + (D - FD) * k / 6; b = FD + (D - FD) * (k + 1) / 6; r = b - (b - a) * .26
    tri = [(D - b, SHED_EAVE - .05), (D - a, SHED_EAVE - .05), (D - r, SHED_HIGH)]
    F.joints('West return gable joints', D - b, D - a, SHED_EAVE - .05, SHED_HIGH, conv=tri, mortar='mortar')
# rear wall
F = jf((XB, D), (X0, D), 'left'); F.joints('Rear wall brick joints', 0, XB - X0, 0, SHED_EAVE, mortar='mortar')
# 1916: wall facing the yard, east block walls, Baring Road gable ends, yard walls
F = jf((X1, FD), (X1, 24.0), 'left')
F.joints('Yard wall brick joints', 0, 24.0 - FD, 0, SHED_EAVE, covers=[(y - 1.15 - FD, y + 1.15 - FD, .83, 3.1) for y in (11.0, 15.0, 19.0)], mortar='mortar_ext')
F = jf((X1, EY0), (XB, EY0), 'left')
F.joints('East block yard wall joints', 0, XB - X1, 0, EE, covers=[(x - 1.15 - X1, x + 1.15 - X1, 1.0, 2.9) for x in (34.0, 41.0)] + [(44.4 - X1, 47.4 - X1, 0, 3.5)], mortar='mortar_ext')
F = jf((XB, EY0), (XB, D), 'left')
F.joints('Baring Road wall joints', 0, D - EY0, 0, EE, covers=[((a + b) / 2 - .95 - EY0, (a + b) / 2 + .95 - EY0, .88, 2.9) for a, b in bays], mortar='mortar_ext')
for a, b in bays:
    r = b - (b - a) * .26
    F.joints('Baring Road gable joints', a - EY0, b - EY0, EE, EH, conv=[(a - EY0, EE), (b - EY0, EE), (r - EY0, EH)], mortar='mortar_ext')
for x0, x1 in ((X1, 38.0), (42.5, XB)):
    F = jf((x0, 0), (x1, 0), 'left'); F.joints('Yard wall joints', 0, x1 - x0, 0, 2.1, mortar='mortar_ext')
F = jf((XB, 0), (XB, EY0), 'left'); F.joints('Yard wall joints', 0, EY0, 0, 2.1, mortar='mortar_ext')
# the chimney, all four faces
for a, b, ins in (((-10.95, 2.6), (-10.15, 2.6), 'left'), ((-10.15, 2.6), (-10.15, 3.4), 'left'), ((-10.15, 3.4), (-10.95, 3.4), 'left'), ((-10.95, 3.4), (-10.95, 2.6), 'left')):
    F = jf(a, b, ins); F.joints('Chimney joints', 0, .8, EV + .6, 8.4, covers=[(0, .8, 7.9, 8.15)], mortar='mortar')
for key, (v, f) in KB.parts.items():
    vv, ff = B.parts.setdefault(key, ([], [])); n = len(vv); vv.extend(v); ff.extend(tuple(n + i for i in face) for face in f)

objects = B.finish(root)

# ---------------------------------------------------------------- the lettering, cut from the stone panel
font = bpy.data.fonts.load(str(P / 'assets' / 'LiberationSerif-Bold.ttf'))


def text3d(name, body, cx, z, w, h):
    curve = bpy.data.curves.new(name, 'FONT'); curve.body = body; curve.align_x = 'CENTER'; curve.align_y = 'CENTER'
    curve.font = font; curve.size = 1; curve.extrude = .025
    ob = bpy.data.objects.new(name, curve); bpy.context.collection.objects.link(ob); ob.data.materials.append(M['stone_dark'])
    bpy.context.view_layer.update()
    if ob.dimensions.x and ob.dimensions.y: ob.scale.x = w / ob.dimensions.x; ob.scale.y = h / ob.dimensions.y
    ob.location = (cx, -.23, z); ob.rotation_euler = (math.pi / 2, 0, 0); bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target='MESH'); ob = bpy.context.object; ob.parent = root; objects.append(ob)


text3d('Cartouche - ST JAMES', 'ST JAMES', GATE, CZ + .24, 1.3, .25)
text3d('Cartouche - WORKS', 'WORKS', GATE, CZ, 1.0, .24)
text3d('Cartouche - A.D. 1900', 'A.D. 1900', GATE, CZ - .26, 1.25, .24)

# ---------------------------------------------------------------- export: geometry grouped by material for the web
deps = bpy.context.evaluated_depsgraph_get(); groups = {}
for ob in objects:
    mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(deps), depsgraph=deps)
    dup = bpy.data.objects.new('Export part', mesh); bpy.context.collection.objects.link(dup); dup.matrix_world = ob.matrix_world.copy()
    key = mesh.materials[0].name if mesh.materials and mesh.materials[0] else 'Unassigned'; groups.setdefault(key, []).append(dup)
merged = []
for key, group in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for ob in group: ob.select_set(True)
    bpy.context.view_layer.objects.active = group[0]
    if len(group) > 1: bpy.ops.object.join()
    out = bpy.context.object; out.name = 'Model parts - ' + key; out.parent = root; merged.append(out)
bpy.ops.object.select_all(action='DESELECT'); root.select_set(True)
for ob in merged: ob.select_set(True)
bpy.context.view_layer.objects.active = root
bpy.ops.export_scene.gltf(filepath=str(P / 'huttons-model-v3.glb'), export_format='GLB', use_selection=True,
                          export_animations=False, export_extras=True, export_apply=True)
for ob in merged: bpy.data.objects.remove(ob, do_unlink=True)

# ---------------------------------------------------------------- two review stills (no turntable)
def area(name, loc, power, size, target):
    bpy.ops.object.light_add(type='AREA', location=loc); o = bpy.context.object; o.name = name; o.data.energy = power
    o.data.shape = 'DISK'; o.data.size = size; o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()


bpy.ops.mesh.primitive_plane_add(size=5000, location=(0, 0, -.01)); fl = bpy.context.object
fl.data.materials.append(mat('Studio floor - light warm grey', (.66, .64, .60), .9))
area('Soft key', (-42, -48, 62), 28000, 42, (0, 15, 4))
area('Gentle fill', (48, -20, 42), 12000, 38, (0, 17, 4))
area('Roof rim', (-6, 75, 60), 23000, 40, (0, 22, 5))
bpy.ops.object.camera_add(); cam = bpy.context.object; scene.camera = cam; cam.data.clip_end = 10000
for name, loc, target, lens in (('front', (-12, -46, 7), (-12, 0, 4.2), 50), ('three-quarter', (-62, -52, 40), (6, 22, 2), 40),
                                 ('gateway', (-6.25, -16, 4.2), (-6.25, 0, 4.6), 50)):
    cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = str(P / ('huttons-model-v3-%s.png' % name)); bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(P / 'huttons-model-v3.blend'))
print('ST_JAMES_MODEL_V3_READY', len(objects), 'part groups')
