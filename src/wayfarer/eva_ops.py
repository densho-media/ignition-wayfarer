"""EVA Operations runtime package (EVA-OPS-001, docs/EVA_OPERATIONS.md): data/simulations/wf_eva_ops.json for the Godot EVA scene.

Standard library only. It gathers, in Godot axes, everything the interactive EVA needs and computes nothing the canonical modules already
compute: masses, gas, tanks, delta-v and drone inertia from eva_system.py; the nozzle layout and mass centres the system check used
(references/p1_eva_system.json `runtime_layout`, written by validation/eva_system.py from the built sockets); the Brow, truss and hull
from forward_shield.py and eva_route.py (shared formulas, never the visual mesh); hazards from the rig proxies and anchors; the
RC-1 cartridge, station, presets, rules and assist gains from data/eva_ops.toml. Values the EVA system leaves PROTOTYPE stay PROTOTYPE;
the suited crew inertia is a box estimate made here and labelled so.

    python3 src/wayfarer/eva_ops.py            # writes data/simulations/wf_eva_ops.json and prints the delta-v parity line
    python3 src/wayfarer/eva_ops.py --check    # exits 1 if the committed file differs from a fresh build

Axes: Godot (x, y, z) = Blender (x, z, -y), for the ship (vehicle frame, +X bow) and for both bodies. Suit body frame: the astronaut
faces +Z, +Y up, +X left, origin between the feet. Drone body frame: nose -Z, dorsal +Y, dock face -Y, +X left. Positions in a body
are measured from that body's mass centre.
"""
import argparse
import itertools
import json
import math
from pathlib import Path
import sys
import tomllib

import eva_route
import eva_ship
import eva_system as ev
import eva_tour
import forward_shield
import front_lances
import ring_bays
import ring_circulation
import ring_crossing
import spec
import vertex_cluster

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'data/simulations/wf_eva_ops.json'
LAYOUT = ROOT/'references/p1_eva_system.json'


def g(p):
    """Blender (x, y, z) -> Godot (x, z, -y)."""
    return [round(p[0], 5), round(p[2], 5), round(-p[1], 5)]


def ship_axes(p):
    """Godot (x, y, z) -> Blender (x, -z, y)."""
    return (p[0], -p[2], p[1])


def sub(a, b):
    return [x-y for x, y in zip(a, b)]


def box_inertia(m, size):
    x, y, z = size
    return [round(m/12*(y*y+z*z), 4), round(m/12*(x*x+z*z), 4), round(m/12*(x*x+y*y), 4)]


def cartridge(c):
    v = ev.DRONE['vessels']; spec_ = dict(n=1, outer_d_m=v['outer_d_m'], length_m=c['vessel_length_m'], wall_m=v['wall_m'])
    t = ev.tank(spec_)
    return dict(c, volume_l=t['volume_l'], n2_kg=t['n2_kg'], usable_kg=t['usable_kg'], wet_kg=round(c['hardware_kg']+t['n2_kg'], 3),
                vessel=spec_, status='PROTOTYPE accessory (data/eva_ops.toml [cartridge]); the canonical suit and drone are unchanged')


def bodies(layout):
    """Suit and drone in Godot body frames from the built layout (Blender suit frame / drone LOCAL frame)."""
    b = ev.budget(); M = ev.MASSES
    crew_kg = M['crew_kg']+M['suit_kg']; pack_kg = M['plss_kg']+M['reserve_hw_kg']+b['suit_reserve']['n2_kg']
    com_s = ev.mass_centre([(crew_kg, tuple(layout['suit_body_com'])), (pack_kg, tuple(layout['suit_pack_centre']))])
    cs = g(com_s); cd = g(layout['drone_com_local'])
    suit_dry = M['crew_kg']+M['suit_kg']+M['plss_kg']+M['reserve_hw_kg']
    suit = dict(id='WAYFARER_EVA_Y155', status='PROTOTYPE, NOT CERTIFIED', dry_kg=round(suit_dry, 3), com_suit_frame=cs,
                inertia_kg_m2=box_inertia(b['suited_crew_wet_kg'], (0.60, 1.78, 0.56)),
                inertia_status='PROTOTYPE estimate made here: uniform box 0.60 x 1.78 x 0.56 m (width, height, depth) of the suited crew; '
                               'no measured suited-crew inertia exists',
                thrust_n=ev.THRUST['suit_n'], reserve=dict(b['suit_reserve'], feed_pa=ev.P['reserve_feed_pressure_pa']),
                nozzles=[dict(name=n['name'], p=[round(v, 5) for v in sub(g(n['p']), cs)], e=g(n['e'])) for n in layout['suit_nozzles']])
    drone = dict(id='WAYFARER_EVA_DRONE', status='PROTOTYPE', dry_kg=b['drone_dry_kg'], com_local=cd,
                 inertia_kg_m2=[round(v, 4) for v in (lambda I: (I[0], I[2], I[1]))(ev.drone_inertia(b['drone_wet_kg']))],
                 inertia_status='eva_system.drone_inertia: uniform slab of the stowed bounding box (conservative low estimate)',
                 thrust_n=ev.THRUST_N, vessels=dict(b['drone_vessels'], feed_pa=ev.P['feed_pressure_pa']), proximity_m=ev.PROP['proximity_m'],
                 near_suit=ev.PROP['near_suit'], approach_speed_max_m_s=ev.PROP['approach_speed_max_m_s'],
                 nozzles=[dict(name=n['name'], p=[round(v, 5) for v in sub(g(n['p']), cd)], e=g(n['e']), inhibit_near_suit=n['inhibit_near_suit'])
                          for n in layout['drone_nozzles']],
                 arms={K: dict(role=a['role'], shoulder_local=g((a['side']*a['shoulder_x_m'], a['shoulder_y_m'], 0.0)),
                               reach_m=round(a['l_upper_m']+a['l_fore_m']+a['l_wrist_m'], 3), tip_force_n=a['tip_force_n']) for K, a in ev.ARMS.items()})
    # the docked drone pose in the suit frame: Blender 4x4 (suit frame <- drone LOCAL) -> Godot basis columns and origin
    Mb = layout['dock_matrix']; C = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]          # Godot = C @ Blender
    R = [[Mb[i][j] for j in range(3)] for i in range(3)]
    Rg = [[sum(C[i][k]*R[k][l]*C[j][l] for k in range(3) for l in range(3)) for j in range(3)] for i in range(3)]   # C R C^T
    dock = dict(origin=g([Mb[i][3] for i in range(3)]), basis_columns=[[round(Rg[i][j], 6) for i in range(3)] for j in range(3)],
                note='drone body frame (LOCAL) in the suit frame while docked, from SOCKET_DRONE_DOCK of the built system scene')
    return suit, drone, dock


