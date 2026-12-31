"""The way between a spinning habitat ring's roof hatch and the main airlock, and what happens to somebody who lets go on it.
PROTOTYPE, SIMULATION_ONLY; standard library only. Placements in data/eva_ops.toml [ring_exit], the rest from the shared formulas.

    python3 src/wayfarer/ring_crossing.py      # lengths, clearances and the let-go table

Ship frame, metres, +X bow, +Z dorsal; azimuth about the ship axis from +Y towards +Z. The part on the ring is given from the ring's
centre as the ship is modelled, with the ring at its index, and turns with it. A knot is (rail point, ahead, away): the body lies along `ahead`, its back towards `away`.
"""
import math
import tomllib
from pathlib import Path

import architecture
import crew_dynamics
import crew_transfer
import eva_ship
import forward_shield
import habitat_ring
import hull_geometry
import ring_bays
import rotor_interface

ROOT = Path(__file__).resolve().parents[2]
AXIS = (1.0, 0.0, 0.0)


def out(deg):
    a = math.radians(deg)
    return (0.0, math.cos(a), math.sin(a))


def spinward(deg):
    a = math.radians(deg)
    return (0.0, -math.sin(a), math.cos(a))


def mix(*terms):
    return tuple(sum(k*v[i] for k, v in terms) for i in range(3))


def minus(v):
    return mix((-1.0, v))


def unit(v):
    n = math.hypot(*v)
    return tuple(c/n for c in v)


def along_ship(x, r, deg, beside=0.0):
    return mix((x, AXIS), (r, out(deg)), (beside, spinward(deg)))


def rate(s, c):
    return crew_dynamics.ring_sign(s, c['rotor']-1)*habitat_ring.omega(s)


def spoke(s, c):
    spokes = [k for k in habitat_ring.spokes(s) if k['ring'] == c['rotor'] and k['side'] > 0]
    return min(spokes, key=lambda k: abs(math.degrees(k['angle'])-c['spoke_deg']))


def at_index_deg(s, rotor, ring_deg):
    return ring_deg+s['prototype']['rotor_phase_deg'][rotor-1]


def spoke_stands_deg(s, c):
    return at_index_deg(s, c['rotor'], c['spoke_deg'])


def roof_hatch(s, c):
    hatch = ring_bays.roof_hatch(s, c['rotor'])
    return dict(hatch, deg=at_index_deg(s, c['rotor'], hatch['deg']))


def roof_way(s, c):
    """Where the boots go on the ring's inner hoop: from beside the hatch to the foot of the spoke's forward rail."""
    k = spoke(s, c); r = k['r1']; hatch = roof_hatch(s, c); start_deg = hatch['deg']-math.degrees(c['start_beside_hatch_m']/r)
    foot_u = k['u']+k['radius']+c['rail_stand_off_m']+c['body_off_rail_m']
    return [along_ship(hatch['u_m'], r, start_deg), along_ship(foot_u, r, spoke_stands_deg(s, c))]


def spoke_rail(s, c):
    k = spoke(s, c); begins_r_m = k['r1']-c['rail_begins_over_roof_m']; a = spoke_stands_deg(s, c); u = k['u']+k['radius']+c['rail_stand_off_m']; lean = unit(mix((0.45, AXIS), (-1.0, out(a))))
    lean_away = unit(mix((1.0, AXIS), (0.45, out(a)))); straight = (minus(out(a)), AXIS)
    return [(along_ship(u, begins_r_m, a), *straight), (along_ship(u, c['hub_rail_r_m']+2.0, a), *straight),
            (along_ship(c['hub_rail_u_m'], c['hub_rail_r_m'], a), lean, lean_away)]


def hoop_x(s, c):
    x = next(r['x'] for r in rotor_interface.rotors(s) if r['index'] == c['rotor'])
    return x+sum(s['rotor_interface']['fluid_coupling']['stator_u_m'])/2


def slot_x(s):
    """Midway between the two rims' sweeps."""
    a, b = sorted(habitat_ring.centers(s)[:2])
    return (a+b)/2


