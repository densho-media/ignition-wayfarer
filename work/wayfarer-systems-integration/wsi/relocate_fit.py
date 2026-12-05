"""Hardening study tool (WSI-P26): where can a stationary part go? For each named part, slide it along x (candidate offsets) and report the
offsets where its evaluated mesh, grown by a margin, touches no other built part (rotor frames 1 and 91, so a rotating neighbour is seen at
two poses; the hub sweep bands are excluded separately by x). Parts named together move together and are ignored as obstacles of each other.

    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python work/wayfarer-systems-integration/wsi/relocate_fit.py -- q.json
q.json: {"groups": {"<label>": {"parts": [...], "dx": [start, stop, step], "dy": 0, "dz": 0, "margin": 0.1, "forbid_x": [[67.6, 79.6]]}}}
"""
import json
import sys
from fnmatch import fnmatch
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

QF = Path(sys.argv[sys.argv.index('--')+1]); Q = json.loads(QF.read_text())
SKIP = {'scale_reference', 'hull_envelope', 'annotation', 'sweep_proxy', 'body_proxy'}


def records(frame):
    bpy.context.scene.frame_set(frame); out = []
    for it in bpy.context.evaluated_depsgraph_get().object_instances:
        o = it.object
        if o.type != 'MESH' or o.get('kind') in SKIP or o.name.startswith(('WSI_', 'PROXY', 'SIM_')) or o.hide_render:
            continue
        mw = it.matrix_world.copy(); me = o.to_mesh()
        if me and me.polygons:
            v = [mw @ q.co for q in me.vertices]; f = [tuple(p.vertices) for p in me.polygons]
            out.append(dict(name=o.name, lo=[min(q[i] for q in v) for i in range(3)], hi=[max(q[i] for q in v) for i in range(3)], v=v, f=f))
        o.to_mesh_clear()
    return out


R = {fr: records(fr) for fr in (1, 91)}
res = {}
for label, g in Q['groups'].items():
    pats = g['parts']; m = g.get('margin', 0.1); mine = [r for r in R[1] if any(fnmatch(r['name'], p) for p in pats)]
    if not mine:
        res[label] = dict(error='no parts'); continue
    lo = [min(r['lo'][i] for r in mine) for i in range(3)]; hi = [max(r['hi'][i] for r in mine) for i in range(3)]
    trees = {}
    a, b, st = g['dx']; dx = a; rows = []
    while (dx <= b+1e-9) if st > 0 else (dx >= b-1e-9):
        sh = Vector((dx, g.get('dy', 0.0), g.get('dz', 0.0)))
        nlo = [lo[i]+sh[i]-m for i in range(3)]; nhi = [hi[i]+sh[i]+m for i in range(3)]
        bad = any(not (nhi[0] < f0 or nlo[0] > f1) for f0, f1 in g.get('forbid_x', []))
        hits = set()
        if not bad:
            for fr in (1, 91):
                for r in R[fr]:
                    if any(fnmatch(r['name'], p) for p in pats) or any(fnmatch(r['name'], p) for p in g.get('ignore', [])):
                        continue
                    if any(r['lo'][i] > nhi[i] or r['hi'][i] < nlo[i] for i in range(3)):
                        continue
                    key = (fr, r['name'])
                    t = trees.get(key) or trees.setdefault(key, BVHTree.FromPolygons(r['v'], r['f']))
                    for p in mine:
                        # grown box of each own part as the probe (conservative)
                        plo = [p['lo'][i]+sh[i]-m for i in range(3)]; phi = [p['hi'][i]+sh[i]+m for i in range(3)]
                        if any(r['lo'][i] > phi[i] or r['hi'][i] < plo[i] for i in range(3)):
                            continue
                        c = [(plo[0], plo[1], plo[2]), (phi[0], plo[1], plo[2]), (phi[0], phi[1], plo[2]), (plo[0], phi[1], plo[2]),
                             (plo[0], plo[1], phi[2]), (phi[0], plo[1], phi[2]), (phi[0], phi[1], phi[2]), (plo[0], phi[1], phi[2])]
                        bt = BVHTree.FromPolygons([Vector(q) for q in c], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
                        inside = any(all(plo[i] <= q[i] <= phi[i] for i in range(3)) for q in r['v'][::max(1, len(r['v'])//200)])
                        if bt.overlap(t) or inside:
                            hits.add(r['name']); break
        rows.append(dict(dx=round(dx, 3), forbidden=bad, hits=sorted(hits)))
        dx += st
    res[label] = dict(bounds=[lo, hi], parts=[r['name'] for r in mine], free=[r['dx'] for r in rows if not r['forbidden'] and not r['hits']], rows=rows)
QF.with_suffix('.out.json').write_text(json.dumps(res, indent=1))
print('WF_RELOCATE_FIT', QF.with_suffix('.out.json'))
