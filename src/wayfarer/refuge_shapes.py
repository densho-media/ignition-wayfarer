"""Shapes for rooms that lie round the ship's spine (the storm refuge): boxes, round bodies, soft lofts and water cells in the room's own coordinates.

x runs to the bow. At an angle (degrees from port toward dorsal) t runs round the ship and r out from its axis, metres. Elements come out in the
ship's frame (modules.py, `asset_origin`). Standard library only.
"""
import math

import production_detail as pd

FACE_STEP_M = 0.06
SUPERELLIPSE = 2.6


def axes(angle_deg):
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    return (1.0, 0.0, 0.0), (0.0, -s, c), (0.0, c, s)


def at(angle_deg, x, t, r):
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    return x, r*c-t*s, r*s+t*c


def in_frame(angle_deg, p):
    """A ship point as (x, t, r) at an angle."""
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    return p[0], -p[1]*s+p[2]*c, p[1]*c+p[2]*s


def box(angle_deg, x, t, r):
    middle = at(angle_deg, *(sum(limits)/2 for limits in (x, t, r)))
    return pd.box(middle, axes(angle_deg), [limits[1]-limits[0] for limits in (x, t, r)])


def shell(x, r, angles_deg, step_deg=5.0):
    """A plate bent round the ship's axis."""
    return pd.bent(lambda along, radius, phi: (along, radius*math.cos(phi), radius*math.sin(phi)), x[0], x[1], r[0], r[1], *angles_deg, step_deg=step_deg, n=1)


def tube(angle_deg, points, radius, sides=8):
    """Straight tubes through points (x, t, r) at an angle."""
    return merged(pd.rod(at(angle_deg, *p), at(angle_deg, *q), radius, sides) for p, q in zip(points, points[1:]))


def bow(x, r, angles_deg, radius, step_deg=6.0, sides=8):
    """A tube that follows the room round the ship's axis."""
    first, last = angles_deg
    steps = max(1, math.ceil((last-first)/step_deg))
    places = [first+(last-first)*k/steps for k in range(steps+1)]
    closed = abs(last-first-360.0) < 1e-9
    ring = lambda phi: [at(phi, x+radius*math.cos(math.tau*j/sides), 0.0, r+radius*math.sin(math.tau*j/sides)) for j in range(sides)]
    return skinned([ring(phi) for phi in (places[:-1] if closed else places)], closed)


def skinned(rings, closed=False):
    """A solid through rings of equally many points: end faces, or its last ring joined to its first."""
    n, count = len(rings[0]), len(rings)
    points = [p for ring in rings for p in ring]
    faces = [(n*i+j, n*i+(j+1) % n, n*((i+1) % count)+(j+1) % n, n*((i+1) % count)+j) for i in range(count if closed else count-1) for j in range(n)]
    return points, faces if closed else faces+[tuple(range(n-1, -1, -1)), tuple(range(n*(count-1), n*count))]


def turned(angle_deg, centre, axis, profile, sides=20):
    """A round body about 'x', 't' or 'r' through centre (x, t, r): profile of (radius, distance along the axis)."""
    along = 'xtr'.index(axis)
    first, second = (i for i in range(3) if i != along)
    def point(radius, distance, k):
        p = list(centre)
        p[along] += distance
        p[first] += radius*math.cos(math.tau*k/sides)
        p[second] += radius*math.sin(math.tau*k/sides)
        return at(angle_deg, *p)
    return skinned([[point(radius, distance, k) for k in range(sides)] for radius, distance in profile])


def hoop(angle_deg, centre, axis, radius, tube_radius, sides=24, tube_sides=6):
    along = 'xtr'.index(axis)
    first, second = (i for i in range(3) if i != along)
    rings = []
    for k in range(sides):
        out, ring = math.tau*k/sides, []
        for j in range(tube_sides):
            p = list(centre)
            reach = radius+tube_radius*math.cos(math.tau*j/tube_sides)
            p[first] += reach*math.cos(out)
            p[second] += reach*math.sin(out)
            p[along] += tube_radius*math.sin(math.tau*j/tube_sides)
            ring.append(at(angle_deg, *p))
        rings.append(ring)
    return skinned(rings, closed=True)


def soft(angle_deg, sections, sides=20):
    """A soft body along the ship: sections of (x, middle t, middle r, half width, half depth) with rounded corners."""
    power = 2.0/SUPERELLIPSE
    bend = lambda v: math.copysign(abs(v)**power, v)
    return skinned([[at(angle_deg, x, t+a*bend(math.cos(math.tau*k/sides)), r+b*bend(math.sin(math.tau*k/sides))) for k in range(sides)] for x, t, r, a, b in sections])


def cell(point, u, v, back, front, bulge, rim=0.16):
    """A cushion of water under a clear skin: point(u, v, depth) places it, its skin stands `bulge` further out inside a rim."""
    steps = (0.0, rim, 1.0-rim, 1.0)
    n = len(steps)-1
    place = lambda i, j, depth: point(u[0]+(u[1]-u[0])*steps[i], v[0]+(v[1]-v[0])*steps[j], depth)
    edge = [(i, 0) for i in range(n)]+[(n, j) for j in range(n)]+[(i, n) for i in range(n, 0, -1)]+[(0, j) for j in range(n, 0, -1)]
    points = [place(i, j, front if (i, j) in edge else bulge) for i in range(n+1) for j in range(n+1)]+[place(i, j, back) for i, j in edge]
    index, count = lambda i, j: i*(n+1)+j, len(edge)
    faces = [(index(i, j), index(i+1, j), index(i+1, j+1), index(i, j+1)) for i in range(n) for j in range(n)]
    faces += [(index(*edge[(k+1) % count]), index(*edge[k]), (n+1)**2+k, (n+1)**2+(k+1) % count) for k in range(count)]
    return points, faces+[tuple((n+1)**2+k for k in range(count-1, -1, -1))]


def merged(solids):
    points, faces = [], []
    for vs, fs in solids:
        faces += [tuple(len(points)+i for i in f) for f in pd.outward(vs, fs)]
        points += vs
    return points, faces


def surface_points(element):
    """Points spread over an element's faces, FACE_STEP_M apart or closer, for clearance screens."""
    vs = element['vs']
    for f in element['fs']:
        a = vs[f[0]]
        for i in range(1, len(f)-1):
            b, c = vs[f[i]], vs[f[i+1]]
            n = max(1, math.ceil(max(math.dist(a, b), math.dist(a, c), math.dist(b, c))/FACE_STEP_M))
            for p in range(n+1):
                for q in range(n+1-p):
                    yield tuple(a[k]+(b[k]-a[k])*p/n+(c[k]-a[k])*q/n for k in range(3))
