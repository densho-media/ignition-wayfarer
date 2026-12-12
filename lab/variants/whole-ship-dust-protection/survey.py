"""DUST-5 (issue #66): what the dust meets first engine first. Ray-cast map of the stern disc on the built ship. Variant, not canon.

    /snap/bin/blender -b --factory-startup --python lab/variants/whole-ship-dust-protection/survey.py   (~1 min, results/stern_map.json)

Rays run along +X (engine first the grains move forward in the body frame) from behind the envelope through a square grid over the r 45 m
disc. Each ray records the first built mesh it meets and where. The #57 Crown thrust girder (candidate, results/hcb.json design C at the
released station) is added as tubes, and the production members it replaces are skipped, so the map is that of the #57 stern.
Display effects (plume glow, field zones) are not geometry and are skipped. The grid cell is GRID m square.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GRID = 0.4
R_OUT = 45.0
X0 = -260.0
HCB = json.loads((ROOT / 'lab/variants/habitat-crown-bracing/results/hcb.json').read_text())
C0 = next(r for r in HCB['crown'] if r['design'] == 'C' and r['dx'] == 0.0)

bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'assets/wayfarer/WF_WAYFARER_001.blend'))
dg = bpy.context.evaluated_depsgraph_get()


def skip(name):
    return ('_FX_' in name or name.startswith(('Field_Zone', 'FX_', 'HUMAN_', 'CAM_')) or 'Plume' in name or 'Glow' in name)


trees = []
for inst in dg.object_instances:
    o = inst.object
    if o.type != 'MESH':
        continue
    src = inst.instance_object if inst.is_instance else o
    name = (src.original if src else o.original).name
    oname = o.original.name
    if skip(name) or skip(oname) or o.original.hide_render:
        continue
    me = o.to_mesh(); M = inst.matrix_world.copy()
    vs = [M @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]
    o.to_mesh_clear()
    if not vs or not fs:
        continue
    ys = [v.y for v in vs]; zs = [v.z for v in vs]
    if min(math.hypot(v.y, v.z) for v in vs) > R_OUT + 1:
        continue
    trees.append((oname, BVHTree.FromPolygons(vs, fs), min(v.x for v in vs), max(v.x for v in vs)))


def tube_tree(p0, p1, r, n=12):
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized()
    a = d.orthogonal().normalized(); b = d.cross(a)
    vs = [p + r * (math.cos(2 * math.pi * k / n) * a + math.sin(2 * math.pi * k / n) * b) for p in (p0, p1) for k in range(n)]
    fs = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    return BVHTree.FromPolygons(vs, fs)


for m in C0['members']:
    trees.append(('HCB_' + m['name'], tube_tree(m['p0'], m['p1'], m['r']), min(m['p0'][0], m['p1'][0]) - m['r'], max(m['p0'][0], m['p1'][0]) + m['r']))
REPLACED = ('_Thrust_Strut_', 'Flank_Tie')       # #57 removes these production members (they are faces of CL_STRUCTURE_structure)
print('WF_TREES', len(trees))

rows = []
n = int(R_OUT / GRID)
for i in range(-n, n + 1):
    for j in range(-n, n + 1):
        y, z = (i + 0.5) * GRID, (j + 0.5) * GRID
        if math.hypot(y, z) > R_OUT:
            continue
        o = Vector((X0, y, z)); d = Vector((1, 0, 0))
        best = (1e9, None)
        for name, t, xa, xb in trees:
            h = t.ray_cast(o, d, best[0])
            if h[0] is not None and h[3] < best[0]:
                best = (h[3], name)
        rows.append([round(y, 2), round(z, 2), best[1], round(X0 + best[0], 2) if best[1] else None])
out = dict(note=__doc__.split('\n\n')[2].replace('\n', ' '), grid_m=GRID, r_out_m=R_OUT, crown='hcb.json design C dx 0 (#57 candidate)',
           replaced_members_not_removed_from_mesh=list(REPLACED), rows=rows)
(HERE / 'results').mkdir(exist_ok=True)
(HERE / 'results' / 'stern_map.json').write_text(json.dumps(out, separators=(',', ':')))
print('WF_RAYS', len(rows), 'hit', sum(1 for r in rows if r[2]))
