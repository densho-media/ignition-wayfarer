"""Detail pack ring_a_pantry (docs/MODULES.md): RA.PANTRY.A and RA.PANTRY.B, the two pantry rooms of ring A beside the spoke at 300 degrees.

Every room is a block of latched boxes, filled to the front; one box is pulled out and open. Boxes of the front column are eaten first.
Owned with data/detail/ring_a_pantry.toml.
"""
import random

import production_detail as pd
import ring_rooms

PACK = 'ring_a_pantry'
ROOMS = {'RA.PANTRY.A': 'first', 'RA.PANTRY.B': 'second'}
WALL_M = 0.012


class Boxes:
    def __init__(self, room, q):
        self.room, self.q = room, q
        self.a0, self.a1 = q['along_m'][0]+0.042, q['along_m'][1]-0.042
        self.wide = (self.a1-self.a0-0.040)/2
        self.pitch = q['tier_pitch_m']
        self.floors = [q['first_box_h_m']+k*self.pitch for k in range(q['tiers'])]

    def columns(self):
        return [(self.a0, self.a0+self.wide), (self.a1-self.wide, self.a1)]

    def places(self):
        return [(tier, column) for tier in range(len(self.floors)) for column in range(2)]

    def limits(self, tier, column, out_m=0.0):
        h, a = self.floors[tier], self.columns()[column]
        front, back = self.q['box_u_m']
        return (front-out_m, back-out_m), (h+0.012, h+self.pitch-0.018), (a[0]+0.004, a[1]-0.004)

    def volume_m3(self):
        return sum((u[1]-u[0])*(h[1]-h[0])*(a[1]-a[0]) for u, h, a in (self.limits(*place) for place in self.places()))


def rack(room, boxes):
    q = boxes.q
    front, back = q['box_u_m']
    top = boxes.floors[-1]+boxes.pitch
    uprights = (boxes.a0-0.018, (boxes.a0+boxes.a1)/2, boxes.a1+0.018)
    beams = [room.block((u-0.018, u+0.018), (0.05, top), (a-0.018, a+0.018)) for a in uprights for u in (front+0.05, back-0.05)]
    beams += [room.block((front+0.068, back-0.068), (h-0.012, h+0.012), (a-0.018, a+0.018)) for a in uprights for h in boxes.floors+[top]]
    beams += [room.block((back-0.032, 1.36), (h-0.02, h+0.02), (a-0.018, a+0.018)) for a in uprights for h in (0.50, 1.90)]
    room.add('Rack', 'rack', 'frame_structural', *beams)
    inner = lambda a: min(max(a, room.span[0]+0.055), room.span[1]-0.055)
    room.add('Rack', 'lugs', 'safety_orange', *[lug for a in uprights for lug in (room.fixing(0.125, 0.0, inner(a)), room.fixing(1.06, 0.0, inner(a)), room.fixing(1.39, 0.50, inner(a), True), room.fixing(1.39, 1.90, inner(a), True))])


def open_box(room, boxes, tier, column):
    u, h, a = boxes.limits(tier, column, boxes.q['pulled_m'])
    room.add('Open_Box', 'walls', 'rp_box', room.block(u, (h[0], h[0]+WALL_M), a), room.block((u[0], u[0]+WALL_M), (h[0]+WALL_M, h[0]+0.17), a),
             *[room.block((u[0]+WALL_M, u[1]), (h[0]+WALL_M, h[1]), limits) for limits in ((a[0], a[0]+WALL_M), (a[1]-WALL_M, a[1]))])
    rng, meals = random.Random(3001+tier), {'rp_meal': [], 'rp_grain': [], 'rp_fruit': []}
    for row in range(2):
        for k in range(5):
            at = a[0]+(a[1]-a[0])*(k+0.5)/5
            material = ('rp_meal', 'rp_grain', 'rp_fruit')[(k+row) % 3]
            meals[material].append(room.slab(at, (u[0]+0.07+0.10*row, h[0]+0.145+0.02*row, 0.0), (0.045, 0.23, 0.090), rng.uniform(-8, 8)))
    for material, solids in meals.items():
        room.add('Open_Box', material[3:], material, *solids)


def shut_boxes(room, boxes, but):
    places = [place for place in boxes.places() if place != but]
    front = boxes.q['box_u_m'][0]
    room.add('Boxes', 'boxes', 'rp_box', *[room.block(*boxes.limits(*place)) for place in places])
    colour = lambda place: ('rp_meal', 'rp_grain', 'rp_fruit')[place[0] % 3]
    for material in ('rp_meal', 'rp_grain', 'rp_fruit'):
        bands = [boxes.limits(*place) for place in places if colour(place) == material]
        room.add('Boxes', f'bands_{material[3:]}', material, *[room.block((front-0.006, front), (h[1]-0.13, h[1]-0.05), a) for _, h, a in bands])
    grips = [boxes.limits(*place) for place in places]
    room.add('Latches', 'latches', 'safety_orange', *[room.block((front-0.022, front), (h[0]+0.05, h[0]+0.09), (sum(a)/2-0.08, sum(a)/2+0.08)) for _, h, a in grips])


def furnished(s, assembly):
    q = pd.params(s, PACK)
    own = q[ROOMS[assembly]]
    room = ring_rooms.Room(s, assembly, q['bay'], *own['along_m'], 'pantry of ring A: latched boxes of stored food, filled to the front')
    boxes = Boxes(room, q['rack'] | own)
    rack(room, boxes)
    pulled = tuple(own['open_box'])
    shut_boxes(room, boxes, pulled)
    open_box(room, boxes, *pulled)
    sign = boxes.limits(q['rack']['tiers']-1, 0)
    room.text('title', 'gasket', own['title'], sign[0][0]-0.008, sign[1][0]+0.17, sum(own['along_m'])/2, 0.075)
    if own['food_kg'] > boxes.volume_m3()*q['rack']['packed_kg_m3']:
        room.failures.append(f"{boxes.volume_m3():.2f} m3 of boxes hold {boxes.volume_m3()*q['rack']['packed_kg_m3']:.0f} kg")
    return room


def furnish(assembly):
    pd.builder(assembly)(lambda s: furnished(s, assembly).elements)
    pd.CHECKS[assembly] = lambda s, elements: ring_rooms.failures(s, furnished(s, assembly), pd.params(s, PACK) | pd.params(s, PACK)[ROOMS[assembly]])


for name in ROOMS:
    furnish(name)
