"""The ship as solid shapes for the EVA flight round it: capsules, discs and tori from the shared formulas (tanks, bulkhead, rings, skirt,
stern shield, engines, structure), never from the visual mesh. Standard library only. Ship frame, metres, +X bow, +Z dorsal.

PROTOTYPE collision proxies for the training simulation, not released surfaces. eva_ops.py puts them into the runtime package beside the
hull profile, the Bow Shield and the radiator blades; eva_tour.py keeps its flight paths clear of them.
"""
import math

import architecture
import engine_collar
import forward_shield
import front_lances
import fuel_storage
import habitat_ring
import hull_geometry
import radiator_zones
import reconciled
import stern_shield
import thermal_geometry
import vertex_cluster

TANK, RADIATOR, STRUCTURE, RING, SHIELD, DRIVE = 'tank', 'radiator', 'structure', 'ring', 'shield', 'drive'


def capsule(id_, part, a, b, radius_m):
    return dict(id=id_, part=part, kind='capsule', a=tuple(a), b=tuple(b), radius_m=radius_m)


def cylinder(id_, part, a, b, radius_m):
    return dict(capsule(id_, part, a, b, radius_m), kind='cylinder')


def disc(id_, part, x0, x1, r0, r1, rotor=None):
    return dict(id=id_, part=part, kind='disc', x0=min(x0, x1), x1=max(x0, x1), r0=r0, r1=r1, rotor=rotor)


def box(id_, part, centre, axes, size):
    return dict(id=id_, part=part, kind='box', centre=tuple(centre), axes=[tuple(a) for a in axes], size=list(size))


def tanks(s):
    return [cylinder(t['name'], TANK, (t['x0'], t['y'], t['z']), (t['x1'], t['y'], t['z']), t['a_env']) for t in fuel_storage.tanks(s)]


def blades(s):
    """The hot blades and the cooler zones forward of the bulkhead, each a plate in its radial plane."""
    b = thermal_geometry.blade_of(s); cell_m = s['prototype']['radiator_thickness_m']; frame_m = s['radiators']['geometry']['truss_depth_m']
    phase, step = s['prototype']['radiator_phase_deg'], s['radiators']['separation_deg']; out = []
    zones = [(f'Radiator_Blade_{k+1:02d}', math.radians(phase+k*step), b['aft_x_m'], b['front_x_m'], b['root_radius_m'], b['outer_radius_m'], frame_m)
             for k in range(s['radiators']['count'])]
    zones += [(z['name'], z['azimuth'], z['x0'], z['x1'], z['r0'], z['r1'], cell_m) for z in radiator_zones.plates(s)]
    for name, az, x0, x1, r0, r1, depth in zones:
        out_axis = (0.0, math.cos(az), math.sin(az)); normal = (0.0, -math.sin(az), math.cos(az)); r = (r0+r1)/2
        out.append(box(name, RADIATOR, ((x0+x1)/2, r*out_axis[1], r*out_axis[2]), ((1.0, 0.0, 0.0), out_axis, normal), (x1-x0, r1-r0, depth)))
    return out


def bulkhead(s):
    layers = radiator_zones.layers(s)
    xs = [x for L in layers for x in (L['x_inner'], L['x_rim'])]
    return [disc('Radiator_Bulkhead', RADIATOR, min(xs), max(xs), layers[0]['r0'], max(L['r1'] for L in layers))]


def rings(s):
    """Each habitat ring's rim, a solid of revolution: turning does not change where it is."""
    half = habitat_ring.sweep_half(s); outer = habitat_ring.outer(s); inner = max(k['r1'] for k in habitat_ring.spokes(s))
    return [disc(f'Habitat_Ring_{"AB"[i]}', RING, x-half, x+half, inner, outer, rotor=f'WF.ROTOR.{i+1}')
            for i, x in enumerate(habitat_ring.centers(s))]


def _polyline(member, part):
    return [capsule(f"{member['name']}_{i:02d}", part, a, b, member['r']) for i, (a, b) in enumerate(zip(member['points'], member['points'][1:]))]


def rim_cover(s):
    if not reconciled.dust_protection(s):
        return []
    cover = reconciled.config(s)['rim_cover']; x = reconciled.rim_cover_x(s); out = [disc('Rim_Back_Cover', SHIELD, x, x+cover['panel_thickness_m'], cover['bands_m'][0], cover['bands_m'][-1])]
    for member in reconciled.rim_cover_frame(s):
        if member['name'].startswith('RC_Post'):
            out += _polyline(member, SHIELD)
    return out