def alloc_table(nozzles, thrust, com, iters=4000):
    """Per signed pure axis, the valve duty cycles that give a unit wrench along it (1 N, or 0.3 N m as in eva_system.authority_cols), by
    the canonical non-negative least squares (eva_system.nnls). Godot body frame; positions already measured from the mass centre `com`.
    The runtime mixes these columns linearly and scales the mix down if any duty passes 1 (the allocation keeps its direction)."""
    cols = ev.wrench_matrix([(tuple(n['p']), tuple(n['e'])) for n in nozzles], thrust, com)
    out = {}
    for i, nm in enumerate(ev.AXES):
        for sg in (1, -1):
            unit = 1.0 if i < 3 else 0.3; target = [0.0]*6; target[i] = sg*unit
            x, err = ev.nnls(cols, target, iters); peak = max(x) if x else 0.0; ok = err < 0.02*unit and peak > 0
            out[('+' if sg > 0 else '-')+nm] = dict(ok=ok, max=round(unit/peak, 4) if ok else 0.0, duty_per_unit=[round(v/unit, 6) for v in x] if ok else [0.0]*len(x),
                                                   residual=round(err, 5))
    return out


def tables(suit, drone, dock):
    """The four flight configurations of the canonical study, each with its own nozzle set and mass centre (Godot body frames)."""
    d_all = drone['nozzles']; d_near = [n for n in d_all if not n['inhibit_near_suit']]
    b = ev.budget(); m_s = b['suited_crew_wet_kg']; m_d = b['drone_wet_kg']
    B = dock['basis_columns']; o = dock['origin']; cs = suit['com_suit_frame']
    to_suit = lambda v: [B[0][i]*v[0]+B[1][i]*v[1]+B[2][i]*v[2] for i in range(3)]
    # docked: drone nozzles (live set) in the suit frame measured from the suit's mass centre, then the pair's mass centre
    cd_suit = [o[i]+to_suit(drone['com_local'])[i]-cs[i] for i in range(3)]          # drone CoM from the suit CoM, suit frame
    pair = [cd_suit[i]*m_d/(m_s+m_d) for i in range(3)]                             # pair CoM from the suit CoM
    docked = [dict(name=n['name'], p=[round(o[i]+to_suit([n['p'][k]+drone['com_local'][k] for k in range(3)])[i]-cs[i]-pair[i], 5) for i in range(3)],
                   e=[round(v, 6) for v in to_suit(n['e'])]) for n in d_near]
    z = (0.0, 0.0, 0.0)
    return dict(
        drone_free=dict(nozzles=[n['name'] for n in d_all], axes=alloc_table(d_all, ev.THRUST_N, z), thrust_n=ev.THRUST_N),
        drone_near_suit=dict(nozzles=[n['name'] for n in d_near], axes=alloc_table(d_near, ev.THRUST_N, z), thrust_n=ev.THRUST_N),
        docked=dict(nozzles=[n['name'] for n in docked], axes=alloc_table(docked, ev.THRUST_N, z), thrust_n=ev.THRUST_N, nozzle_layout=docked,
                    pair_com_from_suit_com=[round(v, 5) for v in pair], drone_com_from_suit_com=[round(v, 5) for v in cd_suit],
                    feed='drone vessels (suit reserve isolated: one propulsion system at a time)'),
        suit_reserve=dict(nozzles=[n['name'] for n in suit['nozzles']], axes=alloc_table(suit['nozzles'], ev.THRUST['suit_n'], z), thrust_n=ev.THRUST['suit_n'],
                          feed='dock line first (drone or RC-1 cartridge, check valves), then the reserve'))


