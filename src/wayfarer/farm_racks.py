"""FARM-RACKS: the rack both farm bays of ring A are built from (docs/MODULES.md): five tiers of trays under their lamps, held on the bay's tracks.

Room coordinates as in ring_rooms.py: u to the bow, h above the floor, a along the ring. Under thrust the aft wall is down, so every tray has a lip and a
latch on the corridor side and lids hold the roots. Standard library only.
"""
import math
import random

import ring_rooms

POST_M = 0.04
TRAY_GAP_M = 0.015
TRAY_M = 0.075
LID_M = 0.012
LIP_M = 0.05
LAMP_M = 0.018


class Rack:
    def __init__(self, room, q, look):
        self.room, self.q, self.look = room, q, look
        first, last, n = *q['rack_a_m'], q['sections']
        self.frames = [first+(last-first)*k/n for k in range(n+1)]
        self.floors = [q['first_tray_h_m']+k*q['tier_pitch_m'] for k in range(q['tiers'])]
        self.front, self.back = q['rack_u_m']

    def places(self):
        """(tier, section) of every tray, the lowest tier first."""
        return [(tier, section) for tier in range(len(self.floors)) for section in range(len(self.frames)-1)]

    def span(self, section):
        half = POST_M/2+TRAY_GAP_M
        return self.frames[section]+half, self.frames[section+1]-half

    def ground(self, tier):
        return self.floors[tier]+TRAY_M+LID_M

    def headroom(self):
        return self.q['tier_pitch_m']-TRAY_M-LID_M-LAMP_M

    def tray_m2(self, places):
        return sum((self.back-self.front)*(self.span(section)[1]-self.span(section)[0]) for _, section in places)

    def build(self):
        room, look, half = self.room, self.look, POST_M/2
        top = self.floors[-1]+self.q['tier_pitch_m']
        ends = self.frames[0]-half, self.frames[-1]+half
        posts = [room.block((u-half, u+half), (0.05, top), (a-half, a+half)) for a in self.frames for u in (self.front+half, self.back-half)]
        carriers = [room.block((self.front+POST_M, self.back-POST_M), (h-0.03, h), (a-half, a+half)) for a in self.frames for h in self.floors]
        ties = [room.block((self.back, 1.36), (h-0.02, h+0.02), (a-half, a+half)) for a in self.frames for h in (0.50, 1.90)]
        room.add('Racks', 'posts', 'frame_structural', *posts, *ties, *[room.block((u-0.03, u+0.03), (0.0, 0.05), ends) for u in (self.front+half, 1.06)])
        room.add('Racks', 'carriers', 'frame_structural', *carriers)
        room.add('Racks', 'lugs', 'safety_orange', *[lug for a in self.frames for lug in (room.fixing(1.06, 0.05, a), room.fixing(1.39, 0.50, a, True), room.fixing(1.39, 1.90, a, True))])
        room.add('Racks', 'grab_rail', 'safety_orange', room.rod([(self.front-0.045, 0.99, a) for a in self.frames], 0.0175, 5),
                 *[room.rod([(self.front-0.045, 0.99, a), (self.front, 0.99, a)], 0.010, 4) for a in self.frames])
        inside = (self.front+0.004, self.back-0.045)
        trays, lids, lamps, latches = [], [], [], []
        for tier, section in self.places():
            h, a = self.floors[tier], self.span(section)
            trays += [room.block(inside, (h, h+TRAY_M), a), room.block((self.front-0.008, self.front+0.004), (h, h+TRAY_M+LIP_M), a)]
            lids.append(room.block((inside[0]+0.01, inside[1]-0.01), (h+TRAY_M, h+TRAY_M+LID_M), (a[0]+0.01, a[1]-0.01)))
            lamps.append(room.block((self.front+0.10, self.back-0.12), (h+self.q['tier_pitch_m']-0.03-LAMP_M, h+self.q['tier_pitch_m']-0.03), (a[0]+0.06, a[1]-0.06)))
            middle = sum(a)/2
            latches.append(room.block((self.front-0.022, self.front-0.008), (h+0.02, h+0.05), (middle-0.05, middle+0.05)))
        room.add('Trays', 'trays', look['tray'], *trays)
        room.add('Trays', 'lids', look['lid'], *lids)
        room.add('Trays', 'latches', 'safety_orange', *latches)
        room.add('Lamps', 'lamps', look['lamp'], *lamps)
        pipe = self.back+0.012
        room.add('Pipes', 'feed', look['water'], *[room.rod([(pipe, 0.12, a), (pipe, 0.86, a)], 0.014, 6) for a in (self.frames[0]+0.10, self.frames[-1]-0.10)],
                 *[room.rod([(pipe, 1.04, a), (pipe, self.floors[-1]+0.05, a)], 0.014, 6) for a in (self.frames[0]+0.10, self.frames[-1]-0.10)])

    def plant(self, family, name, places, grow, seed):
        """grow(rng, middle of the plant as (u, h, a), room) -> {material: solids}; `grid` plants (u, a) in every tray of `places`."""
        rng, by = random.Random(seed), {}
        across, along = grow.grid
        for tier, section in places:
            a = self.span(section)
            for i in range(across):
                for j in range(along):
                    u = self.front+0.10+(self.back-self.front-0.24)*(i+0.5)/across
                    at = a[0]+(a[1]-a[0])*(j+0.5+(0.2 if i % 2 else -0.2))/along
                    for material, solids in grow(rng, (u, self.ground(tier), at), self).items():
                        by.setdefault(material, []).extend(solids)
        for material, solids in by.items():
            self.room.add(family, f'{name}_{material}', material, *solids)

    def held(self, u, h, a, tier_ground):
        """A leaf that stays between its lamps, its posts and the corridor."""
        return min(max(u, self.front+0.02), self.back-0.05), min(h, tier_ground+self.headroom()-0.045), min(max(a, self.frames[0]+0.03), self.frames[-1]-0.03)


