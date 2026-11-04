"""Print a GLB's bounds in glTF axes (x, z, height), applying node transforms (translation, rotation, scale)."""
import json, struct, sys, math
def qrot(q, v):
    x, y, z, w = q; vx, vy, vz = v
    ix = w*vx + y*vz - z*vy; iy = w*vy + z*vx - x*vz; iz = w*vz + x*vy - y*vx; iw = -x*vx - y*vy - z*vz
    return (ix*w + iw*-x + iy*-z - iz*-y, iy*w + iw*-y + iz*-x - ix*-z, iz*w + iw*-z + ix*-y - iy*-x)
def main(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20+n])
    lo = [1e9]*3; hi = [-1e9]*3
    def walk(i, chain):
        nd = g['nodes'][i]; chain = chain + [nd]
        if 'mesh' in nd:
            for p in g['meshes'][nd['mesh']]['primitives']:
                a = g['accessors'][p['attributes']['POSITION']]
                for cx in (a['min'][0], a['max'][0]):
                    for cy in (a['min'][1], a['max'][1]):
                        for cz in (a['min'][2], a['max'][2]):
                            v = (cx, cy, cz)
                            for t in reversed(chain):
                                s = t.get('scale', [1, 1, 1]); v = (v[0]*s[0], v[1]*s[1], v[2]*s[2])
                                if 'rotation' in t: v = qrot(t['rotation'], v)
                                tr = t.get('translation', [0, 0, 0]); v = (v[0]+tr[0], v[1]+tr[1], v[2]+tr[2])
                            for k in range(3): lo[k] = min(lo[k], v[k]); hi[k] = max(hi[k], v[k])
        for c in nd.get('children', []): walk(c, chain)
    for i in g['scenes'][g.get('scene', 0)]['nodes']: walk(i, [])
    print(json.dumps({'x': [round(lo[0], 2), round(hi[0], 2)], 'z': [round(lo[2], 2), round(hi[2], 2)], 'height': round(hi[1], 2), 'ymin': round(lo[1], 2)}))
main(sys.argv[1])