def backpack(c, suit):
    """The MMU-class flight backpack (data/eva_ops.toml [backpack]) as worn: its 24 nozzles (three at each of eight corners, as on NASA's MMU),
    the mass centre and inertia of the pair, and the pair's allocation. Suit body frame; positions from the pair's mass centre."""
    n2 = c['tanks']*c['tank_n2_kg']; usable = n2*ev.P['usable_fraction']; dry = c['loaded_kg']-n2; w, h, d = c['size_m']
    suit_kg = suit['dry_kg']+suit['reserve']['n2_kg']; from_suit = sub(c['centre_suit_m'], suit['com_suit_frame'])
    com = [v*c['loaded_kg']/(suit_kg+c['loaded_kg']) for v in from_suit]; centre = sub(from_suit, com); nozzles = []
    for sx in (1, -1):
        for sy in (1, -1):
            for sz in (1, -1):
                corner = [round(centre[0]+sx*w/2, 5), round(centre[1]+sy*h/2, 5), round(centre[2]+sz*d/2, 5)]
                for axis, exhaust in (('X', [sx, 0, 0]), ('Y', [0, sy, 0]), ('Z', [0, 0, sz])):
                    nozzles.append(dict(name=f"MMU_{'LR'[sx < 0]}{'UD'[sy < 0]}{'FA'[sz < 0]}_{axis}", p=corner, e=exhaust))
    offset2 = lambda m, r: [m*(r[1]**2+r[2]**2), m*(r[0]**2+r[2]**2), m*(r[0]**2+r[1]**2)]
    inertia = [round(sum(k), 4) for k in zip(suit['inertia_kg_m2'], offset2(suit_kg, com), box_inertia(c['loaded_kg'], (w, h, d)), offset2(c['loaded_kg'], centre))]
    dv_m_s = dv(suit_kg+c['loaded_kg'], usable, ev.P['isp_s']*ev.G0)
    return dict(id=c['id'], status=c['status'], size_m=c['size_m'], centre_suit_m=c['centre_suit_m'], dry_kg=round(dry, 3),
                gas=dict(n2_kg=n2, usable_kg=round(usable, 4), feed_pa=c['feed_pa'], tanks=c['tanks']), com_from_suit_com=[round(v, 5) for v in com],
                inertia_kg_m2=inertia, inertia_status='PROTOTYPE estimate: uniform boxes for the suited crew and the backpack, about their common mass centre',
                worn_kg=round(suit_kg+c['loaded_kg'], 3), dv_m_s=round(dv_m_s, 3), nozzle_layout=nozzles,
                allocation=dict(nozzles=[n['name'] for n in nozzles], axes=alloc_table(nozzles, c['thrust_n'], (0.0, 0.0, 0.0)), thrust_n=c['thrust_n']))


def refill(c, worn, drone_kg):
    """The personal drone's refill (data/eva_ops.toml [refill]): the bottle pair it carries, taken from the backpack's own published mass."""
    pair_kg = worn['gas']['tanks']*c['bottle_kg']; full_kg = pair_kg+worn['gas']['n2_kg']
    return dict(status='PROTOTYPE; the nitrogen the ship can spare for refills is OPEN', **c, empty_pair_kg=pair_kg, full_pair_kg=round(full_kg, 3),
                flight_usable_kg=round(c['flight_n2_kg']*ev.P['usable_fraction'], 4), loaded_drone_kg=round(drone_kg+full_kg+c['flight_n2_kg']+c['flight_bottle_kg'], 3))


FUEL_NAMES = dict(He3='HELIUM-3', D2='DEUTERIUM', H2='HYDROGEN')


def tank_names(s):
    """Every propellant tank's painted name (its number and what is in it), its axis in Godot axes and the way its outer side faces."""
    out = []
    for p in (p for p in eva_ship.solids(s) if p['part'] == 'tank'):
        number, fuel = p['id'].removeprefix('Fuel_Tank_').split('_'); _, y, z = p['a']; off_axis = math.hypot(y, z)
        out.append(dict(name=f'TANK {number}  {FUEL_NAMES[fuel]}', a=g(p['a']), b=g(p['b']), radius_m=p['radius_m'], outward=g((0.0, y/off_axis, z/off_axis))))
    return out