def keel(s, c):
    """The thrust collar's two chords on the line's azimuth: radius from the axis and the thickest member's radius."""
    members = [m for m in architecture.hardened_members(s)[0] if m['fam'] == 'collar' and min(math.hypot(*m[p][1:]) for p in ('p0', 'p1')) > habitat_ring.outer(s)]
    near = [m for m in members if abs(math.degrees(math.atan2(m['p0'][2], m['p0'][1]))-c['line_deg']) < 1.0]
    radii = [math.hypot(*m[p][1:]) for m in near for p in ('p0', 'p1')]
    return dict(inner_r_m=min(radii), outer_r_m=max(radii), member_r_m=max(m['r'] for m in near))


def still_rail(s, c, anchor):
    a = c['line_deg']; hub = hoop_x(s, c); mid = slot_x(s); k = keel(s, c); beside = c['keel_beside_m']; r0 = c['hoop_r_m']
    top = k['outer_r_m']+k['member_r_m']+c['keel_clear_m']; hatch = airlock_x(s); hatch_deg = s['prototype']['airlock_angle_deg']
    leave_x = hatch+c['leave_keel_from_hatch_m']; inner = k['inner_r_m']-habitat_ring.outer(s)
    outward, forward = (out(a), spinward(a)), (AXIS, out(a)); knots = []
    for deg in range(round(c['step_lands_deg']), round(a)+4, -5):
        knots.append((along_ship(hub, r0, deg), minus(spinward(deg)), out(deg)))
    knots += [(along_ship(hub+0.1, r0+1.1, a), *outward), (along_ship(mid, habitat_ring.outer(s)-inner, a, beside), *outward),
              (along_ship(mid, k['outer_r_m']+0.5, a, beside+0.1), *outward), (along_ship(mid+1.2, top+0.1, a, beside), *forward), (along_ship(mid+4.0, top, a, beside/2), *forward)]
    foot = along_ship(leave_x, c['descent_ends_r_m'], hatch_deg); edge = along_ship(leave_x, k['outer_r_m']-1.0, a, beside+0.15); down = unit(mix((1, foot), (-1, edge)))
    knots += [(along_ship(leave_x-4.0, top, a, beside/2), *forward), (along_ship(leave_x-1.2, top, a, beside), *forward), (edge, down, AXIS), (foot, down, AXIS), (anchor, AXIS, out(hatch_deg))]
    return knots


def airlock_x(s):
    return next(f['x'] for f in hull_geometry.service_fittings(s) if f['name'] == 'Airlock_EVA')


def body_line(c, knots):
    return [mix((1, p), (c['body_off_rail_m'], away)) for p, _, away in knots]


