"""The twelve Dustbreak guns behind flush doors on the steep Bow Shield (issues 90 and 92). Pure geometry in the bay frame (local +X axial, +Y
radial, +Z tangential) unless a function says otherwise; forward_shield.py owns bays, controls and weights."""
import math
import forward_shield as fsh

DOOR_ARC_SAMPLES = 5


def table(s):
    return s['forward_shield']['gun_doors']


def head_radius_m(s):
    return fsh.prototype(s)['crown_emitter_diameter_m']/2


def muzzle_x_stowed(s):
    """The stowed head's front, as far forward as the lowered skin doors allow over the head's footprint."""
    p = fsh.prototype(s); q = table(s); outer_r = p['crown_stowed_radius_m']+head_radius_m(s)
    return fsh.skin_aft_at(s, outer_r)-q['drop_m']-q['beam_clearance_m']


def carriage_x_stowed(s):
    p = fsh.prototype(s)
    return muzzle_x_stowed(s)-p['crown_emitter_length_m']-p['crown_carriage_axial_m']/2


def stroke_m(s):
    """Travel that brings the whole head, back included, clear ahead of the skin at the head's inner edge."""
    p = fsh.prototype(s); inner_r = p['crown_stowed_radius_m']-head_radius_m(s)
    return fsh.face_x_at(s, inner_r)+table(s)['head_forward_clearance_m']-(carriage_x_stowed(s)-p['crown_carriage_axial_m']/2)


def beam_radius_at_layer_m(s):
    """Radius that a full-aperture beam, turned to the pointing limit, needs at the far extended layer."""
    p = fsh.prototype(s); far = fsh.disruptor_layers(s)[-1]; inner_r = p['crown_stowed_radius_m']-head_radius_m(s)
    reach = fsh.layer_x_extended(s, far, inner_r)[1]-(carriage_x_stowed(s)+stroke_m(s))
    return head_radius_m(s)+reach*math.tan(math.radians(p['crown_head_max_deg']))


def port_half_m(s):
    return beam_radius_at_layer_m(s)+table(s)['beam_clearance_m']


def doors(s):
    """The door sets of one bay: the skin first, then each layer. Offsets are from the shield face at the same radius."""
    c = fsh.crown(s); w = fsh.crown_skin_windows(s)[0]; port = fsh.crown_ports(s)[0]; t = fsh.prototype(s)['skin_thickness_m']
    out = [dict(surface='SKIN', layer=0, r0=w['r0'], r1=w['r1'], width=w['width'], half_angle=w['half_angle'], aft_offset=-t, thickness=t)]
    out += [dict(surface='LAYER', layer=q['index'], r0=port['r0'], r1=port['r1'], width=port['width'], half_angle=port['half_angle'], aft_offset=q['standoff'], thickness=q['thickness'])
            for q in fsh.disruptor_layers(s)]
    return [dict(d, slide=2*d['r1']*math.sin(d['half_angle']/2)+fsh.clearance(s), drop=table(s)['drop_m'], stowed_r=c['stowed_r']) for d in out]


def leaf_name(bay_index, door, side):
    leaf = 'A' if side < 0 else 'B'
    return f'Crown_Shutter_{bay_index:02}_{leaf}' if door['surface'] == 'SKIN' else f"Crown_Port_Cover_{bay_index:02}_{door['layer']}_{leaf}"


def leaf_mesh(s, door, side):
    """One closed door leaf, following the cone. X is measured from the shield face's rim plane plus the door's own aft offset."""
    j = table(s)['joint_m']; r0, r1 = door['r0']+j, door['r1']-j; vs = []; n = DOOR_ARC_SAMPLES; datum = leaf_datum_x(s, door)
    for lift in (0.0, door['thickness']):
        for r in (r0, r1):
            lo, hi = j/2/r, door['half_angle']-j/r
            for i in range(n):
                a = side*(lo+(hi-lo)*i/(n-1)); vs.append((fsh.face_x_at(s, r)+door['aft_offset']+lift-datum, r*math.cos(a), r*math.sin(a)))
    at = lambda lift, row, i: 2*n*lift+n*row+i; fs = []
    for i in range(n-1):
        fs += [(at(1, 0, i), at(1, 1, i), at(1, 1, i+1), at(1, 0, i+1)), (at(0, 0, i), at(0, 0, i+1), at(0, 1, i+1), at(0, 1, i)),
               (at(0, 0, i), at(1, 0, i), at(1, 0, i+1), at(0, 0, i+1)), (at(0, 1, i), at(0, 1, i+1), at(1, 1, i+1), at(1, 1, i))]
    fs += [(at(0, 0, 0), at(0, 1, 0), at(1, 1, 0), at(1, 0, 0)), (at(0, 0, n-1), at(1, 0, n-1), at(1, 1, n-1), at(0, 1, n-1))]
    return vs, (fs if side > 0 else [tuple(reversed(f)) for f in fs])


