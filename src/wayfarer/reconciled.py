"""The reconciled Wayfarer configuration (EC-1, #105; candidate #79) as production geometry: the [reconciled] switches and the pure layout
of the parts they add. Ship frame, metres, +X bow, +Z dorsal. Blender draws what this module returns (components/protection.py, the EYE
subsystem, crown_frame, architecture.hardened_members)."""
import math
import re

FLIGHT_AXIS = (1.0, 0.0, 0.0)
CANDIDATE = 'CANDIDATE (EC-1 reconciled configuration, #79; owner decisions U1-U9 open; zero protection credit)'


def config(s):
    return s.get('reconciled') or {}


def eye_on_turrets(s):
    return config(s).get('eye_mount') == 'TURRET'


def crown_girder(s):
    return config(s).get('crown_frame') == 'GIRDER'


def engine_collars(s):
    return config(s).get('crown_frame') == 'ENGINE_FRAME'


def collar_legs_rerouted(s):
    return config(s).get('collar_legs') == 'REROUTED'


def dust_protection(s):
    return bool(config(s).get('dust_protection'))


def _radial(az_deg):
    a = math.radians(az_deg)
    return (0.0, math.cos(a), math.sin(a))


def _at(x, radial, r):
    return (x, radial[1]*r, radial[2]*r)


def _along(p, d, t):
    return tuple(p[i]+d[i]*t for i in range(3))


# ---------- EYE turrets and the stern Lance -----------------------------------------------------------------------------------------

def turrets(s):
    """The four EYE turrets on the Bow Shield rim girder's aft face in their rest pose (stowed: arm folded inboard, head axis aft, lid
    closed). Each carries the released EYE telescope of its facet (F1-F4) in that facet's eye.facet_map quadrant."""
    import forward_shield as fsh
    t = config(s)['turrets']; labels = s['eye']['facet_map']['labels']
    hinge_x = fsh.stations(s)['truss_aft']-t['hinge_aft_of_rim_m']
    pylon_aft_x = fsh.stations(s)['truss_aft']; ahead = config(s)['front_arms']['eye_head_ahead_m']; joint = t['arm_len_m']-t['head_radius_m']-config(s)['front_arms']['wrist_m']
    out = []
    for j, (sign_y, sign_z) in enumerate(s['eye']['facet_map']['quadrants']):
        az = next(a for a in t['azimuths_deg'] if math.copysign(1, math.cos(math.radians(a))) == sign_y and math.copysign(1, math.sin(math.radians(a))) == sign_z)
        u = _radial(az); hinge = _at(hinge_x, u, t['hinge_r_m']); head_centre = _at(hinge_x-ahead, u, t['hinge_r_m']-t['arm_len_m'])
        head_axis = (-1.0, 0.0, 0.0)
        out.append(dict(index=j+1, label=labels[j], azimuth_deg=az, hinge=hinge,
                        pylon=(hinge, _at(pylon_aft_x+0.05, u, t['hinge_r_m']), t['pylon_radius_m']),
                        arm=(hinge, _at(hinge_x, u, t['hinge_r_m']-joint), t['arm_radius_m']),
                        head=(_along(head_centre, head_axis, -t['head_len_m']/2), _along(head_centre, head_axis, t['head_len_m']/2), t['head_radius_m']),
                        window=(_along(head_centre, head_axis, t['head_len_m']/2), _along(head_centre, head_axis, t['head_len_m']/2+0.03), t['aperture_m']/2),
                        lid=(_along(head_centre, head_axis, t['head_len_m']/2+0.03), _along(head_centre, head_axis, t['head_len_m']/2+0.03+t['lid_thickness_m']),
                             t['head_radius_m']*1.02)))
    return out