def eye_turrets(s):
    if not reconciled.eye_on_turrets(s):
        return []
    return [capsule(f"EYE_Turret_{t['index']}_{k}", SHIELD, *t[k]) for t in reconciled.turrets(s) for k in ('pylon', 'arm', 'head')]


def gun_arms(s):
    """The four dust guns parked behind the shield, and the three racks with the spare plates."""
    import front_arms
    import plate_magazine
    if not front_arms.active(s):
        return []
    out = []
    for arm in front_arms.guns(s):
        row = dict(arm, swing=0.0, roll=0.0, tilt=0.0); at = lambda *p: front_arms.to_ship(arm, p); half = front_arms.head_half_m(s, front_arms.GUN); radius = front_arms.head_radius_m(s, front_arms.GUN)
        core = max(0.0, half-radius); ends = [front_arms.to_ship(arm, front_arms.to_bay(s, row, (x, 0.0, 0.0))) for x in (-core, core)]; label = f"Gun_{arm['index']}"
        out += [capsule(f'{label}_pylon', SHIELD, at(forward_shield.stations(s)['truss_aft'], arm['hinge_r'], 0.0), at(arm['hinge_x'], arm['hinge_r'], 0.0), reconciled.config(s)['turrets']['pylon_radius_m']),
                capsule(f'{label}_arm', SHIELD, at(arm['hinge_x'], arm['hinge_r'], 0.0), at(arm['hinge_x'], arm['hinge_r']-arm['joint_m'], 0.0), reconciled.config(s)['turrets']['arm_radius_m']),
                capsule(f'{label}_head', SHIELD, *ends, radius)]
    for rack in plate_magazine.racks(s):
        half = rack['depth_m']/2; out.append(capsule(f"Plate_Rack_{rack['index']}", SHIELD, (rack['x']-half, rack['y'], rack['z']), (rack['x']-half, rack['y'], rack['z']), rack['reach_m']))
    return out


def engines(s):
    """One cylinder per engine body along its canted axis, its Engine Armour at the exit, and the Stern Shield as rings that step along its dome."""
    if not reconciled.dust_protection(s):
        return []
    exit_x = engine_collar.aft_end_x(s); front_x = vertex_cluster.stations(s)['hub_fwd']
    radius = engine_collar.rim_radius_m(s); rims = [stern_shield.table(s)['lance_port_r_m'], *(h['r_m'] for h in stern_shield.table(s)['hoops'])]; behind = 2*stern_shield.table(s)['spokes']['tube_r_m']
    out = [disc(f'Stern_Shield_{k+1}', SHIELD, stern_shield.x_at(s, r0)-0.3, stern_shield.x_at(s, r1)+behind, r0, r1) for k, (r0, r1) in enumerate(zip(rims, rims[1:]))]
    for e in reconciled.engine_axes(s):
        a = (front_x, *reconciled.engine_axis_at(e, front_x)); b = (exit_x, *reconciled.engine_axis_at(e, exit_x))
        out.append(cylinder(f"Engine_{e['engine']}", DRIVE, a, b, radius))
    return out


def engine_frame(s):
    out = []
    for p in reconciled.crown_frame(s):
        if p['shape'] == 'tube':
            out += _polyline(dict(name=p['name'], points=p['points'], r=p['radius']), DRIVE)
    return out


def thrust_deck(s):
    """The tanks' thrust deck: a wheel of trusses too dense to fly through."""
    k = fuel_storage.deck(s)
    return [disc('Thrust_Deck', STRUCTURE, k['x0'], k['x1'], hull_geometry.radius_at(s, k['x1']), max(math.hypot(*m['p0'][1:]) for m in _deck_wheel(s)))]


def _members(s):
    return architecture.hardened_members(s)[0]


def _deck_wheel(s):
    x = fuel_storage.deck(s)['x1']
    bay = min(m['group'].split('-')[0] for m in _members(s) if m['fam'] == 'deck' and max(m['p0'][0], m['p1'][0]) <= x+0.5)
    return [m for m in _members(s) if m['fam'] == 'deck' and m['group'].startswith(bay) and max(m['p0'][0], m['p1'][0]) <= x+0.5]


