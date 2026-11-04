"""Living Memory factory rebuilds: shared modelling kit (Claude, 1 Nov 2026).

The Church's v3 standard, made reusable:
- Walls have real openings. The wall face stops at each opening, the reveal (the side of the opening) goes back into
  the wall, and the window sits at the back of the reveal, so every window throws a shadow line.
- Brick joints are thin dark strips of geometry in running bond on every brick face (as brick_lines_front in
  build_churchs_v3.py). They stop at openings, piers, bands and other dressings laid over the wall.
- Stone dressings, piers, cornices, sills, lintels and arches are separate pieces.
- Geometry and flat colours only: no photo textures.

A Frame is one flat wall: u runs along the wall, d runs into the building (d < 0 is in front of the wall face), z is
height. Every polygon is given the direction it must face, so walls can run in any direction on the plan.
Use inside Blender: sys.path.insert(0, <this folder>); from lm_build import *
"""
import bpy, math
from mathutils import Vector

M = {}


def reset_scene(samples=24):
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.materials, bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
        for x in list(coll): coll.remove(x)
    s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'; s.eevee.taa_render_samples = samples
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    s.world = bpy.data.worlds.new('Studio ambient'); s.world.use_nodes = True
    bg = s.world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.72, .70, .65, 1); bg.inputs['Strength'].default_value = .34
    return s


def mat(name, c, rough=.75, metal=0):
    m = bpy.data.materials.new(name); m.diffuse_color = (*c, 1); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    return m


def materials(spec):
    """spec: {key: (name, (r,g,b), rough, metal)}. Glass is matt on purpose (the map showed a bright streak on shiny glass)."""
    M.clear()
    for k, v in spec.items(): M[k] = mat(v[0], v[1], *(v[2:] if len(v) > 2 else ()))
    return M


def _newell(pts):
    n = Vector((0, 0, 0))
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        n.x += (a[1] - b[1]) * (a[2] + b[2]); n.y += (a[2] - b[2]) * (a[0] + b[0]); n.z += (a[0] - b[0]) * (a[1] + b[1])
    return n


