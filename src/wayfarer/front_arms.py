"""The eight arms behind the Bow Shield's rim (issue 95): four carry the EYE telescopes, four the dust guns. Pure geometry and motion.

Bay frame: local +X axial, +Y radial, +Z tangential, turned to the arm's azimuth. An arm turns about the tangential axis of its hinge, from
parked (inboard, behind the shield) over aft to swung out (outboard of the rim). At its end a roll joint turns about the arm and a tilt joint
turns the head about a cross axis, so that a swung-out head can look at any direction the ship itself does not cover. Head frame: +X along the
line of sight, +Y toward the hinge; parked, the head looks aft with its lid closed."""
import math
import forward_shield as fsh
import reconciled

EYE, GUN = 'EYE', 'GUN'
INWARD_LIMIT = 0.02            # sine of the inward tilt that still passes the rim; heads the ship covers wait at it with the lid closed
FULL_AIM_DEG = 180.0
EYE_CONTROL = 'EYE_ARM_CTRL'
EYE_CONTROLS = ('eye_swing', 'crown_point', 'crown_azimuth', *(f'eye_shutter_{j}' for j in range(1, 5)))


def table(s):
    return s['reconciled']['front_arms']


def active(s):
    return fsh.steep_cone(s) is not None and reconciled.eye_on_turrets(s)


def head_radius_m(s, kind):
    return s['reconciled']['turrets']['head_radius_m'] if kind == EYE else s['forward_shield']['gun_arms']['head_radius_m']


def head_half_m(s, kind):
    return (s['reconciled']['turrets']['head_len_m'] if kind == EYE else s['forward_shield']['gun_arms']['head_len_m'])/2


def head_ahead_m(s, kind):
    """Distance from the joints to the head's middle along the line of sight."""
    return table(s)['eye_head_ahead_m' if kind == EYE else 'gun_head_ahead_m']


def head_aside_m(s, kind):
    """Distance from the joints to the line of sight."""
    return head_radius_m(s, kind)+table(s)['wrist_m']


def arms(s):
    """Hinge, joint and azimuth of all eight arms: telescopes F1 to F4, then guns 1 to 4 from +Y toward +Z. Of each kind, two opposite arms swing out
    over the first half of the control and the other two, the reserve, over the second half."""
    t = s['reconciled']['turrets']; hinge_x = fsh.stations(s)['truss_aft']-t['hinge_aft_of_rim_m']; out = []
    rows = [(EYE, q['index'], q['azimuth_deg']) for q in reconciled.turrets(s)]+[(GUN, k, a) for k, a in enumerate(table(s)['gun_azimuths_deg'], 1)]
    for kind, index, deg in rows:
        rank = sorted(d for k, _, d in rows if k == kind).index(deg)
        out.append(dict(kind=kind, index=index, name='Gun' if kind == GUN else 'EYE', azimuth=math.radians(deg), azimuth_deg=deg, hinge_x=hinge_x, hinge_r=t['hinge_r_m'],
                        reserve=rank % 2 == 1, reach_m=t['arm_len_m'], joint_m=t['arm_len_m']-head_aside_m(s, kind)))
    return out


def guns(s):
    return [a for a in arms(s) if a['kind'] == GUN]


def telescopes(s):
    return [a for a in arms(s) if a['kind'] == EYE]


def frame_names(arm):
    """Names of the bay, swing, roll and head frames."""
    return tuple(f"{arm['name']}_{part}_Frame_{arm['index']:02}" for part in ('Bay', 'Swing', 'Roll', 'Head'))


# ---------- motion --------------------------------------------------------------------------------------------------------------------

def aim_angles(azimuth, away_from_bow, toward):
    """Roll about the arm and outward tilt that point a swung-out head `away_from_bow` radians from the bow toward the ship azimuth `toward`, and
    whether that direction is free of the ship."""
    d = toward-azimuth; outward = math.sin(away_from_bow)*math.cos(d)
    return math.atan2(math.sin(away_from_bow)*math.sin(d), math.cos(away_from_bow)), math.asin(max(-INWARD_LIMIT, min(1.0, outward))), outward > -INWARD_LIMIT


