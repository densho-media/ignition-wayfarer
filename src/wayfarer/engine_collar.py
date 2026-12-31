"""The collar that shields the open end of each engine: equal curved petals over the last magnet coil, a throat ring round the exhaust opening and a framed
inner face round the hydrogen injector. All of it is drawn about the engine's own axis (x aft is negative), so one petal fits every place on all four engines."""
import math
import forward_shield as fsh
import reconciled

PETAL_STEPS = 6
BOSS_SIDES = 6


def table(s):
    return reconciled.config(s)['engine_armour']


def outline(s):
    """(x, r) of the outer surface of a petal from the throat over the coil to the rim."""
    return [tuple(p) for p in table(s)['petal_outline_m']]


def _normals(points):
    """Outward normal (toward the stern) at every point of an outline."""
    turns = []
    for k in range(len(points)):
        a, b = points[max(k-1, 0)], points[min(k+1, len(points)-1)]; L = math.dist(a, b); turns.append((-(b[1]-a[1])/L, (b[0]-a[0])/L))
    return turns


def _moved(points, distance):
    return [(x+distance*nx, r+distance*nr) for (x, r), (nx, nr) in zip(points, _normals(points))]


def _shell(outer, inner, from_rad, to_rad, half_joint_m, steps=PETAL_STEPS):
    """A closed curved plate between two outlines and two angles, its long edges set back half a joint."""
    loop = [*outer, *reversed(inner)]; P = len(loop); vs = []
    for i in range(steps+1):
        for x, r in loop:
            a0, a1 = from_rad+half_joint_m/r, to_rad-half_joint_m/r; a = a0+(a1-a0)*i/steps; vs.append((x, r*math.cos(a), r*math.sin(a)))
    faces = [(i*P+j, (i+1)*P+j, (i+1)*P+(j+1) % P, i*P+(j+1) % P) for i in range(steps) for j in range(P)]
    return outward((vs, faces+[tuple(range(P)), tuple(steps*P+j for j in range(P-1, -1, -1))]))


def outward(mesh):
    """The closed mesh with its faces turned outward."""
    vs, fs = mesh; volume = 0.0
    for f in fs:
        a = vs[f[0]]
        for b, c in zip(f[1:], f[2:]):
            b, c = vs[b], vs[c]; volume += a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])
    return (vs, fs) if volume > 0 else (vs, [tuple(reversed(f)) for f in fs])


def _point_at(points, r):
    for a, b in zip(points, points[1:]):
        if a[1] <= r <= b[1]:
            u = (r-a[1])/(b[1]-a[1]); return a[0]+u*(b[0]-a[0]), r
    raise ValueError(f'no petal at r {r}')


def _normal_at(s, r):
    points = outline(s); a, b = next((a, b) for a, b in zip(points, points[1:]) if a[1] <= r <= b[1]); L = math.dist(a, b)
    return -(b[1]-a[1])/L, (b[0]-a[0])/L


def _boss(s, r, turn_rad):
    """A six-sided lock cover on a petal at radius r."""
    q = table(s); x, _ = _point_at(outline(s), r); nx, nr = _normal_at(s, r); ring = []
    for radius, lift in ((q['lock_radius_m'], -0.01), (q['lock_radius_m'], 0.6*q['lock_height_m']), (0.7*q['lock_radius_m'], q['lock_height_m'])):
        for k in range(BOSS_SIDES):
            a = 2*math.pi*k/BOSS_SIDES; along, across = radius*math.cos(a), radius*math.sin(a); rr = r+lift*nr-along*nx; xx = x+lift*nx+along*nr
            ring.append((xx, rr*math.cos(turn_rad)-across*math.sin(turn_rad), rr*math.sin(turn_rad)+across*math.cos(turn_rad)))
    n = BOSS_SIDES; faces = [(o+k, o+(k+1) % n, o+n+(k+1) % n, o+n+k) for o in (0, n) for k in range(n)]
    return outward((ring, faces+[tuple(range(n-1, -1, -1)), tuple(2*n+k for k in range(n))]))


def petals_mesh(s):
    """Two rows of equal petals set like bricks, the outer row centred on the flanges of the last coil; each has a strip under its next neighbour and a lock cover."""
    q = table(s); t = q['thickness_m']; step = 2*math.pi/q['petals']; parts = []
    for line, shift, lock_r in zip(_rows(s), (0.5, 0.0), q['lock_r_m']):
        inner = _moved(line, -t); under_joint = _between(line, line[0][1]+q['strip_end_m'], line[-1][1]-q['strip_end_m']); seat = _moved(under_joint, -t-q['strip_gap_m']); under = _moved(seat, -t)
        for k in range(q['petals']):
            middle = (k+shift)*step; parts.append(_shell(line, inner, middle-step/2, middle+step/2, q['joint_m']/2))
            parts += [_shell_strip(seat, under, middle+step/2, q['strip_width_m']/2), _boss(s, lock_r, middle)]
    line = _between(outline(s), q['row_joint_r_m']-q['strip_width_m']/2, q['row_joint_r_m']+q['strip_width_m']/2); seat = _moved(line, -t-q['strip_gap_m'])
    parts += [_shell(seat, _moved(seat, -t), k*step, (k+1)*step, 0.0) for k in range(q['petals'])]
    return fsh.merged(parts)


def _between(points, r0, r1):
    """The part of an outline between two radii."""
    return [_point_at(points, r0), *(p for p in points if r0 < p[1] < r1), _point_at(points, r1)]


def _rows(s):
    """Outlines of the inner and the outer row of petals."""
    q = table(s); points = outline(s); split, half = q['row_joint_r_m'], q['joint_m']/2
    return _between(points, points[0][1], split-half), _between(points, split+half, points[-1][1])