def eye_facet_frames(s):
    """One frame per EYE facet F1-F4 at its aperture centre in the rest pose: the well bottom looking +X (eye_mount WELL), or the turret
    window looking along the head axis, aft when stowed (eye_mount TURRET). (position, boresight)."""
    import forward_shield as fsh
    if not eye_on_turrets(s):
        return [((w['x0'], w['y'], w['z']), (1.0, 0.0, 0.0)) for w in fsh.wells(s)]
    frames = []
    for t in turrets(s):
        (a, b, _) = t['head']; length = math.dist(a, b)
        frames.append((t['window'][0], tuple((b[i]-a[i])/length for i in range(3))))
    return frames


def turret_head_radius_m(s):
    head_p0 = turrets(s)[0]['head'][0]
    return math.hypot(head_p0[1], head_p0[2])


def stern_lance(s):
    """The stern Lance stowed: four nested telescoping stages from the Crown hub aft face, then the tip cartridge."""
    import vertex_cluster as vc
    L = config(s)['stern_lance']; root = vc.stations(s)['hub_aft']
    stages = [dict(stage=k+1, p0=(root, 0.0, 0.0), p1=(root-L['stage_len_m'], 0.0, 0.0), r=r) for k, r in enumerate(L['stage_radii_m'])]
    tip = dict(p0=(root-L['stage_len_m'], 0.0, 0.0), p1=(root-L['stage_len_m']-L['tip_len_m'], 0.0, 0.0), r=L['tip_radius_m'])
    return dict(root_x=root, stages=stages, tip=tip, stowed_tip_x=tip['p1'][0])


# ---------- engines at a station -----------------------------------------------------------------------------------------------------

def engine_axes(s):
    import vertex_cluster as vc
    return [dict(engine=f"N{pl['n']}", origin=pl['origin'], axis=pl['axes'][0], azimuth_deg=pl['azimuth_deg']) for pl in vc.placements(s)]


def engine_axis_at(e, x):
    t = (x-e['origin'][0])/e['axis'][0]
    return (e['origin'][1]+e['axis'][1]*t, e['origin'][2]+e['axis'][2]*t)


def nearest_engine_distance(engines, y, z, x):
    return min(math.hypot(y-cy, z-cz) for cy, cz in (engine_axis_at(e, x) for e in engines))


# ---------- segmented shields -----------------------------------------------------------------------------------------------------------

def segments(s, bands, x, family, ports, openings=()):
    """Annular segments of a shield plane: rings from `bands`, each cut into arcs no longer than the segment arc; a segment is the set of
    0.25 m polar cells of its arc outside the engine ports and the Lance port (when `ports`) and outside round `openings` (y, z, radius). Cells are (r0, r1, a0, a1 in degrees)."""
    sh = config(s)['stern_shield']; engines = engine_axes(s)
    port_r = sh['engine_envelope_r_m']+sh['port_margin_m']; out = []
    for i in range(len(bands)-1):
        r0, r1 = bands[i], bands[i+1]; rm = 0.5*(r0+r1)
        n_arcs = max(4, 4*math.ceil(2*math.pi*rm/sh['segment_arc_m']/4)); n_r = max(2, int(round((r1-r0)/0.25)))
        for k in range(n_arcs):
            a0, a1 = 360.0*k/n_arcs, 360.0*(k+1)/n_arcs; n_a = max(2, int(round(math.radians(a1-a0)*rm/0.25)))
            cells, area = [], 0.0
            for ir in range(n_r):
                ra, rb = r0+(r1-r0)*ir/n_r, r0+(r1-r0)*(ir+1)/n_r
                for ia in range(n_a):
                    aa, ab = a0+(a1-a0)*ia/n_a, a0+(a1-a0)*(ia+1)/n_a
                    rc, ac = 0.5*(ra+rb), math.radians(0.5*(aa+ab))
                    if ports and (rc < sh['lance_port_r_m'] or nearest_engine_distance(engines, rc*math.cos(ac), rc*math.sin(ac), x) < port_r):
                        continue
                    if any(math.hypot(rc*math.cos(ac)-y, rc*math.sin(ac)-z) < radius for y, z, radius in openings):
                        continue
                    cells.append((ra, rb, aa, ab)); area += 0.5*(rb*rb-ra*ra)*math.radians(ab-aa)
            if area >= 1.0:
                prefix = 'RC' if family == 'RIM' else 'SB'
                fam = family or ('HUB' if r1 <= 12.6+1e-6 else 'WEB')
                out.append(dict(id=f'{prefix}_{fam}_{i}_{k:02d}', family=fam, x=x, r=(r0, r1), az=(a0, a1), cells=cells, area_m2=area))
    return out