def solids(s):
    """The ship's solid parts (eva_ship.py) in Godot axes, one line each: tubes as `ax ay az bx by bz radius`."""
    parts = eva_ship.solids(s); tubes = {}
    for p in parts:
        if p['kind'] in ('capsule', 'cylinder'):
            tubes.setdefault(p['part'], {}).setdefault(p['kind'], []).append(' '.join(f'{v:.2f}' for v in (*g(p['a']), *g(p['b']), p['radius_m'])))
    discs = [dict(id=p['id'], part=p['part'], x=[round(p['x0'], 3), round(p['x1'], 3)], r=[round(p['r0'], 3), round(p['r1'], 3)], rotor=p['rotor'])
             for p in parts if p['kind'] == 'disc']
    boxes = [dict(id=p['id'], part=p['part'], centre=g(p['centre']), axes=[g(a) for a in p['axes']], size=[round(v, 3) for v in p['size']])
             for p in parts if p['kind'] == 'box']
    return dict(status='PROTOTYPE collision proxies from the shared formulas (src/wayfarer/eva_ship.py), never the visual mesh', tubes=tubes, discs=discs, boxes=boxes)


def tour(s, c, net):
    """The flight round the ship: stops, flight lanes and speeds (src/wayfarer/eva_tour.py), Godot axes."""
    return dict(status='PROTOTYPE training flight; FLIGHT_EVA stays HOLD', speeds_m_s=c['speeds_m_s'], start_speed=c['start_speed'], fast_forward=c['fast_forward'],
                reach_m=c['reach_m'], path_clearance_m=c['path_clearance_m'], exit_clearance_m=c['exit_clearance_m'],
                stops=[dict(id=q['id'], title=q['title'], caption=q['caption'], node=net['stop_node'][q['id']], p=g(net['nodes'][net['stop_node'][q['id']]]), look=g(q['look']))
                       for q in eva_tour.stops(s, c)],
                nodes=[' '.join(f'{v:.2f}' for v in g(p)) for p in net['nodes']], edges=[f'{i} {j}' for i, j in net['edges']])


def transport(c, ways, rider_kg):
    """The transport drone (data/eva_ops.toml [transport]): its mass and nitrogen, the thrust that stays balanced with the rider at its front, and its ways."""
    vessels = ev.tank(c['vessels']); dry_kg = sum(c['dry_parts_kg'].values()); empty_kg = dry_kg+vessels['n2_kg']; loaded_kg = empty_kg+rider_kg
    centre_z = c['feet_m'][2]*rider_kg/loaded_kg; lever = c['thruster_corners_m'][2]
    balanced_n = 4*c['thruster_n']/(1+abs(centre_z)/lever)
    keep = ('id', 'status', 'deck_m', 'centre_above_deck_m', 'body_radius_m', 'clearance_m', 'feet_m', 'bed_m', 'bed_height_m', 'payload_max_kg', 'thruster_n', 'thruster_corners_m',
            'top_speed_m_s', 'near_speed_m_s', 'rise_speed_m_s', 'brake_fraction', 'turn_rate_deg_s', 'turn_accel_deg_s2', 'waits_below_m', 'backs_off_m',
            'fast_forward_coming', 'fast_forward_riding', 'refill_s', 'return_margin')
    return dict({k: c[k] for k in keep}, vessels=dict(c['vessels'], **vessels), dry_kg=dry_kg, loaded_kg=round(loaded_kg, 1), thrust_n=round(balanced_n, 1),
                feed_pa=ev.P['feed_pressure_pa'], cradle=dict(c['cradle'], out=g(ways['out'])),
                ways=dict(nodes=[' '.join(f'{v:.2f}' for v in g(p)) for p in ways['nodes']], edges=[f'{i} {j}' for i, j in ways['edges']],
                          hatch=ways['hatch'], moored=ways['moored'], closed=ways['closed']))


def engines(s):
    """Where the runtime draws the engines' light: the exhaust and the hot armour of the shared effect definition, metres aft of each exit."""
    effect = {e['name']: e for e in vertex_cluster.engine_effects(s)}; plume, face = effect['FX_PLUME'], effect['FX_HOT_SHIELD_FACE']; exit_x = plume['origin'][0]
    rings = [e for name, e in effect.items() if name.startswith('FX_HOT_') and e['shape'] == 'torus']
    colour = lambda name: [round(c, 3) for c in effect[name]['color']]
    return dict(status='SPECULATIVE display; the colours are not a spectrum',
                exits=[dict(p=g(vertex_cluster.to_ship(pl, plume['origin'])), aft=g([-c for c in pl['axes'][0]])) for pl in vertex_cluster.placements(s)],
                plume_profile_m=[[round(-x, 3), round(r, 3)] for x, r in plume['profile']],
                hot_rings=[dict(aft_m=round(exit_x-e['x'], 3), r_m=round(e['R'], 3), half_width_m=round(e['a'], 3)) for e in rings],
                hot_face=dict(aft_m=round(exit_x-face['center'][0], 3), r_m=round(face['radius'], 3)),
                colors=dict(plume=colour('FX_PLUME'), burn=colour('FX_BURN_CORE'), hot=colour('FX_HOT_SHIELD_FACE')))


def anchor_at(route, from_hatch_m):
    return min(route['anchors'], key=lambda a: abs(a['x']-route['hatch'][0]-from_hatch_m))['id']