def length_m(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def _samples(points, step_m=0.1):
    for a, b in zip(points, points[1:]):
        n = max(1, math.ceil(math.dist(a, b)/step_m))
        yield from (mix((1-i/n, a), (i/n, b)) for i in range(n+1))


def _polyline_gap_m(p, points, radius_m):
    """From (u, r) to a swept polyline given as (u, r) too: what turns is a solid of revolution."""
    best = math.inf
    for (u0, r0), (u1, r1) in zip(points, points[1:]):
        du, dr = u1-u0, r1-r0; n2 = du*du+dr*dr; t = 0.0 if n2 == 0 else min(1.0, max(0.0, ((p[0]-u0)*du+(p[1]-r0)*dr)/n2))
        best = min(best, math.hypot(p[0]-u0-t*du, p[1]-r0-t*dr))
    return best-radius_m


def turning_profiles(s):
    """Everything of both rotors that a still body could meet, as (x, r) polylines with a radius: rims, spokes, crew tubes, drums, vestibules."""
    ri = s['rotor_interface']; rows = []
    for rot in rotor_interface.rotors(s):
        j, x = rot['index'], rot['x']; half = habitat_ring.sweep_half(s); v = crew_transfer.vestibule(s, j)
        rim = [(-half, habitat_ring.spokes(s)[0]['r1']), (half, habitat_ring.spokes(s)[0]['r1']), (half, habitat_ring.outer(s)), (-half, habitat_ring.outer(s))]
        rows.append((f'Rim_{j}', [(x+u, r) for u, r in rim+rim[:1]], 0.0))
        rows += [(k['name'], [(x+k['u'], k['r0']), (x+k['u'], k['r1'])], k['radius']) for k in habitat_ring.spokes(s) if k['ring'] == j]
        rows += [(f'Drum_{j}', [(x+u, ri['drum_outer_radius_m']) for u in ri['drum_u_m']], 0.0), (f'Vestibule_{j}', [(x+v['u0'], v['r1']), (x+v['u1'], v['r1'])], 0.0)]
    for q in crew_transfer.rotating(s):
        if 'points' in q:
            rows.append((q['name'], [(p[0], math.hypot(*p[1:])) for p in q['points']], q['radius']))
    return rows


def still_clearances(s, c, knots):
    """The least distance of the suit's mass centre to anything that turns and to the still structure, past the rail's own first and last metres."""
    points = list(_samples(body_line(c, knots))); turning = min((_polyline_gap_m((p[0], math.hypot(*p[1:])), q, r), name) for p in points for name, q, r in turning_profiles(s))
    walked = [p for p in points if math.hypot(*p[1:]) > 9.0]
    solids = [q for q in eva_ship.solids(s) if q['part'] != eva_ship.RING and 'iface' not in q['id']]
    lo, hi = min(p[0] for p in points)-3, max(p[0] for p in points)+3
    solids = [q for q in solids if q['kind'] not in ('capsule', 'cylinder') or max(q['a'][0], q['b'][0]) > lo and min(q['a'][0], q['b'][0]) < hi]
    still = min((eva_ship.distance_m(q, p), q['id']) for p in walked[::3] for q in solids)
    return dict(turning=turning, still=still)


def in_g(s, c, r):
    return habitat_ring.omega(s)**2*r/habitat_ring.G0


def flight(s, r0, r1):
    """Straight on from a circle of radius r0 at its own speed: when and how fast the way crosses r1, and how fast the ring's own part there comes at it."""
    w = habitat_ring.omega(s); v = w*r0; radial = v*math.sqrt(1-(r0/r1)**2); against = w*r1-v*r0/r1
    return dict(after_s=math.sqrt(r1*r1-r0*r0)/v, radial_m_s=radial, onto_the_ring_m_s=math.hypot(radial, against))


def reference_circles(s, c):
    """The four places of the ring exit study (program 376), on their own radii."""
    k = spoke(s, c)
    return dict(HUB=k['r0'], SPOKE=12.0, ROOF_EDGE=k['r1'], RIM=habitat_ring.outer(s))


def let_go(s, c):
    roof = spoke(s, c)['r1']; rim = habitat_ring.outer(s); shade = forward_shield.shield_radius(s); w = habitat_ring.omega(s); rows = []
    for q in c['let_go']:
        meets = 'ROOF' if q['r_m'] < roof and q['u_m'] < habitat_ring.sweep_half(s) else 'OPEN'; there = flight(s, q['r_m'], roof if meets == 'ROOF' else shade)
        rows.append(dict(id=q['id'], u_m=q['u_m'], r_m=q['r_m'], deg=spoke_stands_deg(s, c), speed_m_s=w*q['r_m'], weight_g=in_g(s, c, q['r_m']), stay_m_s2=w*w*q['r_m'], meets=meets,
                         after_s=there['after_s'], onto_the_ring_m_s=there['onto_the_ring_m_s'] if meets == 'ROOF' else None))
    return dict(places=rows, shadow_r_m=shade, roof_r_m=roof, rim_r_m=rim)


def plan(s, c, anchor):
    ring = spoke_rail(s, c); still = still_rail(s, c, anchor)
    return dict(roof=roof_way(s, c), ring=ring, still=still, let_go=let_go(s, c), rate_rad_s=rate(s, c), centre_x_m=habitat_ring.centers(s)[c['rotor']-1])


def settings(root=ROOT):
    return tomllib.loads((root/'data/eva_ops.toml').read_text())['ring_exit']


def main():
    import spec
    s = spec.load(ROOT)[0]; c = settings(); hatch_deg = s['prototype']['airlock_angle_deg']
    p = plan(s, c, along_ship(airlock_x(s)+3.25, 6.65, hatch_deg))
    print('lengths_m', {k: round(length_m([q[0] if k != 'roof' else q for q in p[k]]), 1) for k in ('roof', 'ring', 'still')})
    print('rate_rad_s', p['rate_rad_s'], 'clearances', still_clearances(s, c, p['still']))
    print('reference', {k: (round(habitat_ring.omega(s)*r, 2), round(in_g(s, c, r), 2)) for k, r in reference_circles(s, c).items()})
    for row in p['let_go']['places']:
        print(row)


if __name__ == '__main__':
    main()
