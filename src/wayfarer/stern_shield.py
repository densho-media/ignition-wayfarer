"""The Stern Shield: a cap of the same sphere as the Bow Shield (shield_plates), curved outward to the stern, with a framed round opening for each engine
and for the stern lance. Shapes are drawn in the face frame (x outward from the crown of the cap) and turned to face aft; places are in the ship frame."""
import math
import forward_shield as fsh
import reconciled
import shield_plates

HALVES = 2


def table(s):
    return reconciled.config(s)['stern_shield']


def outer_radius_m(s):
    return table(s)['outer_r_m']


def x_at(s, r):
    """X of the back of the plates at radius r."""
    return table(s)['apex_x_m']+fsh.dome_sag_m(s, r)


def to_ship(s, p):
    """A point of the face frame in the ship frame: half a turn about the dorsal axis."""
    return table(s)['apex_x_m']-p[0], -p[1], p[2]


def port_radius_m(s):
    q = table(s)
    return q['engine_envelope_r_m']+q['port_margin_m']


def ports(s):
    """Round engine openings in the face frame: (y, z, radius) about each engine axis where it crosses the shield."""
    out = []
    for e in reconciled.engine_axes(s):
        x = table(s)['apex_x_m']
        for _ in range(4):
            y, z = reconciled.engine_axis_at(e, x); x = x_at(s, math.hypot(y, z))
        out.append((-y, z, port_radius_m(s)))
    return out


def plates(s):
    """Every plate (shield_plates.fit) with its half (0 the middle plate); one half is the other after half a turn."""
    q = table(s); trimmed_ports = [(y, z, r+q['port_frame_seat_m']) for y, z, r in ports(s)]
    fitted = shield_plates.fit(s, outer_radius_m(s)-q['edge_guard_seat_m'], trimmed_ports, ((0.0, 0.0, q['lance_port_r_m']),))
    return [dict(p, half=0 if p['q'] == p['r'] == 0 else 1 if p['r'] > 0 or p['r'] == 0 and p['q'] > 0 else 2) for p in fitted]


def plates_mesh(s, half):
    everyone = plates(s); mine = [p for p in everyone if p['half'] == half]
    return fsh.merged([shield_plates.plate_mesh(s, p) for p in mine]+[m for m in (shield_plates.lip_mesh(s, p, everyone) for p in mine) if m[1]])


def port_frame_mesh(s):
    """The frame round one engine opening, drawn about local +Y: a raised collar over the trimmed plates, its inner edge drawn back along the engine."""
    q = table(s); radius = math.hypot(*ports(s)[0][:2]); t = fsh.bumper(s)['plate_thickness_m']; w, h, d = q['port_frame_width_m'], q['port_frame_height_m'], q['port_frame_depth_m']
    profile = [(0.0, -d), (0.0, h-0.08), (0.08, h), (w-0.30, h), (w, t+0.01), (w, t-0.02), (0.10, t-0.02), (0.10, -d)]
    return shield_plates.ring_band_mesh(s, (radius, 0.0, port_radius_m(s)), profile, q['port_frame_segments'], q['frame_joint_m'])


def edge_guard_mesh(s):
    q = table(s); t = fsh.bumper(s)['plate_thickness_m']; w, h, d = q['edge_guard_width_m'], q['edge_guard_height_m'], q['edge_guard_depth_m']
    profile = [(0.0, -d), (0.0, h-0.08), (-0.08, h), (-w+0.20, h), (-w, t+0.01), (-w, t-0.02), (-0.10, t-0.02), (-0.10, -d)]
    return shield_plates.ring_band_mesh(s, (0.0, 0.0, outer_radius_m(s)), profile, q['edge_guard_segments'], q['frame_joint_m'])


def lance_collar_mesh(s):
    q = table(s); t = fsh.bumper(s)['plate_thickness_m']; r = q['lance_port_r_m']
    return shield_plates.ring_band_mesh(s, (0.0, 0.0, r), [(-0.03, -0.10), (-0.03, t+0.08), (0.03, t+0.12), (0.16, t+0.12), (0.25, t+0.01), (0.25, t-0.02), (0.03, t-0.02), (0.03, -0.10)], 6, 0.02, 8)


# ---------- the frame that carries the plates, ship frame --------------------------------------------------------------------------------

def _clear_runs(s, r, tube_r):
    """Arcs of a hoop at radius r (degrees) between the engine openings."""
    openings = ports(s); step = 0.5; free = [all(math.hypot(r*math.cos(a)+y, r*math.sin(a)-z) >= radius+tube_r for y, z, radius in openings) for a in (math.radians(k*step) for k in range(720))]
    if all(free):
        return [(0.0, 360.0)]
    starts = [k for k in range(720) if free[k] and not free[k-1]]
    runs = [(k*step, (next(m for m in range(k, k+721) if not free[m % 720])-1)*step) for k in starts]
    return [(a0, a1) for a0, a1 in runs if a1-a0 > 1.0]


