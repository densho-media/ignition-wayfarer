"""Hardening study tool: which built parts a candidate volume would touch. Reads the saved vehicle (evaluated instances, rotor at a given
frame), answers queries from a JSON file and writes the answers next to it. A query is a radial box (x0, x1, angle_deg, r0, r1, width_m),
an axis-aligned box (lo, hi), a cylinder shell about the x axis (x0, x1, r0, r1) or 'list' with name patterns (bounds of matching parts).

    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python work/wayfarer-systems-integration/wsi/space_query.py -- q.json [frame ...]
"""
from fnmatch import fnmatch
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--')+1:]
QF = Path(argv[0]); FRAMES = [int(f) for f in argv[1:]] or [1]
Q = json.loads(QF.read_text())
SKIP_KIND = {'scale_reference', 'hull_envelope', 'annotation', 'sweep_proxy', 'body_proxy'}


def records(frame):
    bpy.context.scene.frame_set(frame); out = []
    for it in bpy.context.evaluated_depsgraph_get().object_instances:
        o = it.object
        if o.type != 'MESH' or o.get('kind') in SKIP_KIND or o.name.startswith(('WSI_', 'PROXY', 'SIM_')) or o.hide_render:
            continue
        mw = it.matrix_world.copy(); me = o.to_mesh()
        if me and me.polygons:
            v = [mw @ q.co for q in me.vertices]; f = [tuple(p.vertices) for p in me.polygons]
            out.append(dict(name=o.name, kind=o.get('kind', ''), lo=[min(q[i] for q in v) for i in range(3)], hi=[max(q[i] for q in v) for i in range(3)],
                            v=v, f=f))
        o.to_mesh_clear()
    return out


def box_mesh(q):
    if q['type'] == 'aabb':
        lo, hi = q['lo'], q['hi']
        c = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    elif q['type'] == 'radial':
        a = math.radians(q['angle_deg']); u = (0, math.cos(a), math.sin(a)); t = (0, -math.sin(a), math.cos(a))
        c = [(x, r*u[1]+w*t[1], r*u[2]+w*t[2]) for x in (q['x0'], q['x1']) for r in (q['r0'], q['r1']) for w in (-q['width_m']/2, q['width_m']/2)]
    else:                                                      # cylinder shell, 48 sides, as boxes quads
        n = 48; v = []; f = []
        for i in range(n):
            a = 2*math.pi*i/n
            for x in (q['x0'], q['x1']):
                for r in (q['r0'], q['r1']):
                    v.append((x, r*math.cos(a), r*math.sin(a)))
        idx = lambda i, xi, ri: (i % n)*4+xi*2+ri
        for i in range(n):
            for ri in (0, 1):
                f.append((idx(i, 0, ri), idx(i+1, 0, ri), idx(i+1, 1, ri), idx(i, 1, ri)))
            for xi in (0, 1):
                f.append((idx(i, xi, 0), idx(i+1, xi, 0), idx(i+1, xi, 1), idx(i, xi, 1)))
        return [Vector(p) for p in v], f
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return [Vector(p) for p in c], f


def inside(p, v, f):
    """Ray parity test against a closed box mesh (cheap: boxes only)."""
    lo = [min(q[i] for q in v) for i in range(3)]; hi = [max(q[i] for q in v) for i in range(3)]
    return all(lo[i] <= p[i] <= hi[i] for i in range(3))


answers = {}
for frame in FRAMES:
    R = records(frame); trees = {}
    for key, q in Q.items():
        if q['type'] == 'list':
            answers.setdefault(key, {})[frame] = [dict(name=r['name'], kind=r['kind'], lo=[round(x, 3) for x in r['lo']], hi=[round(x, 3) for x in r['hi']], v0=[round(x, 3) for x in r['v'][len(r['v'])//3]])
                                                   for r in R if any(fnmatch(r['name'], p) for p in q['patterns'])]
            continue
        v, f = box_mesh(q); t = BVHTree.FromPolygons(v, f)
        lo = [min(p[i] for p in v) for i in range(3)]; hi = [max(p[i] for p in v) for i in range(3)]; hits = []
        for r in R:
            if any(r['lo'][i] > hi[i] or r['hi'][i] < lo[i] for i in range(3)):
                continue
            if q.get('ignore') and any(fnmatch(r['name'], p) for p in q['ignore']):
                continue
            rt = trees.get(r['name']+str(id(r))) or trees.setdefault(r['name']+str(id(r)), BVHTree.FromPolygons(r['v'], r['f']))
            if t.overlap(rt) or (q['type'] != 'cyl' and any(inside(p, v, f) for p in r['v'][:64])):
                hits.append(r['name'])
        answers.setdefault(key, {})[frame] = sorted(set(hits))
QF.with_suffix('.out.json').write_text(json.dumps(answers, indent=1))
print('WF_SPACE_QUERY', QF.with_suffix('.out.json'))
