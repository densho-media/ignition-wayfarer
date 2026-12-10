"""DPA-2 (issue #47): reconfigurable Fiji exhaust assembly, pure pose and state module. Standard library only. Variant, not canon.

    python3 lab/variants/fiji-exhaust-modes/poses.py        writes results/dpa2.json and prints the headline (~3 s)

It reads the released production engine (src/wayfarer/fiji_crown.py on the Vertex generator, four placements from vertex_cluster) and
builds the DPA-1 X1 candidate on it (owner direction D1, 2026-12-10: L4 retracts forward, moves only with the engines off, latches carry
thrust). Nothing here changes the production model; the Blender script make_review.py draws these poses in VAR_ collections.

1. The moving set. The L4 collimating-loop group (DPA-1 section 2, 39 parts) splits into
   - the carriage: the coil body (8 segments, 8 joints, winding), its armour ring and header and the lead turret, all rigid;
   - the eight seats, which become telescoping struts between the fixed longeron end (on cage hoop L4) and the carriage;
   - four service lines (lead branch, cryo branch, two lithium jumpers), fixed at x -29.2 m and flexing at the carriage end.
   Cage hoop L4, the longerons and everything else stay where the production model has them.
2. The stroke limit, from the real parts: every rigid carriage part against every fixed part of the engine, by (x, r, azimuth) boxes
   with a clearance (a conservative test for the ring-shaped parts), swept over the stroke. DPA-1's 1.456 m checked the coil against
   L3 only; the lead turret meets cage hoop L4 first.
3. The poses (NARROW, WIDE, transits, faults) on all four engines in the ship frame, the strut lengths, the service-line slack, the
   plume display envelopes (10 and 30 degree half-angles: display and screening values, D6) and the direction vectors per flight state.
4. The operating sequence in the 300 s engines-off flip window, the interlocks and the safe and fault states.
5. Interface consequences that the geometry can answer (thermal view of the armour from the plasma column end, thrust imbalance of a
   mixed-mode fault); the rest stays OPEN.

Every number carries a class: MODEL (read from the production model), SOURCE, THEORY, CANDIDATE (this variant's choice) or OPEN.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))

import fiji_crown as fc  # noqa: E402
import spec as spec_mod  # noqa: E402
import vertex_cluster as vc  # noqa: E402
import vertex_engine as ve  # noqa: E402

DPA1 = ROOT / 'lab' / 'studies' / 'directional-protection' / 'results' / 'dpa1.json'
FIJI_JSON = ROOT / 'data' / 'architecture' / 'fiji_crown.json'

# ---------- CANDIDATE choices of this variant (none is canon; each is listed in results['assumptions']) ----------------------------------
CAND = {
    'clearance_m': (0.10, 'minimum gap between moving L4 hardware and any fixed part (DPA-1 stroke clearance)'),
    'wide_margin_m': (0.10, 'the WIDE pose stops this far short of the computed stroke limit (positioning tolerance and thermal growth)'),
    'theta_narrow_deg': (10.0, 'narrow plume half-angle, 90 % jet power inside (D6: display and screening only)'),
    'theta_wide_deg': (30.0, 'wide braking plume half-angle, 90 % jet power inside (D6: display and screening only)'),
    'plume_r0_m': (3.0, 'plume radius at the L4 plane (DPA-1 candidate)'),
    'plume_display_len_m': (140.0, 'drawn plume length aft of the L4 plane (display only; a real plume has no edge)'),
    'flip_window_s': (300.0, 'engines-off flip at cruise (DPA-1 / dust-impacts value)'),
    't_unlatch_s': (20.0, 'release eight latch pins (carriage held by the strut brakes)'),
    't_travel_s': (120.0, 'carriage travel over the full stroke (about 8 mm/s, quasi-static)'),
    't_latch_s': (20.0, 'engage eight latch pins at the new station'),
    't_verify_s': (30.0, 'position, latch and field-map check before thrust is permitted'),
    'endpoint_tolerance_m': (0.005, 'carriage must be within this of a latch station before its pins can engage'),
    'strut_min_overlap_frac': (0.25, 'telescoping strut: inner rod kept inside the sleeve by at least this share of the closed length'),
}


def cv(k):
    return CAND[k][0]


CARRIAGE = ('VTX_L4_Segment', 'VTX_L4_Joint', 'VTX_L4_Winding', 'VTX_L4_Armour', 'VTX_L4_Lead_Turret')
STRUTS = ('VTX_Loop_Seat_L4',)
SERVICES = ('VTX_L4_Lead_Branch', 'VTX_L4_Cryo_Branch', 'VTX_L4_Lithium_Supply_Jumper', 'VTX_L4_Lithium_Return_Jumper')
FIXED_X = -29.2 + 1e-6      # the fixed ends of seats and service lines (the longeron ends on cage hoop L4), MODEL; refined below


def _r(x, n=3):
    if isinstance(x, float):
        return round(x, n)
    if isinstance(x, (list, tuple)):
        return [_r(v, n) for v in x]
    if isinstance(x, dict):
        return {k: _r(v, n) for k, v in x.items()}
    return x


def role(name):
    if name.startswith(CARRIAGE):
        return 'carriage'
    if name.startswith(STRUTS):
        return 'strut'
    if name.startswith(SERVICES):
        return 'service'
    return 'fixed'


def box(p):
    """(x0, x1, r0, r1, az0, az1, full_ring) of a part in the engine frame. Azimuth in degrees; full_ring when it spans the circle."""
    vs = ve.mesh_of(p)[0]
    xs = [v[0] for v in vs]; rs = [math.hypot(v[1], v[2]) for v in vs]
    az = sorted(math.degrees(math.atan2(v[2], v[1])) % 360.0 for v in vs if math.hypot(v[1], v[2]) > 1e-6)
    gaps = [(az[i + 1] - az[i], i) for i in range(len(az) - 1)] + [(az[0] + 360.0 - az[-1], len(az) - 1)]
    g, i = max(gaps)
    full = g < 30.0
    a0 = az[(i + 1) % len(az)]; a1 = a0 + (360.0 - g)
    return dict(x0=min(xs), x1=max(xs), r0=min(rs), r1=max(rs), az0=a0, az1=a1, full=full)


def _az_overlap(a, b):
    if a['full'] or b['full']:
        return True
    for k in (-360.0, 0.0, 360.0):
        if a['az0'] + k <= b['az1'] and b['az0'] <= a['az1'] + k:
            return True
    return False


def samples(p, n=12):
    """A tube part as sampled centre-line points (x, r, az) with its radius; None for other shapes (they use their box)."""
    if p['shape'] != 'tube':
        return None
    pts = p['points']; out = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        for k in range(n + 1):
            t = k / n; q = tuple(a[j] + (b[j] - a[j]) * t for j in range(3))
            out.append((q[0], math.hypot(q[1], q[2]), math.degrees(math.atan2(q[2], q[1])) % 360.0))
    return out, p['radius']


def _in_az(b, az, pad=8.0):
    if b['full']:
        return True
    return any(b['az0'] - pad <= az + k <= b['az1'] + pad for k in (-360.0, 0.0, 360.0))


def gap(a, b, dx, b_samples=None):
    """Lower bound of the distance between moving box a (shifted +dx along the engine axis) and fixed part b.
    Box against box: the larger of the axial and radial separations (both metric, a conservative test for ring parts).
    Box against a tube: the (x, r) distance from each sampled centre-line point to the box, less the tube radius, for samples inside
    the box's azimuth span (8 degree pad). None when they cannot meet (no azimuth overlap)."""
    if b_samples:
        pts, rad = b_samples; best = None
        for x, r, az in pts:
            if not _in_az(a, az):
                continue
            sx = max(a['x0'] + dx - x, x - (a['x1'] + dx), 0.0); sr = max(a['r0'] - r, r - a['r1'], 0.0)
            d = math.hypot(sx, sr) - rad
            best = d if best is None or d < best else best
        return best
    if not _az_overlap(a, b):
        return None
    sx = max(b['x0'] - (a['x1'] + dx), (a['x0'] + dx) - b['x1'], 0.0)
    sr = max(b['r0'] - a['r1'], a['r0'] - b['r1'], 0.0)
    return max(sx, sr)


