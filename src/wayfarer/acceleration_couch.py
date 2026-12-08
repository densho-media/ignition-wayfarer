"""FX-C1 acceleration couch in the ring sector's burn-couch blocks ([acceleration_couch], PROTOTYPE).

The couch form is the FORTRESS acceleration-couch study (version 1, research configuration Fortress-F): a gel-lined shell on a yoke
that rides on the aft bulkhead, a head cradle with bolsters, armrest consoles with a side stick and keys, a five-point harness, a
Z-fold legrest on telescoping struts and a display arch. PARTS keeps the study's primitives in the couch frame: x across, y out of the
backrest toward the occupant, z from the head to the feet, metres; a cyl has its axis on local y (size radius, length, radius), a sph
its radii.

The static model is the COAST pose, stowed inside the block so the couch's free strip and the CIRC-001 through-passage stay clear: the
couch slides coast_slide_m toward the deck on its yoke, the legrest Z-folds about the hip and the knee onto the seat, its struts
telescope into the yoke, the side sticks fold flat, the slack harness lies on the gel and the arch folds back over the head. The BURN
pose is the study pose with the arch lowered to arch_burn_deg; it opens into the couch's own free strip only during a burn (burn()).
Parts wider than the block move inboard to its half width (the study couch is 0.83 m over its trunnions, the block 0.70 m;
the yoke is 0.70 m wide here, 0.72 m in the study). In the burn pose the head cradle rises 0.08 m above the 2.0 m block into the free
space under the ceiling (no block stands above a couch).

Run as a script for the fit screen of both poses in every burn-couch block."""
import math

# name, kind, pos, size, rot_deg (applied X, then Y, then Z), material, group
PARTS = [
    ('Shell_Back', 'box', (0, -.07, -.03), (.6, .08, .85), (0, 0, 0), 'shell', ''),
    ('Shell_Seat', 'box', (0, -.03, .42), (.5, .08, .2), (-20, 0, 0), 'shell', ''),
    ('Gel_Back', 'box', (0, -.015, -.03), (.52, .035, .78), (0, 0, 0), 'gel', ''),
    ('Head_Cradle', 'box', (0, -.04, 0), (.3, .06, .3), (0, 0, 0), 'shell', 'head'),
    ('Head_Bolster_1', 'box', (-.14, .05, -.02), (.05, .16, .20), (0, 0, 0), 'gel', 'head'),
    ('Ear_Sensor_1', 'cyl', (-.128, .07, .06), (.022, .012, .022), (0, 0, 90), 'sensor', 'head'),
    ('Head_Bolster_2', 'box', (.14, .05, -.02), (.05, .16, .20), (0, 0, 0), 'gel', 'head'),
    ('Ear_Sensor_2', 'cyl', (.128, .07, .06), (.022, .012, .022), (0, 0, 90), 'sensor', 'head'),
    ('Rail_1', 'box', (-.34, 0, .1), (.04, .1, 1.3), (0, 0, 0), 'frame', ''),
    ('Console_1', 'box', (-.325, .05, .16), (.09, .06, .5), (0, 0, 0), 'pad', ''),
    ('Stick_1', 'cyl', (-.325, .14, .43), (.018, .12, .018), (0, 0, 0), 'frame', 'stick'),
    ('Stick_Grip_1', 'sph', (-.325, .21, .43), (.03, .03, .03), (0, 0, 0), 'accent', 'stick'),
    ('Keys_1', 'box', (-.325, .085, .36), (.07, .012, .07), (0, 0, 0), 'accent', ''),
    ('Arm_Line_1', 'cyl', (-.325, .085, .05), (.012, .1, .012), (90, 0, 0), 'sensor', ''),
    ('Rail_2', 'box', (.34, 0, .1), (.04, .1, 1.3), (0, 0, 0), 'frame', ''),
    ('Console_2', 'box', (.325, .05, .16), (.09, .06, .5), (0, 0, 0), 'pad', ''),
    ('Stick_2', 'cyl', (.325, .14, .43), (.018, .12, .018), (0, 0, 0), 'frame', 'stick'),
    ('Stick_Grip_2', 'sph', (.325, .21, .43), (.03, .03, .03), (0, 0, 0), 'accent', 'stick'),
    ('Keys_2', 'box', (.325, .085, .36), (.07, .012, .07), (0, 0, 0), 'accent', ''),
    ('Arm_Line_2', 'cyl', (.325, .085, .05), (.012, .1, .012), (90, 0, 0), 'sensor', ''),
    ('Strap_1', 'box', (-.09, .14, -.16), (.045, .01, .48), (8, 6, 0), 'strap', 'harness'),
    ('Strap_2', 'box', (.09, .14, -.16), (.045, .01, .48), (8, -6, 0), 'strap', 'harness'),
    ('Lap_Belt', 'box', (0, .16, .18), (.42, .01, .05), (0, 0, 0), 'strap', 'harness'),
    ('Strap_Crotch', 'box', (0, .12, .3), (.045, .01, .18), (-30, 0, 0), 'strap', 'harness'),
    ('Buckle', 'cyl', (0, .235, .1), (.045, .02, .045), (0, 0, 0), 'frame', 'harness'),
    ('Yoke', 'box', (0, -.2, .25), (.70, .08, 1.6), (0, 0, 0), 'frame', ''),
    ('Trunnion_1', 'cyl', (-.38, -.18, .25), (.06, .05, .06), (0, 0, 90), 'frame', ''),
    ('Trunnion_2', 'cyl', (.38, -.18, .25), (.06, .05, .06), (0, 0, 90), 'frame', ''),
    ('Umbilical', 'cyl', (.28, -.14, .62), (.025, .4, .025), (90, 0, 0), 'sensor', ''),
    ('Arch_Panel', 'box', (0, .74, .3), (.7, .36, .04), (-70, 0, 0), 'screen', 'arch'),
    ('Arch_Leg_1', 'box', (-.375, .37, .4), (.03, .76, .05), (-12, 0, 0), 'frame', 'arch'),
    ('Arch_Leg_2', 'box', (.375, .37, .4), (.03, .76, .05), (-12, 0, 0), 'frame', 'arch'),
]


