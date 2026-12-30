"""The frame in which a ring bay is furnished, and the screens every furnished bay passes (standard library only).

Room coordinates: u along the ship axis towards the bow, h the height above the curved deck, a the metres along the deck in the sense of growing
ring angle, from the bay anchor (modules.py `ring_bay`). `Room.arc` bends a part with the ring; `Room.stand` gives a piece of furniture its own level
frame: x along the ring, h up, z towards the bow, turned about the upright. A room collects its parts per material, so that one piece of furniture
is a few elements and not one per screw. PROTOTYPE fittings; nothing here is a load, pressure or mass statement.
"""
import math

import production_detail as pd

ARC_STEP_M = 0.60
TOUCHES_WITHIN_M = 0.006
FIXED_TO_DECK_BELOW_M = 0.012
X = (1.0, 0.0, 0.0)
_SIGNS = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]


def closed(vs, fs):
    return vs, pd.outward(vs, fs)


def joined(solids):
    vs, fs = [], []
    for points, faces in solids:
        first = len(vs)
        vs += points
        fs += [tuple(first+i for i in face) for face in faces]
    return vs, fs


def prism(outline, place):
    """A flat closed outline of (p, q) drawn out between two depths; place(p, q, side) gives the point, side 0 or 1."""
    n = len(outline)
    vs = [place(p, q, side) for side in (0, 1) for p, q in outline]
    return closed(vs, [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]+[tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))])


class Stand:
    """A piece of furniture's own level frame on the deck."""

    def __init__(self, room, u, a, turn_deg=0.0, h=0.0):
        self.room, self.u, self.a, self.h = room, u, a, h
        self.cos, self.sin = math.cos(math.radians(turn_deg)), math.sin(math.radians(turn_deg))

    def point(self, x, h, z):
        along, bow = x*self.cos-z*self.sin, x*self.sin+z*self.cos
        angle = self.a/self.room.floor_r
        high = self.room.floor_r-self.h-h
        return self.u+bow, high*math.cos(angle)-along*math.sin(angle)-self.room.floor_r, high*math.sin(angle)+along*math.cos(angle)

    def box(self, x, h, z):
        vs = [self.point(p, q, r) for p in x for q in h for r in z]
        return closed(vs, pd.BOX_FACES)

    def rod(self, start, end, radius, sides=8):
        return closed(*pd.rod(self.point(*start), self.point(*end), radius, sides))

    def tube(self, points, radius, sides=6):
        return [self.rod(p, q, radius, sides) for p, q in zip(points, points[1:])]

    def slab(self, outline, z):
        """An outline in (x, h), as thick as z = (from, to)."""
        return prism(outline, lambda x, h, side: self.point(x, h, z[side]))

    def plate(self, outline, h):
        """An outline in (x, z) lying level between two heights."""
        return prism(outline, lambda x, z, side: self.point(x, h[side], z))

    def side(self, outline, x):
        """An outline in (z, h), as thick as x = (from, to)."""
        return prism(outline, lambda z, h, side: self.point(x[side], h, z))

    def hoop(self, middle, outer, inner, depth, axis='z', sides=24, sweep_deg=(0.0, 360.0)):
        """A flat ring or a piece of one about an axis through the middle (x, h, z)."""
        whole = sweep_deg[1]-sweep_deg[0] >= 360.0
        steps = sides if whole else max(2, round(sides*(sweep_deg[1]-sweep_deg[0])/360.0))
        rows = steps if whole else steps+1
        vs = []
        for i in range(rows):
            turn = math.radians(sweep_deg[0]+(sweep_deg[1]-sweep_deg[0])*i/steps)
            for radius, d in ((inner, -depth/2), (outer, -depth/2), (outer, depth/2), (inner, depth/2)):
                p, q = radius*math.cos(turn), radius*math.sin(turn)
                x, h, z = {'z': (p, q, d), 'x': (d, q, p), 'h': (p, d, q)}[axis]
                vs.append(self.point(middle[0]+x, middle[1]+h, middle[2]+z))
        fs = [(4*i+k, 4*i+(k+1) % 4, 4*((i+1) % rows)+(k+1) % 4, 4*((i+1) % rows)+k) for i in range(steps) for k in range(4)]
        if not whole:
            fs += [(3, 2, 1, 0), tuple(4*steps+k for k in range(4))]
        return closed(vs, fs)

    def turned(self, foot, profile, sides=12):
        """A solid turned about the upright through foot (x, h, z); profile lists (radius, height) from below."""
        x, h, z = foot
        vs = [self.point(x+r*math.cos(math.tau*k/sides), h+high, z+r*math.sin(math.tau*k/sides)) for r, high in profile for k in range(sides)]
        fs = [(sides*i+k, sides*i+(k+1) % sides, sides*(i+1)+(k+1) % sides, sides*(i+1)+k) for i in range(len(profile)-1) for k in range(sides)]
        last = sides*(len(profile)-1)
        return closed(vs, fs+[tuple(range(sides-1, -1, -1)), tuple(range(last, last+sides))])

    def directions(self):
        """Unit vectors of x, up and z in the anchor frame."""
        zero = self.point(0.0, 0.0, 0.0)
        return [tuple(q-p for p, q in zip(zero, self.point(*unit))) for unit in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))]


