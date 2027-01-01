"""The plate system shared by the Bow Shield's front layers and the Stern Shield. Both are caps of one sphere, so every plate has the same curve and
comes out of one mould; regular six-sided plates in a few sizes cover the cap, set out so that the joint round a plate is even on all six sides.
Pure geometry in the face frame: x outward from the crown of the cap, y and z across the ship."""
import math
import forward_shield as fsh

ARC_STEP_M = 1.3
HOLE_SIDES = 24
LIP_LIFT_M = 0.015
NEIGHBOURS = ((1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1))


def table(s):
    return s['forward_shield']['front_plates']


# ---------- the sphere and its lattice --------------------------------------------------------------------------------------------------

def surface_x(s, y, z):
    return -fsh.dome_sag_m(s, math.hypot(y, z))


def map_radius_m(s, r):
    """Distance from the middle on the flat map of the cap, which keeps every angle true."""
    R = fsh.dome_radius_m(s)
    return 2*r/(1+math.sqrt(1-(r/R)**2))


def lattice(s):
    """Distance between plate centres and side of a cell on the flat map: the outer lances stand a whole number of plates from the middle one."""
    pitch = map_radius_m(s, s['forward_shield']['lance_set']['outer_radius_m'])/table(s)['plates_to_outer_lance']
    return dict(pitch=pitch, side=pitch/fsh.SQRT3)


def _node(s, q, r):
    """(angle from the axis, azimuth) of a plate centre on the sphere."""
    p = lattice(s)['pitch']; u, v = p*(q+r/2), p*fsh.SQRT3/2*r
    return 2*math.atan2(math.hypot(u, v), 2*fsh.dome_radius_m(s)), math.atan2(v, u)


def _direction(node):
    polar, azimuth = node
    return math.cos(polar), math.sin(polar)*math.cos(azimuth), math.sin(polar)*math.sin(azimuth)


def _spacing_m(s, a, b):
    dot = sum(p*q for p, q in zip(_direction(a), _direction(b)))
    return fsh.dome_radius_m(s)*math.acos(max(-1.0, min(1.0, dot)))


def _hexagon_on_sphere(s, node, side):
    """Corners (y, z) of a regular hexagon laid on the sphere, seen along the ship axis."""
    polar, azimuth = node; R = fsh.dome_radius_m(s); out = []
    for k in range(6):
        turn = math.radians(30+60*k)-azimuth; reach = side/R
        up = math.cos(polar)*math.cos(reach)-math.sin(polar)*math.sin(reach)*math.cos(turn)
        ahead = math.sin(polar)*math.cos(reach)+math.cos(polar)*math.sin(reach)*math.cos(turn); across = math.sin(reach)*math.sin(turn)
        assert up > 0
        out.append((R*(ahead*math.cos(azimuth)-across*math.sin(azimuth)), R*(ahead*math.sin(azimuth)+across*math.cos(azimuth))))
    return out


_KEPT = {}


def cells(s):
    """Every lattice place whose plate reaches the shield: its node, size (1 the largest) and outline."""
    return _layout(s)[1]


def plate_widths_m(s):
    """Width across the flats of each plate size, largest first; the smallest fits the tightest place."""
    return _layout(s)[0]


def _layout(s):
    key = (fsh.dome_radius_m(s), fsh.shield_radius(s), lattice(s)['pitch'], table(s)['joint_m'], table(s)['size_count'])
    if key not in _KEPT:
        _KEPT[key] = _lay_out(s)
    return _KEPT[key]


def _lay_out(s):
    R = fsh.dome_radius_m(s); limit = math.asin(fsh.shield_radius(s)/R)+lattice(s)['side']/R; reach = int(limit*R/lattice(s)['pitch'])+4; room = {}
    for q in range(-2*reach, 2*reach+1):
        for r in range(-2*reach, 2*reach+1):
            node = _node(s, q, r)
            if node[0] <= limit:
                room[q, r] = node, min(_spacing_m(s, node, _node(s, q+dq, r+dr)) for dq, dr in NEIGHBOURS)-table(s)['joint_m']
    low, high = (pick(w for _, w in room.values()) for pick in (min, max)); n = table(s)['size_count']; widths = [low+(high-low)*(n-1-k)/n for k in range(n)]; out = {}
    for key, (node, width) in room.items():
        size = next(k for k, w in enumerate(widths, 1) if w <= width+1e-9)
        out[key] = dict(node=node, size=size, outline=_hexagon_on_sphere(s, node, widths[size-1]/fsh.SQRT3))
    return widths, out


