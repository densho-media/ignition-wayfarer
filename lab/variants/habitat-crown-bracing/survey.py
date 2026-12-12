"""#57: dump the released vehicle's evaluated objects (world AABB, radial extent, collection path, vertex count) for the ring-bay and
aft-Crown surveys. Variant tooling, reads the built asset only.

    /snap/bin/blender -b --factory-startup --python lab/variants/habitat-crown-bracing/survey.py -- --out runs/hcb/objects.json   (~1 min)
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
a = argparse.ArgumentParser()
a.add_argument('--blend', type=Path, default=ROOT / 'assets/wayfarer/WF_WAYFARER_001.blend')
a.add_argument('--out', type=Path, default=ROOT / 'runs/hcb/objects.json')
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
bpy.ops.wm.open_mainfile(filepath=str(a.blend))
dg = bpy.context.evaluated_depsgraph_get()


def colls(o):
    return [c.name for c in o.users_collection]


rows = []
for inst in dg.object_instances:
    o = inst.object
    if o.type != 'MESH':
        continue
    M = inst.matrix_world
    me = o.data
    n = len(me.vertices)
    if n == 0:
        continue
    step = max(1, n // 4000)
    xs, ys, zs, rs = [], [], [], []
    for i in range(0, n, step):
        p = M @ me.vertices[i].co
        xs.append(p.x); ys.append(p.y); zs.append(p.z); rs.append(math.hypot(p.y, p.z))
    src = inst.instance_object.name if inst.is_instance and inst.instance_object else ''
    par = inst.parent.name if inst.is_instance and inst.parent else ''
    rows.append(dict(name=o.name, inst=src or par, colls=colls(o), verts=n,
                     x=[min(xs), max(xs)], y=[min(ys), max(ys)], z=[min(zs), max(zs)], r=[min(rs), max(rs)],
                     az=[math.degrees(math.atan2(sum(zs) / len(zs), sum(ys) / len(ys)))]))
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(rows))
print('WF_SURVEY', len(rows), a.out)