def work_site(s, c):
    site = eva_tour.work_site(s, c)
    return dict(status='PROTOTYPE training fixtures, drawn by the runtime only', component=c['tank'], approach=g(site['approach']),
                fixtures=[dict(p=g(p), n=g(n)) for p, n in site['fixtures']])


def brow_inspection(s, space, c, handrail_dx):
    """The Bow Shield fixture that the drone inspects and its way there from the handrail (src/wayfarer/eva_tour.py), Godot axes."""
    site = eva_tour.brow_site(s, space, c, handrail_dx); grips = forward_shield.brow_panel_fixture_grips(s)
    ahead = itertools.takewhile(lambda name: name != c['assembly'], grips)
    return dict(status='PROTOTYPE training task on a real handling fixture; FLIGHT_EVA stays HOLD', component=c['assembly'],
                fixture=sum(len(grips[name]) for name in ahead)+c['fixture'], p=g(site['p']), standoff=g(site['way'][-1]), way=[g(p) for p in site['way']],
                way_clearance_m=c['way_clearance_m'], cruise_m_s=c['cruise_m_s'], corner_m_s=c['corner_m_s'])


def ring_exit(s, c, end, allocation, worn, budget):
    """The way between ring A's roof hatch and the main airlock (src/wayfarer/ring_crossing.py), Godot axes: a knot is `rail point, ahead, away`,
    the ones on the ring from the ring's centre at its index. The aids are what somebody who let go could still use."""
    plan = ring_crossing.plan(s, c, ship_axes(end['p'])); hatch = ring_crossing.roof_hatch(s, c)
    knots = lambda rows: [' '.join(f'{v:.4f}' for q in row for v in g(q)) for row in rows]
    aid = lambda id_, dv_m_s, axes, kg: dict(id=id_, dv_m_s=round(dv_m_s, 3), push_m_s2=round(axes['+Fz']['max']/kg, 4))
    kg = budget['suited_crew_wet_kg']; land = plan['still'][0]; speed = abs(plan['rate_rad_s'])*(c['hoop_r_m']+c['body_off_rail_m'])
    return dict(status='PROTOTYPE, SIMULATION_ONLY; the rails are drawn by the runtime only. Emergency and practice: stopping the ring stays the fallback',
                rotor=f"WF.ROTOR.{c['rotor']}", centre_x_m=plan['centre_x_m'], rate_rad_s=plan['rate_rad_s'], spoke_deg=ring_crossing.spoke_stands_deg(s, c),
                hatch=dict(p=g(ring_crossing.along_ship(hatch['u_m'], plan['let_go']['roof_r_m'], hatch['deg'])), out=g(ring_crossing.minus(ring_crossing.out(hatch['deg']))), clear_m=hatch['clear_m'],
                           cover=f"{hatch['object']}_Hatch_Cover", wheel=f"{hatch['object']}_Hatch_Wheel", slides_rad=hatch['slides_rad']),
                roof=[g(p) for p in plan['roof']], ring=knots(plan['ring']), still=knots(plan['still']), step=dict(lands_deg=c['step_lands_deg'], takes_s=c['step_over_s'],
                arms_take_n=round(kg*speed/c['step_over_s'], 1)), hoop=dict(x_m=land[0][0], r_m=c['hoop_r_m']), body_off_rail_m=c['body_off_rail_m'], strap_m=c['strap_m'], fast_forward=c['fast_forward'],
                ends_at=end['id'], room=ring_exit_room(s, c['rotor'], hatch), let_go=plan['let_go'],
                aids=[aid('JETS', budget['dv_suit_reserve_alone_m_s'], allocation['suit_reserve']['axes'], kg), aid('DRONE', budget['dv_docked_drone_gas_m_s'], allocation['docked']['axes'], budget['docked_kg']),
                      aid('BACKPACK', worn['dv_m_s'], worn['allocation']['axes'], worn['worn_kg'])])


def ring_exit_room(s, ring, hatch):
    """The room under the hatch with the ring at its index: where the feet of its suits stand (detail pack ring_a_exit), which way each one looks, and the deck below the hatch."""
    room = s['detail_packs']['ring_a_exit']['params']['exit']; floor_r = ring_circulation.floor_r(s)
    bay_deg = ring_crossing.at_index_deg(s, ring, next(q['at_deg'] for q in ring_bays.places(s, ring) if q['id'] == room['place']))

    def stand(q):
        turn, deg = math.radians(q['face_deg']), bay_deg+math.degrees((room['middle_m']+q['along_m'])/floor_r)
        looks = ring_crossing.mix((-math.cos(turn), ring_crossing.AXIS), (-math.sin(turn), ring_crossing.spinward(deg)))
        return dict(at=g(ring_crossing.along_ship(q['u_m'], floor_r, deg)), looks=g(looks))
    return dict(place=room['place'], under_the_hatch=g(ring_crossing.along_ship(hatch['u_m'], floor_r, hatch['deg'])), stands=[stand(q) for q in room['stands']])