def leaf_datum_x(s, door):
    return fsh.face_x_at(s, fsh.shield_radius(s))+door['aft_offset']


def door_drop_phase(opening):
    return min(1.0, 4*opening)


def door_slide_phase(opening):
    return max(0.0, (4*opening-1)/3)


def arm_stages(s):
    """The telescoping arm behind the head: the first stage stands on the housing's aft plate, each further one takes an equal share of the stroke."""
    q = table(s); c = fsh.crown(s); back = c['carriage_x']-c['carriage']['axial']/2; x0 = c['x0']; radii = q['arm_stage_radii_m']; n = len(radii); step = 0.05
    return [dict(index=k+1, radius=r, x0=x0+step*k, x1=back-step*(n-1-k), travel_share=k/(n-1)) for k, r in enumerate(radii)]


def fields_of_travel(s):
    """Radii, axial spans and overlaps the screen checks."""
    a = arm_stages(s); stroke = stroke_m(s)
    return dict(stroke_m=stroke, arm_overlap_m=min(p['x1']-q['x0']-stroke*(q['travel_share']-p['travel_share']) for p, q in zip(a, a[1:])))


def screen(s):
    """(name, ok, detail) for guns, doors and beam ports."""
    p = fsh.prototype(s); c = fsh.crown(s); q = table(s); clr = fsh.clearance(s); st = fsh.stations(s); out = []
    skin, *layer_doors = doors(s); head_r = head_radius_m(s); r_in, r_out = c['stowed_r']-head_r, c['stowed_r']+head_r
    out.append(('head passes its skin window', skin['r0'] <= r_in-q['beam_clearance_m'] and skin['r1'] >= r_out+q['beam_clearance_m'] and skin['width'] >= 2*head_r+2*q['beam_clearance_m'], f"{skin['width']:.2f} m wide"))
    out.append(('window inside the housing', c['inner_r'] <= skin['r0'] and skin['r1'] <= c['outer_r'], f"{skin['r0']:.2f} to {skin['r1']:.2f} m"))
    out.append(('housing inside the rim depth', c['x0'] >= st['truss_aft']-1e-9, f"{c['x0']-st['truss_aft']:.2f} m"))
    out.append(('beam ports inside the rim', layer_doors[0]['r1'] <= fsh.shield_radius(s)-0.3, f"{layer_doors[0]['r1']:.2f} m"))
    travel = fields_of_travel(s)
    out.append(('arm keeps its overlap', travel['arm_overlap_m'] >= 0.3, f"{travel['arm_overlap_m']:.2f} m over a {travel['stroke_m']:.2f} m stroke"))
    radii = q['arm_stage_radii_m']
    out.append(('arm stages nest', all(a-b >= q['arm_wall_clearance_m'] for a, b in zip(radii, radii[1:])), f'{radii}'))
    for d in doors(s):
        gaps = []
        for side in (-1, 1):
            for x, y, z in leaf_mesh(s, d, side)[0]:
                z_open = z+side*d['slide']; r = math.hypot(y, z_open)
                gaps.append(fsh.face_x_at(s, r)+d['aft_offset']-(x+leaf_datum_x(s, d)-d['drop']))
        out.append((f"{d['surface'].lower()} {d['layer']} doors part under their surface", min(gaps) >= 0.01, f'{min(gaps):.3f} m'))
        inner_edge = min(abs(z+side*d['slide']) for side in (-1, 1) for _, _, z in leaf_mesh(s, d, side)[0])
        out.append((f"{d['surface'].lower()} {d['layer']} doors uncover the opening", inner_edge >= d['r1']*math.sin(d['half_angle']), f"{inner_edge:.2f} m"))
    near = fsh.disruptor_layers(s)[0]; import front_lances
    frame_aft = fsh.layer_x_extended(s, near, r_out)[0]-front_lances.layers_table(s)['frame_depth_m']
    out.append(('extended heads stay behind the near layer', frame_aft-(muzzle_x_stowed(s)+stroke_m(s)) >= clr, f'{frame_aft-(muzzle_x_stowed(s)+stroke_m(s)):.2f} m'))
    return out


MIRROR_CELL_RINGS = 3
HEAD_SIDES = 36
FIN_COUNT = 18


def _mirror_x(s, r):
    """Dish surface in head coordinates: shallow at the middle, rising to the rim."""
    length = fsh.prototype(s)['crown_emitter_length_m']
    return length*(0.42+0.30*(r/head_radius_m(s))**2)


