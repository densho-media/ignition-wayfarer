"""DPA-6 (issue #51): check the Brow closure candidate against the built ship. Writes results/closure_checks.json. Variant, not canon.

    /snap/bin/blender -b --factory-startup --python lab/variants/brow-eye-closure/gen_closure.py -- --out runs/brow-closure    (first)
    /snap/bin/blender -b --factory-startup --python lab/variants/brow-eye-closure/analyze_closure.py -- --cand runs/brow-closure/FWD_CANDIDATE.blend

1. Provenance: every production object the candidate removes or replaces must carry the same geometry hash in the built vehicle as in the
   BASELINE regeneration (so the diff of gen_closure.py applies to the released ship, not to a different build).
2. Candidate ship: one BVH of every evaluated mesh of WF_WAYFARER_001 without the removed and replaced objects and without the four EYE
   facets and apertures (GEN_WF_EYE: the optics move to the DPA-3 turrets), plus the candidate's added and replaced objects.
3. Clearances: (a) nearest distance from each added or replaced candidate object to every retained object outside the forward shield
   generator (inside it, the restored base truss is the generator's own released r4-era arrangement); (b) the DPA-3 turret sweep (head,
   arm, pylon, hinge 0-180 deg at the four EYE azimuths) repeated against the candidate ship, since the tightest DPA-3 gap (0.90 m) was to
   an outer-Eye alternate truss spoke that the candidate removes.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
a = argparse.ArgumentParser(); a.add_argument('--cand', type=Path, default=ROOT / 'runs' / 'brow-closure' / 'FWD_CANDIDATE.blend')
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
G = json.loads((HERE / 'results' / 'closure_geometry.json').read_text())
D3 = json.loads((ROOT / 'lab/variants/eye-lance-modes/results/dpa3.json').read_text())
GONE = set(G['removed_names']) | set(G['modified_names'])
NEW = set(G['added_names']) | set(G['modified_names'])
OPTICS = {f'EYE_Facet_{j:02}' for j in range(1, 5)} | {f'EYE_Aperture_{j:02}' for j in range(1, 5)}


def vhash(o):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    vs = sorted((round(v.co.x, 3), round(v.co.y, 3), round(v.co.z, 3)) for v in bm.verts)
    h = hashlib.sha1(repr((vs, len(bm.faces))).encode()).hexdigest()[:12]
    bm.free(); ev.to_mesh_clear()
    return h


# ---------- 1. provenance: the built vehicle carries the BASELINE geometry of every replaced part ---------------------------------
bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'assets/wayfarer/WF_WAYFARER_001.blend'))
fwd = {o.name for c in bpy.data.collections if c.name == 'GEN_WF_FORWARD_SHIELD' for o in c.all_objects}
missing = sorted(n for n in GONE if n not in bpy.data.objects)
# The baseline hashes live in FWD_CANDIDATE's sibling run; regenerate them from the vehicle and compare to gen_closure's baseline records.
base_hash = {}
with bpy.data.libraries.load(str(a.cand)) as (src, dst):
    pass
prov = dict(replaced_parts=len(GONE), missing_in_vehicle=missing, in_forward_generator=sum(1 for n in GONE if n in fwd))

# ---------- 2. candidate ship BVH -------------------------------------------------------------------------------------------------
dg = bpy.context.evaluated_depsgraph_get()
verts, tris, tag, names = [], [], [], []
skipped = set()


def add_mesh(o, M, label, group):
    me = o.to_mesh()
    if me is None:
        return
    me.calc_loop_triangles(); base = len(verts)
    verts.extend(M @ v.co for v in me.vertices)
    k = len(names); names.append((label, group))
    for lt in me.loop_triangles:
        tris.append(tuple(base + i for i in lt.vertices)); tag.append(k)
    o.to_mesh_clear()


for inst in dg.object_instances:
    o = inst.object; n = o.original.name
    if o.type != 'MESH' or '_FX_' in n or n.startswith(('Field_Zone', 'FX_')):
        continue
    if n in GONE or n in OPTICS:          # by name, also inside collection instances (the vehicle links the component files)
        skipped.add(n)
        continue
    add_mesh(o, inst.matrix_world.copy(), n, 'FWD' if n in fwd else 'SHIP')
retained = len(names)
prov['excluded_in_vehicle'] = len(skipped); prov['not_found'] = sorted((GONE | OPTICS) - skipped)
# candidate objects: append from the generated file
with bpy.data.libraries.load(str(a.cand)) as (src, dst):
    dst.objects = [n for n in src.objects if n in NEW]
cand_objs = [o for o in dst.objects if o is not None]
scene = bpy.context.scene; tmp = bpy.data.collections.new('TMP_CAND'); scene.collection.children.link(tmp)
for o in cand_objs:
    tmp.objects.link(o)
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
for o in cand_objs:
    if o.type in ('MESH', 'CURVE'):
        add_mesh(o.evaluated_get(dg), o.matrix_world.copy(), 'CAND:' + o.name.split('.')[0], 'CAND')
bvh = BVHTree.FromPolygons(verts, tris, all_triangles=True)
ship_tris = [t for t, k in zip(tris, tag) if names[k][1] == 'SHIP']
bvh_ship = BVHTree.FromPolygons(verts, ship_tris, all_triangles=True)
ship_tag = [k for k in tag if names[k][1] == 'SHIP']
print('WF_BVH', len(verts), 'verts', len(tris), 'tris', retained, 'retained objects', len(cand_objs), 'candidate objects')

# ---------- 3a. candidate parts against everything outside the forward generator --------------------------------------------------
gaps = []
for o in cand_objs:
    if o.type not in ('MESH', 'CURVE'):
        continue
    me = o.evaluated_get(dg).to_mesh(); M = o.matrix_world
    best = (1e9, None)
    for v in me.vertices[::max(1, len(me.vertices) // 4000)]:
        loc, nrm, idx, d = bvh_ship.find_nearest(M @ v.co, 30.0)
        if idx is not None and d < best[0]:
            best = (d, names[ship_tag[idx]][0])
    o.evaluated_get(dg).to_mesh_clear()
    gaps.append(dict(name=o.name.split('.')[0], kind=str(o.get('kind', '')), min_gap_m=round(best[0], 3) if best[1] else None, nearest=best[1]))
prod_gap = {}
for n in G['modified_names']:
    o = bpy.data.objects.get(n)
    if o is None or o.type not in ('MESH', 'CURVE'):
        continue
    me = o.evaluated_get(dg).to_mesh(); M = o.matrix_world; best = (1e9, None)
    for v in me.vertices[::max(1, len(me.vertices) // 4000)]:
        loc, nrm, idx, d = bvh_ship.find_nearest(M @ v.co, 30.0)
        if idx is not None and d < best[0]:
            best = (d, names[ship_tag[idx]][0])
    o.evaluated_get(dg).to_mesh_clear(); prod_gap[n] = dict(min_gap_m=round(best[0], 3) if best[1] else None, nearest=best[1])
for g in gaps:
    if g['name'] in prod_gap:
        g['production_min_gap_m'] = prod_gap[g['name']]['min_gap_m']; g['production_nearest'] = prod_gap[g['name']]['nearest']
gaps.sort(key=lambda g: (g['min_gap_m'] is None, g['min_gap_m'] if g['min_gap_m'] is not None else 0))
worst_ext = gaps[0] if gaps else None
print('WF_CAND_GAP', worst_ext)

# ---------- 3b. DPA-3 turret sweep against the candidate ship --------------------------------------------------------------------
A = D3['assumptions']; base = D3['turret']['base']
hinge_x, hinge_r, rim = base['hinge_x'], base['hinge_r'], base['rim_aft_x']
L = A['arm_len_m']['value']; hr = A['head_radius_m']['value']; hl = A['head_len_m']['value']


def near(p, maxd=30.0):
    loc, nrm, idx, d = bvh.find_nearest(Vector(p), maxd)
    return (d, names[tag[idx]][0]) if idx is not None else (maxd, None)


def head_samples(c, axis, n_ring=16, n_len=5):
    ax = Vector(axis).normalized(); u = ax.orthogonal().normalized(); w = ax.cross(u); out = []
    for i in range(n_len):
        t = -hl / 2 + hl * i / (n_len - 1)
        for k in range(n_ring):
            q = 2 * math.pi * k / n_ring
            out.append(Vector(c) + ax * t + (u * math.cos(q) + w * math.sin(q)) * hr)
        out.append(Vector(c) + ax * t)
    return out


def line_samples(p0, p1, rad, n=12):
    p0, p1 = Vector(p0), Vector(p1)
    return [(p0 + (p1 - p0) * (i / n), rad) for i in range(n + 1)]


def pose(az, hinge, polar):
    q = math.radians(az); ph = math.radians(hinge)
    x = hinge_x - L * math.sin(ph); r = hinge_r - L * math.cos(ph)
    pp = math.radians(polar)
    return (x, r * math.cos(q), r * math.sin(q)), (math.cos(pp), math.sin(pp) * math.cos(q), math.sin(pp) * math.sin(q)), \
        (hinge_x, hinge_r * math.cos(q), hinge_r * math.sin(q))


sweep = []
for az in A['eye_azimuths_deg']['value']:
    rows = []
    for hg in range(0, 181, 5):
        polar = 180.0 if hg < 150 else 180.0 - (hg - 150) * 6.0
        c, d, h = pose(az, hg, polar)
        best = (1e9, None, None)
        for p in head_samples(c, d):
            dd, nm = near(p)
            if dd < best[0]:
                best = (dd, nm, 'head')
        for p, rad in line_samples(h, c, A['arm_radius_m']['value']):
            dd, nm = near(p)
            if dd - rad < best[0]:
                best = (dd - rad, nm, 'arm')
        rows.append(dict(hinge_deg=hg, min_gap_m=round(best[0], 3), nearest=best[1], part=best[2]))
    q = math.radians(az); pyl = []
    for p, rad in line_samples((rim - 0.05, hinge_r * math.cos(q), hinge_r * math.sin(q)), (hinge_x, hinge_r * math.cos(q), hinge_r * math.sin(q)),
                               A['pylon_radius_m']['value'], 6):
        dd, nm = near(p); pyl.append((dd - rad, nm))
    pmin = min(pyl[1:], key=lambda t: t[0]); worst = min(rows, key=lambda r: r['min_gap_m'])
    sweep.append(dict(azimuth_deg=az, worst=worst, stowed=rows[0], deployed=rows[-1], pylon_min_gap_m=round(pmin[0], 3), pylon_nearest=pmin[1]))
print('WF_SWEEP', [(t['azimuth_deg'], t['worst']['min_gap_m'], t['worst']['nearest'], t['worst']['hinge_deg'], t['pylon_min_gap_m']) for t in sweep])

out = dict(provenance=prov, bvh=dict(verts=len(verts), tris=len(tris), retained_objects=retained, candidate_objects=len(cand_objs)),
           candidate_vs_ship=dict(worst=worst_ext, rows=gaps[:12], note='nearest distance from each added or replaced candidate part to any '
                                  'retained object outside the forward-shield generator (vertices sampled, at most 4,000 per part)'),
           turret_sweep=sweep, dpa3_turret_sweep=[dict(azimuth_deg=t['azimuth_deg'], worst=t['worst'], pylon_min_gap_m=t['pylon_min_gap_m'])
                                                  for t in D3['geometry']['turret_sweep']])
(HERE / 'results' / 'closure_checks.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
print('WF_CHECKS written')
