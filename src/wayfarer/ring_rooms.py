"""RING-ROOMS: the shapes, the fit screen and the holding screen shared by the detail packs that furnish a habitat ring's bays.

A room's own coordinates: u along the ship axis (+ to the bow), h above the floor, a along the floor from the bay's ring angle, metres.
Elements come out in the bay anchor's frame (modules.py, `ring_bay`). Standard library only.
"""
import math

import production_detail as pd
import ring_circulation

THRUST_G = 1.5
G0 = 9.80665
LONGEST_FLAT_M = 1.2
TOUCH_M = 0.0005
RAIL_CLEAR_M = 0.012
RAIL_RADIUS_M = 0.0175
RAIL_OFF_WALL_M = 0.07
RAIL_FROM_END_M = 0.18


class Room:
    def __init__(self, s, assembly, bay, a_from, a_to, function, cls='ENGINEERING_FLEXIBLE'):
        self.assembly, self.bay, self.span = assembly, bay, (a_from, a_to)
        self.function, self.cls = function, cls
        self.floor_r = ring_circulation.floor_r(s)
        self.rail_h = s['ring_circulation']['handrail_height_m']
        self.elements, self.failures, self.fixings = [], [], 0

    def axes(self, a):
        angle = a/self.floor_r
        return (1.0, 0.0, 0.0), (0.0, -math.cos(angle), -math.sin(angle)), (0.0, -math.sin(angle), math.cos(angle))

    def point(self, u, h, a):
        angle, r = a/self.floor_r, self.floor_r-h
        return u, r*math.cos(angle)-self.floor_r, r*math.sin(angle)

    def beside(self, a, u, h, across):
        """A point of the flat frame that stands on the floor at a."""
        origin, axes = self.point(0.0, 0.0, a), self.axes(a)
        return tuple(origin[i]+u*axes[0][i]+h*axes[1][i]+across*axes[2][i] for i in range(3))

    def room_coordinates(self, p):
        return p[0], self.floor_r-math.hypot(p[1]+self.floor_r, p[2]), math.atan2(p[2], p[1]+self.floor_r)*self.floor_r

    def block(self, u, h, a):
        """A box that follows the ring: limits in u, h and a."""
        steps = max(1, math.ceil((a[1]-a[0])/LONGEST_FLAT_M))
        return pd.bent(lambda along, height, angle: self.point(along, height, angle*self.floor_r), u[0], u[1], h[0], h[1],
                       math.degrees(a[0]/self.floor_r), math.degrees(a[1]/self.floor_r), step_deg=360.0, n=steps)

    def slab(self, a, centre, size, tilt_deg=0.0, turn_deg=0.0):
        """A flat box standing at a: centre and size as (u, h, across); tilt lifts its bow edge, turn swings it about the upright."""
        u, h, across = self.axes(a)
        tilt, turn = math.radians(tilt_deg), math.radians(turn_deg)
        mix = lambda p, x, q, y: tuple(p[i]*x+q[i]*y for i in range(3))
        along, sideways = mix(u, math.cos(turn), across, math.sin(turn)), mix(u, -math.sin(turn), across, math.cos(turn))
        axes = mix(along, math.cos(tilt), h, math.sin(tilt)), mix(along, -math.sin(tilt), h, math.cos(tilt)), sideways
        return pd.box(self.beside(a, *centre), axes, size)

    def rod(self, points, radius, sides=6):
        """Straight tubes through points (u, h, a)."""
        return joined(pd.rod(self.point(*p), self.point(*q), radius, sides) for p, q in zip(points, points[1:]))

    def turned(self, a, centre, axis, profile, sides=24):
        """A round body about an axis ('u', 'h' or 'a') through centre (u, h, across) at a: profile of (radius, distance along the axis)."""
        frame = dict(zip('uha', self.axes(a)))
        along = frame.pop(axis)
        p, q = frame.values()
        middle = self.beside(a, *centre)
        at = lambda r, d, k: tuple(middle[i]+along[i]*d+r*(p[i]*math.cos(math.tau*k/sides)+q[i]*math.sin(math.tau*k/sides)) for i in range(3))
        vs = [at(r, d, k) for r, d in profile for k in range(sides)]
        fs = [(sides*j+k, sides*j+(k+1) % sides, sides*(j+1)+(k+1) % sides, sides*(j+1)+k) for j in range(len(profile)-1) for k in range(sides)]
        return vs, fs+[tuple(range(sides-1, -1, -1)), tuple(range(sides*(len(profile)-1), sides*len(profile)))]

    def hoop(self, a, centre, axis, radius, tube, sides=24, tube_sides=6):
        """A closed ring of round tube about an axis."""
        frame = dict(zip('uha', self.axes(a)))
        along = frame.pop(axis)
        p, q = frame.values()
        middle = self.beside(a, *centre)
        vs = []
        for k in range(sides):
            out = [p[i]*math.cos(math.tau*k/sides)+q[i]*math.sin(math.tau*k/sides) for i in range(3)]
            vs += [tuple(middle[i]+out[i]*(radius+tube*math.cos(math.tau*j/tube_sides))+along[i]*tube*math.sin(math.tau*j/tube_sides) for i in range(3))
                   for j in range(tube_sides)]
        at = lambda k, j: tube_sides*(k % sides)+j % tube_sides
        return vs, [(at(k, j), at(k, j+1), at(k+1, j+1), at(k+1, j)) for k in range(sides) for j in range(tube_sides)]

    def fixing(self, u, h, a, along_wall=False):
        """A lug on one of the bay's fixing tracks; holds against spin and against thrust."""
        self.fixings += 1
        return self.block((u-0.03, u) if along_wall else (u-0.05, u+0.05), (h-0.04, h+0.04) if along_wall else (h, h+0.05), (a-0.05, a+0.05))

    def add(self, family, name, material, *solids, bevel=0.0):
        for vs, _ in solids:
            self._fits(name, vs)
        vs, fs = joined(solids)
        self.elements.append(pd.element(self.assembly, family, f"{self.assembly.replace('.', '_')}_{family}_{name}", material, self.cls, self.function, vs, fs, bevel))

    def text(self, name, material, text, u, h, a, height, facing='aft', tilt_deg=0.0):
        """Lettering read by somebody who looks to the bow ('aft' faces them) or along the ring toward growing ('back') or falling ('on') a."""
        bow, up, along = self.axes(a)
        minus = lambda v: tuple(-x for x in v)
        right = {'aft': minus(along), 'back': bow, 'on': minus(bow)}[facing]
        if tilt_deg:
            up = tuple(up[i]*math.cos(math.radians(tilt_deg))+bow[i]*math.sin(math.radians(tilt_deg)) for i in range(3))
        centre = self.point(u, h, a)
        self._fits(name, [centre])
        self.elements.append(pd.lettering(self.assembly, 'Lettering', f"{self.assembly.replace('.', '_')}_{name}", material, self.function, text, centre, right, up, height, curve_steps=2))

    def _fits(self, name, vs):
        u, h, a = zip(*(self.room_coordinates(p) for p in vs))
        limits = ((min(u), max(u), self.bay['equipment_from_u_m'], self.bay['forward_u_m']), (min(h), max(h), 0.0, self.bay['clear_height_m']), (min(a), max(a), *self.span))
        for axis, (low, high, first, last) in zip(('u', 'height', 'along'), limits):
            if low < first-TOUCH_M or high > last+TOUCH_M:
                self.failures.append(f'{name}: {axis} {low:.3f} to {high:.3f} m leaves the room ({first:.3f} to {last:.3f})')
        rail_u = self.bay['forward_u_m']-RAIL_OFF_WALL_M-RAIL_RADIUS_M-RAIL_CLEAR_M
        reach = RAIL_RADIUS_M+RAIL_CLEAR_M
        beside_rail = max(a) < self.span[0]+RAIL_FROM_END_M or min(a) > self.span[1]-RAIL_FROM_END_M
        if not beside_rail and max(u) > rail_u and min(h) < self.rail_h+reach and max(h) > self.rail_h-reach:
            self.failures.append(f'{name}: closes in on the grab rail')