def pose(s, values):
    """Per arm: swing weight, roll, tilt, lid opening and whether its direction is free, for a control state."""
    out = []; away = math.pi*values['crown_point']; toward = 2*math.pi*values['crown_azimuth']; count = len(guns(s))
    for a in arms(s):
        jammed = a['kind'] == GUN and abs(count*values['crown_fault']-a['index']) < 0.5; level = values['crown_engage'] if a['kind'] == GUN else values['eye_swing']
        swing = 0.0 if jammed else max(0.0, 2*level-1) if a['reserve'] else min(1.0, 2*level)
        roll, tilt, free = aim_angles(a['azimuth'], away, toward); out_now = 1.0 if swing >= 1.0 else 0.0
        lid = (values['crown_prepare'] if a['kind'] == GUN else 1.0-values[f"eye_shutter_{a['index']}"])*out_now*(1.0 if free else 0.0)
        out.append(dict(a, swing=swing, roll=roll*out_now, tilt=tilt*out_now, lid=lid, free=free, jammed=jammed))
    return out


def _turned(p, axis, angle):
    c, sn = math.cos(angle), math.sin(angle); x, y, z = p
    return (x*c-y*sn, x*sn+y*c, z) if axis == 'z' else (x*c+z*sn, y, -x*sn+z*c)


def head_seat(s, kind):
    """Origin of the head in its frame on the tilt joint; the head is also turned half a turn about local Y there."""
    return (-head_ahead_m(s, kind), -head_aside_m(s, kind), 0.0)


def to_bay(s, row, p):
    """A point of the head (head coordinates) in the bay frame."""
    ox, oy, oz = head_seat(s, row['kind']); x, y, z = p
    x, y, z = _turned(_turned((ox-x, oy+y, oz-z), 'z', row['tilt']), 'y', row['roll'])
    x, y, z = _turned((x, y-row['joint_m'], z), 'z', -math.pi*row['swing'])
    return x+row['hinge_x'], y+row['hinge_r'], z


def to_ship(row, p):
    x, y, z = p; c, sn = math.cos(row['azimuth']), math.sin(row['azimuth'])
    return x, y*c-z*sn, y*sn+z*c


def drivers(s, kind):
    """(object, data path, index, expression) for the arms of one kind; the short names are forward_shield.VARIABLES."""
    out = []; count = len(guns(s)); n = lid_leaves(s, kind); opened = math.radians(lid_open_deg(s, kind)); away = '3.1415927*pt'
    for a in (q for q in arms(s) if q['kind'] == kind):
        _, swing, roll, head = frame_names(a); sound = f"*(abs({count}*flt-{a['index']})>=0.5)" if kind == GUN else ''
        level = 'eng' if kind == GUN else 'swg'; weight = (f'max(0,2*{level}-1)' if a['reserve'] else f'min(1,2*{level})')+sound; toward = f"(6.2831853*az-{a['azimuth']:.8g})"; out_now = f'(({weight})>=1)'
        outward = f'sin({away})*cos({toward})'
        out.append((swing, 'rotation_euler', 2, f'-3.1415927*{weight}'))
        out.append((roll, 'rotation_euler', 1, f'{out_now}*atan2(sin({away})*sin({toward}),cos({away}))'))
        out.append((head, 'rotation_euler', 2, f'{out_now}*asin(max(-{INWARD_LIMIT},min(1,{outward})))'))
        lid = 'prep' if kind == GUN else f"(1-e{a['index']})"
        out += [(leaf_name(a, k), 'rotation_euler', 2, f'{opened:.8g}*{lid}*{out_now}*({outward}>-{INWARD_LIMIT})') for k in range(1, n+1)]
    return out


def display(s, row):
    """The driven values of one posed arm, as drivers() gives them."""
    _, swing, roll, head = frame_names(row); opened = math.radians(lid_open_deg(s, row['kind']))
    return {(swing, 'rotation_euler', 2): -math.pi*row['swing'], (roll, 'rotation_euler', 1): row['roll'], (head, 'rotation_euler', 2): row['tilt'],
            **{(leaf_name(row, k), 'rotation_euler', 2): opened*row['lid'] for k in range(1, lid_leaves(s, row['kind'])+1)}}


def lid_leaves(s, kind):
    return (s['reconciled']['telescope'] if kind == EYE else s['forward_shield']['gun_arms'])['lid_leaf_count']


def lid_open_deg(s, kind):
    return (s['reconciled']['telescope'] if kind == EYE else s['forward_shield']['gun_arms'])['lid_open_deg']


def leaf_name(arm, k):
    return f"{arm['name']}_Lid_{arm['index']:02}_{k}"


# ---------- parts the arms share --------------------------------------------------------------------------------------------------------

def arm_tube(s, arm):
    """The arm in its swing frame: from the hinge to the roll joint."""
    return (0.0, 0.0, 0.0), (0.0, -(arm['joint_m']-table(s)['roll_drum_half_m']), 0.0), s['reconciled']['turrets']['arm_radius_m']