def _rot(rx, ry, rz):
    rx, ry, rz = map(math.radians, (rx, ry, rz))
    X = [[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]]
    Y = [[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]]
    Z = [[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]]
    mm = lambda A, B: [[sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mm(Z, mm(Y, X))


def _hinge(p, h, deg):
    """Point p turned by deg about the couch-x axis through h = (y, z)."""
    a = math.radians(deg); y, z = p[1]-h[0], p[2]-h[1]
    return (p[0], h[0]+y*math.cos(a)-z*math.sin(a), h[1]+y*math.sin(a)+z*math.cos(a))


def _corners(kind, pos, size, rot):
    """Eight corners, index 4*ix + 2*iy + iz over the local axes."""
    half = [v/2 for v in size] if kind == 'box' else [size[0], size[1]/2, size[2]] if kind == 'cyl' else list(size)
    M = _rot(*rot)
    return [tuple(sum(M[i][k]*v[k] for k in range(3))+pos[i] for i in range(3))
            for v in ([sx*half[0], sy*half[1], sz*half[2]] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1))]


# Body proportions of stature H (Drillis and Contini 1966 via Winter, Biomechanics and Motor Control of Human Movement, ESTIMATE): hip
# joint to head centre, thigh (hip to knee), shank (knee to ankle), foot length; limb radii from the study's figure.
BODY = dict(hip_head=0.405, thigh=0.245, shank=0.246, foot=0.152, heel=0.04, r_thigh=0.075, r_shank=0.058, r_torso=0.13, r_head=0.11)
GEL, SHELL = 0.03, 0.07        # pad layers under a limb: gel on a shell


def body(s, H=None, pose='burn', slide=True):
    """Occupant joints of stature H (default the couch's design stature) in the couch frame: hip, knee, ankle, toe, head centre, as (y, z).
    BURN: back on the gel, thighs raised thigh_deg from the back plane, shins level, feet plantar-flexed foot_deg; COAST (stowed couch):
    standing on the deck with the back on the gel."""
    c = s['acceleration_couch']; H = H or c['design_stature_m']; B = BODY; hy, hz = c['hip_joint_m']
    if pose == 'coast':      # standing: the deck at couch z foot_z_m, hip 0.53 H above it, legs straight down the back plane
        hz = c['foot_z_m']-0.53*H; return dict(hip=(hy, hz), knee=(hy, hz+B['thigh']*H), ankle=(hy, c['foot_z_m']-0.039*H),
                                               toe=(hy+B['foot']*H*.8, c['foot_z_m']), head=(hy, hz-B['hip_head']*H))
    th, ft = math.radians(c['thigh_deg']), math.radians(c['foot_deg'])
    knee = (hy+B['thigh']*H*math.sin(th), hz+B['thigh']*H*math.cos(th)); ankle = (knee[0], knee[1]+B['shank']*H)
    toe = (ankle[0]+B['foot']*H*.8*math.sin(ft), ankle[1]+B['foot']*H*.8*math.cos(ft))
    out = dict(hip=(hy, hz), knee=knee, ankle=ankle, toe=toe, head=(hy, hz-B['hip_head']*H))
    if slide:
        d = burn_slide(s, H); out = {k: (v[0], v[1]-d) for k, v in out.items()}
    return out


def burn_slide(s, H=None):
    """Headward travel of the couch on its yoke rails for a burn: the foot plate's far end (the heel plus a foot length along the sole)
    stays foot_clear_m short of the deck, which is a wall under thrust."""
    c = s['acceleration_couch']; H = H or c['design_stature_m']; j = body(s, H, 'burn', slide=False); ft = math.radians(c['foot_deg'])
    end = j['ankle'][1]+BODY['heel']+BODY['foot']*H*math.cos(ft)+.03*math.sin(ft)
    return max(0.0, end-(c['foot_z_m']-c['foot_clear_m']))


def _box_along(name, mat, a, u, L, thick, width, off):
    """A box of length L from point a (y, z) along unit u (y, z), `thick` deep, centred `off` along n = u turned to the back side (n_y <= 0)."""
    n = (-u[1], u[0]) if -u[1] <= 0 else (u[1], -u[0])
    mid = (a[0]+u[0]*L/2+n[0]*off, a[1]+u[1]*L/2+n[1]*off)
    return (name, mat, _corners('box', (0, mid[0], mid[1]), (width, thick, L), (-math.degrees(math.atan2(u[0], u[1])), 0, 0)))


def _pads(stem, a, b, r, ws, wg):
    """Gel on shell under the limb segment a -> b (y, z) of radius r."""
    L = math.hypot(b[0]-a[0], b[1]-a[1]); u = ((b[0]-a[0])/L, (b[1]-a[1])/L)
    return [_box_along(f'Shell_{stem}', 'shell', a, u, L, SHELL, ws, r+GEL+SHELL/2), _box_along(f'Gel_{stem}', 'gel', a, u, L, GEL, wg, r+GEL/2)]


def legrest(s, pose='burn'):
    """The legrest drawn for the design stature: thigh and calf pads (gel on shell), a foot plate, two telescoping struts from the yoke.
    COAST stows it flat in the back plane (thighs at 0 degrees, the foot plate folded down), where it is the lower backrest of a standing
    occupant; BURN raises the thigh pad thigh_deg about the hip and lifts the calf pad level onto the struts."""
    c = s['acceleration_couch']; B = BODY; H = c['design_stature_m']
    if pose == 'coast':
        s = dict(s, acceleration_couch=dict(c, thigh_deg=0.0))
    j = body(s, H, 'burn', slide=False); hip, knee, ankle = j['hip'], j['knee'], j['ankle']
    start = (hip[0], hip[1]+B['r_thigh'])          # the thigh pad starts under the buttock, clear of the seat pan
    out = _pads('Thigh', start, knee, B['r_thigh'], .48, .42)+_pads('Calf', knee, ankle, B['r_shank'], .44, .38)
    # The foot plate under the sole from the heel: plantar-flexed foot_deg from the shin in burn, folded flat beyond the calf pad in coast.
    ft = math.radians(c['foot_deg']); L = B['foot']*H; heel = (ankle[0]-B['r_shank'], ankle[1]+B['heel'])
    u = (math.sin(ft), math.cos(ft)) if pose == 'burn' else (0.0, 1.0)
    if pose == 'burn':
        out.append(_box_along('Foot_Plate', 'frame', heel, u, L, .03, .40, -.015))
    else:
        z0 = ankle[1]+.005; z1 = min(z0+L, c['foot_z_m']-.005)
        out.append(_box_along('Foot_Plate', 'frame', (ankle[0]-B['r_shank']-GEL-SHELL, z0), u, z1-z0, .03, .40, -.015))
    # Struts: from the yoke face to the calf shell at mid-shin, at both sides.
    yb = min(p[1] for p in out[2][2]); zm = (knee[1]+ankle[1])/2; root = c['strut_root_y_m']
    for k, x in ((1, -.17), (2, .17)):
        top = yb if pose == 'burn' else root+c['strut_stowed_m']
        out.append((f'Legrest_Strut_{k}', 'frame', _corners('box', (x, (root+top)/2, zm), (.04, max(top-root, .02), .05), (0, 0, 0))))
    return out


def couch(s, pose='coast', depth=0.45, width=0.70):
    """Parts of the couch in its own frame for pose 'coast' (stowed, the static model) or 'burn' in a block depth x width (metres):
    [(name, material, corners)]."""
    c = s['acceleration_couch']; out = []; front, half = depth-c['back_y_m'], width/2
    hz = body(s, pose='burn', slide=False)['head'][1]
    for name, kind, pos, size, rot, mat, group in PARTS:
        if group == 'head':
            pos = (pos[0], pos[1], pos[2]+hz)
        if group == 'arch' and pose == 'coast':
            continue          # the display arch is unclipped from the rails and kept in the couch's locker in coast
        if name == 'Shell_Seat' and pose == 'coast':
            rot = (0, 0, 0)   # the seat pan flattens with the legrest into the backrest plane
        pts = _corners(kind, pos, size, rot)
        if group == 'arch':
            pts = [_hinge(p, c['arch_hinge_m'], c['arch_burn_deg']) for p in pts]
        if pose == 'coast':
            if group == 'stick':
                pts = [_hinge(p, c['stick_root_m'], c['stick_fold_deg']) for p in pts]
            if group == 'harness':
                over = max(p[1] for p in pts)-front
                pts = [(p[0], p[1]-max(0.0, over), p[2]) for p in pts]
        out.append((name, mat, pts))
    out += legrest(s, pose)
    if pose == 'burn':        # the couch rides headward on the yoke rails; the yoke and its trunnions stay
        d = burn_slide(s); out = [(n, m, q if n.startswith(('Yoke', 'Trunnion')) else [(p[0], p[1], p[2]-d) for p in q]) for n, m, q in out]
    # Parts outboard of the block's half width move inboard to it.
    for k, (name, mat, pts) in enumerate(out):
        lo, hi = min(p[0] for p in pts), max(p[0] for p in pts); dx = min(0.0, half-hi)+max(0.0, -half-lo)
        if dx:
            out[k] = (name, mat, [(p[0]+dx, p[1], p[2]) for p in pts])
    return out


EYE_FORWARD_M = 0.085      # eye in front of the head centre, toward the face (ESTIMATE, adult head ~0.19 m deep)


def eye(s, H=None):
    """The occupant's eye point in the BURN pose, couch frame (x, y, z): 0.085 m in front of the head centre, on the centre line. The
    first-person views on the website (The Burn, First Ignition) and the berth panorama (presentation/couch_view.py) look from here."""
    hy, hz = body(s, H)['head']
    return (0.0, round(hy+EYE_FORWARD_M, 4), round(hz, 4))


def gel_y(s):
    """Depth of the backrest gel's face from the block's aft face (the standing occupant's back rests on it in coast)."""
    _, _, pos, size, _, _, _ = next(p for p in PARTS if p[0] == 'Gel_Back')
    return s['acceleration_couch']['back_y_m']+pos[1]+size[1]/2


def place(s, b, pose='coast'):
    """The couch in burn-couch block b, in the sector frame: [(name, material, corners)], corners indexed 4*ix + 2*iy + iz and right-handed.
    The yoke's back face is on the block's aft face (x0), the couch faces +X, its feet on the deck (y1), its centre line on the block's."""
    c = s['acceleration_couch']; (x0, _, z0), (_, y1, z1) = b['min'], b['max']; zc, side = (z0+z1)/2, b.get('side', 1)
    out = []
    for name, mat, pts in couch(s, pose, b['max'][0]-x0, z1-z0):
        q = [(x0+c['back_y_m']+p[1], y1-c['foot_z_m']+p[2], zc+side*p[0]) for p in pts]
        e = [[q[i][k]-q[0][k] for k in range(3)] for i in (4, 2, 1)]
        det = (e[0][0]*(e[1][1]*e[2][2]-e[1][2]*e[2][1])-e[0][1]*(e[1][0]*e[2][2]-e[1][2]*e[2][0])+e[0][2]*(e[1][0]*e[2][1]-e[1][1]*e[2][0]))
        if det < 0:
            q = q[4:]+q[:4]       # a mirrored couch: swap the ix halves so the faces still wind outward
        out.append((name, mat, q))
    return out


def fit(s, b, pose='coast'):
    """Overruns of the placed couch beyond block b, metres per part: {'x_front', 'x_back', 'top', 'deck', 'side'}; empty when it fits."""
    (x0, y0, z0), (x1, y1, z1) = b['min'], b['max']; out = {}
    for name, _, q in place(s, b, pose):
        lo = [min(p[k] for p in q) for k in range(3)]; hi = [max(p[k] for p in q) for k in range(3)]
        r = {'x_front': hi[0]-x1, 'x_back': x0-lo[0], 'top': y0-lo[1], 'deck': hi[1]-y1, 'side': max(z0-lo[2], hi[2]-z1)}
        r = {k: round(v, 3) for k, v in r.items() if v > 1e-6}
        if r:
            out[name] = r
    return out


def screen(s, function, b, blocks, ceiling_y):
    """Verification of one couch block (issue #6): poses, anatomy over the stature range, deployment, the passage width left, medical access,
    suits. Distances in metres; the burn floor is the aft wall (aft down), the passage band the CIRC-001 tangential walkway of coast."""
    c, w = s['acceleration_couch'], s['sector_whitebox']; (x0, y0, z0), (x1, y1, z1) = b['min'], b['max']; face = x1-x0-c['back_y_m']
    burn = fit(s, b, 'burn');     parts = couch(s, 'burn', x1-x0, z1-z0); drawn = body(s, slide=False)
    rows = {}
    for H in [c['stature_range_m'][0], c['design_stature_m'], c['stature_range_m'][1]]:
        j = body(s, H); ju = body(s, H, slide=False); jc = body(s, H, 'coast')
        reach = max(j['toe'][0]+.02, j['knee'][0]+BODY['r_thigh'], j['hip'][0]+BODY['r_torso'])-face
        rows[f'{H:.2f}'] = dict(burn_slide_m=round(burn_slide(s, H), 3), cradle_setting_m=round(ju['head'][1]-drawn['head'][1], 3),
                                knee_off_pad_m=round(math.dist(ju['knee'], drawn['knee']), 3), body_reach_beyond_block_m=round(max(0, reach), 3),
                                head_above_block_m=round(max(0.0, (y0-(y1-c['foot_z_m']+j['head'][1]-BODY['r_head']-.04))), 3),
                                standing_head_off_cradle_m=round(jc['head'][1]-drawn['head'][1], 3))
    reach = max([v.get('x_front', 0) for v in burn.values()]+[r['body_reach_beyond_block_m'] for r in rows.values()])
    px0, px1 = s['ring_circulation']['passage_x_m']; width = px1-px0; left = width-max(0.0, x1+reach-px0)
    needs = c['passage_needs_m']
    # Medical access with aft down: the floor strip between this couch and its mirror, the head end under the ceiling, room over the chest.
    mirror = [q for q in blocks if q['zone'] == 'burn_couch' and q is not b and q['min'][0] == x0]
    strip = min((abs(z0) if z0 > 0 else abs(z1))*2 for _ in [0]) if mirror else None
    over = [q for q in blocks if q is not b and q['min'][0] >= x1-1e-6 and q['min'][2] < z1 and q['max'][2] > z0 and q['min'][1] < y1 and q['max'][1] > y0]
    chest_x = x0+c['back_y_m']+body(s)['hip'][0]+BODY['r_torso']
    cons = [q for n, _, q in parts if n.startswith('Console')]
    between = min(p[0] for p in cons[1])-max(p[0] for p in cons[0]) if cons[0][0][0] < cons[1][0][0] else min(p[0] for p in cons[0])-max(p[0] for p in cons[1])
    hipw, add = c['hip_breadth_p95_m'], c['suit_breadth_add_m']
    head_over = max(r['head_above_block_m'] for r in rows.values())
    return dict(block=b['name'], function=function, coast_inside_block=not fit(s, b), statures=rows,
                cradle_travel_m=round(max(r['cradle_setting_m'] for r in rows.values())-min(r['cradle_setting_m'] for r in rows.values()), 3),
                deployed_reach_beyond_block_m=round(reach, 3), passage_width_m=round(width, 3), passage_left_deployed_m=round(left, 3),
                passage=dict({k: left >= v-1e-9 for k, v in needs.items()}, stowed_left_m=round(width, 3)),
                aft_floor_strip_m=strip, head_end_free_m=round(y0-ceiling_y-head_over, 3),
                over_chest_m=round(min(q['min'][0] for q in over)-chest_x, 3) if over else None,
                console_gap_m=round(between, 3), suits={'shirt-sleeve': between >= hipw, 'unpressurized IVA': between >= hipw+add['unpressurized'],
                                                        'pressurized IVA': between >= hipw+add['pressurized']})


# Emergency access (issue #6 refinement). Couch poses: 'stowed' is the coast geometry with its occupant standing in spin gravity or lying
# flat in 0 g and under thrust; 'recline' is the burn pose with the display arch unclipped (post-burn recovery, care in the couch); 'burn'
# is the burn pose with the arch on. Gravity states: 'spin' (radial floor, rings turning; the CIRC-001 passage is the walking route),
# 'zero_g' (drive off, rings stopped and locked), 'thrust' (aft wall the floor, rings locked, up to the 1.5 g of [habitat.thrust_movement]).
POSES = ('stowed', 'recline', 'burn')
# Release to stowed (judgment, ESTIMATE): the arch's two quick-release clips and its lift-off into the locker; the legrest and the yoke slide
# return on the damped drive or the attendant's lever at the foot end (downhill or gravity-neutral in every state).
RELEASE_S = dict(arch=10.0, legrest=6.0)


def reach(s, b, pose, H=None, suit=0.0):
    """Reach of a couch in `pose` with its occupant of stature H beyond block b's front face (metres; the CIRC-001 passage starts there).
    `suit` is the suit's added breadth, half of it on each surface of the body."""
    c = s['acceleration_couch']; depth = b['max'][0]-b['min'][0]; front = depth-c['back_y_m']; B = BODY; add = suit/2
    drive = 'coast' if pose == 'stowed' else 'burn'
    parts = [q for n, _, q in couch(s, drive, depth, b['max'][2]-b['min'][2]) if not (pose == 'recline' and n.startswith('Arch'))]
    j = body(s, H, 'coast' if pose == 'stowed' else 'burn')
    occ = max(j['toe'][0]+.02+add, j['knee'][0]+B['r_thigh']+add, j['hip'][0]+B['r_torso']+add)
    return max(0.0, max(max(p[1] for p in q) for q in parts)-front, occ-front)


def _aabb_gap(p, q):
    """Distance from point p to the axis-aligned box round corners q (0 inside): conservative for an oriented part."""
    return math.sqrt(sum(max(min(v[k] for v in q)-p[k], 0.0, p[k]-max(v[k] for v in q))**2 for k in range(3)))


def thrust_step_clearance(s, b, H=None, suit=0.0):
    """Q47 step below the sector hatch with aft down, against the burn couch in block b: the gap from its climber (human_entry.thrust_stepper,
    widened by `suit`) to the couch's burn parts and its occupant's head, and the free width of the approach along the couch's head end
    (from the head end to the step ladder's stiles). None when the step does not stand beside this block."""
    import human_entry
    S = human_entry.thrust_step(s); r = s['human_entry']['handrail_radius_m']; (x0, y0, z0), (x1, y1, z1) = b['min'], b['max']
    if not (z0-.5 < S['z'] < z1+.5):
        return None
    c = s['acceleration_couch']; H = H or c['stature_range_m'][1]; zc, side = (z0+z1)/2, b.get('side', 1)
    parts = [q for _, _, q in place(s, b, 'burn')]
    head = body(s, H)['head']; hp = (x0+c['back_y_m']+head[0], y1-c['foot_z_m']+head[1], zc)
    gap = []
    for name, pts, rad in human_entry.thrust_stepper(s)['local']:
        for i in range(21):
            p = tuple(pts[0][k]+(pts[1][k]-pts[0][k])*i/20 for k in range(3))
            gap.append(min(_aabb_gap(p, q) for q in parts)-rad-suit/2)
            gap.append(math.dist(p, hp)-BODY['r_head']-rad-suit/2)
    end = min(min(p[1] for q in parts for p in q), hp[1]-BODY['r_head'])
    return dict(climber_gap_m=round(min(gap), 3), approach_width_m=round(end-(S['y']+r), 3))


def access(s, function, b, blocks):
    """Casualty access and evacuation screen of one couch block (issue #6 refinement): per pose the passage width left in front of the couch
    and what it passes (spin and 0 g), the release time back to 'stowed', and the aft-down floor strip and hatch step under thrust."""
    import habitat_interior
    c = s['acceleration_couch']; needs = dict(c['passage_needs_m'], suited=s['human_entry']['mannequin']['suited_envelope_diameter_m'])
    px0, px1 = s['ring_circulation']['passage_x_m']; width = px1-px0; gap0 = px0-b['max'][0]; tall = c['stature_range_m'][1]
    rel = RELEASE_S; t = dict(stowed=0.0, recline=rel['legrest'], burn=rel['arch']+rel['legrest'])
    poses = {}
    for pose in POSES:
        left = width-max(0.0, max(reach(s, b, pose, H) for H in c['stature_range_m']+[c['design_stature_m']])-gap0)
        poses[pose] = dict(passage_left_m=round(left, 3), release_to_stowed_s=t[pose], **{k: left >= v-1e-9 for k, v in needs.items()})
    (x0, _, z0), (_, _, z1) = b['min'], b['max']
    mirror = any(q['zone'] == 'burn_couch' and q is not b and q['min'][0] == x0 for q in blocks)
    strip = 2*min(abs(z0), abs(z1)) if mirror and z0*z1 > 0 else None
    suit = c['suit_breadth_add_m']['pressurized']
    step = thrust_step_clearance(s, b, tall)
    if step:
        lo, hi = c['stature_range_m']; hs = [round(lo+k*.01, 2) for k in range(int(round((hi-lo)/.01))+1)]
        app = {H: thrust_step_clearance(s, b, H)['approach_width_m'] for H in hs}
        step = dict(climber_gap_m=step['climber_gap_m'], climber_gap_suited_m=thrust_step_clearance(s, b, tall, suit)['climber_gap_m'],
                    approach_width_m={f'{H:.2f}': app[H] for H in (lo, c['design_stature_m'], hi)},
                    suited_approach_max_stature_m=max([H for H in hs if app[H] >= needs['suited']-1e-9], default=None))
    empty = width-max(0.0, max(max(p[1] for p in q) for _, _, q in couch(s, 'coast', b['max'][0]-b['min'][0], b['max'][2]-b['min'][2]))
                      -(b['max'][0]-b['min'][0]-c['back_y_m'])-gap0)
    return dict(block=b['name'], function=function, stowed_empty_passage_m=round(empty, 3), poses=poses,
                thrust=dict(floor_strip_m=strip, floor_strip_length_m=round(b['max'][1]-habitat_interior.section(s)['ceiling_y_m'], 3),
                            strip_passes={k: strip is not None and strip >= v for k, v in needs.items()}, hatch_step=step))


if __name__ == '__main__':
    import json, sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import habitat_interior as hi, spec
    s = spec.load()[0]; sec = hi.section(s); rows = []; acc = []
    for f in s['sector_whitebox']['functions']:
        blocks = hi.zones(s, f)
        for b in blocks:
            if b['zone'] == 'burn_couch':
                rows.append(screen(s, f, b, blocks, sec['ceiling_y_m']))
        for b in blocks:
            if b['zone'] == 'burn_couch':
                acc.append(access(s, f, b, blocks))
    ok = all(r['coast_inside_block'] for r in rows)
    print(json.dumps(dict(coast_pass=ok, rows=rows, access=acc), indent=1))
    sys.exit(0 if ok else 1)