def ship(s):
    """Brow, truss, body and hull route in Godot axes from the shared formulas."""
    st = forward_shield.stations(s); p = forward_shield.prototype(s); R = st['shield_r']
    prof = [0.0, st['hub_opening_r'], st['cone_r']]+[st['cone_r']+(R-st['cone_r'])*k/8 for k in range(1, 9)]
    face = [[round(r, 4), round(forward_shield.face_x_at(s, r), 4), round(forward_shield.skin_aft_at(s, r), 4)] for r in prof]
    member_r = forward_shield.truss(s)['member_radius']; segs = [[g(m['a']), g(m['b'])] for m in eva_ship.bow_truss(s)]
    fixtures = [g(p) for grips in forward_shield.brow_panel_fixture_grips(s).values() for p in grips]
    rt = eva_route.runtime(ROOT)
    route = {k: rt[k] for k in ('mode', 'modes', 'flight', 'configuration', 'rail_up', 'hatch', 'runs', 'rail_radius_m', 'rail_azimuth_deg', 'anchors',
                                'collider', 'tether_reach_m', 'tether_reach_status', 'ring_sweep', 'suit_sweep_radius_m')}
    route['holds'] = {k: dict(p=h['p'], status=h['status'], flight=h['flight']) for k, h in rt['holds'].items()}
    return dict(axes='Godot (x, z, -y) of the vehicle frame; radii about the ship axis +X',
                shield=dict(radius_m=R, face_profile_r_xface_xskinaft=face, truss_aft_rim_x=st['truss_aft'], truss_aft_hub_x=st['truss_aft_hub'],
                            spine_end_x=st['spine_end'], hub_r=st['hub_r'], lance=dict(x0=st['face'], x1=st['lance_tip'], r0=forward_shield.lance_radius_at(s, st['face']),
                                                                                     r1=p['lance_tip_radius_m'], axes_yz=[[round(q['y'], 4), round(q['z'], 4)] for q in front_lances.axes(s)]),
                            truss_member_radius_m=member_r, truss_segments=segs, fixtures=fixtures,
                            fixture_status='S04 Bow Shield panel handling fixtures on the skin aft face (forward_shield.brow_panel_fixtures, PROTOTYPE)',
                            service_rule='Bow Shield service only from the protected aft side (14 regenerative_brow, 50!AG-A02); the ram face is never a work site'),
                route=route)


def _through(keys, share):
    """Catmull-Rom through the key rows at `share` (0..1 of the way along the rows)."""
    at = share*(len(keys)-1); i = min(int(at), len(keys)-2); f = at-i
    a, b, c, d = (keys[max(0, min(len(keys)-1, k))] for k in (i-1, i, i+1, i+2))
    return [0.5*(2*q+(r-p)*f+(2*p-5*q+4*r-w)*f*f+(3*q-p-3*r+w)*f**3) for p, q, r, w in zip(a, b, c, d)]


def passage(c, route, cabin_kpa, step_m=0.05):
    """The way out through the EVA airlock: chamber, hatches and pressures, and its handrail as rows [u, radius, forward, lean], where u is
    the outside rail's own x at the far end and falls by the rail's length on the way in."""
    fine = [_through(c['rail'], k/2000) for k in range(2001)]; run = [0.0]
    for a, b in zip(fine, fine[1:]):
        run.append(run[-1]+math.hypot(b[0]-a[0], b[1]-a[1]))
    joins_x = route['hatch'][0]+c['rail'][-1][1]; rows = math.ceil(run[-1]/step_m); rail = []
    for k in range(rows+1):
        i = min(range(len(run)), key=lambda j: abs(run[j]-run[-1]*k/rows)); r, forward, lean = fine[i]
        rail.append([round(joins_x-run[-1]+run[i], 4), round(r, 4), round(forward, 4), round(math.radians(lean), 4)])
    u_at = lambda r: min(rail, key=lambda q: abs(q[1]-r)+(9.0 if q[2] > 0.95 else 0.0))[0]
    fitting = route['collider']['fitting']; keep = {k: v for k, v in c.items() if k not in ('rail', 'handholds_r_m')}
    return dict(keep, status='PROTOTYPE training passage; SP-11 lock size, doors and cycle OPEN; FLIGHT_EVA stays HOLD', cabin_kpa=cabin_kpa,
                x=fitting['x'], theta_deg=fitting['theta_deg'], shell_radius_m=fitting['radius_m'], shell_r_m=[fitting['r_inner'], fitting['r_outer']],
                rail=[' '.join(f'{v:g}' for v in q) for q in rail], joins_u=rail[-1][0], suit_up_u=u_at(c['suit_up_r_m']), handholds_u=[u_at(r) for r in c['handholds_r_m']])