# ---------- plane outlines (y, z), counter-clockwise ------------------------------------------------------------------------------------

def area(polygon):
    return 0.5*sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(polygon, polygon[1:]+polygon[:1]))


def centroid(polygon):
    A = area(polygon); cy = cz = 0.0
    for a, b in zip(polygon, polygon[1:]+polygon[:1]):
        k = a[0]*b[1]-b[0]*a[1]; cy += (a[0]+b[0])*k; cz += (a[1]+b[1])*k
    return cy/6/A, cz/6/A


def _crossings(a, b, circle):
    cy, cz, radius = circle; d = (b[0]-a[0], b[1]-a[1]); w = (a[0]-cy, a[1]-cz)
    A = d[0]**2+d[1]**2; B = 2*(w[0]*d[0]+w[1]*d[1]); C = w[0]**2+w[1]**2-radius**2; disc = B*B-4*A*C
    return [u for u in ((-B-math.sqrt(disc))/2/A, (-B+math.sqrt(disc))/2/A) if 1e-9 < u < 1-1e-9] if disc > 0 else []


def _arc(a, b, circle):
    """Points between a and b on the circle, without the ends."""
    cy, cz, radius = circle; t0 = math.atan2(a[1]-cz, a[0]-cy); dt = math.remainder(math.atan2(b[1]-cz, b[0]-cy)-t0, 2*math.pi); k = max(1, math.ceil(abs(dt)*radius/ARC_STEP_M))
    return [(cy+radius*math.cos(t0+dt*i/k), cz+radius*math.sin(t0+dt*i/k)) for i in range(1, k)]


