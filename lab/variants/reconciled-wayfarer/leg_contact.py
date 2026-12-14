"""DUST-8 (#79): the collar:14 ring-side legs, released and rerouted (#57), against the LOW radiator zone cells. Variant, not canon.

    /snap/bin/blender -b runs/rwc/REVIEW_RWC.blend --python lab/variants/reconciled-wayfarer/leg_contact.py      (~1 min; results/leg_low_contact.json)

The review builder's clearance screen reports 0.0 m from the rerouted legs to the LOW zone; this measures how far each leg's member envelope
(radius r) overlaps a cell, for both leg routes, so the reroute is judged against what production already does.
"""
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
bpy.context.scene.frame_set(2)
dg = bpy.context.evaluated_depsgraph_get()
cells = []
for inst in dg.object_instances:
    o = inst.object
    if not o.original.name.startswith('Radiator_Zone_LOW'):
        continue
    me = o.to_mesh(); M = inst.matrix_world.copy()
    vs = [M @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]; o.to_mesh_clear()
    cells.append((o.original.name, BVHTree.FromPolygons(vs, fs)))
legs = json.loads((ROOT / 'lab/variants/habitat-crown-bracing/results/hcb.json').read_text())['habitat']['legs']
rows = []
for tag, key in (('rerouted', 'new_foot'), ('released', 'old_foot')):
    for i, leg in enumerate(legs):
        p0, p1 = Vector(leg[key]), Vector(leg['head']); d = p1 - p0; best = (9e9, None, None)
        for k in range(401):
            t = k / 400; p = p0 + d * t
            for nm, tr in cells:
                h = tr.find_nearest(p, 4.0)
                if h[0] is not None and h[3] - leg['r'] < best[0]:
                    best = (h[3] - leg['r'], nm, t)
        rows.append(dict(legs=tag, leg=i, surface_gap_m=round(best[0], 3), cell=best[1], t=None if best[2] is None else round(best[2], 3),
                         length=round(d.length, 2)))


def span(tag):
    g = [r['surface_gap_m'] for r in rows if r['legs'] == tag]
    return [min(g), max(g)]


out = dict(note='member envelope (radius r) of each collar:14 ring-side leg against the LOW radiator zone cells, sampled at 401 points along the axis '
           'in REVIEW_RWC.blend frame 2 (Blender BVH). Negative = the member envelope overlaps the cell. The released legs already overlap the front '
           'cells where their heads meet the collar node in the blade plane; the reroute keeps that overlap at the same place (t about 0.9 from the foot).',
           summary=dict(released=span('released'), rerouted=span('rerouted')), rows=rows)
(HERE / 'results' / 'leg_low_contact.json').write_text(json.dumps(out, indent=1))
print('WF_LEG', out['summary'])