def _sets(s):
    parts = fc.parts(s)
    mov = [(p['name'], box(p)) for p in parts if role(p['name']) == 'carriage']
    fix = [(p['name'], box(p), samples(p)) for p in parts if role(p['name']) == 'fixed']
    return mov, fix


def check_pose(s, dx, sets=None):
    """Minimum gap of every rigid carriage part to every fixed part at stroke dx (engine frame); negative is interference."""
    mov, fix = sets or _sets(s)
    worst = None
    for mn, mb in mov:
        for fn, fb, fs in fix:
            g = gap(mb, fb, dx, fs)
            if g is not None and (worst is None or g < worst[0]):
                worst = (g, mn, fn)
    return dict(stroke_m=dx, min_gap_m=worst[0], pair=[worst[1], worst[2]])


def stroke_limit(s, step=0.01, max_stroke=2.0):
    """Sweep the carriage forward (+x in the engine frame, toward L3) in steps until a rigid carriage part comes closer than the
    clearance to a fixed part it was not already that close to at rest. Returns the limit, the limiting pair and DPA-1's L3-only figure."""
    sets = _sets(s); mov, fix = sets
    cl = cv('clearance_m')
    g0 = check_pose(s, 0.0, sets)
    dx = 0.0; c = g0
    while dx < max_stroke:
        c = check_pose(s, dx + step, sets)
        if c['min_gap_m'] < cl:
            break
        dx += step
    l3 = [b for n, b, _ in fix if n.startswith(('VTX_L3_', 'VTX_Loop_Seat_L3'))]
    coil = [b for n, b in mov if not n.startswith('VTX_L4_Lead_Turret')]
    l3_only = min(b['x0'] for b in l3) - max(b['x1'] for b in coil) - cl
    hoop = next(b for n, b, _ in fix if n == 'VTX_Cage_Hoop_L4')
    coil_r1 = max(b['r1'] for b in coil)
    return dict(limit_m=round(dx, 3), limiting_moving=c['pair'][0], limiting_fixed=c['pair'][1], gap_at_rest_m=g0['min_gap_m'], pair_at_rest=g0['pair'],
                l3_only_limit_m=l3_only, hoop_inner_r=hoop['r0'], coil_outer_r=coil_r1, coil_hoop_radial_gap_m=hoop['r0'] - coil_r1)