def stern_shield_segments(s):
    sh = config(s)['stern_shield']
    return segments(s, sh['bands_m'], sh['x_m'], None, ports=True)


def rim_cover_x(s):
    import forward_shield as fsh
    return fsh.stations(s)['truss_aft']-config(s)['rim_cover']['aft_of_rim_m']


def beam_openings(s):
    q = config(s)['rim_cover']['beam_openings']
    return [(*_at(0.0, _radial(az), q['r_m'])[1:], q['radius_m']) for az in q['azimuths_deg']]


def rim_cover_segments(s):
    return segments(s, config(s)['rim_cover']['bands_m'], rim_cover_x(s), 'RIM', ports=False, openings=beam_openings(s))


def scout_door(s, segment):
    """The scout that leaves through this Rim Back Cover segment, or None: the segment behind its parking place is its hinged door."""
    import scouts
    hits = [p['index'] for p in scouts.parked(s) if any(ra <= math.hypot(*p['p'][1:]) <= rb and (math.degrees(p['azimuth'])-aa) % 360.0 <= ab-aa for ra, rb, aa, ab in segment['cells'])]
    return hits[0] if hits else None


def _hoop_runs(s, r, tube_r, x, ports):
    """Arcs of a hoop at radius r in the plane x, broken where it would enter an engine port (degrees)."""
    if not ports:
        return [(0.0, 360.0)]
    sh = config(s)['stern_shield']; engines = engine_axes(s); port_r = sh['engine_envelope_r_m']+sh['port_margin_m']
    runs, start = [], None
    for k in range(721):
        a = k*0.5; ok = nearest_engine_distance(engines, r*math.cos(math.radians(a)), r*math.sin(math.radians(a)), x) >= port_r+tube_r
        if ok and start is None:
            start = a
        if (not ok or k == 720) and start is not None:
            runs.append((start, a)); start = None
    return [(a0, a1) for a0, a1 in runs if a1-a0 > 1.0]


def arc_points(x, r, a0, a1, step_deg=2.0):
    n = max(4, int(abs(a1-a0)/step_deg))
    return [(x, r*math.cos(math.radians(a0+(a1-a0)*k/n)), r*math.sin(math.radians(a0+(a1-a0)*k/n))) for k in range(n+1)]


def stern_frame(s):
    """Stern Shield support frame: the hub ring, hoops on the band boundaries (broken at the engine ports), four spokes between the ports
    and the posts to the Crown hub aft face. Members are polylines (name, points, tube radius)."""
    import vertex_cluster as vc
    sh = config(s)['stern_shield']; xf = sh['x_m']+sh['frame_offset_m']; out = []
    for h in [sh['hub_ring']]+sh['hoops']:
        for i, (a0, a1) in enumerate(_hoop_runs(s, h['r_m'], h['tube_r_m'], xf, ports=True)):
            out.append(dict(name=f"SB_Hoop_r{h['r_m']:g}_{i}", points=arc_points(xf, h['r_m'], a0, a1), r=h['tube_r_m']))
    r_hub, r_out = sh['hub_ring']['r_m'], sh['bands_m'][-1]
    for k in range(sh['spokes']['n']):
        u = _radial(360.0*k/sh['spokes']['n'])
        out.append(dict(name=f'SB_Spoke_{k}', points=[_at(xf, u, r_hub), _at(xf, u, r_out)], r=sh['spokes']['tube_r_m']))
    hub_aft = vc.stations(s)['hub_aft']; p = sh['posts']
    for k in range(p['n']):
        u = _radial(360.0*k/p['n']+180.0/p['n'])
        out.append(dict(name=f'SB_Post_{k}', points=[_at(hub_aft-0.02, u, p['foot_r_m']), _at(xf, u, r_hub)], r=p['tube_r_m']))
    return out