def _about_y(mesh):
    vs, fs = mesh
    return [(-y, x, z) for x, y, z in vs], fs


def _about_z(mesh):
    vs, fs = mesh
    return [(-z, y, x) for x, y, z in vs], fs


def roll_mesh(s):
    """Roll drum on the arm's end with the two cheeks that hold the tilt pin, in the roll frame (origin on the joint, the arm lies toward +Y)."""
    import front_lances
    q = table(s); r = s['reconciled']['turrets']['arm_radius_m']; h = q['roll_drum_half_m']; w = q['cheek_half_gap_m']; t = q['cheek_m']; reach = q['pin_radius_m']+0.07
    drum = _about_y(front_lances.turned_profile([(h-0.02, 0.0), (h-0.02, r+0.05), (h+0.10, r+0.05), (h+0.12, r+0.03), (h+0.24, r+0.03), (h+0.24, 0.0)], 28))
    parts = [drum]
    for side in (-1, 1):
        z0, z1 = side*w, side*(w+t); outline = [(-reach, h), (reach, h), (reach, 0.0), (0.6*reach, -0.8*reach), (-0.6*reach, -0.8*reach), (-reach, 0.0)]; n = len(outline)
        vs = [(x, y, z) for z in (z0, z1) for x, y in outline]; faces = [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n)), *((i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n))]
        parts.append((vs, faces))
    return fsh.merged(parts)


def knuckle_mesh(s, kind):
    """Tilt pin and the block that joins it to the head's bearing, in the head frame on the tilt joint."""
    import front_lances
    q = table(s); w = q['cheek_half_gap_m']-0.02; end = head_aside_m(s, kind)-head_radius_m(s, kind)-0.18; r = q['pin_radius_m']; b = 0.8*r
    pin = _about_z(front_lances.turned_profile([(-w-q['cheek_m']-0.06, 0.0), (-w-q['cheek_m']-0.06, 0.5*r), (-w, 0.5*r), (-w, r), (w, r), (w, 0.5*r), (w+q['cheek_m']+0.06, 0.5*r), (w+q['cheek_m']+0.06, 0.0)], 24))
    vs = [(x, y, z) for x in (-b, b) for y in (-end, 0.0) for z in (-0.8*w, 0.8*w)]
    return fsh.merged([pin, (vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])])


def guard_sleeve(s, arm):
    """The sleeve that keeps dust off the arm: it turns with the arm (p0, p1, radius in the swing frame)."""
    g = s['reconciled']['turret_guard']; t = s['reconciled']['turrets']; r = max(t['arm_radius_m'], t['pylon_radius_m'])+g['sleeve_gap_m']
    return (0.0, -s['reconciled']['telescope']['hinge_radius_m'], 0.0), (0.0, -(arm['joint_m']-table(s)['roll_drum_half_m']-0.3), 0.0), r


# ---------- fit and view ----------------------------------------------------------------------------------------------------------------

def head_points(s, kind):
    """Outline of a head with its closed lid, in head coordinates."""
    R, h = head_radius_m(s, kind), head_half_m(s, kind); lid = s['reconciled']['turrets']['lid_thickness_m']+0.05
    return [(x, f*R*math.cos(a), f*R*math.sin(a)) for x in (-h, 0.0, h+lid) for f in (0.5, 1.0) for a in (2*math.pi*k/24 for k in range(24))]


def rim_gap_m(s, p, x_rim):
    """From a ship point to the shield, taken as the solid cylinder of its full radius ahead of the rim's aft face."""
    return math.hypot(max(0.0, x_rim-p[0]), max(0.0, math.hypot(p[1], p[2])-fsh.shield_radius(s)))


def aim_values(away_deg, toward_deg):
    return dict(crown_point=away_deg/FULL_AIM_DEG, crown_azimuth=(toward_deg % 360.0)/360.0, crown_engage=1.0, eye_swing=1.0, crown_prepare=1.0, crown_fault=0.0, **{f'eye_shutter_{j}': 0.0 for j in range(1, 5)})


def neighbours(s):
    """Fixed things near the parked arms as (name, y, z, radius)."""
    import plate_magazine
    import scouts
    out = [(f'outer beam {k}', *o) for k, o in enumerate(reconciled.beam_openings(s), 1)]
    out += [(f"scout {p['index']}", *p['p'][1:], s['reconciled']['scouts']['parked_radius_m']) for p in scouts.parked(s)]
    return out+[(r['name'], r['y'], r['z'], r['reach_m']) for r in plate_magazine.racks(s)]


