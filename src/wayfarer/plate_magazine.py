"""Spare front plates in racks on the back of the Rim Back Cover (issue 96). Pure geometry in the rack frame: origin on the middle of the rack's
foot, local -X away from the bow, +Y outward from the ship's axis."""
import math
import forward_shield as fsh
import front_lances

STRAP_HALF_M = 0.10


def table(s):
    return s['forward_shield']['plate_magazine']


def racks(s):
    import front_facing
    import reconciled
    q = table(s); side = front_facing.lattice(s)['side']; x = reconciled.rim_cover_x(s)-reconciled.config(s)['rim_cover']['panel_thickness_m']; out = []
    for k, deg in enumerate(q['azimuths_deg'], 1):
        a = math.radians(deg); out.append(dict(index=k, name=f'plate rack {k}', azimuth=a, x=x, y=q['r_m']*math.cos(a), z=q['r_m']*math.sin(a), reach_m=side+q['rail_radius_m'], depth_m=depth_m(s)))
    return out


def spare_count(s):
    return len(table(s)['azimuths_deg'])*table(s)['plates_per_rack']


def depth_m(s):
    q = table(s)
    return q['foot_m']+q['plates_per_rack']*q['slot_m']+q['lid_m']


def _prism(outline, x0, x1):
    n = len(outline); lo, hi = min(x0, x1), max(x0, x1); vs = [(x, y, z) for x in (lo, hi) for y, z in outline]
    return vs, [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n)), *((i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n))]


def _hexagon(side, corner_deg=0.0):
    return [(side*math.cos(math.radians(corner_deg+60*k)), side*math.sin(math.radians(corner_deg+60*k))) for k in range(6)]


def stack_mesh(s):
    """The spare plates, one behind the other with a gap for the gripper; the drone takes the last one first."""
    import front_facing
    q = table(s); side = front_facing.lattice(s)['side']-0.03; t = fsh.bumper(s)['plate_thickness_m']
    return fsh.merged([_prism(_hexagon(side), -(q['foot_m']+k*q['slot_m']), -(q['foot_m']+k*q['slot_m']+t)) for k in range(q['plates_per_rack'])])


def frame_mesh(s):
    """Foot ring, six corner rails, a middle ring and the guide hooks."""
    import front_facing
    q = table(s); side = front_facing.lattice(s)['side']+q['rail_radius_m']; d = depth_m(s); r = q['rail_radius_m']; ring = _hexagon(side); parts = []
    for y, z in ring:
        parts.append(front_lances.strut_mesh((0.0, y, z), (-d, y, z), r, 6))
    for x in (-0.05, -d/2, -d+0.05):
        parts += [front_lances.strut_mesh((x, *a), (x, *b), 0.8*r, 6) for a, b in zip(ring, ring[1:]+ring[:1])]
    return fsh.merged(parts)


def lid_mesh(s):
    """The guard behind the stack: it takes the dust while the ship brakes tail first, and swings open for the drone. A frame and a cross keep it stiff."""
    import front_facing
    q = table(s); side = front_facing.lattice(s)['side']+q['rail_radius_m']; d = depth_m(s); parts = [_prism(_hexagon(side), -d, -d+0.4*q['lid_m'])]
    ring = _hexagon(0.96*side)
    parts += [front_lances.strut_mesh((-d-0.03, *a), (-d-0.03, *b), 0.045, 5) for a, b in [*zip(ring, ring[1:]+ring[:1]), *((ring[k], ring[k+3]) for k in range(3))]]
    return fsh.merged(parts)


def mass_kg(s):
    """Spare plates alone and with the rack."""
    import front_facing
    plates = spare_count(s)*front_facing.whole_plate_mass_kg(s)
    return dict(plates=plates, with_racks=plates+len(racks(s))*table(s)['rack_mass_kg'])


def screen(s):
    q = table(s); out = [('spare plates have a gap between them', q['slot_m'] > fsh.bumper(s)['plate_thickness_m'], f"{q['slot_m']-fsh.bumper(s)['plate_thickness_m']:.3f} m")]
    side = max(r['reach_m'] for r in racks(s)); far = max(math.hypot(q['r_m']+y, z) for y, z in _hexagon(side))
    out.append(('racks stay behind the shield', far <= fsh.shield_radius(s), f'{far:.2f} m'))
    return out
