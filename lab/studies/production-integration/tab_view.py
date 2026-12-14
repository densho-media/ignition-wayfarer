"""EC-1 (#105): the LOW forward tabs' view to space at the released station (over the rings) and at the #57 farm station, on the built ship.

The #74 thermal gate estimated the moved tabs' blocked face fraction (5-20 %) and the He-3 vessel O7 view factor (0.2-0.6) as ranges and
compared them with a released station it assumed unblocked. This script measures both stations the same way: cosine-weighted rays from each
tab's emitting face against every visible built mesh near the ring bay and the farm (BVH), counting what each ray meets first.

    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python lab/studies/production-integration/tab_view.py -- \
        --out lab/studies/production-integration/results/tab_view.json [--rays 4000]

Rays leave the outer (white) face of each panel; the inner low-e face toward the collar truss does not emit by design (architecture_parts).
A ray that meets nothing within 2 km leaves to space. View factors are per tab face, from the hit fractions (Monte Carlo, seeded).
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = argparse.ArgumentParser()
a.add_argument('--out', type=Path, required=True)
a.add_argument('--rays', type=int, default=4000)
a.add_argument('--farm-dx', type=float, default=16.44)
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

REGION = dict(x=(20.0, 130.0), r_max=48.0)
GROUPS = (('ring', ('Ring_', 'Prod_RA', 'Prod_RB', 'Sector_', 'Crew_Tube', 'Interior_')), ('He3_O7', ('Fuel_Tank_O7',)),
          ('fuel_tanks', ('Fuel_Tank_',)), ('farm_deck', ('Arch_deck_15',)), ('collar', ('Arch_collar', 'Arch_Node')),
          ('LOW_blade', ('Radiator_Zone_LOW',)), ('fuel_lines', ('Fuel_', 'FPS_')))


def group_of(name):
    for g, prefixes in GROUPS:
        if name.startswith(prefixes):
            return g
    return 'other'


def scene_bvh(skip_prefix):
    dg = bpy.context.evaluated_depsgraph_get(); verts, polys, owner = [], [], []
    for inst in dg.object_instances:
        o = inst.object
        if o.type != 'MESH' or o.original.hide_render or o.original.name.startswith(skip_prefix):
            continue
        mw = inst.matrix_world
        corners = [mw @ Vector(c) for c in o.bound_box]
        if max(p.x for p in corners) < REGION['x'][0] or min(p.x for p in corners) > REGION['x'][1]:
            continue
        if min(math.hypot(p.y, p.z) for p in corners) > REGION['r_max']:
            continue
        me = o.to_mesh(); me.calc_loop_triangles(); base = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        for t in me.loop_triangles:
            polys.append(tuple(base + i for i in t.vertices)); owner.append(o.original.name)
        o.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys, all_triangles=True), owner


def tab_faces(dx):
    """Each tab's emitting face: corners in world space and the outward normal (away from the blade plane)."""
    out = []
    for o in bpy.data.objects:
        if not o.name.startswith('Arch_LOW_Tab_') or o.type != 'MESH':
            continue
        mw = o.matrix_world; vs = [mw @ v.co for v in o.data.vertices]
        a_deg = float(o['blade_az']); ang = math.radians(a_deg)
        t_hat = Vector((0.0, -math.sin(ang), math.cos(ang)))                 # blade-plane normal (architecture_parts._P local t)
        centre = sum(vs, Vector()) / len(vs); side = 1.0 if (centre.y * t_hat.y + centre.z * t_hat.z) > 0 else -1.0
        n = t_hat * side
        xs = [v.x for v in vs]; rs = [math.hypot(v.y, v.z) for v in vs]
        out.append(dict(name=o.name, az=a_deg, normal=n, t_hat=t_hat, x=(min(xs) + dx, max(xs) + dx), r=(min(rs), max(rs)),
                        offset=centre.y * t_hat.y + centre.z * t_hat.z))
    return sorted(out, key=lambda f: f['name'])


def sample(face, rng):
    x = rng.uniform(*face['x']); r = rng.uniform(*face['r']); ang = math.radians(face['az'])
    radial = Vector((0.0, math.cos(ang), math.sin(ang))); n = face['normal']
    p = Vector((x, 0.0, 0.0)) + radial * r + face['t_hat'] * face['offset'] + n * 0.04
    u1, u2 = rng.random(), rng.random(); st = math.sqrt(u1); phi = 2 * math.pi * u2
    e1 = Vector((1.0, 0.0, 0.0)); e2 = n.cross(e1)
    d = e1 * (st * math.cos(phi)) + e2 * (st * math.sin(phi)) + n * math.sqrt(1 - u1)
    return p, d.normalized()


def station(label, dx, bvh, owner, rays, seed):
    rng = random.Random(seed); rows = []; total = {}
    for face in tab_faces(dx):
        hits = {}
        for _ in range(rays):
            p, d = sample(face, rng)
            loc, nrm, idx, dist = bvh.ray_cast(p, d, 2000.0)
            g = 'space' if idx is None else group_of(owner[idx])
            hits[g] = hits.get(g, 0) + 1
        frac = {k: round(v / rays, 4) for k, v in sorted(hits.items())}
        rows.append(dict(tab=face['name'], x=[round(v, 2) for v in face['x']], view=frac))
        for k, v in hits.items():
            total[k] = total.get(k, 0) + v
    n = rays * len(rows)
    return dict(station=label, dx_m=dx, tabs=rows, view=({k: round(v / n, 4) for k, v in sorted(total.items())}),
                blocked=round(1 - total.get('space', 0) / n, 4))


bvh, owner = scene_bvh('Arch_LOW_Tab_')
res = dict(issue=105, cls='MODEL (ray cast on the built ship, Monte Carlo, seeded)', rays_per_face=a.rays,
           note='fraction of each emitting face\'s cosine-weighted hemisphere that meets a built part first; 1 - space is the blocked fraction',
           released=station('released (over the rings)', 0.0, bvh, owner, a.rays, 7),
           farm=station(f'farm (#57 HD, +{a.farm_dx} m)', a.farm_dx, bvh, owner, a.rays, 7))
a.out.parent.mkdir(parents=True, exist_ok=True); a.out.write_text(json.dumps(res, indent=1))
print('WF_TAB_VIEW', json.dumps({k: res[k]['view'] for k in ('released', 'farm')}))
