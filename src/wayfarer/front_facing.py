"""The closed face of the two front layers (issue 96): the plates of `shield_plates` over the whole dome, a drilled plate with a collar at each lance and an
edge guard of equal segments over the trimmed rim. One sixth of the face is drawn and turned six times; both layers share it. Pure geometry; x is
measured from the layer's front on the ship axis."""
import math
import forward_shield as fsh
import shield_plates
from shield_plates import area, inset, lattice, plate_mesh, surface_x, table

EDGE_STEPS = 5
SECTORS = 6
SKIN_RIBBON_M = 0.03
SKIN_LIFT_M = 0.004


def outer_radius_m(s):
    return fsh.bumper(s)['rim_guard_inner_radius_m']-table(s)['joint_m']/2


def cut_radius_m(s):
    """Round hole for a lance: inside the collar, clear of the widest hole of the two layers."""
    import front_lances
    return max(h['radius'] for layer in fsh.disruptor_layers(s) for h in front_lances.layer_holes(s, layer))+0.02


_KEPT = {}


def plates(s):
    """Every plate of one layer (shield_plates.fit) with the sixth it belongs to (0 the middle plate)."""
    import front_lances
    drilled = tuple((a['y'], a['z'], cut_radius_m(s)) for a in front_lances.axes(s)); q = table(s)
    key = (fsh.dome_radius_m(s), outer_radius_m(s), drilled, q['joint_m'], q['size_count'], q['smallest_share'])
    if key not in _KEPT:
        _KEPT[key] = [dict(p, sector=_sixth(p)) for p in shield_plates.fit(s, outer_radius_m(s), drilled=drilled)]
    return [dict(p) for p in _KEPT[key]]


def _sixth(p):
    return 0 if p['q'] == p['r'] == 0 else int(math.floor((math.degrees(math.atan2(p['z'], p['y']))+30+1e-6)/60)) % SECTORS+1


def whole_plate_area_m2(s):
    return shield_plates.whole_area_m2(s)


def whole_plate_mass_kg(s):
    return whole_plate_area_m2(s)*table(s)['areal_mass_kg_m2']


def core_density_kg_m3(s):
    """Density the filling between the two skins may have, so that the drawn thickness weighs what the layer study counts."""
    q = table(s); t = fsh.bumper(s)['plate_thickness_m']
    return (q['areal_mass_kg_m2']-2*q['skin_m']*q['skin_density_kg_m3'])/(t-2*q['skin_m'])


# ---------- meshes; x from the layer's front on the axis ---------------------------------------------------------------------------------

def lip_mesh(s, plate, everyone):
    return shield_plates.lip_mesh(s, plate, everyone)


def sector_mesh(s, sector):
    """All plates of one sixth (1), or the middle plate (0), with their lips."""
    everyone = plates(s); mine = [p for p in everyone if p['sector'] == sector]
    return fsh.merged([plate_mesh(s, p) for p in mine]+[m for m in (lip_mesh(s, p, everyone) for p in mine) if m[1]])


def collar_mesh(s, layer, r=0.0):
    """The raised ring round a lance at radius r where it passes through a plate, about the lance axis."""
    import front_lances
    q = table(s); t = fsh.bumper(s)['plate_thickness_m']; stage = front_lances.layer_stage(s, layer)['index']; last = len(front_lances.stages(s)); tube = front_lances.stages(s)[min(stage, last-1)]['radius']+0.02
    inner = tube+(0.01 if stage == last else q['collar_slide_gap_m']); outer = cut_radius_m(s)+q['collar_width_m']; h = q['collar_height_m']
    ring = front_lances.turned_profile([(-0.02, inner), (-0.02, outer), (t+0.4*h, outer), (t+h, outer-0.6*h), (t+h, inner+0.3*h), (t+0.7*h, inner), (-0.02, inner)], 36)
    return front_lances.tilted_like_face(s, ring, r)


def sensor_skin_mesh(s, sector):
    """The sensor film's conductors on the plates of one sixth: a ribbon along every edge and one from the middle to every corner, just proud of the plate."""
    b = fsh.bumper(s); vs, fs = [], []; lift = b['plate_thickness_m']+SKIN_LIFT_M
    def ribbon(a, e):
        dy, dz = e[0]-a[0], e[1]-a[1]; d = math.hypot(dy, dz); ny, nz = -dz/d*SKIN_RIBBON_M/2, dy/d*SKIN_RIBBON_M/2; o = len(vs)
        vs.extend((surface_x(s, p[0]+k*ny, p[1]+k*nz)+lift, p[0]+k*ny, p[1]+k*nz) for p, k in ((a, -1), (e, -1), (e, 1), (a, 1))); fs.append((o, o+1, o+2, o+3))
    for p in plates(s):
        if p['sector'] != sector:
            continue
        line = inset(p['outline'], 2.2*b['plate_bevel_m']); c = (p['y'], p['z']); hole = p['hole_m']+table(s)['collar_width_m'] if p['hole_m'] else 0.0
        for a, e in zip(line, line[1:]+line[:1]):
            ribbon(a, e)
        for corner in line if p['kind'] != 'TRIMMED' else ():
            d = math.dist(c, corner); ribbon((c[0]+(corner[0]-c[0])*hole/d, c[1]+(corner[1]-c[1])*hole/d), corner)
    return vs, fs