def structure(s):
    """The longitudinal structure outside the hull skin: girders, frames and ties, without what lies inside a tank or the thrust deck."""
    hull_r = hull_geometry.radius_at(s, 0.0); buried = tanks(s)+thrust_deck(s)+rings(s); out = []
    for m in _members(s):
        middle = [(a+b)/2 for a, b in zip(m['p0'], m['p1'])]; points = (m['p0'], middle, m['p1'])
        outside_hull = max(math.hypot(*p[1:]) for p in points) > hull_r+1.0
        if outside_hull and not any(all(distance_m(q, p) < 0.3 for p in points) for q in buried):
            out.append(capsule(f"Arch_{m['fam']}_{m['i']:04d}", STRUCTURE, m['p0'], m['p1'], m['r']))
    return out


def low_tabs(s):
    out = []
    for t in reconciled.low_tab_panels(s):
        c = t['corners']; centre = [sum(p[i] for p in c)/4 for i in range(3)]
        u = [c[1][i]-c[0][i] for i in range(3)]; v = [c[2][i]-c[1][i] for i in range(3)]; lu, lv = math.hypot(*u), math.hypot(*v)
        out.append(box(t['name'], RADIATOR, centre, ([k/lu for k in u], [k/lv for k in v], t['normal']), (lu, lv, 0.1)))
    return out


def solids(s):
    return tanks(s)+thrust_deck(s)+blades(s)+bulkhead(s)+rings(s)+rim_cover(s)+eye_turrets(s)+gun_arms(s)+engines(s)+engine_frame(s)+structure(s)+low_tabs(s)


def distance_m(solid, p):
    """From a point to a solid's surface, negative inside."""
    if solid['kind'] in ('capsule', 'cylinder'):
        a, b = solid['a'], solid['b']; ab = [b[i]-a[i] for i in range(3)]; ap = [p[i]-a[i] for i in range(3)]
        t = min(1.0, max(0.0, sum(x*y for x, y in zip(ab, ap))/max(1e-9, sum(x*x for x in ab))))
        return math.dist(p, [a[i]+ab[i]*t for i in range(3)])-solid['radius_m']
    if solid['kind'] == 'disc':
        r = math.hypot(p[1], p[2]); dx = max(solid['x0']-p[0], p[0]-solid['x1']); dr = max(solid['r0']-r, r-solid['r1'])
        return math.hypot(max(dx, 0.0), max(dr, 0.0)) if max(dx, dr) > 0 else max(dx, dr)
    d = [abs(sum((p[i]-solid['centre'][i])*axis[i] for i in range(3)))-size/2 for axis, size in zip(solid['axes'], solid['size'])]
    return math.hypot(*(max(k, 0.0) for k in d)) if max(d) > 0 else max(d)


def bow_shield(s):
    """The Bow Shield and the stowed Dust Lances as plain envelopes, for flight paths only: the runtime already builds their real faces."""
    st = forward_shield.stations(s)
    return [disc(BOW_SHIELD, SHIELD, st['truss_aft'], st['face']+2.0, 0.0, st['shield_r']),
            *(cylinder(f"Dust_Lance_{q['index']:02}", SHIELD, (st['face'], q['y'], q['z']), (st['lance_tip'], q['y'], q['z']), forward_shield.lance_radius_at(s, st['face'])) for q in front_lances.axes(s))]


RING_FACETS = 48
BOW_SHIELD = 'Bow_Shield'


def bow_truss(s):
    """The Bow Shield's truss behind its skin, member by member."""
    t = forward_shield.truss(s); r = t['member_radius']; members = []
    for spoke in t['spokes']:
        members += [(f"Truss_Spoke_{spoke['index']:02}_{role}", points) for role, points in spoke['members']]
    for k, ring in enumerate(t['rings']):
        turn = [2*math.pi*i/RING_FACETS for i in range(RING_FACETS+1)]
        members.append((f'Truss_Ring_{k+1:02}', [(ring['x'], ring['radius']*math.cos(a), ring['radius']*math.sin(a)) for a in turn]))
    members = [(name, points) for name, points in members if name not in t['removed']]+[(q['name'], q['pts']) for q in t['alternate']]
    return [tube for name, points in members for tube in _polyline(dict(name=name, points=points, r=r), SHIELD)]


def hull(s):
    return [cylinder(name, STRUCTURE, (a, 0.0, 0.0), (b, 0.0, 0.0), max(hull_geometry.radius_at(s, a+(b-a)*k/20) for k in range(21)))
            for name, a, b in hull_geometry.intervals(s)]


def segment_clearance_m(solid, a, b, step_m=1.0):
    n = max(1, math.ceil(math.dist(a, b)/step_m))
    return min(distance_m(solid, [a[i]+(b[i]-a[i])*k/n for i in range(3)]) for k in range(n+1))