def strut(p, dx):
    """A seat as a telescoping strut: fixed end at the longeron/hoop (the aft point at x -29.2 is the forward one), carriage end moved."""
    a, b = p['points']
    fixed, moving = (a, b) if a[0] > b[0] else (b, a)
    m2 = (moving[0] + dx, moving[1], moving[2])
    return fixed, m2, math.dist(fixed, m2)


def strut_table(s, wide):
    seats = [p for p in fc.parts(s) if role(p['name']) == 'strut']
    L0 = [strut(p, 0.0)[2] for p in seats]; L1 = [strut(p, wide)[2] for p in seats]
    lmax, lmin = max(L0), min(L1)
    f = cv('strut_min_overlap_frac')
    # an n-stage strut closed at lmin opens to at most lmin * (n - (n - 1) * f); find the fewest stages that reach lmax
    stages = next(n for n in range(2, 6) if lmin * (n - (n - 1) * f) >= lmax)
    reach = lmin * (stages - (stages - 1) * f)
    ang0 = [math.degrees(math.atan2(math.hypot(*strut(p, 0)[1][1:]) - math.hypot(*strut(p, 0)[0][1:]), strut(p, 0)[0][0] - strut(p, 0)[1][0])) for p in seats]
    ang1 = [math.degrees(math.atan2(math.hypot(*strut(p, wide)[1][1:]) - math.hypot(*strut(p, wide)[0][1:]), strut(p, wide)[0][0] - strut(p, wide)[1][0])) for p in seats]
    return dict(count=len(seats), length_narrow_m=lmax, length_wide_m=lmin, stroke_ratio=lmin / lmax, stages=stages, reach_m=reach, incline_narrow_deg=abs(sum(ang0) / len(ang0)), incline_wide_deg=abs(sum(ang1) / len(ang1)),
                note='The seats lean outward from the coil to the hoop. As the coil moves forward they steepen toward radial and shorten; a '
                     'telescoping strut (stages as listed) with a brake carries them (CANDIDATE). Struts guide and hold position; the eight latch '
                     'pins carry thrust.')


