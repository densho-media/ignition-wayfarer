"""EC-H (#111): where the six LOW forward tabs can go so that both habitat rings are clear overhead, measured on the built ship.

For each tab layout of reconciled.low_tab_panels (RELEASED over the rings, FARM: the released panels moved +16.44 m as #57 HD, CANOPY:
the same face area over the farm facing outward) it casts cosine-weighted rays from both faces of every panel against every visible
built mesh except the tabs (BVH) and records what each ray meets first:

- the emitting face's view to space, which sets the tab's rejection (blocked rays counted as no rejection, for every layout alike);
- where the rays land on each propellant vessel, binned on the vessel surface: the irradiance there raises the outer blanket temperature,
  and the extra 20 K blanket leak reaches LOW through the 20 K coolers (gate G4);
- the nearest built part to each panel (clearance).

    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python lab/studies/production-integration/tab_relocation.py -- \
        --out lab/studies/production-integration/results/tab_relocation.json [--rays 20000]

The thermal reading is MODEL (view factors) and ESTIMATE (blanket response); its assumptions are in ASSUMPTIONS and in the output.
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

ROOT = Path(bpy.data.filepath).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import architecture  # noqa: E402
import reconciled  # noqa: E402
import spec  # noqa: E402

SIGMA = 5.670374419e-8
ASSUMPTIONS = dict(
    T_tab_K=320.0, emissivity_white_face=0.9, emissivity_low_e_back=0.05, emissivity_low_e_back_bound=0.10,
    vessel_environment_K=150.0, mli_radiative_exponent=4.67, cooler_W_per_W_20K=60.0,
    note='T_tab and the white-face emissivity as #74 thermal_gate.json. The 20 K blanket radiative flux scales with its outer temperature to '
         'the power 4.67 (Lockheed MLI radiation term) from its design flux taken at the 150 K vessel environment of #74: a warmer true '
         'reference would make the tab increment smaller, so this bounds it from above. A gray blanket cover (absorptance = emittance) facing '
         'space settles at T^4 = T_env^4 + E/sigma for added irradiance E. Supports are unchanged. The 3 K stage sits inside the 20 K shield '
         'and does not see the tabs. A blocked ray rejects nothing in every layout.')
GROUPS = (('ring', ('Ring_', 'Prod_RA', 'Prod_RB', 'Sector_', 'Crew_Tube', 'Interior_', 'Hab_')), ('vessel', ('Fuel_Tank_',)),
          ('farm_deck', ('Arch_deck_15', 'Arch_deck_16')), ('collar', ('Arch_collar', 'Arch_Node')), ('LOW_blade', ('Radiator_Zone_LOW',)),
          ('fuel_lines', ('Fuel_', 'FPS_')))
FARM_DX_M = 16.44
BIN_X_M = 1.0
BIN_DEG = 10.0


def group_of(name):
    for g, prefixes in GROUPS:
        if name.startswith(prefixes):
            return g
    return 'other'


def vessel_of(name):
    return name.split('_')[2] if name.startswith('Fuel_Tank_') else None


def scene_bvh():
    dg = bpy.context.evaluated_depsgraph_get(); verts, polys, owner = [], [], []
    for inst in dg.object_instances:
        o = inst.object
        if o.type != 'MESH' or o.original.hide_render or o.original.name.startswith('Arch_LOW_Tab_'):
            continue
        mw = inst.matrix_world
        me = o.to_mesh(); me.calc_loop_triangles(); base = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        for t in me.loop_triangles:
            polys.append(tuple(base+i for i in t.vertices)); owner.append(o.original.name)
        o.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys, all_triangles=True), owner


def vessels(s):
    out = {}
    for v in architecture.config(s)['tanks']['vessels']:
        out[v['id']] = v
    return out


def panels(s, layout):
    if layout == 'FARM':
        return [dict(p, corners=[(c[0]+FARM_DX_M, c[1], c[2]) for c in p['corners']]) for p in reconciled.low_tab_panels(s, 'RELEASED')]
    return reconciled.low_tab_panels(s, layout)


def face_frame(p, front):
    c = [Vector(q) for q in p['corners']]; n = Vector(p['normal']) * (1 if front else -1)
    return c, n


def sample_point(c, rng):
    u, v = rng.random(), rng.random()
    return c[0] + (c[1]-c[0])*u + (c[3]-c[0])*v


def cosine_dir(n, rng):
    u1, u2 = rng.random(), rng.random(); st = math.sqrt(u1); phi = 2*math.pi*u2
    e1 = Vector((1.0, 0.0, 0.0)) if abs(n.x) < 0.9 else Vector((0.0, 1.0, 0.0))
    e1 = (e1 - n*e1.dot(n)).normalized(); e2 = n.cross(e1)
    return (e1*(st*math.cos(phi)) + e2*(st*math.sin(phi)) + n*math.sqrt(1-u1)).normalized()


def vessel_bin(hit, v):
    az = math.radians(v['az']); cy, cz = v['R']*math.cos(az), v['R']*math.sin(az)
    ang = math.degrees(math.atan2(hit.z-cz, hit.y-cy)) % 360.0
    return (v['id'], int((hit.x)//BIN_X_M), int(ang//BIN_DEG))


def cast(bvh, owner, panel, front, rays, rng, power_W, V):
    c, n = face_frame(panel, front); hits = {}; landed = {}; names = {}
    for _ in range(rays):
        p = sample_point(c, rng) + n*0.05; d = cosine_dir(n, rng)
        loc, _nrm, idx, _dist = bvh.ray_cast(p, d, 3000.0)
        if idx is None:
            g = 'space'
        else:
            nm = owner[idx]; g = group_of(nm)
            if g == 'other':
                names[nm] = names.get(nm, 0)+1
            vid = vessel_of(nm)
            if vid and vid in V:
                g = f'vessel_{vid}'; k = vessel_bin(loc, V[vid]); landed[k] = landed.get(k, 0.0)+power_W/rays
        hits[g] = hits.get(g, 0)+1
    return {k: v/rays for k, v in sorted(hits.items())}, landed, sorted(names.items(), key=lambda kv: -kv[1])[:5]


def clearance(bvh, owner, panel):
    c = [Vector(q) for q in panel['corners']]; best = {}
    for i in range(13):
        for j in range(7):
            p = c[0] + (c[1]-c[0])*(i/12) + (c[3]-c[0])*(j/6)
            loc, _n, idx, dist = bvh.find_nearest(p, 15.0)
            if idx is None:
                continue
            g = group_of(owner[idx])
            if dist < best.get(g, (99.0, ''))[0]:
                best[g] = (round(dist, 3), owner[idx])
    return best


def blanket_increment(landed, V):
    """Extra 20 K blanket leak (W) from the tab irradiance on each vessel's surface bins."""
    A = ASSUMPTIONS; Te = A['vessel_environment_K']; n = A['mli_radiative_exponent']
    area_m2 = {vid: BIN_X_M * (v['a']+0.3) * math.radians(BIN_DEG) for vid, v in V.items()}
    q_ref = 12501.393478923897*0.867/51173.6754/1.5        # T1-B 20 K stage: leak / blanket area, radiative share (wsi t1b.py STAGE, factor)
    per_vessel, peak = {}, {}
    for (vid, _xb, _ab), P in landed.items():
        E = P/area_m2[vid]; To = (Te**4 + E/SIGMA)**0.25
        per_vessel[vid] = per_vessel.get(vid, 0.0) + area_m2[vid]*q_ref*((To/Te)**n - 1)
        peak[vid] = max(peak.get(vid, 0.0), E)
    return per_vessel, peak, q_ref


