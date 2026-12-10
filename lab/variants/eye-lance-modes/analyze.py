"""DPA-3 geometry checks on the built ship: sweep clearances and ray-cast lines of sight. Writes results/dpa3_geometry.json.

  python3 lab/variants/eye-lance-modes/poses.py                    (first: results/dpa3.json)
  /snap/bin/blender -b --factory-startup --python lab/variants/eye-lance-modes/analyze.py      (~3 min, needs the built assets)
  python3 lab/variants/eye-lance-modes/poses.py                    (again: merges the geometry into results/dpa3.json)

1. One BVH of every evaluated mesh of WF_WAYFARER_001 (collection instances resolved), each triangle tagged with its object and ship
   system group (10_SHIP children: 11_STRUCTURE ... 16_SERVICE, or the top collection).
2. Clearance: the EYE head (sampled cylinder), arm and pylon over the hinge sweep 0-180 deg at every turret azimuth; the four Lance
   stages and tip stowed and deployed. Nearest-surface distance to the ship, with the object that sets it.
3. Line of sight: from the deployed and stowed head centres (field of regard, the head and gimbal are not in the ship mesh) and from the
   released Brow well apertures (E0), rays on a 2 x 4 deg sky grid against the ship and against the DPA-2 plume envelopes, extended as
   cones to 10 km (a real plume has no edge; the display angles are D6 screening values). Plume cases: OFF, NARROW (four lit), WIDE (four
   lit), WIDE pair (N2 and N3 lit, engine out). Each cell records clear, ship (by system group) or plume.
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R = json.loads((HERE / 'results' / 'dpa3.json').read_text())
D2 = json.loads((ROOT / 'lab/variants/fiji-exhaust-modes/results/dpa2.json').read_text())
t0 = time.time()

bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'assets/wayfarer/WF_WAYFARER_001.blend'))
dg = bpy.context.evaluated_depsgraph_get()


GROUP = {}
for top in bpy.data.collections:
    if top.name[:2].isdigit() and top.name[2:3] == '_' and top.name[:1] == '1' and top.name != '10_SHIP':
        for ob in top.all_objects:
            GROUP.setdefault(ob.name, top.name)


def group_of(inst):
    for cand in ((inst.parent.original.name if inst.is_instance and inst.parent else None), inst.object.original.name):
        if cand and cand in GROUP:
            return GROUP[cand]
    return 'OTHER'


verts, tris, tag = [], [], []
names = []
SKIP = ('_FX_',)                     # display effects (plume glow, field zones) are not hardware
for inst in dg.object_instances:
    o = inst.object
    if o.type != 'MESH' or any(k in o.name for k in SKIP) or o.name.startswith(('Field_Zone', 'FX_')):
        continue
    if not (o.original.visible_get() if not inst.is_instance else True):
        pass
    M = inst.matrix_world.copy()
    me = o.to_mesh()
    if me is None:
        continue
    me.calc_loop_triangles()
    base = len(verts)
    verts.extend(M @ v.co for v in me.vertices)
    grp = group_of(inst)
    k = len(names); names.append((o.name, grp))
    for lt in me.loop_triangles:
        tris.append(tuple(base + i for i in lt.vertices)); tag.append(k)
    o.to_mesh_clear()
bvh = BVHTree.FromPolygons(verts, tris, all_triangles=True)
from collections import Counter
print('WF_GROUPS', Counter(g for _, g in names))
print('WF_BVH', len(verts), 'verts', len(tris), 'tris', len(names), 'objects', round(time.time() - t0, 1), 's')


def near(p, maxd=30.0):
    loc, nrm, idx, d = bvh.find_nearest(Vector(p), maxd)
    return (d, names[tag[idx]]) if idx is not None else (maxd, None)


# ---------- clearance sweeps -----------------------------------------------------------------------------------------------------
A = R['assumptions']
hinge_x = R['turret']['base']['hinge_x']; hinge_r = R['turret']['base']['hinge_r']; L = A['arm_len_m']['value']
hr = A['head_radius_m']['value']; hl = A['head_len_m']['value']; rim = R['turret']['base']['rim_aft_x']


def head_samples(c, axis, n_ring=16, n_len=5):
    ax = Vector(axis).normalized(); u = ax.orthogonal().normalized(); w = ax.cross(u)
    out = []
    for i in range(n_len):
        t = -hl / 2 + hl * i / (n_len - 1)
        for k in range(n_ring):
            a = 2 * math.pi * k / n_ring
            out.append(Vector(c) + ax * t + (u * math.cos(a) + w * math.sin(a)) * hr)
        out.append(Vector(c) + ax * t)
    return out


def line_samples(a, b, rad, n=12):
    a, b = Vector(a), Vector(b); out = []
    for i in range(n + 1):
        out.append((a + (b - a) * (i / n), rad))
    return out


def pose(az, hinge, polar):
    a = math.radians(az); ph = math.radians(hinge)
    x = hinge_x - L * math.sin(ph); r = hinge_r - L * math.cos(ph)
    c = (x, r * math.cos(a), r * math.sin(a))
    pp = math.radians(polar)
    d = (math.cos(pp), math.sin(pp) * math.cos(a), math.sin(pp) * math.sin(a))
    h = (hinge_x, hinge_r * math.cos(a), hinge_r * math.sin(a))
    return c, d, h


turret_sweep = []
for az in A['eye_azimuths_deg']['value']:
    rows = []
    for hg in range(0, 181, 5):
        polar = 180.0 if hg < 150 else 180.0 - (hg - 150) * 6.0        # the head stays aft-pointing until the arm is almost out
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
    a = math.radians(az)
    pyl = []
    for p, rad in line_samples((rim - 0.05, hinge_r * math.cos(a), hinge_r * math.sin(a)), (hinge_x, hinge_r * math.cos(a), hinge_r * math.sin(a)),
                               A['pylon_radius_m']['value'], 6):
        dd, nm = near(p); pyl.append((dd - rad, nm))
    pmin = min(pyl[1:], key=lambda t: t[0])           # the root sample touches the Brow aft face by design
    worst = min(rows, key=lambda r: r['min_gap_m'])
    turret_sweep.append(dict(azimuth_deg=az, worst=worst, stowed=rows[0], deployed=rows[-1], pylon_min_gap_m=round(pmin[0], 3), pylon_nearest=pmin[1],
                             rows=rows))
print('WF_TURRET', [(t['azimuth_deg'], t['worst']['min_gap_m'], t['worst']['nearest'], t['worst']['hinge_deg']) for t in turret_sweep])

lan = R['lance']
lance_rows = []
for state, frac in (('STOWED', 0.0), ('DEPLOYED', 1.0)):
    best = (1e9, None, None)
    for st in lan['stages']:
        x1 = lan['root_x']; xa = st['aft_stowed'] + (st['aft_deployed'] - st['aft_stowed']) * frac
        xf = xa + st['len']
        for i in range(13):
            x = xf + (xa - xf) * i / 12
            for k in range(12):
                a = 2 * math.pi * k / 12
                p = (x, st['r'] * math.cos(a), st['r'] * math.sin(a))
                if x > lan['root_x'] - 0.05:
                    continue                                        # the root face sits on the hub by design
                dd, nm = near(p)
                if dd < best[0]:
                    best = (dd, nm, f"stage {st['stage']}")
    lance_rows.append(dict(state=state, min_gap_m=round(best[0], 3), nearest=best[1], part=best[2]))
# the free axial lane forward of the hub face (why the stage radii are what they are)
lane = []
for x in [lan['root_x'] + 0.2 + 2.0 * i for i in range(14)]:
    hit = bvh.ray_cast(Vector((x, 0, 0)), Vector((0, 1, 0)), 20.0)
    lane.append(dict(x=round(x, 2), first_hit_r=round(hit[3], 3) if hit[0] else None, by=names[tag[hit[2]]][0] if hit[0] else None))
print('WF_LANCE', lance_rows)

# ---------- lines of sight -----------------------------------------------------------------------------------------------------------
PL = {}
for mode in ('NARROW', 'WIDE'):
    p = D2['poses'][mode]
    PL[mode] = [dict(engine=e['engine'], c=Vector(e['l4_centre']), ax=Vector(e['exhaust_dir']).normalized(), th=math.radians(p['theta_deg'])) for e in p['engines']]
r0 = 3.0
CASES = {'OFF': [], 'NARROW': PL['NARROW'], 'WIDE': PL['WIDE'], 'WIDE_PAIR': [c for c in PL['WIDE'] if c['engine'] in ('N2', 'N3')]}


def hits_cone(o, d, cone, far=10000.0):
    """Entry distance of the ray o + t d (t >= 0) into the solid cone (radius r0 at the L4 plane, half-angle th along ax, to far metres
    aft), or None. The solid is convex, so the entry is t = 0, a root of the cone quadric or the L4 cap plane."""
    c, ax, th = cone['c'], cone['ax'], cone['th']
    zmin = r0 / math.tan(th); apex = c - ax * zmin; op = o - apex
    k2 = math.cos(th) ** 2
    da, oa = d.dot(ax), op.dot(ax)
    A_ = da * da - k2; B_ = 2 * (da * oa - k2 * d.dot(op)); C_ = oa * oa - k2 * op.dot(op)
    cand = [0.0]
    if abs(A_) > 1e-12:
        disc = B_ * B_ - 4 * A_ * C_
        if disc >= 0:
            q = math.sqrt(disc); cand += [(-B_ - q) / (2 * A_), (-B_ + q) / (2 * A_)]
    elif abs(B_) > 1e-12:
        cand.append(-C_ / B_)
    if abs(da) > 1e-12:
        cand.append((zmin - oa) / da)

    def inside(t):
        v = op + d * t; z = v.dot(ax)
        tol = 1e-3 * (1.0 + abs(z))          # mathutils vectors are single precision
        return zmin - tol <= z <= zmin + far and (v - ax * z).length <= z * math.tan(th) + tol

    for t in sorted(x for x in cand if x >= 0):
        if inside(t):
            return t
    return None


DIRS = [(pi, ai) for pi in range(0, 181, 2) for ai in range(0, 360, 4)]


def sky(origin, az_ref, exclude=()):
    """Per (polar from +X, azimuth about +X measured from the observer's own azimuth) cell: '.', 'P' plume or a ship group letter."""
    o = Vector(origin)
    ship = {}
    for pi, ai in DIRS:
        p = math.radians(pi); a = math.radians(az_ref + ai)
        d = Vector((math.cos(p), math.sin(p) * math.cos(a), math.sin(p) * math.sin(a)))
        oo = o + d * 0.3
        loc, nrm, idx, dist = bvh.ray_cast(oo, d, 6000.0)
        while idx is not None and names[tag[idx]][0].startswith(exclude):
            oo = loc + d * 0.01; loc, nrm, idx, dist = bvh.ray_cast(oo, d, 6000.0)
        ship[(pi, ai)] = (names[tag[idx]][1], names[tag[idx]][0], dist) if idx is not None else None
    out = {}
    for case, cones in CASES.items():
        grid = []; blockers = {}
        for pi in range(0, 181, 2):
            row = []
            for ai in range(0, 360, 4):
                h = ship[(pi, ai)]
                p = math.radians(pi); a = math.radians(az_ref + ai)
                d = Vector((math.cos(p), math.sin(p) * math.cos(a), math.sin(p) * math.sin(a)))
                tp = min((t for t in (hits_cone(o, d, cn) for cn in cones) if t is not None), default=None)
                if h and (tp is None or h[2] < tp):
                    ch = h[0][1] if h[0][:2].isdigit() else 'S'; row.append(ch); blockers[h[1]] = blockers.get(h[1], 0) + 1
                elif tp is not None:
                    row.append('P')
                else:
                    row.append('.')
            grid.append(row)
        out[case] = grid
        out[case + '_blockers'] = dict(sorted(blockers.items(), key=lambda kv: -kv[1])[:12])
    return out


def solid_fraction(grid, pred):
    tot = vis = 0.0
    for i, row in enumerate(grid):
        w = math.sin(math.radians(2 * i)) or 0.25 * math.sin(math.radians(1))
        for ch in row:
            tot += w; vis += w * pred(ch)
    return vis / tot


def cone_stats(grids):
    """Union over several observers: visible fraction of the sky, and for the +X and -X directions the half-angle of the cone around
    each direction that no observer can see (blind cone)."""
    rows = len(grids[0]); cols = len(grids[0][0])
    union = [[any(g[i][j] == '.' for g in grids) for j in range(cols)] for i in range(rows)]
    tot = vis = 0.0
    for i in range(rows):
        w = math.sin(math.radians(2 * i)) or 0.004
        for j in range(cols):
            tot += w; vis += w * union[i][j]
    def blind(from_top):
        rng = range(rows) if from_top else range(rows - 1, -1, -1)
        for k, i in enumerate(rng):
            if any(union[i]):
                return 2 * k
        return 180
    def first_full(from_top):
        rng = range(rows) if from_top else range(rows - 1, -1, -1)
        for k, i in enumerate(rng):
            if sum(union[i]) >= 0.5 * cols:
                return 2 * k
        return 180
    return dict(visible_fraction=round(vis / tot, 4), blind_cone_fwd_deg=blind(True), blind_cone_aft_deg=blind(False),
                half_ring_fwd_deg=first_full(True), half_ring_aft_deg=first_full(False))


los = {}
positions = {}
azs = A['eye_azimuths_deg']['value']
for tagname, hinge in (('TURRET_DEPLOYED', 180.0), ('TURRET_STOWED', 0.0)):
    for az in azs:
        c, d, h = pose(az, hinge, 0.0)
        positions[f'{tagname}_{az:.0f}'] = (c, az)
# released Brow well apertures (E0): the EYE aperture objects, origin 0.5 m in front of them
for nm, _g in names:
    pass
eye_ap = {}
for inst in dg.object_instances:
    o = inst.object
    if o.type == 'MESH' and o.name.startswith('EYE_Aperture'):
        bb = [inst.matrix_world @ Vector(v) for v in o.bound_box]
        cc = sum(bb, Vector()) / 8
        eye_ap[o.name] = cc
for k, cc in sorted(eye_ap.items())[:4]:
    az = math.degrees(math.atan2(cc.z, cc.y)) % 360
    positions[f'WELL_{az:.0f}'] = ((cc.x + 0.5, cc.y, cc.z), az)
print('WF_POSITIONS', {k: (tuple(round(x, 2) for x in v[0]), round(v[1], 1)) for k, v in positions.items()})
grids = {}
for k, (c, az) in positions.items():
    t1 = time.time()
    grids[k] = sky(c, az, exclude=('EYE_Aperture', 'EYE_Window', 'EYE_Lid', 'EYE_Glass') if k.startswith('WELL') else ())
    print('WF_SKY', k, round(time.time() - t1, 1), 's')
summary = {}
for grp in ('TURRET_DEPLOYED', 'TURRET_STOWED', 'WELL'):
    ks = [k for k in grids if k.startswith(grp)]
    summary[grp] = {case: dict(per_unit=[round(solid_fraction(grids[k][case], lambda ch: ch == '.'), 4) for k in ks],
                               union=cone_stats([grids[k][case] for k in ks]),
                               blockers=grids[ks[0]][case + '_blockers'])
                    for case in CASES}
# off-axis clearance from the velocity in braking for one deployed turret: smallest angle from -X with any clear cell, per plume case
off = {}
k = 'TURRET_DEPLOYED_45'
for case in CASES:
    g = grids[k][case]
    off[case] = next((2 * n for n, i in enumerate(range(len(g) - 1, -1, -1)) if '.' in g[i]), 180)
out = dict(note='Blender ray casts and nearest-surface queries on the built WF_WAYFARER_001 (all evaluated meshes, display effects skipped); '
                'plume envelopes are the DPA-2 display cones extended to 10 km',
           bvh=dict(verts=len(verts), tris=len(tris), objects=len(names)),
           turret_sweep=[{k: v for k, v in t.items() if k != 'rows'} for t in turret_sweep], turret_sweep_rows_45=turret_sweep[0]['rows'],
           lance=lance_rows, lance_lane=lane, los_summary=summary, turret_off_axis_from_velocity_deg=off,
           sky_grid=dict(polar_step_deg=2, azimuth_step_deg=4, azimuth_from='observer azimuth (0 = outboard)',
                         legend={'.': 'clear', 'P': 'plume envelope', '1-6': 'ship system group 11_STRUCTURE .. 16_SERVICE (second digit)', 'S': 'other ship'},
                         maps={k: {case: [''.join(r) for r in v[case]] for case in CASES} for k, v in grids.items()
                               if k in ('TURRET_DEPLOYED_45', 'TURRET_STOWED_45', min(x for x in grids if x.startswith('WELL')))}),
           positions={k: dict(origin=[round(x, 3) for x in v[0]], azimuth_deg=round(v[1], 2)) for k, v in positions.items()},
           seconds=round(time.time() - t0, 1))
(HERE / 'results' / 'dpa3_geometry.json').write_text(json.dumps(out, indent=1) + '\n')
print('WF_GEOM written', out['seconds'], 's')
print('WF_LOS', json.dumps({g: {c: v['union'] for c, v in s.items()} for g, s in summary.items()}))
print('WF_OFF', off)