def service_table(s, wide):
    rows = []
    for p in fc.parts(s):
        if role(p['name']) != 'service':
            continue
        pts = p['points']; L0 = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        rows.append(dict(name=p['name'], category=p['category'], length_m=L0, slack_needed_m=wide,
                         note='fixed at the hoop end; the carriage end moves with the coil; the existing loop (jumpers) or a new service '
                              'loop takes the stroke'))
    return rows


def moved_points(p, dx):
    """Engine-frame point list of a part at stroke dx, for the Blender poses (struts and services are re-pointed, carriage translated)."""
    r = role(p['name'])
    if r == 'fixed':
        return None
    if r == 'strut':
        f, m, _ = strut(p, dx)
        return [m, f] if p['points'][0][0] < p['points'][1][0] else [f, m]
    if r == 'service':
        pts = p['points']
        x_fix = max(q[0] for q in pts)
        span = x_fix - min(q[0] for q in pts)
        out = []
        for q in pts:
            if abs(q[0] - x_fix) < 1e-6:
                out.append(q)
            else:
                # the carriage end moves by dx; the bend that joins the two ends takes the rest (a service loop)
                w = 1.0 if span <= 0 else min(1.0, (x_fix - q[0]) / span * 4.0)
                out.append((q[0] + dx * w, q[1], q[2]))
        return out
    return None


def plume_profile(theta_deg, x_l4, length):
    """Revolve profile (x, r) of the display envelope in the engine frame, aft from the L4 plane."""
    r0 = cv('plume_r0_m'); t = math.tan(math.radians(theta_deg))
    return [(x_l4 + 0.5, r0 * 0.8), (x_l4, r0), (x_l4 - length * 0.15, r0 + t * length * 0.15), (x_l4 - length, r0 + t * length)]


def thermal_view(s, wide):
    """THEORY screen: distance from the plasma column's aft end to the L4 armour ring in both poses. Inverse-square scaling of the
    direct radiation and neutron flux onto the armour (a point-source screen; the real view factor and the curtain shadow are OPEN)."""
    st = fc.stations(s)
    arm = [box(p) for p in fc.parts(s) if p['name'].startswith('VTX_L4_Armour_0')]
    xa = sum(0.5 * (b['x0'] + b['x1']) for b in arm) / len(arm); ra = sum(0.5 * (b['r0'] + b['r1']) for b in arm) / len(arm)
    d0 = math.hypot(st['plasma_aft'] - xa, ra); d1 = math.hypot(st['plasma_aft'] - (xa + wide), ra)
    return dict(armour_x_narrow=xa, armour_x_wide=xa + wide, armour_r=ra, distance_narrow_m=d0, distance_wide_m=d1,
                flux_ratio_wide=(d0 / d1) ** 2,
                note='point-source inverse-square screen from the plasma column aft end (x %.2f m); OPEN: view factor, curtain and loop '
                     'shadowing, the plume wing radiation of the wider flare, armour cooling margin' % st['plasma_aft'])


def directions():
    """Body axis, thrust (force on the ship), exhaust and velocity (incoming dust) per flight state, body frame (+X bow)."""
    rows = [('DOCKED / STOWED', None, None, 'NARROW', 'OFF'),
            ('ACCELERATION', +1, +1, 'NARROW', 'NARROW'),
            ('COAST', None, +1, 'NARROW', 'OFF'),
            ('FLIP', None, None, 'TRANSIT_TO_WIDE', 'OFF'),
            ('BRAKING', +1, -1, 'WIDE', 'WIDE'),
            ('BRAKING, FD-DPA-P declined', +1, -1, 'NARROW', 'NARROW'),
            ('POST-BRAKE / REST', None, None, 'TRANSIT_TO_NARROW', 'OFF')]
    out = []
    for name, thrust, vel, pose, plume in rows:
        out.append(dict(state=name, body_axis=[1, 0, 0], thrust_on_ship=None if thrust is None else [thrust, 0, 0],
                        exhaust=None if thrust is None else [-thrust, 0, 0], velocity=None if vel is None else [vel, 0, 0],
                        incoming_dust=None if vel is None else [-vel, 0, 0], l4_pose=pose, plume=plume,
                        leading_face={+1: 'Brow (bow first)', -1: 'engine fronts and stern disc (engine first)', None: 'broadside / none'}[vel if vel else None] if name != 'FLIP' else 'broadside',
                        plume_runs_with_velocity=bool(thrust and vel and -thrust == vel)))
    return out