def hazards(rig, sh, route, s):
    """Keep-out volumes (Godot axes): from the rig proxies and anchors and the route's ring sweep. Warning-and-recovery only."""
    A = {a['name']: a for a in rig['anchors']}; out = []
    for p in rig['proxies']:
        n = p['name']
        if p['shape'] == 'box' and n.startswith('WF_SIMPROXY_RADIATOR'):
            a = A[p['anchor']]; c = p['center_m']
            w = [a['position_m'][i]+c[0]*a['axis'][i]+c[1]*a['side'][i]+c[2]*a['up'][i] for i in range(3)]
            out.append(dict(id=n.replace('WF_SIMPROXY_', ''), kind='box', centre=g(w), axis=g(a['axis']), side=g(a['side']), up=g(a['up']),
                            size=p['size_m'], label='Radiator blade: hot surface, do not approach'))
    for b in eva_ship.blades(s):
        if b['id'].startswith('Radiator_Zone'):
            out.append(dict(id=b['id'].upper(), kind='box', centre=g(b['centre']), axis=g(b['axes'][0]), side=g(b['axes'][1]), up=g(b['axes'][2]), size=b['size'],
                            label='Radiator plate: warm surface, do not approach'))
    rs = route['ring_sweep']
    out.append(dict(id='RING_SWEEP', kind='annulus', x0=rs['x0'], x1=rs['x1'], r_in=6.5, r_out=rs['r_outer'],
                    label='Habitat rings: rotating structure, keep out'))
    for a in rig['anchors']:
        if a['name'].startswith('WF_SIM_EYE_FACET'):
            out.append(dict(id=a['name'].replace('WF_SIM_', ''), kind='sphere', centre=g(a['position_m']), r=4.0,
                            label='EYE optics: sensitive, keep plumes and hands off'))
    L = sh['shield']['lance']
    out.append(dict(id='DUST_LANCE', kind='cylinder_x', x0=L['x0'], x1=L['x1'], r=L['r0']+1.0, label='Dust Lance and field zone: keep out'))
    out.append(dict(id='RAM_FACE', kind='ahead_of_face', label='Bow Shield ram face: exposed to incoming dust in flight; training simulation only',
                    operational=False))
    th = next(a for a in rig['anchors'] if a['name'] == 'WF_SIM_THRUST_CENTER')['position_m'][0]
    out.append(dict(id='DRIVE_PLUME', kind='behind_x', x=th-8.0, label='Drive exhaust: lethal, keep out'))
    return out


def mag_boots(m, route, s, root=ROOT):
    """LOCO-002: the magnetic-boot walkway and limits (data/eva_ops.toml [mag_boots]) with the gait the suit clips were made with
    (data/eva_suit.toml [mag_gait]). Godot angles: a point at radius r and angle phi about +X is (x, r cos phi, r sin phi); the walkway lies
    at the rail line's angle minus the offsets (away from the hatch side), its length measured from the hatch."""
    up = route['rail_up']; phi_rail = math.atan2(up[2], up[1]); hatch_x = route['hatch'][0]
    gait = tomllib.loads((root/'data/eva_suit.toml').read_text())['mag_gait']
    lo, hi = (phi_rail-math.radians(d) for d in m['walkway_offset_deg'])
    phi_s = phi_rail-math.radians(m['start_offset_deg'])
    x0, x1 = (round(hatch_x+d, 3) for d in m['walkway_from_hatch_m']); start_x = round(hatch_x+m['start_from_hatch_m'], 3)
    anchor = min(route['anchors'], key=lambda a: abs(a['x']-start_x))
    placement = ('walkway_from_hatch_m', 'walkway_offset_deg', 'start_from_hatch_m', 'start_offset_deg')
    return dict({k: v for k, v in m.items() if k not in placement}, walkway_x_m=[x0, x1], start_x_m=start_x,
                walkway_phi_rad=[round(min(lo, hi), 6), round(max(lo, hi), 6)], start_phi_rad=round(phi_s, 6),
                surface_r_m=round(max(eva_route.body_radius(s, x0+(x1-x0)*k/40) for k in range(41)), 4), tether_anchor=anchor['id'],
                gait=dict(gait, source='data/eva_suit.toml [mag_gait]'),
                note='PROTOTYPE mechanism; FLIGHT_EVA HOLD. The plate is drawn by the runtime only; the engineering model is unchanged.')