def head_shell_mesh(s):
    """The light head's body: domed back, side wall, open front lip and the cooling fins on its back."""
    import front_lances
    R = head_radius_m(s); L = fsh.prototype(s)['crown_emitter_length_m']; lip = R-0.07
    shell = front_lances.turned_profile([(0.0, 0.0), (0.0, 0.36*R), (0.16*L, 0.84*R), (0.42*L, R), (L-0.03, R), (L, R-0.03), (L, lip), *((_mirror_x(s, lip*f)-0.03, lip*f) for f in (1.0, 0.75, 0.5, 0.25, 0.0))], HEAD_SIDES)
    parts = [shell]
    for k in range(FIN_COUNT):
        a = 2*math.pi*(k+0.5)/FIN_COUNT; c, sn = math.cos(a), math.sin(a); w = 0.012
        corners = [(0.02, 0.42*R), (0.17*L, 0.86*R), (0.05*L, 0.86*R), (-0.06, 0.60*R)]
        vs = [(x, r*c-t*sn, r*sn+t*c) for t in (-w, w) for x, r in corners]
        parts.append((vs, [(0, 1, 2, 3), (7, 6, 5, 4)]+[(i, 4+i, 4+(i+1) % 4, (i+1) % 4) for i in range(4)]))
    return fsh.merged(parts)


def mirror_mesh(s):
    """The segmented mirror: hexagonal cells on the dish with open joints, each split into six facets."""
    R = head_radius_m(s)-0.09; n = MIRROR_CELL_RINGS; side = R/(n*math.sqrt(3)+1); gap = 0.012; vs, fs = [], []
    for q in range(-n, n+1):
        for r in range(max(-n, -q-n), min(n, -q+n)+1):
            cy, cz = side*1.5*q, side*math.sqrt(3)*(r+q/2)
            if q == r == 0:
                continue
            o = len(vs); vs.append((_mirror_x(s, math.hypot(cy, cz)), cy, cz))
            for y, z in fsh.hexagon(side-gap, cy, cz):
                vs.append((_mirror_x(s, math.hypot(y, z)), y, z))
            fs += [(o, o+1+k, o+1+(k+1) % 6) for k in range(6)]
    return vs, fs


def feed_mesh(s):
    """The central feed: the interceptor tube through the mirror, the small secondary mirror round it and its three thin struts."""
    import front_lances
    p = fsh.prototype(s); L = p['crown_emitter_length_m']; r = p['crown_launcher_diameter_m']/2; x0 = L-p['crown_launcher_length_m']; R = head_radius_m(s)-0.07
    tube = front_lances.turned_profile([(x0, 0.0), (x0, r), (L-0.10, r), (L-0.10, 1.7*r), (L-0.04, 1.7*r), (L-0.04, r), (L, r), (L, 0.7*r), (L-0.2, 0.7*r), (L-0.2, 0.0)], 18)
    struts = [front_lances.strut_mesh((L-0.07, 1.6*r*math.cos(a), 1.6*r*math.sin(a)), (L-0.07, R*math.cos(a), R*math.sin(a)), 0.018, 5) for a in (2*math.pi*(k+0.25)/3 for k in range(3))]
    return fsh.merged([tube, *struts])


def carriage_mesh(s):
    """Round bearing drum behind the head with its six pointing actuators."""
    import front_lances
    c = fsh.crown(s)['carriage']; h = c['axial']/2; r = c['radial']/2; R = head_radius_m(s)
    drum = front_lances.turned_profile([(-h, 0.0), (-h, r), (-h+0.05, r), (-h+0.05, r-0.06), (h-0.05, r-0.06), (h-0.05, r), (h, r), (h, 0.0)])
    rods = [front_lances.strut_mesh((0.0, (r-0.03)*math.cos(a), (r-0.03)*math.sin(a)), (h+0.11, 0.62*R*math.cos(b), 0.62*R*math.sin(b)), 0.035, 6)
            for a, b in ((2*math.pi*k/6, 2*math.pi*(k+(0.35 if k % 2 else -0.35))/6) for k in range(6))]
    return fsh.merged([drum, *rods])


def arm_stage_mesh(s, stage):
    """One arm tube from its own aft end, with a seal ring at the head end; the fixed stage carries a root flange."""
    import front_lances
    L = stage['x1']-stage['x0']; r = stage['radius']; band = r+0.02
    root = [(0.0, 0.0), (0.0, 1.5*r), (0.06, 1.5*r), (0.06, r)] if stage['index'] == 1 else [(0.0, 0.0), (0.0, r)]
    return front_lances.turned_profile([*root, (L-0.10, r), (L-0.10, band), (L, band), (L, 0.0)], 20)


def service_line_meshes(s):
    """Cooling and power lines looped from the housing's aft plate to the drum, stowed; one flexible loop on each side of the arm."""
    import front_lances
    c = fsh.crown(s); x0 = c['x0']; x1 = c['carriage_x']-c['carriage']['axial']/2; parts = []
    for side in (-1, 1):
        for k, r in enumerate((0.05, 0.03)):
            t = side*(0.62+0.11*k); pts = [(x0+0.02, t, 0.35), (x0+0.55*(x1-x0), t+side*0.12, 0.42), (x1-0.12, t, 0.18), (x1+0.02, side*0.42, 0.06)]
            parts += [front_lances.strut_mesh(a, b, r, 6) for a, b in zip(pts, pts[1:])]
    return fsh.merged(parts)