STATES = [
    dict(id='NARROW_LATCHED', stroke='0', latch='LATCHED', thrust='permitted', plume='NARROW', note='The released production pose. Default and safe state.'),
    dict(id='UNLATCHING', stroke='0', latch='FREE', thrust='inhibited', plume='OFF', note='Pins withdraw; strut brakes hold the carriage.'),
    dict(id='TRANSIT_TO_WIDE', stroke='0 -> WIDE', latch='FREE', thrust='inhibited', plume='OFF', note='Carriage drives forward on the struts, engines off.'),
    dict(id='WIDE_LATCHED', stroke='WIDE', latch='LATCHED', thrust='permitted', plume='WIDE', note='Braking pose (FD-DPA-P candidate). Thrust 0.94 of narrow.'),
    dict(id='TRANSIT_TO_NARROW', stroke='WIDE -> 0', latch='FREE', thrust='inhibited', plume='OFF', note='Return for acceleration, docking, service.'),
    dict(id='FAULT_HELD', stroke='any', latch='BRAKED', thrust='inhibited', plume='OFF', note='Drive or position fault mid-stroke: strut brakes hold. '
         'Recovery: drive to the nearer latch station on the backup drive; else the engine is safed and the ship flies the DPA-1 engine-out case.'),
    dict(id='FAULT_LATCHED', stroke='0 or WIDE', latch='LATCHED', thrust='permitted (that pose)', plume='as latched', note='A transit that cannot start: '
         'the engine stays latched where it is and keeps thrusting in that pose.'),
    dict(id='LATCH_UNCONFIRMED', stroke='0 or WIDE', latch='PARTIAL', thrust='inhibited (that engine)', plume='OFF', note='Fewer than eight pins confirmed: '
         'the engine is not lit; its diagonal partner is safed with it to keep the thrust central (DPA-1 engine-out pair).'),
    dict(id='POWER_LOSS', stroke='any', latch='as is', thrust='down', plume='OFF', note='Pins are spring-engaged and powered open, struts brake on loss of '
         'power: the carriage cannot move uncommanded. Field decay with the engines down (stored energy OPEN, OD-018).'),
]

INTERLOCKS = [
    'Thrust permitted only with eight pins confirmed and the carriage within the endpoint tolerance of a latch station.',
    'Carriage drive permitted only at zero engine thrust and with the L4 coil current at its standby value (field forces on the coil OPEN).',
    'All four engines in the same pose before thrust; a mixed pose is a fault (thrust imbalance below), except the deliberate diagonal pair.',
    'Pose changes in the engines-off flip window, or with the ship at rest; never during a burn.',
    'Docking, EVA and engine removal: NARROW_LATCHED (the released geometry and the removal path).',
]


def sequence(wide):
    t = 0.0; rows = []
    for step, dur, pose in [('engines off, cut-off confirmed', 0.0, 'NARROW_LATCHED'), ('unlatch', cv('t_unlatch_s'), 'UNLATCHING'),
                            ('travel to WIDE', cv('t_travel_s'), 'TRANSIT_TO_WIDE'), ('latch', cv('t_latch_s'), 'WIDE_LATCHED'),
                            ('verify', cv('t_verify_s'), 'WIDE_LATCHED')]:
        t += dur; rows.append(dict(step=step, t_end_s=t, state=pose))
    return dict(steps=rows, total_s=t, window_s=cv('flip_window_s'), margin_s=cv('flip_window_s') - t, rate_mm_s=1000 * wide / cv('t_travel_s'),
                note='CANDIDATE timing inside the flip; the flip attitude manoeuvre and the pose change run together (attitude control by the '
                     'CMGs/RCS, engines off).')