def build(root=ROOT, layout_path=LAYOUT):
    s = spec.load(root)[0]
    rep = json.loads(Path(layout_path).read_text()); layout = rep['runtime_layout']
    ops = tomllib.loads((root/'data/eva_ops.toml').read_text()); rig = json.loads((root/'data/simulations/wf_sim_rig.json').read_text())
    suit, drone, dock = bodies(layout); b = ev.budget(); sh = ship(s); alloc = tables(suit, drone, dock)
    worn = backpack(ops['backpack'], suit); hold_id = anchor_at(sh['route'], ops['exit']['hold_from_hatch_m'])
    hold = next(a for a in sh['route']['anchors'] if a['id'] == hold_id)
    net, space = eva_tour.network(s, ops['tour'], ops['exit']['hold_from_hatch_m'])
    cabin_kpa = tomllib.loads((root/'data/eva_suit.toml').read_text())['telemetry']['cabin_pressure_kpa']['value']
    modes = {}
    for k, m in ops['modes'].items():
        a_g = m['accel_g'] if 'accel_g' in m else rig['dynamics']['modes'][m['rig_mode']]['demo_ship_accel_g']
        modes[k] = dict(m, accel_g=a_g, source=('wf_sim_rig.json dynamics.modes.'+m['rig_mode']) if 'rig_mode' in m else 'eva_drone.toml gas.burn_g')
    return dict(contract='wf_eva_ops v1', status='PROTOTYPE / TRAINING SIMULATION', generated_by='src/wayfarer/eva_ops.py',
                sources=['data/eva_suit.toml', 'data/eva_drone.toml', 'src/wayfarer/eva_system.py', 'references/p1_eva_system.json runtime_layout',
                         'src/wayfarer/forward_shield.py', 'src/wayfarer/eva_route.py', 'src/wayfarer/eva_ship.py', 'src/wayfarer/eva_tour.py', 'src/wayfarer/ring_crossing.py',
                         'data/simulations/wf_sim_rig.json', 'data/eva_ops.toml'],
                gas=dict(isp_s=ev.P['isp_s'], g0=ev.G0, ve_m_s=round(ev.P['isp_s']*ev.G0, 4), tank_pressure_pa=ev.P['tank_pressure_pa'],
                         usable_fraction=ev.P['usable_fraction'], n2_density_kg_m3=b['n2_density_kg_m3']),
                suit=suit, drone=drone, dock=dock, allocation=alloc, cartridge=cartridge(ops['cartridge']), station=ops['station'], modes=modes,
                rules=ops['rules'], assist=ops['assist'], easy_flight=ops['easy_flight'], mag_boots=mag_boots(ops['mag_boots'], sh['route'], s, root),
                backpack=worn, refill=refill(ops['refill'], worn, b['drone_wet_kg']),
                transport=transport(ops['transport'], eva_tour.transport_ways(s, space, ops['tour'], ops['exit']['hold_from_hatch_m'], net, ops['transport']), worn['worn_kg']),
                ring_exit=ring_exit(s, ops['ring_exit'], hold, alloc, worn, b),
                passage=passage(ops['passage'], sh['route'], cabin_kpa), tour=tour(s, ops['tour'], net),
                exit={k: anchor_at(sh['route'], ops['exit'][f'{k}_from_hatch_m']) for k in ('hold', 'first_goal')},
                first_flight=dict(surface_goal=anchor_at(sh['route'], ops['first_flight']['surface_goal_from_hatch_m'])), work_site=work_site(s, ops['work_site']),
                brow_inspection=brow_inspection(s, space, ops['brow_inspection'], ops['first_flight']['surface_goal_from_hatch_m']), engines=engines(s), tank_names=tank_names(s),
                budget={k: b[k] for k in ('drone_wet_kg', 'suited_crew_wet_kg', 'docked_kg', 'dv_drone_alone_m_s', 'dv_docked_drone_gas_m_s',
                                          'dv_suit_reserve_alone_m_s', 'total_impulse_drone_ns', 'total_impulse_reserve_ns')},
                ship=dict(sh, solids=solids(s)), hazards=hazards(rig, sh, sh['route'], s), standard_gravity_m_s2=rig['dynamics']['standard_gravity_m_s2'])


def dv(m0, mp, ve):
    return ve*math.log(m0/(m0-mp))


def parity(pkg):
    """Delta-v from the package's own masses and tanks (what the runtime integrates) against the canonical budget."""
    ve = pkg['gas']['ve_m_s']; s = pkg['suit']; d = pkg['drone']
    suit_wet = s['dry_kg']+s['reserve']['n2_kg']; drone_wet = d['dry_kg']+d['vessels']['n2_kg']
    got = dict(dv_drone_alone_m_s=dv(drone_wet, d['vessels']['usable_kg'], ve),
               dv_docked_drone_gas_m_s=dv(drone_wet+suit_wet, d['vessels']['usable_kg'], ve),
               dv_suit_reserve_alone_m_s=dv(suit_wet, s['reserve']['usable_kg'], ve))
    return {k: (round(v, 3), pkg['budget'][k]) for k, v in got.items()}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--check', action='store_true'); ap.add_argument('--layout', type=Path, default=LAYOUT)
    ap.add_argument('--out', type=Path, default=OUT); a = ap.parse_args()
    text = json.dumps(build(ROOT, a.layout), indent=1)+'\n'
    if a.check:
        ok = a.out.exists() and a.out.read_text() == text
        print('WF_EVA_OPS', 'CURRENT' if ok else 'STALE'); sys.exit(0 if ok else 1)
    a.out.write_text(text); pkg = json.loads(text)
    print('WF_EVA_OPS', a.out.relative_to(ROOT) if a.out.is_relative_to(ROOT) else a.out, len(text), 'bytes', json.dumps(parity(pkg)))


if __name__ == '__main__':
    main()
