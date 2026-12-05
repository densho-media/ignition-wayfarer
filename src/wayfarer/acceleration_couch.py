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
    ('Shell_Back', 'box', (0, -.07, -.08), (.6, .08, .95), (0, 0, 0), 'shell', ''),
    ('Shell_Seat', 'box', (0, -.03, .42), (.5, .08, .2), (-20, 0, 0), 'shell', ''),
    ('Shell_Thigh', 'box', (0, .23, .57), (.48, .07, .58), (-45, 0, 0), 'shell', 'thigh'),
    ('Shell_Calf', 'box', (0, .4, 1.0), (.44, .07, .52), (0, 0, 0), 'shell', 'calf'),
    ('Gel_Back', 'box', (0, -.015, -.08), (.52, .035, .88), (0, 0, 0), 'gel', ''),
    ('Gel_Thigh', 'box', (0, .265, .535), (.42, .03, .5), (-45, 0, 0), 'gel', 'thigh'),
    ('Gel_Calf', 'box', (0, .445, 1.0), (.38, .03, .46), (0, 0, 0), 'gel', 'calf'),
    ('Head_Cradle', 'box', (0, -.04, -.66), (.3, .06, .3), (0, 0, 0), 'shell', ''),
    ('Head_Bolster_1', 'box', (-.14, .05, -.64), (.05, .16, .26), (0, 0, 0), 'gel', ''),
    ('Ear_Sensor_1', 'cyl', (-.115, .07, -.6), (.022, .012, .022), (0, 0, 90), 'sensor', ''),
    ('Head_Bolster_2', 'box', (.14, .05, -.64), (.05, .16, .26), (0, 0, 0), 'gel', ''),
    ('Ear_Sensor_2', 'cyl', (.115, .07, -.6), (.022, .012, .022), (0, 0, 90), 'sensor', ''),
    ('Rail_1', 'box', (-.34, 0, .1), (.04, .1, 1.3), (0, 0, 0), 'frame', ''),
    ('Console_1', 'box', (-.3, .05, .16), (.12, .06, .5), (0, 0, 0), 'pad', ''),
    ('Stick_1', 'cyl', (-.31, .14, .43), (.018, .12, .018), (0, 0, 0), 'frame', 'stick'),
    ('Stick_Grip_1', 'sph', (-.31, .21, .43), (.03, .03, .03), (0, 0, 0), 'accent', 'stick'),
    ('Keys_1', 'box', (-.31, .085, .36), (.07, .012, .07), (0, 0, 0), 'accent', ''),
    ('Arm_Line_1', 'cyl', (-.3, .085, .05), (.012, .1, .012), (90, 0, 0), 'sensor', ''),
    ('Rail_2', 'box', (.34, 0, .1), (.04, .1, 1.3), (0, 0, 0), 'frame', ''),
    ('Console_2', 'box', (.3, .05, .16), (.12, .06, .5), (0, 0, 0), 'pad', ''),
    ('Stick_2', 'cyl', (.31, .14, .43), (.018, .12, .018), (0, 0, 0), 'frame', 'stick'),
    ('Stick_Grip_2', 'sph', (.31, .21, .43), (.03, .03, .03), (0, 0, 0), 'accent', 'stick'),
    ('Keys_2', 'box', (.31, .085, .36), (.07, .012, .07), (0, 0, 0), 'accent', ''),
    ('Arm_Line_2', 'cyl', (.3, .085, .05), (.012, .1, .012), (90, 0, 0), 'sensor', ''),
    ('Strap_1', 'box', (-.09, .14, -.16), (.045, .01, .48), (8, 6, 0), 'strap', 'harness'),
    ('Strap_2', 'box', (.09, .14, -.16), (.045, .01, .48), (8, -6, 0), 'strap', 'harness'),
    ('Lap_Belt', 'box', (0, .16, .18), (.42, .01, .05), (0, 0, 0), 'strap', 'harness'),
    ('Strap_Crotch', 'box', (0, .12, .3), (.045, .01, .18), (-30, 0, 0), 'strap', 'harness'),
    ('Buckle', 'cyl', (0, .235, .1), (.045, .02, .045), (0, 0, 0), 'frame', 'harness'),
    ('Yoke', 'box', (0, -.2, .25), (.70, .08, 1.6), (0, 0, 0), 'frame', ''),
    ('Legrest_Strut_1', 'box', (-.17, .1, 1.02), (.04, .56, .05), (0, 0, 0), 'frame', 'strut'),
    ('Legrest_Strut_2', 'box', (.17, .1, 1.02), (.04, .56, .05), (0, 0, 0), 'frame', 'strut'),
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