def evaluate(bvh, owner, layout, rays, eps_back):
    A = ASSUMPTIONS; flux = SIGMA*A['T_tab_K']**4; V = vessels(S); rows = []; landed_all = {}
    rng = random.Random(111)
    for p in panels(S, layout):
        area = p['face_area_m2']
        f_front, land_f, other_f = cast(bvh, owner, p, True, rays, rng, A['emissivity_white_face']*flux*area, V)
        f_back, land_b, other_b = cast(bvh, owner, p, False, rays//2, rng, eps_back*flux*area, V)
        for k, v in list(land_f.items())+list(land_b.items()):
            landed_all[k] = landed_all.get(k, 0.0)+v
        rs = [math.hypot(q[1], q[2]) for q in p['corners']]
        rows.append(dict(tab=p['name'], x=[round(min(q[0] for q in p['corners']), 2), round(max(q[0] for q in p['corners']), 2)],
                         r=[round(min(rs), 2), round(max(rs), 2)], face_area_m2=round(area, 2), front=f_front, back=f_back,
                         other_front=other_f, other_back=other_b, clearance_m=clearance(bvh, owner, p),
                         rejection_to_space_W=A['emissivity_white_face']*flux*area*f_front.get('space', 0.0),
                         incident_on_vessels_W=sum(land_f.values())+sum(land_b.values()), incident_on_rings_W=(
                             A['emissivity_white_face']*flux*area*f_front.get('ring', 0.0)+eps_back*flux*area*f_back.get('ring', 0.0))))
    leak, peak, q_ref = blanket_increment(landed_all, V)
    leak_W = sum(leak.values()); low_W = leak_W*(A['cooler_W_per_W_20K']+1)
    rej = sum(r['rejection_to_space_W'] for r in rows)
    return dict(layout=layout, eps_back=eps_back, tabs=rows, face_area_m2=round(sum(r['face_area_m2'] for r in rows), 2),
                space_view_front=round(sum(r['front'].get('space', 0.0)*r['face_area_m2'] for r in rows)/sum(r['face_area_m2'] for r in rows), 4),
                rejection_to_space_W=rej, incident_on_vessels_W=sum(r['incident_on_vessels_W'] for r in rows),
                incident_on_rings_W=sum(r['incident_on_rings_W'] for r in rows),
                blanket_leak_20K_W={k: round(v, 3) for k, v in sorted(leak.items())}, peak_irradiance_W_m2={k: round(v, 2) for k, v in sorted(peak.items())},
                blanket_design_flux_W_m2=q_ref, low_load_from_leak_W=low_W, low_net_W=rej-low_W,
                r_max_m=max(r['r'][1] for r in rows), x_min_m=min(r['x'][0] for r in rows))


a = argparse.ArgumentParser()
a.add_argument('--out', type=Path, required=True)
a.add_argument('--rays', type=int, default=20000)
a = a.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
S = spec.load()[0]
bvh, owner = scene_bvh()
res = dict(issue=111, cls='MODEL (ray cast on the built ship, Monte Carlo, seeded) + ESTIMATE (blanket response)', rays_per_front_face=a.rays,
           assumptions=ASSUMPTIONS, low_tabs_built=reconciled.low_tabs_mode(S), layouts={})
for layout in ('RELEASED', 'FARM', 'CANOPY'):
    res['layouts'][layout] = evaluate(bvh, owner, layout, a.rays, ASSUMPTIONS['emissivity_low_e_back'])
res['layouts']['CANOPY_back_bound'] = evaluate(bvh, owner, 'CANOPY', a.rays, ASSUMPTIONS['emissivity_low_e_back_bound'])
ref = res['layouts']['RELEASED']
for k, v in res['layouts'].items():
    v['vs_released'] = dict(rejection_W=v['rejection_to_space_W']-ref['rejection_to_space_W'], leak_low_W=v['low_load_from_leak_W']-ref['low_load_from_leak_W'],
                            net_low_W=v['low_net_W']-ref['low_net_W'],
                            area_for_released_rejection=ref['rejection_to_space_W']/v['rejection_to_space_W'] if v['rejection_to_space_W'] else None)
a.out.parent.mkdir(parents=True, exist_ok=True); a.out.write_text(json.dumps(res, indent=1, default=float))
for k, v in res['layouts'].items():
    print('WF_TAB_RELOCATION', k, json.dumps(dict(space=v['space_view_front'], rej_kW=round(v['rejection_to_space_W']/1e3, 1),
                                                  leak_W=round(sum(v['blanket_leak_20K_W'].values()), 2), low_leak_kW=round(v['low_load_from_leak_W']/1e3, 2),
                                                  net_vs_released_kW=round(v['vs_released']['net_low_W']/1e3, 1), rings_kW=round(v['incident_on_rings_W']/1e3, 1),
                                                  r_max=v['r_max_m'], x_min=v['x_min_m'])))