def _hoop_outside_openings(s, x, hoop):
    """Arcs of a hoop (degrees) that stay a tube radius clear of the beam openings."""
    r, tube = hoop['r_m'], hoop['tube_r_m']; free = [all(math.hypot(r*math.cos(a)-y, r*math.sin(a)-z) > radius+tube for y, z, radius in beam_openings(s))
                                                     for a in (math.radians(k) for k in range(360))]
    if all(free):
        return [(0.0, 360.0)]
    starts = [k for k in range(360) if free[k] and not free[k-1]]
    return [(float(k), float(next(m for m in range(k, k+361) if not free[m % 360])-1)) for k in starts]


def rim_cover_frame(s):
    """Rim Back Cover support: hoops on the band edges, one rib per Bow Shield truss spoke and posts from the two inner hoops to the spoke's aft chord."""
    import forward_shield as fsh
    k_ = config(s)['rim_cover']; xf = rim_cover_x(s)+k_['frame_offset_m']; r_in, r_mid, r_out = k_['bands_m']
    out = [dict(name=f"RC_Hoop_r{h['r_m']:g}_{i}", points=arc_points(xf, h['r_m'], a0, a1), r=h['tube_r_m'])
           for h in k_['hoops'] for i, (a0, a1) in enumerate(_hoop_outside_openings(s, xf, h))]
    for spoke in fsh.truss(s)['spokes']:
        u = _radial(math.degrees(spoke['azimuth'])); k = spoke['index']
        out.append(dict(name=f'RC_Rib_{k:02d}', points=[_at(xf, u, r_in), _at(xf, u, r_out)], r=k_['rib_tube_r_m']))
        out += [dict(name=f'RC_Post_{k:02d}_{i}', points=[_at(xf, u, r), _at(fsh.truss_aft_at(s, r), u, r)], r=k_['post_tube_r_m']) for i, r in enumerate((r_in, r_mid))]
    return out


def turret_guards(s):
    """Sleeves (name, p0, p1, radius) round the pylons of the eight arms; each arm carries its own sleeve (front_arms.guard_sleeve)."""
    import front_arms
    import forward_shield as fsh
    r = config(s)['turrets']['pylon_radius_m']+config(s)['turret_guard']['sleeve_gap_m']; top = rim_cover_x(s)-config(s)['rim_cover']['panel_thickness_m']; out = []
    for a in front_arms.arms(s) if fsh.steep_cone(s) else ():
        u = _radial(a['azimuth_deg']); out.append(dict(name=f"RC_{'Gun' if a['kind'] == front_arms.GUN else 'Turret'}_Guard_{a['index']:02d}_Pylon", p0=_at(a['hinge_x']+config(s)['telescope']['hinge_radius_m'], u, a['hinge_r']), p1=_at(top, u, a['hinge_r']), r=r))
    return out


# ---------- Engine Armour and the Strike Net -----------------------------------------------------------------------------------------

def engine_armour(s):
    """Per engine: the Engine Armour plates on the fixed cowl ring (inner edge r_in, #78 A6), the Crown-face facing that takes the band
    moved off the cowl, and the bumper lip that closes the port margin. The plates face the dust stream along the flight axis, so a
    canted engine does not push their edge aft of the nozzle exit (the hardware length). Each item: engine, kind, plane x, centre on the
    engine axis, axis, r0, r1, plate count, thickness."""
    A = config(s)['engine_armour']; out = []
    for e in engine_axes(s):
        for kind, x, r0, r1, n, t in (('ARMOUR', A['cowl_x_m'], A['r_in_m'], A['r_out_m'], A['plates'], A['thickness_m']),
                                      ('FACING', A['crown_face']['x_m'], A['crown_face']['r_in_m'], A['r_in_m'], A['crown_face']['plates'], A['thickness_m']),
                                      ('LIP', A['cowl_x_m']-0.05, A['r_out_m'], A['lip']['r_out_m'], 1, A['lip']['thickness_m'])):
            cy, cz = engine_axis_at(e, x)
            out.append(dict(engine=e['engine'], kind=kind, x=x, centre=(x, cy, cz), axis=FLIGHT_AXIS, r0=r0, r1=r1, plates=n, thickness=t))
    return out