def cut_at_circle(polygon, circle, keep_inside):
    """What is left of a polygon on one side of a circle, largest piece; empty when nothing is."""
    on_kept_side = lambda p: (math.hypot(p[0]-circle[0], p[1]-circle[1]) < circle[2]) == keep_inside
    marked = []
    for a, b in zip(polygon, polygon[1:]+polygon[:1]):
        marked.append((a, False)); marked += [((a[0]+u*(b[0]-a[0]), a[1]+u*(b[1]-a[1])), True) for u in _crossings(a, b, circle)]
    cuts = [i for i, (_, cut) in enumerate(marked) if cut]
    if not cuts:
        return polygon if on_kept_side(polygon[0]) else []
    n = len(marked); pieces = []
    for i, j in zip(cuts, cuts[1:]+[cuts[0]+n]):
        run = [marked[k % n][0] for k in range(i, j+1)]; middle = run[len(run)//2] if len(run) > 2 else ((run[0][0]+run[1][0])/2, (run[0][1]+run[1][1])/2)
        if on_kept_side(middle):
            pieces.append(run+_arc(run[-1], run[0], circle))
    return max((p for p in pieces if len(p) > 2), key=area, default=[])


def inset(polygon, distance):
    """The outline moved inward by the same distance on every edge."""
    out = []; n = len(polygon)
    for i in range(n):
        a, p, b = polygon[i-1], polygon[i], polygon[(i+1) % n]; u, v = ((p[0]-a[0], p[1]-a[1]), (b[0]-p[0], b[1]-p[1])); lu, lv = math.hypot(*u), math.hypot(*v)
        n1, n2 = (-u[1]/lu, u[0]/lu), (-v[1]/lv, v[0]/lv); k = distance/max(0.25, 1+n1[0]*n2[0]+n1[1]*n2[1]); out.append((p[0]+k*(n1[0]+n2[0]), p[1]+k*(n1[1]+n2[1])))
    return out


# ---------- the plates of a shield ------------------------------------------------------------------------------------------------------

def fit(s, outer_radius_m, openings=(), drilled=()):
    """Plates of a cap out to a radius: whole ones, drilled ones (a round hole, `drilled` circles, in the middle of a plate) and ones trimmed at the
    edge or at an opening. A piece below the smallest share is left out; the edge guard or the frame of the opening covers its place."""
    out = []; holes = {(round(y, 3), round(z, 3)): radius for y, z, radius in drilled}
    for (q, r), cell in sorted(cells(s).items()):
        polar, azimuth = cell['node']; radius = fsh.dome_radius_m(s)*math.sin(polar); cy, cz = radius*math.cos(azimuth), radius*math.sin(azimuth)
        outline = cut_at_circle(cell['outline'], (0.0, 0.0, outer_radius_m), True)
        for circle in openings:
            outline = outline and cut_at_circle(outline, circle, False)
        share = area(outline)/area(cell['outline']) if outline else 0.0
        if share < table(s)['smallest_share']:
            continue
        hole = holes.get((round(cy, 3), round(cz, 3)))
        kind = 'LANCE' if hole else 'WHOLE' if share > 1-1e-9 else 'TRIMMED'
        out.append(dict(q=q, r=r, y=cy, z=cz, radius=radius, outline=outline, kind=kind, size=cell['size'], hole_m=hole, share=share, area_m2=share*whole_area_m2(s, cell['size'])))
    return out


def whole_area_m2(s, size=1):
    return fsh.SQRT3/2*plate_widths_m(s)[size-1]**2


def spare_side_m(s):
    """Side of a spare plate: the largest size, from which the others are trimmed."""
    return plate_widths_m(s)[0]/fsh.SQRT3


def mould_count(plates):
    """Shapes a crew has to keep: plates of one size count once, a drilled or trimmed plate is a whole one that was worked on."""
    return len({p['size'] for p in plates})


def widest_joint_m(s, plates):
    """Widest gap between two neighbouring whole plates, across their facing edges."""
    at = {(p['q'], p['r']): p for p in plates if p['kind'] != 'TRIMMED'}; every = cells(s); widths = plate_widths_m(s); gaps = []
    for (q, r), p in at.items():
        for dq, dr in NEIGHBOURS:
            other = at.get((q+dq, r+dr))
            if other:
                gaps.append(_spacing_m(s, every[q, r]['node'], every[q+dq, r+dr]['node'])-(widths[p['size']-1]+widths[other['size']-1])/2)
    return min(gaps), max(gaps)


# ---------- meshes ----------------------------------------------------------------------------------------------------------------------

def _fan(polygon):
    """Triangles over a polygon: from its middle where that sees every corner, else corner by corner."""
    c = centroid(polygon); n = len(polygon); at = [*polygon, c]
    if all((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]) > 1e-9 for a, b in zip(polygon, polygon[1:]+polygon[:1])):
        return at, [(i, (i+1) % n, n) for i in range(n)]
    left = list(range(n)); faces = []; turn = lambda a, b, d: (b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0])
    while len(left) > 3:
        for k in range(len(left)):
            i, j, m = left[k-1], left[k], left[(k+1) % len(left)]; a, b, d = polygon[i], polygon[j], polygon[m]
            if turn(a, b, d) > 1e-12 and not any(turn(a, b, polygon[o]) > 0 and turn(b, d, polygon[o]) > 0 and turn(d, a, polygon[o]) > 0 for o in left if o not in (i, j, m)):
                faces.append((i, j, m)); left.pop(k); break
        else:
            raise ValueError('plate outline crosses itself')
    return polygon, [*faces, tuple(left)]