def frame(s):
    """Hub ring, hoops broken at the engine openings, four spokes between the openings, posts to the Crown hub and a brace to each spoke: (name, points, radius)."""
    import vertex_cluster
    q = table(s); at = reconciled.at_radius; hub_aft = vertex_cluster.stations(s)['hub_aft']-0.02; r_hub = q['hub_ring']['r_m']; out = []
    behind = lambda r, tube_r: x_at(s, r)+q['frame_gap_m']+tube_r
    for h in (q['hub_ring'], *q['hoops']):
        out += [dict(name=f"SB_Hoop_r{h['r_m']:g}_{i}", points=reconciled.arc_points(behind(h['r_m'], h['tube_r_m']), h['r_m'], a0, a1), r=h['tube_r_m']) for i, (a0, a1) in enumerate(_clear_runs(s, h['r_m'], h['tube_r_m']))]
    spokes, posts, brace = q['spokes'], q['posts'], q['braces']; last = outer_radius_m(s)-q['hoops'][-1]['tube_r_m']; bays = 8
    for k in range(spokes['n']):
        deg = 360.0*k/spokes['n']; radii = [r_hub+(last-r_hub)*i/bays for i in range(bays+1)]
        out.append(dict(name=f'SB_Spoke_{k}', points=[at(behind(r, spokes['tube_r_m']), deg, r) for r in radii], r=spokes['tube_r_m']))
        out.append(dict(name=f'SB_Brace_{k}', points=[at(hub_aft, deg, posts['foot_r_m']), at(behind(brace['head_r_m'], spokes['tube_r_m']), deg, brace['head_r_m'])], r=brace['tube_r_m']))
    for k in range(posts['n']):
        deg = 360.0*(k+0.5)/posts['n']
        out.append(dict(name=f'SB_Post_{k}', points=[at(hub_aft, deg, posts['foot_r_m']), at(behind(r_hub, q['hub_ring']['tube_r_m']), deg, r_hub)], r=posts['tube_r_m']))
    return out


def witness_places(s):
    """One strike tile in the middle of every whole plate: (id, point, outward normal) in the ship frame."""
    R = fsh.dome_radius_m(s); out = []
    for p in plates(s):
        if p['kind'] == 'WHOLE':
            y, z = p['y'], p['z']; n = (math.sqrt(R*R-y*y-z*z)/R, y/R, z/R); t = fsh.bumper(s)['plate_thickness_m']
            out.append((f"SN_SB_{p['q']}_{p['r']}", to_ship(s, (shield_plates.surface_x(s, y, z)+t*n[0], y+t*n[1], z+t*n[2])), (-n[0], -n[1], n[2])))
    return out


def screen(s):
    """(name, ok, detail) for the PROTOTYPE shape."""
    import vertex_cluster
    q = table(s); every = plates(s); low, high = shield_plates.widest_joint_m(s, every); R = outer_radius_m(s); out = []
    hidden = lambda y, z: math.hypot(y, z) >= R-q['edge_guard_width_m']-1e-6 or any(math.hypot(y-cy, z-cz) <= r+q['port_frame_width_m']+1e-6 for cy, cz, r in ports(s))
    bare = [p for p in _bare_points(s, every) if not hidden(*p)]
    out.append(('frames and edge guard hide every place without a plate', not bare, f'{len(bare)} bare corners'))
    out.append(('joints as on the Bow Shield', low >= shield_plates.table(s)['joint_m']-1e-6 and high <= shield_plates.table(s)['widest_joint_m'], f'{100*low:.1f} to {100*high:.1f} cm'))
    halves = [sorted((p['size'], round(p['share'], 6)) for p in every if p['half'] == k) for k in (1, 2)]
    out.append(('both halves are the same', halves[0] == halves[1], f'{len(halves[0])} plates each'))
    lance = reconciled.stern_lance(s); room = lance['stowed_tip_x']-x_at(s, 0.0)
    out.append(('the stowed stern lance ends inside', room > 0.3, f'{room:.2f} m'))
    out.append(('the stern lance passes its opening', q['lance_port_r_m'] >= max(t['r'] for t in lance['stages'])+0.2, f"r {q['lance_port_r_m']} m"))
    stand_off = vertex_cluster.stations(s)['hub_aft']-x_at(s, 0.0)
    out.append(('at least the stand-off of the dust study', stand_off >= q['least_stand_off_m'], f'{stand_off:.2f} m'))
    between = 2*min(abs(y) for y, _, _ in ports(s))-2*(port_radius_m(s)+q['port_frame_width_m'])
    out.append(('spokes pass between the engine openings', between > 2*q['spokes']['tube_r_m'], f'{between:.2f} m'))
    return out


def _bare_points(s, every):
    q = table(s); taken = {(p['q'], p['r']) for p in every}; out = []
    for key, cell in shield_plates.cells(s).items():
        piece = shield_plates.cut_at_circle(cell['outline'], (0.0, 0.0, outer_radius_m(s)-q['edge_guard_seat_m']), True) if key not in taken else []
        for y, z, r in ports(s):
            piece = piece and shield_plates.cut_at_circle(piece, (y, z, r+q['port_frame_seat_m']), False)
        out += piece
    return out


if __name__ == '__main__':
    from collections import Counter
    from pathlib import Path
    import spec
    ship = spec.load(Path(__file__).resolve().parents[2])[0]
    for name, ok, detail in screen(ship):
        print('PASS' if ok else 'FAIL', name, detail)
    print('plates', dict(Counter((p['kind'], p['size']) for p in plates(ship))), 'ports', ports(ship))