def strike_net(s):
    """Strike Net tile placements (centre, outward normal, face): the Bow Shield skin front (behind the moving front layers) and rim, one tile per Stern Shield and Rim Back
    Cover segment, four per engine cowl."""
    import forward_shield as fsh
    N = config(s)['strike_net']; st = fsh.stations(s); A = config(s)['engine_armour']; out = []
    for k in range(N['bow_face_tiles_per_ring']):
        for r in N['bow_face_rings_m']:
            u = _radial(15.0+360.0*k/N['bow_face_tiles_per_ring'])
            out.append(dict(id=f'SN_BOW_F_{len(out):03d}', face='Bow Shield front', p=_at(fsh.face_x_at(s, r), u, r), n=(1.0, 0.0, 0.0)))
    for k in range(N['bow_rim_tiles']):
        u = _radial(360.0*k/N['bow_rim_tiles'])
        out.append(dict(id=f'SN_BOW_RIM_{k:02d}', face='Bow Shield rim', p=_at(0.5*(st['face']+st['truss_aft']), u, st['shield_r']-tile_thickness_m(s)), n=u))
    for seg in stern_shield_segments(s)+rim_cover_segments(s):
        c = seg['cells'][len(seg['cells'])//2]; rc, ac = 0.5*(c[0]+c[1]), 0.5*(c[2]+c[3])
        face = 'Rim Back Cover' if seg['family'] == 'RIM' else f"Stern Shield {seg['family']}"
        out.append(dict(id=f"SN_{seg['id']}", face=face, p=_at(seg['x']-0.08, _radial(ac), rc), n=(-1.0, 0.0, 0.0)))
    for e in engine_axes(s):
        cy, cz = engine_axis_at(e, A['cowl_x_m']); r = 0.5*(A['r_out_m']+6.0)
        for k in range(N['cowl_tiles_per_engine']):
            a = math.radians(45.0+360.0*k/N['cowl_tiles_per_engine'])
            out.append(dict(id=f"SN_COWL_{e['engine']}_{k}", face='Engine Armour', p=(A['cowl_x_m']-0.06, cy+r*math.cos(a), cz+r*math.sin(a)), n=(-1.0, 0.0, 0.0)))
    return out


def tile_thickness_m(s):
    return 0.08*config(s)['strike_net']['tile_m']


def frame_tube_max_m(s):
    c = config(s)
    return max(h['tube_r_m'] for h in c['stern_shield']['hoops']+c['rim_cover']['hoops'])


def refractory_tile(face):
    """#78 A8: the stern and Engine Armour tiles are a refractory impact-sensor class (PVDF melts near 450 K)."""
    return face.startswith(('Stern Shield', 'Engine Armour'))


# ---------- Crown thrust girder (#57 design C at the released station) ----------------------------------------------------------------

def _az(p):
    return math.degrees(math.atan2(p[2], p[1])) % 360


def _wrap(d):
    return ((d+180) % 360)-180


def girder_nodes(s):
    """The thrust-ring nodes (strut-foot plane) and the girder's aft ring nodes, depth_m further aft."""
    import vertex_cluster as vc
    front = vc.ring_nodes(s); depth = config(s)['crown_girder']['depth_m']
    return front, [(n[0]-depth, n[1], n[2]) for n in front]


def crown_girder_members(s):
    """Per engine two A-frames from the cradle's hub-side points to a thrust-ring node and an aft-ring node, and two flank struts to the
    nearest clear aft-ring node on their own side; the girder's aft ring, posts and diagonals. Replaces the released thrust struts and flank
    ties (vertex_cluster.frame). Landings clear the comms gimbal sweeps and never cross the engine body; thrust-ring landings use the released
    strut foot (vertex_cluster.strut_foot), inboard of the node fitting where the aft RCS pods stand. (name, p0, p1, radius, role)."""
    import vertex_cluster as vc
    G = config(s)['crown_girder']; front, aft = girder_nodes(s); out = []
    for pl in vc.placements(s):
        j = pl['n']; az_e = pl['azimuth_deg'] % 360
        for side, loc in (('A', 150), ('B', 210)):
            c = vc.cradle_point(s, pl, loc)
            order = sorted(range(12), key=lambda k: abs(_wrap(_az(front[k])-_az(c))))
            picks = []
            for k in order:
                for ring, nodes in (('TR', front), ('AR', aft)):
                    if len(picks) < 2 and all(p[0] != ring for p in picks) and vc.clear_of_keepouts(s, c, nodes[k], G['aframe_tube_r_m']*1.1):
                        picks.append((ring, k))
                if len(picks) == 2:
                    break
            for ring, k in picks:
                node = vc.strut_foot(s, front[k], G['aframe_tube_r_m']) if ring == 'TR' else aft[k]
                out.append(dict(name=f'CL_N{j}_AFrame_{side}_{ring}{k:02}', p0=c, p1=node, r=G['aframe_tube_r_m'], role='primary thrust path'))
        used = {int(m['name'][-2:]) for m in out if m['name'].startswith(f'CL_N{j}_AFrame')}
        for side, loc in (('A', 90), ('B', 270)):
            c = vc.cradle_point(s, pl, loc)
            sign = 1 if _wrap(_az(c)-az_e) > 0 else -1
            own = [k for k in range(12) if _wrap(_az(aft[k])-az_e)*sign > 0 and abs(_wrap(_az(aft[k])-az_e)) < 75]
            near = sorted(own, key=lambda k: (k in used, math.dist(c, aft[k])))
            k = next((k for k in near if vc.clear_of_keepouts(s, c, aft[k], G['flank_tube_r_m']*1.1)), None)
            if k is None:
                k = next(k for k in sorted(range(12), key=lambda k: math.dist(c, aft[k])) if vc.clear_of_keepouts(s, c, aft[k], G['flank_tube_r_m']*1.1))
            out.append(dict(name=f'CL_N{j}_Flank_Strut_{side}_AR{k:02}', p0=c, p1=aft[k], r=G['flank_tube_r_m'], role='flank thrust path'))
    for k in range(12):
        out.append(dict(name=f'CL_Girder_AftRing_{k:02}', p0=aft[k], p1=aft[(k+1) % 12], r=G['ring_tube_r_m'], role='thrust girder aft ring'))
        foot = vc.strut_foot(s, front[k], G['post_tube_r_m'])
        out.append(dict(name=f'CL_Girder_Post_{k:02}', p0=foot, p1=aft[k], r=G['post_tube_r_m'], role='thrust girder post'))
        out.append(dict(name=f'CL_Girder_Diagonal_{k:02}', p0=foot, p1=aft[(k+1) % 12], r=G['post_tube_r_m'], role='thrust girder diagonal'))
    return out


# ---------- collar legs ---------------------------------------------------------------------------------------------------------------

def crown_frame(s):
    """The cluster frame members the ship draws: vertex_cluster.frame, with the per-engine thrust struts and flank ties replaced by the
    Crown thrust girder when crown_frame is GIRDER. vertex_cluster.frame itself stays the released frame its pinned Vertex evidence audits."""
    import vertex_cluster as vc
    import vertex_engine as ve
    released = vc.frame(s)
    if not (crown_girder(s) or engine_collars(s)):
        return released
    replaced = re.compile(r'^CL_N\d+_(Thrust_Strut_\d+|Flank_Tie_[AB])$')
    kept = [p for p in released if not replaced.match(p['name'])]
    if engine_collars(s):
        return kept
    girder = [ve.part(m['name'], 'STRUCTURE', 'tube', 'structure', note=f"Crown thrust girder ({m['role']}): {CANDIDATE}",
                      points=[m['p0'], m['p1']], radius=m['r']) for m in crown_girder_members(s)]
    return kept+girder


def reroute_collar(s, members):
    """#57 H2 with the #74 companion: the ring-side collar:14 legs (one end on the hull, r < foot_r_max) land on the x land_x nodes at the
    same radius and azimuth, and the collar:15-21 groups take the stiffened outer radius (wall kept). Returns (members, report), the report
    in the architecture hardening shape (problem, resized, added_kg)."""
    from architecture import DENSITY
    C = config(s)['collar']; out = []
    rep = dict(problem='EC-1 collar legs rerouted and collar:15-21 stiffened (#57 H2, #74)', resized=0, rerouted=0, stiffened=0, added_kg=0.0)

    def shell_kg(m, r):
        return DENSITY[m['mat']]*2*math.pi*r*m['t']*math.dist(m['p0'], m['p1'])
    for m in members:
        if m['group'] == C['group']:
            before = shell_kg(m, m['r'])
            for end in ('p0', 'p1'):
                q = m[end]
                if math.hypot(q[1], q[2]) < C['foot_r_max_m']:
                    m = dict(m, **{end: (C['land_x_m'], q[1], q[2])}, hardening='EC-1 collar legs'); rep['rerouted'] += 1
            rep['added_kg'] += shell_kg(m, m['r'])-before
        elif m['group'] in C['stiffen_groups']:
            stiffened = dict(m, r=m['r']*C['stiffen_radius_factor'], hardening='EC-1 collar stiffening'); rep['stiffened'] += 1
            rep['added_kg'] += shell_kg(stiffened, stiffened['r'])-shell_kg(m, m['r']); m = stiffened
        out.append(m)
    rep['resized'] = rep['rerouted']+rep['stiffened']
    return out, rep


def low_tabs_mode(s):
    return config(s).get('low_tabs', 'RELEASED')


def low_tab_panels(s, mode=None):
    """The six LOW forward tab panels, two per blade (side A at -t, side B at +t of the blade plane), each with its four corners in order
    round the emitting face, the emitting face's unit normal and its face area. RELEASED: radial panels 1.0 m either side of the blade
    plane over the ring bay, emitting away from the plane (WSI-1.0 split tabs). CANOPY: the same face area over the farm, the panel plane
    normal to the blade azimuth at r_normal_m, emitting outward and facing the vessels with its low-e back."""
    import architecture
    mode = mode or low_tabs_mode(s)
    tabs = architecture.radiator_layout(s)['low_tabs']
    (x0, x1), (r0, r1) = (x+architecture.dx(s) for x in tabs['x']), tabs['r']
    panel_area_m2 = (x1-x0)*(r1-r0)
    panels = []
    for az_deg in architecture.blades(s):
        radial = _radial(az_deg)
        across = (0.0, -radial[2], radial[1])
        for sign, side in ((-1, 'A'), (1, 'B')):
            if mode == 'CANOPY':
                C = config(s)['low_tab_canopy']; cx0, cx1 = C['x_m']; r_n = C['r_normal_m']
                t_in = sign*C['t_inner_m']; t_out = sign*(C['t_inner_m']+panel_area_m2/(cx1-cx0))
                corners = [_along(_at(x, radial, r_n), across, t) for x, t in ((cx0, t_in), (cx1, t_in), (cx1, t_out), (cx0, t_out))]
                normal = radial
            else:
                t_off = sign*tabs['t_offset_m']
                corners = [_along(_at(x, radial, r), across, t_off) for x, r in ((x0, r0), (x1, r0), (x1, r1), (x0, r1))]
                normal = tuple(sign*c for c in across)
            panels.append(dict(name=f'Arch_LOW_Tab_{az_deg:.0f}_{side}', az_deg=az_deg, side=side, corners=corners, normal=normal,
                               face_area_m2=panel_area_m2))
    return panels