class Builder:
    def __init__(self): self.parts = {}

    def add(self, sec, m, verts, faces):
        v, f = self.parts.setdefault((sec, m), ([], [])); n = len(v); v.extend(verts)
        f.extend(tuple(n + i for i in face) for face in faces)

    def poly(self, sec, m, pts, normal):
        """One flat polygon, wound so that it faces `normal` (a world direction)."""
        if len(pts) < 3: return
        nn = _newell(pts)
        if nn.length < 1e-9: return
        if nn.dot(Vector(normal)) < 0: pts = list(reversed(pts))
        self.add(sec, m, [tuple(p) for p in pts], [tuple(range(len(pts)))])

    def slab(self, sec, m, top, thick=.12, up=(0, 0, 1)):
        """A roof plane: planar polygon `top` (world points) given thickness straight down."""
        bot = [(x, y, z - thick) for x, y, z in top]; nn = _newell(top)
        if nn.dot(Vector(up)) < 0: top, bot = list(reversed(top)), list(reversed(bot))
        self.poly(sec, m, top, _newell(top)); self.poly(sec, m, list(reversed(bot)), -_newell(top))
        n = len(top); c = Vector((sum(p[0] for p in top) / n, sum(p[1] for p in top) / n, 0))
        for i in range(n):
            a, b = top[i], top[(i + 1) % n]; side = [a, b, bot[(i + 1) % n], bot[i]]
            mid = Vector(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0))
            self.poly(sec, m, side, mid - c)

    def beam(self, sec, m, a, b, w=.22, h=.12, lift=.05):
        """A straight box along any 3D line (hips, ridges, rails), raised `lift` so it sits on the roof."""
        a, b = Vector(a), Vector(b); t = (b - a).normalized()
        side = t.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
        up = side.cross(t).normalized(); a, b = a + up * lift, b + up * lift
        c = [p + side * sx * w / 2 + up * sz * h / 2 for p in (a, b) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        mid = (a + b) / 2
        for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            pts = [c[i] for i in f]; ctr = sum(pts, Vector()) / 4
            self.poly(sec, m, pts, ctr - mid if f not in ((0, 1, 2, 3), (4, 5, 6, 7)) else (-t if f[0] == 0 else t))

    def finish(self, parent, bevel=(), bevel_width=.015):
        objs = []
        for (sec, m), (v, f) in self.parts.items():
            me = bpy.data.meshes.new(sec + ' mesh'); me.from_pydata(v, [], f); me.materials.append(M[m]); me.update()
            ob = bpy.data.objects.new(sec, me); bpy.context.collection.objects.link(ob); ob.parent = parent
            if m in bevel and 'face' not in sec.lower() and 'joint' not in sec.lower():
                mod = ob.modifiers.new('Crisp eased edges', 'BEVEL'); mod.width = bevel_width; mod.segments = 1; mod.limit_method = 'ANGLE'
            objs.append(ob)
        return objs


class Opening:
    """A wall opening: rectangle u0..u1 by z0..z1 (z1 = springing) with a flat, segmental or round head."""
    def __init__(self, u0, u1, z0, z1, head='flat', rise=0.0):
        self.u0, self.u1, self.z0, self.z1, self.head = u0, u1, z0, z1, head
        self.rise = (u1 - u0) / 2 if head == 'round' else (rise if head == 'seg' else 0.0)
        self.top = z1 + self.rise; self.c = (u0 + u1) / 2
        if self.rise > 0:
            h = (u1 - u0) / 2; self.r = (h * h + self.rise * self.rise) / (2 * self.rise); self.zc = self.top - self.r

    def head_z(self, u):
        if self.rise <= 0: return self.z1
        return self.zc + math.sqrt(max(0.0, self.r * self.r - (u - self.c) ** 2))

    def curve(self, n=14):
        return [(self.u0 + (self.u1 - self.u0) * i / n, self.head_z(self.u0 + (self.u1 - self.u0) * i / n)) for i in range(n + 1)]

    def outline(self, n=14):
        if self.rise <= 0: return [(self.u0, self.z0), (self.u1, self.z0), (self.u1, self.z1), (self.u0, self.z1)]
        return [(self.u0, self.z0), (self.u1, self.z0)] + list(reversed(self.curve(n)))


def _clip(poly, lo_u=None, hi_u=None, conv=None):
    """Sutherland-Hodgman: clip a polygon (u,z) by a convex polygon `conv` (counter-clockwise)."""
    out = poly
    for i in range(len(conv)):
        a, b = conv[i], conv[(i + 1) % len(conv)]
        inside = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9
        src, out = out, []
        if not src: break
        for j in range(len(src)):
            p, q = src[j], src[(j + 1) % len(src)]
            ip, iq = inside(p), inside(q)
            if ip: out.append(p)
            if ip != iq:
                dx, dz = q[0] - p[0], q[1] - p[1]; ex, ez = b[0] - a[0], b[1] - a[1]
                den = ex * dz - ez * dx
                if abs(den) > 1e-12:
                    t = (ez * (p[0] - a[0]) - ex * (p[1] - a[1])) / den
                    out.append((p[0] + t * dx, p[1] + t * dz))
    return out


def _ccw(poly):
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    return poly if a > 0 else list(reversed(poly))


def _subtract(lo, hi, cuts):
    ivs = [(lo, hi)]
    for a, b in cuts:
        nxt = []
        for x, y in ivs:
            if b <= x or a >= y: nxt.append((x, y)); continue
            if a > x: nxt.append((x, a))
            if b < y: nxt.append((b, y))
        ivs = nxt
    return [(x, y) for x, y in ivs if y - x > 1e-4]


class Frame:
    def __init__(self, B, p0, t, inward):
        tl = math.hypot(*t); il = math.hypot(*inward)
        self.B, self.p0, self.t, self.i = B, p0, (t[0] / tl, t[1] / tl), (inward[0] / il, inward[1] / il)

    @staticmethod
    def along(B, a, b, inside='left'):
        """Wall running from plan point a to b; the building is on the given side."""
        t = (b[0] - a[0], b[1] - a[1]); inward = (-t[1], t[0]) if inside == 'left' else (t[1], -t[0])
        f = Frame(B, a, t, inward); f.length = math.hypot(*t); return f

    def P(self, u, d, z): return (self.p0[0] + u * self.t[0] + d * self.i[0], self.p0[1] + u * self.t[1] + d * self.i[1], z)
    def V(self, du, dd, dz): return (du * self.t[0] + dd * self.i[0], du * self.t[1] + dd * self.i[1], dz)

    def poly(self, sec, m, pts, n): self.B.poly(sec, m, [self.P(*p) for p in pts], self.V(*n))

    def quad_face(self, sec, m, u0, u1, z0, z1, d=0.0):
        """A flat rectangle in the wall plane facing out of the building."""
        self.poly(sec, m, [(u0, d, z0), (u1, d, z0), (u1, d, z1), (u0, d, z1)], (0, -1, 0))

    def box(self, sec, m, u0, u1, d0, d1, z0, z1):
        if min(u1 - u0, d1 - d0, z1 - z0) <= 0: return
        c = lambda u, d, z: (u, d, z)
        self.poly(sec, m, [c(u0, d0, z0), c(u1, d0, z0), c(u1, d0, z1), c(u0, d0, z1)], (0, -1, 0))
        self.poly(sec, m, [c(u0, d1, z0), c(u1, d1, z0), c(u1, d1, z1), c(u0, d1, z1)], (0, 1, 0))
        self.poly(sec, m, [c(u0, d0, z0), c(u0, d1, z0), c(u0, d1, z1), c(u0, d0, z1)], (-1, 0, 0))
        self.poly(sec, m, [c(u1, d0, z0), c(u1, d1, z0), c(u1, d1, z1), c(u1, d0, z1)], (1, 0, 0))
        self.poly(sec, m, [c(u0, d0, z0), c(u1, d0, z0), c(u1, d1, z0), c(u0, d1, z0)], (0, 0, -1))
        self.poly(sec, m, [c(u0, d0, z1), c(u1, d0, z1), c(u1, d1, z1), c(u0, d1, z1)], (0, 0, 1))

    def prism(self, sec, m, pz, d0, d1):
        """Polygon pz (u,z points) given depth d0..d1."""
        pz = _ccw(list(pz)); n = len(pz)
        self.poly(sec, m, [(u, d0, z) for u, z in pz], (0, -1, 0))
        self.poly(sec, m, [(u, d1, z) for u, z in pz], (0, 1, 0))
        for k in range(n):
            a, b = pz[k], pz[(k + 1) % n]; du, dz = b[0] - a[0], b[1] - a[1]
            if abs(du) + abs(dz) < 1e-9: continue
            self.poly(sec, m, [(a[0], d0, a[1]), (b[0], d0, b[1]), (b[0], d1, b[1]), (a[0], d1, a[1])], (dz, 0, -du))

    def bar(self, sec, m, a, b, w, d0, d1):
        dx, dz = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dz)
        if l < 1e-9: return
        nx, nz = -dz * w / (2 * l), dx * w / (2 * l)
        self.prism(sec, m, [(a[0] + nx, a[1] + nz), (a[0] - nx, a[1] - nz), (b[0] - nx, b[1] - nz), (b[0] + nx, b[1] + nz)], d0, d1)

    def ring(self, sec, m, c, z, ri, ro, d0, d1, start=0, end=2 * math.pi, n=24):
        for j in range(n):
            a = start + (end - start) * j / n; b = start + (end - start) * (j + 1) / n
            self.prism(sec, m, [(c + ri * math.cos(a), z + ri * math.sin(a)), (c + ro * math.cos(a), z + ro * math.sin(a)),
                                (c + ro * math.cos(b), z + ro * math.sin(b)), (c + ri * math.cos(b), z + ri * math.sin(b))], d0, d1)

    # ---- walls -------------------------------------------------------------------------------------------------
    def wall(self, sec, m, u0, u1, z0, z1, openings=(), outline=None, reveal=.22, jamb=None, joints=True, covers=(),
             mortar='mortar', pitch=.08, step=.38):
        """Wall face with real openings and reveals, plus brick joints. outline: convex (u,z) polygon (a gable) that
        replaces the rectangle u0..u1 by z0..z1. covers: (u0,u1,z0,z1) rectangles laid over the wall (no joints)."""
        conv = _ccw(list(outline)) if outline else None
        ops = list(openings)
        us = {u0, u1}; zs = {z0, z1}
        for o in ops: us |= {o.u0, o.u1}; zs |= {o.z0, o.top}
        if conv:
            for u, z in conv: us.add(u); zs.add(z)
        us = sorted(u for u in us if u0 - 1e-6 <= u <= u1 + 1e-6); zs = sorted(z for z in zs if z0 - 1e-6 <= z <= z1 + 1e-6)
        for j in range(len(zs) - 1):
            za, zb = zs[j], zs[j + 1]
            if zb - za < 1e-6: continue
            run = None
            for k in range(len(us) - 1):
                ua, ub = us[k], us[k + 1]
                if ub - ua < 1e-6: continue
                cu, cz = (ua + ub) / 2, (za + zb) / 2
                hole = any(o.u0 < cu < o.u1 and o.z0 < cz < o.top for o in ops)
                cell = None if hole else [(ua, za), (ub, za), (ub, zb), (ua, zb)]
                if cell and conv:
                    clipped = _clip(cell, conv=conv)
                    full = len(clipped) == 4 and all(min(abs(p[0] - q[0]) + abs(p[1] - q[1]) for q in cell) < 1e-6 for p in clipped)
                    if not full:
                        if run: self.quad_face(sec, m, run[0], run[1], za, zb); run = None
                        if len(clipped) >= 3: self.poly(sec, m, [(u, 0, z) for u, z in clipped], (0, -1, 0))
                        continue
                if cell:
                    run = (run[0], ub) if run else (ua, ub)
                else:
                    if run: self.quad_face(sec, m, run[0], run[1], za, zb); run = None
            if run: self.quad_face(sec, m, run[0], run[1], za, zb)
        for o in ops:
            R = o.jamb if hasattr(o, 'jamb') else reveal
            if o.rise > 0:  # brick spandrels between the arch and the top of the opening's box
                cv = o.curve()
                for (ua, za), (ub, zb) in zip(cv, cv[1:]):
                    if o.top - max(za, zb) > 1e-5 or o.top - min(za, zb) > 1e-5:
                        self.poly(sec, m, [(ua, 0, za), (ub, 0, zb), (ub, 0, o.top), (ua, 0, o.top)], (0, -1, 0))
                    self.poly(sec + ' reveal', m, [(ua, 0, za), (ub, 0, zb), (ub, R, zb), (ua, R, za)], (zb - za, 0, -(ub - ua)))
            else:
                self.poly(sec + ' reveal', m, [(o.u0, 0, o.z1), (o.u1, 0, o.z1), (o.u1, R, o.z1), (o.u0, R, o.z1)], (0, 0, -1))
            self.poly(sec + ' reveal', m, [(o.u0, 0, o.z0), (o.u0, R, o.z0), (o.u0, R, o.z1), (o.u0, 0, o.z1)], (1, 0, 0))
            self.poly(sec + ' reveal', m, [(o.u1, 0, o.z0), (o.u1, R, o.z0), (o.u1, R, o.z1), (o.u1, 0, o.z1)], (-1, 0, 0))
            self.poly(sec + ' reveal', m, [(o.u0, 0, o.z0), (o.u1, 0, o.z0), (o.u1, R, o.z0), (o.u0, R, o.z0)], (0, 0, 1))
        if joints:
            cov = list(covers) + [(o.u0, o.u1, o.z0, o.top) for o in ops]
            self.joints(sec + ' brick joints', u0, u1, z0, z1, conv, cov, mortar=mortar, pitch=pitch, step=step)

    def joints(self, sec, u0, u1, z0, z1, conv=None, covers=(), d=-.006, pitch=.08, step=.38, w=.02, mortar='mortar', phase=0.0):
        """Running-bond brick joints as geometry (courses every `pitch`, vertical joints every `step`, half-bond stagger)."""
        if conv: conv = _ccw(list(conv))

        def extent(za, zb):
            if not conv: return u0, u1
            lo, hi = -1e9, 1e9
            for z in (za, zb):
                xs = []
                for k in range(len(conv)):
                    a, b = conv[k], conv[(k + 1) % len(conv)]
                    if (a[1] - z) * (b[1] - z) <= 0 and abs(b[1] - a[1]) > 1e-9:
                        xs.append(a[0] + (z - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
                    elif abs(a[1] - z) < 1e-9: xs.append(a[0])
                if len(xs) < 2: return None
                lo, hi = max(lo, min(xs)), min(hi, max(xs))
            return (max(lo, u0), min(hi, u1)) if hi > lo else None

        def free(za, zb):
            e = extent(za, zb)
            if not e: return []
            return _subtract(e[0], e[1], [(a, b) for a, b, c, dd in covers if c < zb - 1e-6 and dd > za + 1e-6])

        k = 0; z = z0 + (pitch - w if phase else 0)
        while z + w <= z1 + 1e-6:
            for a, b in free(z, z + w): self.poly(sec, mortar, [(a, d, z), (b, d, z), (b, d, z + w), (a, d, z + w)], (0, -1, 0))
            zb0, zb1 = z + w, min(z + pitch, z1)
            if zb1 - zb0 > .01 and step:   # step=0: courses only (back and yard walls, to keep the web file light)
                off = u0 + (step / 2 if k % 2 else 0) + .04
                for a, b in free(zb0, zb1):
                    n0 = max(0, math.ceil((a - off) / step)); u = off + n0 * step
                    while u + w <= b:
                        self.poly(sec, mortar, [(u, d, zb0), (u + w, d, zb0), (u + w, d, zb1), (u, d, zb1)], (0, -1, 0)); u += step
            z += pitch; k += 1

    def pier(self, sec, m, u0, u1, z0, z1, proj=.12, joints=True, covers=(), mortar='mortar'):
        """A projecting brick pier with joints on its face and sides."""
        self.box(sec, m, u0, u1, -proj, 0.0, z0, z1)
        if joints:
            self.joints(sec + ' joints', u0, u1, z0, z1, covers=covers, d=-proj - .006, mortar=mortar)

    # ---- windows and doors -----------------------------------------------------------------------------------
    def window(self, sec, o, R=.22, cols=3, rows=4, fw=.06, bw=.035, frame='frame', glass='glass', sill='stone',
               sill_proj=.07, sill_h=.12, arch_rows=None, mullion_every=None):
        """Glass at the back of the reveal, an outer frame and glazing bars (cols x rows panes below the springing)."""
        g0, g1 = R - .07, R - .045; f0, f1 = R - .12, R - .05
        self.prism(sec + ' glass', glass, o.outline(), g0, g1)
        w = o.u1 - o.u0
        for u in (o.u0 + fw / 2, o.u1 - fw / 2):
            self.box(sec + ' frame', frame, u - fw / 2, u + fw / 2, f0, f1, o.z0, o.head_z(u))
        self.box(sec + ' frame', frame, o.u0, o.u1, f0, f1, o.z0, o.z0 + fw)
        if o.rise > 0:
            cv = o.curve()
            for a, b in zip(cv, cv[1:]): self.bar(sec + ' frame', frame, (a[0], a[1] - fw / 2), (b[0], b[1] - fw / 2), fw, f0, f1)
            self.box(sec + ' frame', frame, o.u0, o.u1, f0, f1, o.z1 - fw / 2, o.z1 + fw / 2)
        else:
            self.box(sec + ' frame', frame, o.u0, o.u1, f0, f1, o.z1 - fw, o.z1)
        for i in range(1, cols):
            u = o.u0 + w * i / cols; heavy = mullion_every and i % mullion_every == 0
            bwi = fw if heavy else bw
            self.box(sec + ' glazing bars', frame, u - bwi / 2, u + bwi / 2, f0 + .01, f1 - .005, o.z0, o.head_z(u) - .02)
        h = o.z1 - o.z0
        for j in range(1, rows):
            z = o.z0 + h * j / rows
            self.box(sec + ' glazing bars', frame, o.u0, o.u1, f0 + .01, f1 - .005, z - bw / 2, z + bw / 2)
        if o.rise > .25 and arch_rows:
            for j in range(1, arch_rows):
                z = o.z1 + o.rise * j / arch_rows; half = math.sqrt(max(0, o.r ** 2 - (z - o.zc) ** 2))
                self.box(sec + ' glazing bars', frame, max(o.u0, o.c - half), min(o.u1, o.c + half), f0 + .01, f1 - .005, z - bw / 2, z + bw / 2)
        if sill:
            self.box(sec + ' sill', sill, o.u0 - .07, o.u1 + .07, -sill_proj, R * .5, o.z0 - sill_h, o.z0)

    def door(self, sec, o, R=.18, m='door', panels=True, fan_rows=0, frame='frame', glass='glass'):
        """A boarded or panelled door at the back of the reveal; an optional glazed fanlight above z1-fan."""
        self.prism(sec + ' leaf', m, o.outline(), R - .08, R - .04)
        if panels:
            w = o.u1 - o.u0
            for i in range(1, 3 if w < 1.6 else 4):
                u = o.u0 + w * i / (3 if w < 1.6 else 4)
                self.box(sec + ' boards', m, u - .015, u + .015, R - .1, R - .08, o.z0 + .1, o.z1 - .05)

    def arch_ring(self, sec, m, o, depth=.23, proj=.025, back=.02, joint_mat='mortar', n=None):
        """Brick (or stone) arch over an opening, with radial joints; flat heads get a gauged lintel."""
        if o.rise <= 0:
            self.box(sec, m, o.u0 - .11, o.u1 + .11, -proj, back, o.z1, o.z1 + depth)
            k = max(4, int((o.u1 - o.u0 + .22) / .075))
            for i in range(1, k):
                u = o.u0 - .11 + (o.u1 - o.u0 + .22) * i / k
                self.box(sec + ' joints', joint_mat, u - .008, u + .008, -proj - .006, -proj, o.z1, o.z1 + depth)
            return
        cv = o.curve(n or 16)
        outer = []
        for u, z in cv:
            nx, nz = u - o.c, z - o.zc; l = math.hypot(nx, nz); outer.append((u + nx / l * depth, z + nz / l * depth))
        pts = cv + list(reversed(outer))
        # build as strips so the concave outline is not needed
        for k in range(len(cv) - 1):
            self.prism(sec, m, [cv[k], cv[k + 1], outer[k + 1], outer[k]], -proj, back)
        arc = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(cv, cv[1:]))
        nj = max(5, int(arc / .085))
        for j in range(1, nj):
            t = j / nj; idx = t * (len(cv) - 1); i0 = min(int(idx), len(cv) - 2); f = idx - i0
            a = (cv[i0][0] + (cv[i0 + 1][0] - cv[i0][0]) * f, cv[i0][1] + (cv[i0 + 1][1] - cv[i0][1]) * f)
            b = (outer[i0][0] + (outer[i0 + 1][0] - outer[i0][0]) * f, outer[i0][1] + (outer[i0 + 1][1] - outer[i0][1]) * f)
            self.bar(sec + ' joints', joint_mat, a, b, .016, -proj - .006, -proj)


# ---- roofs (world coordinates) -------------------------------------------------------------------------------------
def gable_roof(B, F, sec, u0, u1, d0, d1, z, rise, over=.35, end_over=.25, m='roof', thick=.14, ridge_m='ridge',
               hip=(False, False)):
    """Pitched roof over the rectangle u0..u1 by d0..d1 of frame F (ridge along u). Eaves drop below z by the
    overhang's share of the pitch so the roof meets the wall top. hip=(start, end) gives hipped ends."""
    dm = (d0 + d1) / 2; half = (d1 - d0) / 2; slope = rise / half
    ze = z - over * slope; ua, ub = u0 - end_over, u1 + end_over
    ra = u0 + (half if hip[0] else 0) - (0 if hip[0] else end_over); rb = u1 - (half if hip[1] else 0) + (0 if hip[1] else end_over)
    if hip[0]: ua = u0 - over
    if hip[1]: ub = u1 + over
    P = F.P; zr = z + rise
    B.slab(sec, m, [P(ua, d0 - over, ze), P(ub, d0 - over, ze), P(rb, dm, zr), P(ra, dm, zr)], thick)
    B.slab(sec, m, [P(ub, d1 + over, ze), P(ua, d1 + over, ze), P(ra, dm, zr), P(rb, dm, zr)], thick)
    if hip[0]: B.slab(sec, m, [P(ua, d1 + over, ze), P(ua, d0 - over, ze), P(ra, dm, zr)], thick)
    if hip[1]: B.slab(sec, m, [P(ub, d0 - over, ze), P(ub, d1 + over, ze), P(rb, dm, zr)], thick)
    F.box(sec + ' ridge', ridge_m, ra, rb, dm - .13, dm + .13, zr - .02, zr + .12) if ridge_m else None
    return zr


def studio(center, floor_size=900, key=(-40, -60, 70), fill=(80, -20, 50), rim=(40, 90, 70), power=1.0):
    bpy.ops.mesh.primitive_plane_add(size=floor_size, location=(center[0], center[1], -.02)); fl = bpy.context.object
    fl.name = 'Studio floor'; fl.data.materials.append(mat('Studio floor - light warm grey', (.66, .64, .60), .9))

    def area(name, loc, p, size):
        bpy.ops.object.light_add(type='AREA', location=loc); o = bpy.context.object; o.name = name; o.data.energy = p * power
        o.data.shape = 'DISK'; o.data.size = size; o.rotation_euler = (Vector(center) - o.location).to_track_quat('-Z', 'Y').to_euler()
    area('Soft key', key, 38000, 50); area('Gentle fill', fill, 16000, 45); area('Roof rim', rim, 26000, 50)
    bpy.ops.object.camera_add(); cam = bpy.context.object; bpy.context.scene.camera = cam; cam.data.clip_end = 5000
    return cam


def shot(cam, loc, target, lens, path, res=(1600, 900), shift=(0, 0)):
    s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    cam.location = loc; cam.data.lens = lens; cam.data.shift_x, cam.data.shift_y = shift
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = str(path); bpy.ops.render.render(write_still=True)


def export_glb(objects, root, path):
    """Material-grouped GLB (few draw calls on the map); the .blend keeps every named part."""
    deps = bpy.context.evaluated_depsgraph_get(); groups = {}
    for ob in objects:
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(deps), depsgraph=deps); dup = bpy.data.objects.new('Export part', me)
        bpy.context.collection.objects.link(dup); dup.matrix_world = ob.matrix_world.copy()
        key = me.materials[0].name if me.materials and me.materials[0] else 'Unassigned'; groups.setdefault(key, []).append(dup)
    merged = []
    for key, group in groups.items():
        bpy.ops.object.select_all(action='DESELECT')
        for ob in group: ob.select_set(True)
        bpy.context.view_layer.objects.active = group[0]
        if len(group) > 1: bpy.ops.object.join()
        obj = bpy.context.object; obj.name = 'Model parts - ' + key; obj.parent = root; merged.append(obj)
    bpy.ops.object.select_all(action='DESELECT'); root.select_set(True)
    for ob in merged: ob.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_animations=False,
                              export_extras=True, export_apply=True)
    tris = sum(len(o.data.polygons) for o in merged)
    for ob in merged: bpy.data.objects.remove(ob, do_unlink=True)
    return tris
