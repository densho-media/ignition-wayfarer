"""Hardening study tool: free placements for a box of a given size around the spine. Grid of candidate centres (x, azimuth, radius), the box
oriented radially (its +r face outward), grown by a margin, tested against every built part at rotor frames 1 and 91 (BVH overlap plus a
vertex-inside test). Writes the free centres.

    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python work/wayfarer-systems-integration/wsi/free_boxes.py -- q.json
q.json: {"size": [dx, dt, dr], "x": [x0, x1, step], "az": [a0, a1, step], "r": [r0, r1, step], "margin": 0.1, "ignore": [patterns]}
"""
import json, math, sys
from fnmatch import fnmatch
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
QF = Path(sys.argv[sys.argv.index('--')+1]); Q = json.loads(QF.read_text())
SKIP = {'scale_reference', 'hull_envelope', 'annotation', 'sweep_proxy', 'body_proxy'}
def rec(fr):
    bpy.context.scene.frame_set(fr); out = []
    for it in bpy.context.evaluated_depsgraph_get().object_instances:
        o = it.object
        if o.type != 'MESH' or o.get('kind') in SKIP or o.name.startswith(('WSI_', 'PROXY', 'SIM_')) or o.hide_render or any(fnmatch(o.name, p) for p in Q.get('ignore', [])):
            continue
        mw = it.matrix_world.copy(); me = o.to_mesh()
        if me and me.polygons:
            v = [mw @ q.co for q in me.vertices]
            lo = [min(q[i] for q in v) for i in range(3)]; hi = [max(q[i] for q in v) for i in range(3)]
            if hi[0] >= Q['x'][0]-3 and lo[0] <= Q['x'][1]+3:
                out.append((o.name, lo, hi, BVHTree.FromPolygons(v, [tuple(p.vertices) for p in me.polygons]), v[::max(1, len(v)//300)]))
        o.to_mesh_clear()
    return out
R = rec(1)+rec(91)
L, T, D = Q['size']; m = Q.get('margin', 0.1); free = []
def frange(a, b, s):
    while a <= b+1e-9:
        yield a; a += s
F = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
for x in frange(*Q['x']):
    for az in frange(*Q['az']):
        a = math.radians(az); u = Vector((0, math.cos(a), math.sin(a))); t = Vector((0, -math.sin(a), math.cos(a)))
        for r in frange(*Q['r']):
            c = [Vector((x+sx*(L/2+m), 0, 0))+u*(r+sr*(D/2+m))+t*(st*(T/2+m)) for sx in (-1, 1) for st in (-1, 1) for sr in (-1, 1)]
            c = [c[0], c[4], c[6], c[2], c[1], c[5], c[7], c[3]]
            lo = [min(q[i] for q in c) for i in range(3)]; hi = [max(q[i] for q in c) for i in range(3)]
            bt = BVHTree.FromPolygons(c, F); hit = None
            for name, plo, phi, tr, vs in R:
                if any(plo[i] > hi[i] or phi[i] < lo[i] for i in range(3)):
                    continue
                if bt.overlap(tr):
                    hit = name; break
                # inside test in the box frame
                if any(abs(q[0]-x) <= L/2+m and abs((q-Vector((x, 0, 0))).dot(t)) <= T/2+m and abs((q-Vector((x, 0, 0))).dot(u)-r) <= D/2+m for q in vs):
                    hit = name; break
            if not hit:
                free.append([round(x, 2), round(az, 1), round(r, 2)])
QF.with_suffix('.out.json').write_text(json.dumps(dict(query=Q, free=free), indent=0))
print('WF_FREE_BOXES', len(free), QF.with_suffix('.out.json'))