def views(s, step_deg=10):
    """(angle from the bow, ship azimuth, free guns, free telescopes) over all directions."""
    rows = []
    for away in range(0, 181, step_deg):
        for toward in range(0, 360, step_deg):
            posed = [aim_angles(a['azimuth'], math.radians(away), math.radians(toward))[2] for a in arms(s)]
            kinds = [a['kind'] for a in arms(s)]
            rows.append((away, toward, sum(f for f, k in zip(posed, kinds) if k == GUN), sum(f for f, k in zip(posed, kinds) if k == EYE)))
    return rows


def screen(s):
    """(name, ok, detail) for the arms parked, swinging and swung out in every direction."""
    out = []; x_rim = fsh.stations(s)['truss_aft']; clr = fsh.clearance(s); t = s['reconciled']['turrets']
    parked = []
    for a in arms(s):
        y, z = ((a['hinge_r']-a['reach_m'])*f(a['azimuth']) for f in (math.cos, math.sin)); R = head_radius_m(s, a['kind'])
        parked += [(math.hypot(y-ny, z-nz)-R-nr, f"{a['name']} {a['index']} to {name}") for name, ny, nz, nr in neighbours(s)]
        parked += [(2*(a['hinge_r']-a['reach_m'])*abs(math.sin((a['azimuth']-b['azimuth'])/2))-R-head_radius_m(s, b['kind']), f"{a['name']} {a['index']} to {b['name']} {b['index']}") for b in arms(s) if b['azimuth'] != a['azimuth']]
    gap, where = min(parked)
    out.append(('parked heads clear beams, scouts, racks and each other', gap >= 0.5, f'{gap:.2f} m ({where})'))
    swept = []
    for a in (guns(s)[0], telescopes(s)[0]):
        for k in range(0, 41):
            row = dict(a, swing=k/40, roll=0.0, tilt=0.0); posed = [to_bay(s, row, p) for p in head_points(s, a['kind'])]
            swept.append((min(rim_gap_m(s, p, x_rim) for p in posed), a['name']))
    out.append(('heads swing past the rim', min(swept)[0] >= clr, f'{min(swept)[0]:.2f} m ({min(swept)[1]})'))
    aimed, own = [], []
    for a in (guns(s)[0], telescopes(s)[0]):
        for away in range(0, 181, 5):
            for toward in range(0, 360, 10):
                roll, tilt, _ = aim_angles(0.0, math.radians(away), math.radians(toward)); row = dict(a, swing=1.0, roll=roll, tilt=tilt)
                for p in head_points(s, a['kind']):
                    q = to_bay(s, row, p); aimed.append((rim_gap_m(s, q, x_rim), a['name'], away, toward))
                    if a['hinge_r'] < q[1] < a['hinge_r']+a['joint_m']-table(s)['roll_drum_half_m']:
                        own.append((math.hypot(q[0]-a['hinge_x'], q[2])-t['arm_radius_m']-0.05, a['name'], away, toward))
    out.append(('aimed heads clear the shield', min(aimed)[0] >= clr, f'{min(aimed)[0]:.2f} m ({min(aimed)[1]} at {min(aimed)[2]} deg)'))
    out.append(('aimed heads clear their own arm', min(own)[0] >= 0.05, f'{min(own)[0]:.2f} m ({min(own)[1]})'))
    apart = 2*(t['hinge_r_m']+t['arm_len_m'])*math.sin(math.radians(min(abs((a['azimuth_deg']-b['azimuth_deg']+180) % 360-180) for a in arms(s) for b in arms(s) if a['azimuth'] != b['azimuth']))/2)
    span = sum(math.hypot(head_ahead_m(s, k)+head_half_m(s, k), 2*head_radius_m(s, k)+table(s)['wrist_m']) for k in (EYE, GUN))
    out.append(('swung-out neighbours cannot touch', apart-span >= clr, f'{apart:.1f} m apart, {span:.1f} m needed'))
    rows = views(s); out.append(('two guns and two telescopes see every direction', min(min(r[2:]) for r in rows) >= 2, f'{min(r[2] for r in rows)} guns, {min(r[3] for r in rows)} telescopes'))
    ends = [r for r in rows if r[0] in (0, 180)]
    out.append(('all arms see the bow and the stern direction', min(min(r[2:]) for r in ends) == 4, f'{min(min(r[2:]) for r in ends)} of 4'))
    return out


if __name__ == '__main__':
    from pathlib import Path
    import spec
    for name, ok, detail in screen(spec.load(Path(__file__).resolve().parents[2])[0]):
        print('PASS' if ok else 'FAIL', name, detail)