def imbalance(s):
    """THEORY: one engine wide, three narrow. Thrust ratio 0.94 on one engine at the pitch radius gives a couple about the ship's centre
    line; reported as the lateral offset of the resultant thrust line."""
    d = json.loads(DPA1.read_text())
    k = d['plume']['thrust_ratio_wide']; R = s['propulsion_cluster']['pitch_radius_m']
    tot = 3 + k
    off = R * (1 - k) / tot   # the three full engines pull the line toward themselves
    F = d['plume']['braking']['NARROW']['thrust_start_MN'] / 4.0
    return dict(thrust_ratio_wide=k, pitch_radius_m=R, offset_m=off, couple_MNm=F * (1 - k) * R,
                note='Resultant thrust line off the cluster axis by this much with one engine in the other pose. Steering authority to trim '
                     'it is OPEN (06!E52); the interlock forbids a mixed pose, the diagonal pair keeps it central.')


# ---------- replay sequence (shared by make_review.py, render_review.py and make_film.py; reusable by DPA-4/DPA-5) --------------------
FPS = 24
PHASES = [  # (first frame, last frame, phase, caption); time is compressed and the film says so
    (1, 48, 'ACCELERATION', 'ACCELERATION, bow first. L4 NARROW and latched. White plume (10 deg display). Thrust +X, velocity +X.'),
    (49, 60, 'CUT-OFF', 'ENGINES OFF. Cut-off confirmed: the L4 carriage may now move. It never moves under thrust.'),
    (61, 72, 'UNLATCH', 'FLIP begins (engines off, 300 s window). Eight latch pins release; the strut brakes hold the carriage.'),
    (73, 132, 'TRANSIT', 'The L4 carriage travels {wide:.2f} m forward toward L3 on telescoping struts. The ship turns: velocity swings in the body frame.'),
    (133, 156, 'LATCH + VERIFY', 'Pins engage at the WIDE station; position and field check. The pose change takes 190 s of the 300 s flip.'),
    (157, 240, 'BRAKING', 'BRAKING, engine first: thrust +X, velocity -X. Cyan wide plume = proposed Fiction Delta FD-DPA-P: '
                          'protection OPEN, no credit. Thrust 0.94 of narrow.'),
    (250, 266, 'FAULT_HELD', 'FAULT: N1 stopped mid-stroke in the flip. Strut brakes hold it (red); N1 and its diagonal N4 are safed. '
                             'N2 and N3 brake wide as the engine-out pair: half thrust, braking time x2.'),
    (267, 290, 'SAFE', 'SAFE STATE for docking, EVA, service and power-loss recovery: all four NARROW and latched, the released production pose.'),
]
KEYFRAMES = sorted({1, 48, 49, 60, 61, 72, 73, 132, 133, 156, 157, 240, 241, 249, 250, 266, 267, 290} | set(range(73, 133, 4)))
FLIP = (61, 156)


def stroke_at(engine, f):
    """Carriage position as a fraction of the WIDE stroke (0 NARROW, 1 WIDE)."""
    if f >= 267:
        return 0.0
    if f >= 250:
        return 0.5 if engine == 'N1' else 1.0
    if f < 73:
        return 0.0
    if f <= 132:
        u = (f - 73) / (132 - 73); return u * u * (3 - 2 * u)
    return 1.0


def lamp_at(engine, f):
    if 250 <= f < 267:
        return 'FAULT' if engine == 'N1' else 'LATCHED'
    if 61 <= f < 133:
        return 'FREE'
    return 'LATCHED'


def plume_at(engine, f):
    if f <= 48:
        return 'NARROW'
    if 157 <= f <= 240:
        return 'WIDE'
    if 250 <= f < 267 and engine in ('N2', 'N3'):
        return 'WIDE'
    return 'OFF'


def velocity_angle_at(f):
    """Velocity direction in the body frame, degrees from +X about +Z: 0 bow first, 180 engine first (the flip turns it)."""
    if f <= FLIP[0]:
        return 0.0
    if f >= FLIP[1]:
        return 180.0
    u = (f - FLIP[0]) / (FLIP[1] - FLIP[0]); return 180.0 * u * u * (3 - 2 * u)


def phase_at(f):
    return next((ph for f0, f1, ph, _ in PHASES if f0 <= f <= f1), None)