def rim_guard_mesh(s):
    """The edge guard over one sixth of the rim: it covers the plates' trimmed ends and wraps the layer's edge."""
    b = fsh.bumper(s); R = fsh.shield_radius(s); r0 = b['rim_guard_inner_radius_m']; n = b['rim_guard_segments']//SECTORS; t = b['rim_guard_thickness_m']; back = fsh.disruptor_layers(s)[-1]['thickness']
    half = b['rim_guard_joint_m']/2/R; step = 2*math.pi/b['rim_guard_segments']; at = lambda r: surface_x(s, r, 0.0); cover = r0-table(s)['rim_cover_m']; plate = b['plate_thickness_m']
    profile = [(cover, at(cover)+plate+0.005), (r0+0.10, at(r0+0.10)+t), (R-0.06, at(R-0.06)+t), (R, at(R)+t-0.06), (R, at(R)-back-b['rim_guard_wrap_m']), (R-0.10, at(R)-back-b['rim_guard_wrap_m']), (R-0.10, at(R)-back)]
    parts = []; P = len(profile); m = EDGE_STEPS
    for k in range(n):
        a0 = (k-n/2)*step+half; a1 = (k+1-n/2)*step-half; turns = [a0+(a1-a0)*i/m for i in range(m+1)]; vs = [(x, r*math.cos(a), r*math.sin(a)) for a in turns for r, x in profile]
        faces = [(i*P+j, i*P+(j+1) % P, (i+1)*P+(j+1) % P, (i+1)*P+j) for i in range(m) for j in range(P)]
        parts.append((vs, faces+[tuple(range(P-1, -1, -1)), tuple(m*P+j for j in range(P))]))
    return fsh.merged(parts)


def bare_places(s, plates, outer_radius_m, covered):
    """Places of the lattice inside the shield that hold no plate and that `covered` (y, z) does not hide."""
    taken = {(p['q'], p['r']) for p in plates}; out = []
    for key, cell in shield_plates.cells(s).items():
        piece = shield_plates.cut_at_circle(cell['outline'], (0.0, 0.0, outer_radius_m), True) if key not in taken else []
        out += [p for p in piece if not covered(*p)]
    return out


def screen(s):
    """(name, ok, detail) for the closed face."""
    import front_lances
    q = table(s); every = plates(s); R = outer_radius_m(s); out = []; low, high = shield_plates.widest_joint_m(s, every)
    out.append(('six equal sixths round one middle plate', len(every) % SECTORS == 1 and len({sum(p['sector'] == k for p in every) for k in range(1, SECTORS+1)}) == 1, f'{len(every)} plates'))
    cover = fsh.bumper(s)['rim_guard_inner_radius_m']-q['rim_cover_m']
    out.append(('the edge guard hides every place without a plate', not bare_places(s, every, R, lambda y, z: math.hypot(y, z) >= cover-1e-6), f'guard from r {cover:.2f} m'))
    lances = [p for p in every if p['kind'] == 'LANCE']; edge = min(shield_plates.plate_widths_m(s))/2-cut_radius_m(s)-q['collar_width_m']
    out.append(('each lance stands in the middle of a plate', len(lances) == len(front_lances.axes(s)) and edge > 0.3, f'{len(lances)} plates, {edge:.2f} m from collar to edge'))
    out.append(('joints stay between the smallest and the widest', low >= q['joint_m']-1e-6 and high <= q['widest_joint_m'], f'{100*low:.1f} to {100*high:.1f} cm'))
    out.append(('a filling light enough exists for the drawn thickness', core_density_kg_m3(s) >= q['lightest_core_kg_m3'], f'{core_density_kg_m3(s):.1f} kg/m3'))
    return out


if __name__ == '__main__':
    from collections import Counter
    from pathlib import Path
    import spec
    ship = spec.load(Path(__file__).resolve().parents[2])[0]
    for name, ok, detail in screen(ship):
        print('PASS' if ok else 'FAIL', name, detail)
    print('widths', [round(w, 3) for w in shield_plates.plate_widths_m(ship)], 'plates', dict(Counter((p['kind'], p['size']) for p in plates(ship))))
    print('whole plate', round(whole_plate_area_m2(ship), 2), 'm2', round(whole_plate_mass_kg(ship), 1), 'kg')