class Room:
    def __init__(self, s, assembly, prefix, params):
        import ring_circulation
        self.floor_r = ring_circulation.floor_r(s)
        self.assembly, self.prefix, self.params = assembly, prefix, params
        self.elements, self.solids = [], []

    def point(self, u, h, a):
        angle, radius = a/self.floor_r, self.floor_r-h
        return u, radius*math.cos(angle)-self.floor_r, radius*math.sin(angle)

    def where(self, point):
        u, down, along = point
        return u, self.floor_r-math.hypot(self.floor_r+down, along), math.atan2(along, self.floor_r+down)*self.floor_r

    def arc(self, u, h, a):
        steps = max(1, math.ceil((a[1]-a[0])/ARC_STEP_M))
        vs = [self.point(p, q, a[0]+(a[1]-a[0])*i/steps) for i in range(steps+1) for p, q in ((u[0], h[0]), (u[1], h[0]), (u[1], h[1]), (u[0], h[1]))]
        fs = [(4*i+k, 4*i+(k+1) % 4, 4*i+4+(k+1) % 4, 4*i+4+k) for i in range(steps) for k in range(4)]
        return closed(vs, fs+[(3, 2, 1, 0), tuple(4*steps+k for k in range(4))])

    def stand(self, u, a, turn_deg=0.0, h=0.0):
        return Stand(self, u, a, turn_deg, h)

    def add(self, family, name, material, function, solids, artistic=False, bevel_m=0.0, stops=None):
        """stops: what a walker cannot pass, 'whole' for one box round all solids, 'each' for one per solid, None for a thing that stops nobody."""
        solids = [solids] if isinstance(solids, tuple) else list(solids)
        self.solids += [(name, vs) for vs, _ in solids]
        element = pd.element(self.assembly, family, f'{self.prefix}_{name}', material, 'ARTISTIC' if artistic else 'ENGINEERING_FLEXIBLE',
                             function, *joined(solids), bevel=bevel_m)
        element['stops'] = [self.upright_box(vs) for vs in {None: [], 'whole': [joined(solids)[0]], 'each': [vs for vs, _ in solids]}[stops]]
        self.elements.append(element)

    def upright_box(self, vs):
        """(centre, axes, half sizes) of the box that stands upright where the points are, in the anchor frame."""
        along = sum(self.where(p)[2] for p in vs)/len(vs)
        angle = along/self.floor_r
        axes = (X, (0.0, math.cos(angle), math.sin(angle)), (0.0, -math.sin(angle), math.cos(angle)))
        spans = [[sum(p[i]*axis[i] for i in range(3)) for p in vs] for axis in axes]
        middle = [(min(q)+max(q))/2 for q in spans]
        return [sum(middle[k]*axes[k][i] for k in range(3)) for i in range(3)], axes, [(max(q)-min(q))/2 for q in spans]

    def write(self, family, name, material, text, stand, middle, height_m, reads_from=-1):
        """Letters on an upright face; reads_from -1 for a reader on the corridor's side (low z), +1 for one on the other side."""
        along, up, _ = stand.directions()
        right = tuple(reads_from*v for v in along)
        self.elements.append(pd.lettering(self.assembly, family, f'{self.prefix}_{name}', material, 'marking', text, stand.point(*middle), right, up,
                                          height_m, curve_steps=2))