def rim_mesh(s):
    """The ring round the outer edge of the petals: it ends the collar and stiffens it."""
    q = table(s); r = rim_radius_m(s); x = outline(s)[-1][0]; w, d = q['rim_ring']['width_m'], q['rim_ring']['depth_m']; step = 2*math.pi/q['petals']; t = q['thickness_m']
    return fsh.merged([_shell([(x-0.05, r-w), (x-0.05, r-0.03), (x-0.01, r+0.02), (x+d, r+0.02)], [(x+0.04, r-w), (x+0.04, r-0.02-t), (x+0.05, r+0.02-t), (x+d, r+0.02-t)], (k+0.5)*step, (k+1.5)*step, 0.01) for k in range(q['petals'])])


def _shell_strip(outer, inner, at_rad, half_width_m):
    return _shell(outer, inner, at_rad, at_rad, -half_width_m, 1)


def throat_mesh(s):
    """The ring that frames the exhaust opening: a rolled edge aft and a liner that keeps the light of the burn off the coil behind the petals."""
    q = table(s)['throat']; r = outline(s)[0][1]; x = outline(s)[0][0]; w, d = q['edge_width_m'], q['depth_m']; t = table(s)['thickness_m']; step = 2*math.pi/q['segments']
    outer = [(x+d, r), (x-0.02, r), (x-0.07, r+0.05), (x-0.07-_rise(s, w), r+w)]; inner = [(x+d, r+t), (x+0.05, r+t), (x+0.02, r+t+0.03), (x+0.02-_rise(s, w), r+w)]
    return fsh.merged([_shell(outer, inner, k*step, (k+1)*step, table(s)['joint_m']/2) for k in range(q['segments'])])


def _rise(s, w):
    r = outline(s)[0][1]
    return outline(s)[0][0]-_point_at(outline(s), r+w)[0]


def inner_face_mesh(s):
    """The plates at the back of the opening, round the hydrogen injector ring, with a raised frame at the injector."""
    q = table(s)['inner_face']; x, r0, r1, t = q['x_m'], q['r_in_m'], q['r_out_m'], table(s)['thickness_m']; step = 2*math.pi/q['plates']; f = q['frame_width_m']; h = q['frame_height_m']; j = table(s)['joint_m']/2
    plate = lambda k: _shell([(x-t, r0+f), (x-t, r1)], [(x, r0+f), (x, r1)], k*step, (k+1)*step, j); frame = lambda k: _shell([(x-h, r0), (x-h, r0+f)], [(x, r0), (x, r0+f)], (k+0.5)*step, (k+1.5)*step, j)
    return fsh.merged([part(k) for k in range(q['plates']) for part in (plate, frame)])


# ---------- in the ship ------------------------------------------------------------------------------------------------------------------

def placements(s):
    import vertex_cluster
    return vertex_cluster.placements(s)


def rim_radius_m(s):
    return max(r for _, r in outline(s))


def aft_end_x(s):
    """The most aft point of the four collars in the ship frame."""
    pl = placements(s)[0]; X, Y, Z = pl['axes']
    return min(pl['origin'][0]+x*X[0]-r*math.hypot(Y[0], Z[0]) for x, r in outline(s))


def witness_places(s):
    """Strike tiles on every petal but one in turn: (id, point, outward normal) in the ship frame."""
    import vertex_cluster
    q = table(s); r = q['witness_r_m']; (x, _), (nx, nr) = _point_at(outline(s), r), _normal_at(s, r); every = q['petals']//reconciled.config(s)['strike_net']['cowl_tiles_per_engine']; out = []
    for pl in placements(s):
        for k in range(0, q['petals'], every):
            a = 2*math.pi*k/q['petals']; n = (nx, nr*math.cos(a), nr*math.sin(a)); base = pl['origin']; head = vertex_cluster.to_ship(pl, n)
            out.append((f"SN_COWL_N{pl['n']}_{k//every}", vertex_cluster.to_ship(pl, (x, r*math.cos(a), r*math.sin(a))), tuple(h-b for h, b in zip(head, base))))
    return out


def screen(s):
    q = table(s); points = outline(s); face = q['inner_face']; coil = q['last_coil']; out = []
    inner = _moved(points, -2*q['thickness_m']-q['strip_gap_m'])
    gap = min(abs(_point_at(_moved(points, -q['thickness_m']), r)[0])-abs(coil['aft_x_m']) for r in (coil['r_m']-0.2, coil['r_m'], coil['r_m']+0.2))
    out.append(('petals clear the flange of the last coil', gap > 0.005, f'{100*gap:.1f} cm'))
    body = min(abs(_point_at(inner, coil['r_m']+d)[0])-abs(coil['body_aft_x_m']) for d in (-0.2, 0.0, 0.2)); from_edge = min(abs(a*q['petals']/360 % 1-0.5) for a in coil['flange_deg'])
    out.append(('strips clear the coil and lie away from its flanges', body > 0.02 and from_edge > 0.25, f'{100*body:.1f} cm'))
    out.append(('inner face stands round the injector and inside the first coil', face['injector_r_out_m'] < face['r_in_m'] and face['r_out_m'] < face['first_coil_r_in_m'], f"r {face['r_in_m']} to {face['r_out_m']} m"))
    out.append(('the rim covers the opening of the Stern Shield', rim_radius_m(s) >= reconciled.config(s)['stern_shield']['engine_envelope_r_m']+reconciled.config(s)['stern_shield']['port_margin_m'], f'{rim_radius_m(s)} m'))
    return out