def control_board(room, q, title):
    """The board on the rack: the bay's name and the lever in its slot."""
    u, h, a, high, wide = q['u_m'], q['h_m'], q['a_m'], q['high_m'], q['wide_m']
    room.add('Control_Board', 'plate', 'housing', room.slab(a, (u, h, 0.0), (0.024, high, wide)), bevel=0.006)
    room.add('Control_Board', 'slot', 'gasket', room.slab(a, (u-0.013, h-0.045, 0.0), (0.004, 0.045, wide*0.72)))
    room.add('Control_Board', 'lever', 'safety_orange', room.slab(a, (u-0.035, h-0.045, wide*0.20), (0.042, 0.13, 0.045)), bevel=0.005)
    room.text('title', 'placard', title, u-0.014, h+high/2-0.055, a, 0.055)


def grown(across, along):
    def keep(function):
        function.grid = (across, along)
        return function
    return keep


def blade(rack, root, heading, length, wide, rise):
    """One closed leaf of four faces from its root (u, h, a)."""
    u, h, a = root
    c, s = math.cos(heading), math.sin(heading)
    at = lambda out, side, up: rack.room.point(*rack.held(u+c*out-s*side, h+up, a+s*out+c*side, h))
    flat = length*math.sqrt(max(1.0-rise*rise, 0.05))
    return [at(0.0, 0.0, 0.0), at(flat*0.62, wide/2, length*rise*0.8), at(flat*0.62, -wide/2, length*rise*0.8), at(flat, 0.0, length*rise)], [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)]


def ball(rack, middle, radius):
    u, h, a = middle
    out = [(0, radius, 0), (radius, 0, 0), (0, 0, radius), (-radius, 0, 0), (0, 0, -radius), (0, -radius, 0)]
    return [rack.room.point(u+x, h+y, a+z) for x, y, z in out], [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (5, 1, 2), (5, 2, 3), (5, 3, 4), (5, 4, 1)]


def furnished_failures(rack, beds):
    """Trays that hold less than the food model grows on (data/ring_provisions.toml)."""
    return [f'{name}: {rack.tray_m2(places):.1f} m2 of trays, the food model grows on {wanted} m2' for name, places, wanted in beds if rack.tray_m2(places) < wanted-1e-6]