def replay(wide):
    rows = []
    for f in KEYFRAMES:
        ph = phase_at(f)
        rows.append(dict(frame=f, phase=ph, velocity_body_deg=velocity_angle_at(f),
                         thrusting=any(plume_at(e, f) != 'OFF' for e in ('N1', 'N2', 'N3', 'N4')),
                         engines={e: dict(stroke_frac=stroke_at(e, f), stroke_m=stroke_at(e, f) * wide, lamp=lamp_at(e, f), plume=plume_at(e, f))
                                  for e in ('N1', 'N2', 'N3', 'N4')}))
    return dict(fps=FPS, frames=[1, PHASES[-1][1]], phases=[dict(first=f0, last=f1, phase=ph, caption=c.format(wide=wide)) for f0, f1, ph, c in PHASES],
                keyframes=rows, time_compression='burns of 17-20 days and the 300 s flip shown in seconds (DISPLAY timeline, not a mission clock)',
                note='display sequence for review and DPA-5; DPA-4 replaces the frame clock with mission time and keeps the per-engine fields')


def inputs_hash():
    h = hashlib.sha256()
    for p in [ROOT / 'src/wayfarer/fiji_crown.py', ROOT / 'src/wayfarer/vertex_engine.py', ROOT / 'src/wayfarer/vertex_cluster.py', FIJI_JSON, DPA1,
              ROOT / 'data/wayfarer_3d.toml', Path(__file__)]:
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def build():
    s = spec_mod.load()[0]
    lim = stroke_limit(s)
    wide = math.floor((lim['limit_m'] - cv('wide_margin_m')) * 100) / 100.0
    st = fc.stations(s)
    pls = vc.placements(s)
    parts = fc.parts(s)
    moving = [p['name'] for p in parts if role(p['name']) != 'fixed']
    roles = {r: [p['name'] for p in parts if role(p['name']) == r] for r in ('carriage', 'strut', 'service')}
    x_l4 = st['exit']
    sets = _sets(s)
    poses = {}
    for name, dx, theta in [('NARROW', 0.0, cv('theta_narrow_deg')), ('WIDE', wide, cv('theta_wide_deg')), ('MID', wide / 2, None)]:
        eng = []
        for pl in pls:
            a = vc.to_ship(pl, (x_l4 + dx, 0, 0)); ax = pl['axes'][0]
            eng.append(dict(engine=pl['label'], l4_centre=a, axis=list(ax), exhaust_dir=[-c for c in ax]))
        poses[name] = dict(stroke_m=dx, l4_plane_engine_x=x_l4 + dx, theta_deg=theta,
                           plume_profile=plume_profile(theta, x_l4 + dx, cv('plume_display_len_m')) if theta else None,
                           clearance=check_pose(s, dx, sets), engines=eng)
    sweep = [check_pose(s, round(wide * i / 5, 4), sets) for i in range(6)]
    d1 = json.loads(DPA1.read_text())
    fiji = json.loads(FIJI_JSON.read_text())
    # ship length: retraction moves only forward, so the aft extent can only stay or shrink
    aft_parts = [ve.mesh_of(p)[0] for p in parts if role(p['name']) == 'fixed']
    fixed_aft = min(v[0] for vs in aft_parts for v in vs)
    out = dict(
        variant='DPA-2 reconfigurable Fiji exhaust assembly (issue #47, program #45)', status='CANDIDATE (lab variant; no production change)',
        inputs_hash=inputs_hash(), dpa1_inputs_hash=d1['inputs_hash'], dpa1_model_base=d1['model_base'],
        assumptions={k: dict(value=v[0], note=v[1], cls='CANDIDATE') for k, v in CAND.items()},
        moving_set=dict(count=len(moving), roles={k: len(v) for k, v in roles.items()}, parts=roles, fixed_guide='VTX_Cage_Hoop_L4 and VTX_Cage_Longeron_1..8 (unchanged)',
                        cls='MODEL'),
        stroke=dict(**lim, dpa1_coil_vs_l3_m=d1['stroke']['forward_stroke_coil_m'], wide_m=wide, cls='MODEL + CANDIDATE margin',
                    note='The lead turret (r to %.2f m) reaches cage hoop L4 (inner r %.2f m) before the coil reaches L3; the coil body itself '
                         'passes inside the hoop with %.2f m radial gap. WIDE is the limit less the margin, rounded down to 1 cm.'
                         % (max(box(p)['r1'] for p in parts if p['name'] == 'VTX_L4_Lead_Turret'), lim['hoop_inner_r'], lim['coil_hoop_radial_gap_m'])),
        sweep=sweep, struts=strut_table(s, wide), services=service_table(s, wide),
        envelope=dict(engine_aft_narrow=min(min(v[0] for v in ve.mesh_of(p)[0]) for p in parts),
                      engine_aft_wide=min(fixed_aft, min(min(v[0] for v in ve.mesh_of(p)[0]) for p in parts if role(p['name']) != 'fixed') + wide),
                      fixed_aft=fixed_aft, max_radius_unchanged=True, ship_length_narrow_m=d1['ship']['overall']['length_m'],
                      ship_envelope_m=d1['ship']['overall']['envelope_m'],
                      note='Retraction moves hardware forward only: the ship gets shorter, never longer; the radial envelope is unchanged.'),
        poses=poses, directions=directions(), states=STATES, interlocks=INTERLOCKS, sequence=sequence(wide), replay=replay(wide),
        thermal=thermal_view(s, wide), imbalance=imbalance(s),
        thrust=dict(thrust_ratio_wide=d1['plume']['thrust_ratio_wide'], braking=d1['plume']['braking'], cls='THEORY (DPA-1, conical divergence factor)',
                    loads='WIDE thrust is 0.94 of NARROW at the same flow and power: no load case rises; the 21.77 MN verification envelope, '
                          'the 0.25 g sizing and the 2,400 K ceiling are untouched. The L4 share of the thrust, which the eight pins carry, is OPEN.'),
        interfaces=dict(
            DFC_L4_CARRIAGE=dict(parts=roles['carriage'], axis='engine +X (forward), 2 deg cant per placement', stroke_m=[0.0, wide],
                                 states=[x['id'] for x in STATES], latch_stations=[0.0, wide], latches=8, struts=8,
                                 services=[x['name'] for x in service_table(s, wide)]),
            PROTECTION_STATE=dict(fields=['attitude', 'thrust_on_ship', 'velocity', 'incoming_dust', 'l4_pose', 'plume'], rows='directions'),
            consumers='DPA-3 (EYE/Lance coordination), DPA-4 (mission replay: one row per flight state), DPA-5 (render sequence: poses and sequence)'),
        open=['stroke-to-plume-angle mapping (field solve)', 'L4 share of the thrust and the pin rating', 'field forces on the coil while it moves '
              '(standby current)', 'armour heat load in the WIDE pose (view factor, curtain shadow)', 'plume wings and radiation onto the stern '
              'with the wider flare', 'strut, pin and drive masses (DPA-1 band 20-50 t for all mechanisms)', 'cycle life of the service loops',
              'FD-DPA-P effectiveness (D2: declared, OPEN, no credit)'],
        configuration=dict(selected=fiji.get('selected') or fiji.get('configuration', {}).get('selected'), source='data/architecture/fiji_crown.json'),
    )
    return _r(out, 4)


def main():
    out = build()
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'dpa2.json').write_text(json.dumps(out, indent=1) + '\n')
    st = out['stroke']
    print(f"moving set {out['moving_set']['count']} parts {out['moving_set']['roles']}")
    print(f"stroke limit {st['limit_m']} m ({st['limiting_moving']} vs {st['limiting_fixed']}); DPA-1 coil-vs-L3 {st['dpa1_coil_vs_l3_m']} m; WIDE {st['wide_m']} m")
    print(f"WIDE clearance {out['poses']['WIDE']['clearance']}")
    print(f"struts {out['struts']['length_narrow_m']} -> {out['struts']['length_wide_m']} m, {out['struts']['stages']} stages")
    print(f"sequence {out['sequence']['total_s']} s of {out['sequence']['window_s']} s; thermal flux x{out['thermal']['flux_ratio_wide']}; "
          f"mixed-pose offset {out['imbalance']['offset_m']} m")


if __name__ == '__main__':
    main()