def joined(solids):
    vs, fs = [], []
    for points, faces in solids:
        faces = pd.outward(points, faces)
        fs += [tuple(len(vs)+i for i in f) for f in faces]
        vs += points
    return vs, fs


def failures(s, room, q):
    """The fit screen of a furnished room, and whether its fixings hold its equipment when the engine thrusts."""
    out, bay = list(room.failures), room.bay
    if 'ring_bays' in s:
        import ring_bays
        ship = s['ring_bays']
        if ring_bays.housing(s)[0][1] > bay['equipment_from_u_m']+TOUCH_M:
            out.append('Equipment stands in the way of the front')
        place = next(p for j in (1, 2) for p in ring_bays.places(s, j) if p['id'] == q['place'])
        for key, in_the_ship in (('forward_u_m', ship['forward_u_m']), ('clear_height_m', ring_bays.clear_height_m(s, place))):
            if bay[key] != in_the_ship:
                out.append(f'{key} is {bay[key]} m here and {in_the_ship} m in the ship')
        ends = [(t-math.radians(place['at_deg']))*room.floor_r for t in (place['t0'], place['t1'])]
        if room.span[0] < ends[0]-TOUCH_M or room.span[1] > ends[1]+TOUCH_M:
            out.append(f"{q['place']} runs from {ends[0]:.3f} to {ends[1]:.3f} m")
    load_N = q['equipment_kg']*THRUST_G*G0/max(1, room.fixings)
    if load_N > bay['fixing_rated_N']:
        out.append(f'Each of {room.fixings} fixings carries {load_N:.0f} N under thrust')
    return out