def _extent(room, vs):
    places = [room.where(p) for p in vs]
    return [(min(p[i] for p in places), max(p[i] for p in places)) for i in range(3)]


def _overlap(one, other, by_m=0.0):
    return all(p[0] < q[1]-by_m and p[1] > q[0]+by_m for p, q in zip(one, other))


def screen(room):
    """What is wrong with a furnished bay: outside the room, in the way of its sliding front, on the kept-free floor, or held by nothing."""
    q = room.params
    (u0, u1), (a0, a1), high = q['room_u_m'], q['room_a_m'], q['room_high_m']
    rail_u, rail_h = q['rail_from_u_m'], q['rail_h_m']
    wrong = []
    extents = [(name, _extent(room, vs)) for name, vs in room.solids]
    for name, (u, h, a) in extents:
        if u[0] < u0-1e-6 or u[1] > u1+1e-6 or a[0] < a0-1e-6 or a[1] > a1+1e-6 or h[1] > high+1e-6:
            wrong.append(f'{name}: outside the room, u {u[0]:.3f}..{u[1]:.3f} h {h[0]:.3f}..{h[1]:.3f} a {a[0]:.3f}..{a[1]:.3f}')
        if u[1] > rail_u+1e-6 and h[0] < rail_h[1]-1e-6 and h[1] > rail_h[0]+1e-6:
            wrong.append(f'{name}: in the grab rail of the back wall')
        for label, free in q['free'].items():
            if _overlap((u, h, a), (free[0], (0.012, 2.0), free[1]), 1e-4):
                wrong.append(f'{name}: stands on the free floor {label}')
    for element in room.elements:
        for centre, axes, half in element.get('stops', []):
            corners = [tuple(centre[i]+sum(sign[k]*half[k]*axes[k][i] for k in range(3)) for i in range(3)) for sign in _SIGNS]
            wrong += [f"{element['name']}: its collision box stands on the free floor {label}" for label, free in q['free'].items()
                      if _overlap(_extent(room, corners), (free[0], (0.012, 2.0), free[1]), 0.07)]
    wrong += [f'{name}: nothing holds it' for name in _loose(room, extents)]
    return wrong


def _loose(room, extents):
    """Parts that no chain of touching parts ties to the deck, the back wall, an end wall or the ceiling."""
    (_, u1), (a0, a1), high = room.params['room_u_m'], room.params['room_a_m'], room.params['room_high_m']
    fixed = [h[0] <= FIXED_TO_DECK_BELOW_M or u[1] >= u1-TOUCHES_WITHIN_M or h[1] >= high-TOUCHES_WITHIN_M or a[0] <= a0+TOUCHES_WITHIN_M or a[1] >= a1-TOUCHES_WITHIN_M
             for _, (u, h, a) in extents]
    to_do = [i for i, held in enumerate(fixed) if held]
    while to_do:
        i = to_do.pop()
        for j, (_, extent) in enumerate(extents):
            if not fixed[j] and _overlap(extents[i][1], extent, -TOUCHES_WITHIN_M):
                fixed[j] = True
                to_do.append(j)
    return sorted({name for held, (name, _) in zip(fixed, extents) if not held})


def triangles(elements):
    return sum(len(face)-2 for q in elements for face in q['fs'])