def _with_hole(polygon, cy, cz, radius):
    """The ring between a plate outline and its round hole."""
    turns = sorted({round(math.atan2(z-cz, y-cy), 9) for y, z in polygon} | {round(math.pi*(2*k/HOLE_SIDES-1)+1e-4, 9) for k in range(HOLE_SIDES)}); outer = []
    for t in turns:
        u = (math.cos(t), math.sin(t)); far = math.inf
        for a, b in zip(polygon, polygon[1:]+polygon[:1]):
            d = (b[0]-a[0], b[1]-a[1]); det = u[0]*-d[1]+u[1]*d[0]
            if abs(det) > 1e-12:
                w = (a[0]-cy, a[1]-cz); k = (w[0]*-d[1]+w[1]*d[0])/det; m = (u[0]*w[1]-u[1]*w[0])/det
                if k > 0 and -1e-6 <= m <= 1+1e-6:
                    far = min(far, k)
        outer.append((cy+far*u[0], cz+far*u[1]))
    n = len(turns); hole = [(cy+radius*math.cos(t), cz+radius*math.sin(t)) for t in turns]
    return hole+outer, [(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)]


def plate_mesh(s, plate):
    """Edge, bevel and top face of one plate, curved like the sphere."""
    b = fsh.bumper(s); rim = plate['outline']; top = inset(rim, b['plate_bevel_m']); n = len(rim); vs = []
    for ring, dx in ((rim, 0.0), (rim, b['plate_edge_m']), (top, b['plate_thickness_m'])):
        vs += [(surface_x(s, y, z)+dx, y, z) for y, z in ring]
    fs = [(o+i, o+(i+1) % n, o+n+(i+1) % n, o+n+i) for o in (0, n) for i in range(n)]
    points, faces = _with_hole(top, plate['y'], plate['z'], plate['hole_m']) if plate['hole_m'] else _fan(top)
    return fsh.merged([(vs, fs), ([(surface_x(s, y, z)+b['plate_thickness_m'], y, z) for y, z in points], faces)])


def lip_mesh(s, plate, everyone):
    """The strip on the back of a plate that reaches under its outer neighbours and closes the joint."""
    at = {(p['q'], p['r']): p for p in everyone}; vs, fs = [], []; reach = widest_joint_m(s, everyone)[1]+table(s)['lip_m']; rank = lambda p: (round(p['radius'], 4), round(math.atan2(p['z'], p['y']), 4))
    mine = rank(plate)
    for dq, dr in NEIGHBOURS:
        other = at.get((plate['q']+dq, plate['r']+dr))
        if other is None or mine[0] > rank(other)[0] or mine[0] == rank(other)[0] and math.remainder(rank(other)[1]-mine[1], 2*math.pi) < 0:
            continue
        toward = (other['y']-plate['y'], other['z']-plate['z']); edges = zip(plate['outline'], plate['outline'][1:]+plate['outline'][:1])
        a, b = max(edges, key=lambda e: ((e[1][1]-e[0][1])*toward[0]-(e[1][0]-e[0][0])*toward[1])/math.dist(*e))
        L = math.dist(a, b); out = ((b[1]-a[1])/L, -(b[0]-a[0])/L); o = len(vs)
        vs += [(surface_x(s, y, z)+LIP_LIFT_M, y, z) for y, z in (a, b, (b[0]+out[0]*reach, b[1]+out[1]*reach), (a[0]+out[0]*reach, a[1]+out[1]*reach))]
        fs.append((o, o+3, o+2, o+1))
    return vs, fs


def ring_band_mesh(s, circle, profile, segments, joint_m, steps=5, from_rad=0.0):
    """A frame of equal segments round a circle on the cap; profile: (distance outward from the circle, height over the plates' back)."""
    cy, cz, radius = circle; parts = []; P = len(profile); step = 2*math.pi/segments; half = joint_m/2/radius
    for k in range(segments):
        turns = [from_rad+k*step+half+(step-2*half)*i/steps for i in range(steps+1)]; vs = []
        for a in turns:
            for reach, height in profile:
                y, z = cy+(radius+reach)*math.cos(a), cz+(radius+reach)*math.sin(a); vs.append((surface_x(s, y, z)+height, y, z))
        faces = [(i*P+j, i*P+(j+1) % P, (i+1)*P+(j+1) % P, (i+1)*P+j) for i in range(steps) for j in range(P)]
        parts.append((vs, faces+[tuple(range(P-1, -1, -1)), tuple(steps*P+j for j in range(P))]))
    return fsh.merged(parts)