def couch(s, pose='coast', depth=0.45, width=0.70):
    """Parts of the couch in its own frame for pose 'coast' (stowed, the static model) or 'burn' in a block depth x width (metres):
    [(name, material, corners)]."""
    c = s['acceleration_couch']; out = []; front, half = depth-c['back_y_m'], width/2
    for name, kind, pos, size, rot, mat, group in PARTS:
        if pose == 'coast' and group == 'strut':
            L = c['strut_stowed_m']; pos, size = (pos[0], c['strut_root_y_m']+L/2, pos[2]), (size[0], L, size[2])
        pts = _corners(kind, pos, size, rot)
        if group == 'arch':
            pts = [_hinge(p, c['arch_hinge_m'], c['arch_coast_deg' if pose == 'coast' else 'arch_burn_deg']) for p in pts]
        if pose == 'coast':
            if group == 'calf':
                pts = [_hinge(p, c['knee_m'], c['knee_fold_deg']) for p in pts]
            if group in ('thigh', 'calf'):
                pts = [_hinge(p, c['hip_m'], c['hip_fold_deg']) for p in pts]
            if group == 'stick':
                pts = [_hinge(p, c['stick_root_m'], c['stick_fold_deg']) for p in pts]
            if group == 'harness':
                over = max(p[1] for p in pts)-front
                pts = [(p[0], p[1]-max(0.0, over), p[2]) for p in pts]
            pts = [(p[0], p[1], p[2]+c['coast_slide_m']) for p in pts]
        out.append((name, mat, pts))
    # Parts outboard of the block's half width move inboard to it.
    for k, (name, mat, pts) in enumerate(out):
        lo, hi = min(p[0] for p in pts), max(p[0] for p in pts); dx = min(0.0, half-hi)+max(0.0, -half-lo)
        if dx:
            out[k] = (name, mat, [(p[0]+dx, p[1], p[2]) for p in pts])
    return out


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


if __name__ == '__main__':
    import json, sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import habitat_interior as hi, spec
    s = spec.load()[0]; w = s['sector_whitebox']; rows = []
    for f in w['functions']:
        for b in hi.zones(s, f):
            if b['zone'] == 'burn_couch':
                coast, burn = fit(s, b), fit(s, b, 'burn')
                reach = max([v.get('x_front', 0) for v in burn.values()]+[0]); top = max([v.get('top', 0) for v in burn.values()]+[0])
                rows.append(dict(function=f, block=b['name'], coast_fits=not coast, coast=coast,
                                 burn_front_m=reach, burn_within_free_strip=reach <= w['couch_front_clear_m']+1e-9, burn_top_m=top,
                                 burn_top_clear=not any(q is not b and all(q['min'][k] < b['max'][k] and q['max'][k] > b['min'][k] for k in (0, 2))
                                                        and q['max'][1] > b['min'][1]-top-1e-9 and q['min'][1] < b['min'][1] for q in hi.zones(s, f)),
                                 burn_other=[k for k, v in burn.items() if set(v)-{'x_front', 'top'}]))
    ok = all(r['coast_fits'] and r['burn_within_free_strip'] and r['burn_top_clear'] and not r['burn_other'] for r in rows)
    print(json.dumps(dict(pass_=ok, rows=rows), indent=1))
    sys.exit(0 if ok else 1)
