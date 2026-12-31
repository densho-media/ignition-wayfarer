"""Detail pack ring_a_exit (docs/MODULES.md): the ring exit of ring A.

RA.EXIT.STORES before the spoke, RA.EXIT.POST behind it and RA.EXIT.STANDS in the next bay. The stands hold a suit from the front, because its wearer climbs
in from behind. The suits are not here: the walk hangs its own on the stands. Screens show drawings, never a value. Owned with data/detail/ring_a_exit.toml.
"""
import math

import production_detail as pd
import ring_rooms

PACK = 'ring_a_exit'
STORES, POST, STANDS = 'RA.EXIT.STORES', 'RA.EXIT.POST', 'RA.EXIT.STANDS'
TIE_HEIGHT_M = 2.36
WALL_PLATE_M = 0.012


def params(s, room_name):
    q = pd.params(s, PACK)
    room = q[room_name]
    return dict(room, bay=dict(q['bay'], **room.get('bay', {})))


def room_for(s, assembly, q, function):
    return ring_rooms.Room(s, assembly, q['bay'], *q['along_m'], function)


def door(room, name, u, h, a):
    """A latched locker door that faces the corridor."""
    middle = sum(a)/2
    room.add('Lockers', f'{name}_door', 'rx_panel_locker', room.block((u-0.022, u), h, a), bevel=0.006)
    room.add('Lockers', f'{name}_latch', 'rx_strap', room.block((u-0.045, u-0.022), (h[0]+0.05, h[0]+0.085), (middle-0.07, middle+0.07)))


def stores(s):
    q = params(s, 'stores')
    room = room_for(s, STORES, q, 'exit stores: tools, tethers and drink bags, every one behind a latch, a net or a strap')
    a0, a1 = q['along_m'][0]+0.02, q['along_m'][1]-0.04
    middle, u0, u1 = (a0+a1)/2, 0.92, 1.30
    shelves = [room.block((u0, u1), h, (a0, a1)) for h in ((0.10, 0.14), (0.80, 0.83), (1.42, 1.45), (2.04, 2.08))]
    sides = [room.block((u0, u1), (0.10, 2.08), (a-0.012, a+0.012)) for a in (a0+0.012, middle, a1-0.05)]
    room.add('Lockers', 'carcass', 'rx_shelf', *shelves, *sides, room.block((u1-0.012, u1), (0.10, 2.08), (a0, a1-0.05)))
    room.add('Lockers', 'feet', 'frame_structural', *[room.block((0.95, 1.10), (0.0, 0.10), (a-0.04, a+0.04)) for a in (a0+0.10, a1-0.14)],
             *[room.block((u1, 1.36), (h-0.03, h+0.03), (a-0.04, a+0.04)) for a in (a0+0.10, a1-0.14) for h in (0.50, 1.90)])
    room.add('Lockers', 'lugs', 'safety_orange', *[lug for a in (a0+0.10, a1-0.14) for lug in (room.fixing(1.06, 0.0, a), room.fixing(1.39, 0.50, a, True), room.fixing(1.39, 1.90, a, True))])
    for row, h in (('low', (0.15, 0.79)), ('high', (1.46, 2.03))):
        door(room, f'{row}_1', u0, h, (a0+0.03, middle-0.018))
        door(room, f'{row}_2', u0, h, (middle+0.018, a1-0.065))
    bag = lambda a, h, w: room.slab(a, (1.08, h, 0.0), (0.24, 0.26, w))
    room.add('Contents', 'bags', 'rx_pocket_sand', bag(a0+0.20, 0.97, 0.26), bag(a0+0.50, 0.97, 0.26), bevel=0.03)
    room.add('Contents', 'tool_bags', 'rx_pocket_blue', bag(a0+0.20, 1.26, 0.26), bag(a0+0.50, 1.26, 0.26), bevel=0.03)
    reels = [(h, side) for h in (0.99, 1.27) for side in (0.18, 0.47)]
    room.add('Contents', 'tether_reels', 'rx_strap', *[room.turned(middle, (0.0, h, side), 'u', [(0.105, 0.98), (0.105, 1.10)], 18) for h, side in reels])
    room.add('Contents', 'reel_sides', 'rx_steel', *[room.turned(middle, (0.0, h, side), 'u', [(r, u), (r, u+0.012)], 18) for h, side in reels for u, r in ((0.955, 0.125), (1.11, 0.125))],
             *[room.turned(middle, (0.0, h, side), 'u', [(0.03, 0.935), (0.03, 0.955)], 10) for h, side in reels])
    net = [room.rod([(u0-0.006, h, a0+0.02), (u0-0.006, h, a1-0.06)], 0.004, 4) for h in (0.92, 1.02, 1.12, 1.22, 1.32)]
    net += [room.rod([(u0-0.006, 0.82, a), (u0-0.006, 1.43, a)], 0.004, 4) for a in [a0+0.02+k*(a1-a0-0.08)/11 for k in range(12)]]
    room.add('Net', 'net', 'rx_strap', *net)
    wall = a0
    room.add('Contents', 'tether_coils', 'rx_strap', *[room.hoop(wall+0.05, (u, 1.38, 0.0), 'a', 0.16, 0.022, 20, 6) for u in (0.20, 0.62)])
    room.add('Contents', 'coil_hooks', 'rx_steel', *[room.rod([(u, 1.52, wall), (u, 1.52, wall+0.10), (u, 1.56, wall+0.10)], 0.010, 6) for u in (0.20, 0.62)])
    room.add('Contents', 'crate', 'rx_shelf', room.block((0.06, 0.66), (0.02, 0.42), (wall+0.01, wall+0.36)), bevel=0.012)
    room.add('Contents', 'crate_straps', 'rx_strap', *[room.block((u, u+0.05), (0.02, 0.426), (wall+0.004, wall+0.366)) for u in (0.16, 0.50)], room.fixing(0.125, 0.0, wall+0.42))
    room.add('Lockers', 'sign', 'placard', room.block((u0-0.030, u0-0.022), (1.80, 1.94), (middle-0.62, middle-0.12)), room.block((u0-0.030, u0-0.022), (1.80, 1.94), (middle+0.10, middle+0.60)))
    room.text('tools', 'gasket', 'TOOLS', u0-0.0315, 1.87, middle+0.35, 0.085)
    room.text('lines', 'gasket', 'LINES', u0-0.0315, 1.87, middle-0.37, 0.085)
    return room


def screen(room, name, u, h, a, width, height):
    room.add('Console', f'{name}_rim', 'housing', room.slab(a, (u+0.02, h, 0.0), (0.04, height+0.05, width+0.05)), bevel=0.008)
    room.add('Screens', name, 'rx_glass', room.slab(a, (u-0.002, h, 0.0), (0.006, height, width)))


def control_post(s):
    q = params(s, 'post')
    room = room_for(s, POST, q, 'exit control post: whoever stands here sees the ring turn, the hatch and the two people who go out')
    a0, a1 = q['along_m'][0]+0.06, q['along_m'][1]-0.03
    middle, u = (a0+a1)/2, 1.19
    room.add('Console', 'desk', 'panel_service', room.slab(middle, (0.98, 1.035, 0.0), (0.50, 0.045, a1-a0-0.04), 14), bevel=0.008)
    room.add('Console', 'body', 'panel_machinery', room.block((1.02, 1.28), (0.10, 0.88), (a0+0.05, a1-0.05)), room.block((u+0.03, 1.29), (1.10, 2.12), (a0+0.02, a1-0.02)))
    room.add('Console', 'feet', 'frame_structural', *[room.block((0.98, 1.26), (0.0, 0.10), (a-0.05, a+0.05)) for a in (a0+0.16, a1-0.16)],
             *[room.block((1.27, 1.36), (h-0.03, h+0.03), (a-0.04, a+0.04)) for a in (a0+0.16, a1-0.16) for h in (0.50, 1.90)])
    room.add('Console', 'lugs', 'safety_orange', *[lug for a in (a0+0.16, a1-0.16) for lug in (room.fixing(1.06, 0.0, a), room.fixing(1.39, 0.50, a, True), room.fixing(1.39, 1.90, a, True))])
    screen(room, 'ring', u, 1.62, middle, 0.62, 0.70)
    screen(room, 'hatch', u, 1.62, middle+0.49, 0.26, 0.70)
    screen(room, 'suits', u, 1.62, middle-0.49, 0.26, 0.70)
    face = u-0.008
    dot = lambda a, h, r: room.turned(middle, (face, h, a), 'u', [(r, -0.002), (r, 0.002)], 12)
    line = lambda h, a, high, wide: room.slab(middle, (face, h, a), (0.003, high, wide))
    room.add('Drawings', 'ring', 'rx_line', room.hoop(middle, (face, 1.62, 0.0), 'u', 0.23, 0.007, 32, 4), room.hoop(middle, (face, 1.62, 0.0), 'u', 0.045, 0.006, 16, 4),
             *[room.slab(middle, (face, 1.62+0.137*math.cos(t), 0.137*math.sin(t)), (0.003, 0.010+0.175*abs(math.cos(t)), 0.010+0.175*abs(math.sin(t)))) for t in (0.0, math.pi/2, math.pi, 1.5*math.pi)],
             *[line(1.62+h, side, 0.10, 0.075) for side in (-0.49,) for h in (0.10, -0.16)], *[dot(-0.49, 1.62+h, 0.036) for h in (0.20, -0.06)],
             *[line(1.62+h, 0.49, 0.008, 0.17) for h in (-0.17, 0.17)])
    room.add('Drawings', 'exit', 'rx_line_warm', dot(0.23*math.sin(math.radians(68)), 1.62-0.23*math.cos(math.radians(68)), 0.026), room.hoop(middle, (face, 1.62, 0.49), 'u', 0.075, 0.006, 20, 4))
    room.add('Console', 'guards', 'rx_steel', room.rod([(0.70, 0.98, a0+0.05), (0.70, 0.98, a1-0.05)], 0.017, 8), *[room.rod([(0.70, 0.98, a), (0.80, 0.95, a)], 0.012, 6) for a in (a0+0.05, middle, a1-0.05)])
    room.add('Console', 'keys', 'rx_pad', *[room.slab(middle, (0.93, 1.05, side), (0.15, 0.014, 0.20), 14) for side in (-0.42, 0.0, 0.42)])
    room.add('Console', 'stop', 'safety_orange', *[room.turned(middle, (0.86, 1.03, side), 'h', [(0.034, 0.0), (0.034, 0.045)], 14) for side in (-0.20, 0.20)])
    room.add('Perch', 'seat', 'rx_pad', room.turned(middle, (0.36, 0.0, 0.0), 'h', [(0.15, 0.70), (0.17, 0.72), (0.17, 0.77), (0.14, 0.79)], 20))
    room.add('Perch', 'column', 'rx_steel', room.turned(middle, (0.36, 0.0, 0.0), 'h', [(0.03, 0.03), (0.03, 0.70)], 10), room.hoop(middle, (0.36, 0.30, 0.0), 'h', 0.16, 0.012, 20, 6),
             room.block((0.13, 0.52), (0.004, 0.03), (middle-0.13, middle+0.13)), *[room.slab(middle, (0.36, 0.30, side), (0.02, 0.02, 0.13)) for side in (-0.095, 0.095)])
    room.add('Perch', 'lug', 'safety_orange', room.fixing(0.125, 0.0, middle))
    room.text('title', 'placard', 'RING EXIT', u+0.027, 2.055, middle, 0.085)
    return room


class Stand:
    """The frame of one suit: across to the wearer's right, behind them, and up; feet at the floor."""

    def __init__(self, room, middle_m, place):
        self.room, self.a, self.u = room, middle_m+place['along_m'], place['u_m']
        self.turn = math.radians(place['face_deg'])

    def at(self, across, behind, h):
        c, s_ = math.cos(self.turn), math.sin(self.turn)
        return self.u-across*s_+behind*c, h, self.a+across*c+behind*s_

    def tube(self, *points, radius=0.022, sides=8):
        return self.room.rod([self.at(*p) for p in points], radius, sides)

    def plate(self, across, behind, h):
        corners = [self.at(x, y, z) for x in across for y in behind for z in h]
        return [self.room.point(*p) for p in corners], pd.BOX_FACES


def room_ends(q):
    first, last = q['along_m']
    return first+WALL_PLATE_M, last-WALL_PLATE_M


def wall_ties(room, stand, q):
    """The head of each upright held at the nearest wall: the lintel over the front, or the end of the room."""
    ties = []
    for across in (-0.24, 0.24):
        u, h, a = stand.at(across, -0.31, TIE_HEIGHT_M)
        walls = [(u-q['bay']['equipment_from_u_m'], (q['bay']['equipment_from_u_m'], h, a))]
        walls += [(abs(a-end), (u, h, end)) for end in room_ends(q)]
        ties.append(room.rod([(u, h, a), min(walls)[1]], 0.018, 6))
    return ties


def suit_stand(room, name, stand, q):
    bar, step = q['bar_height_m'], q['step_height_m']
    room.add('Stands', f'{name}_frame', 'rx_steel', *[stand.tube((x, -0.31, 0.03), (x, -0.31, 2.38), radius=0.026) for x in (-0.24, 0.24)],
             *[stand.tube((-0.24, -0.31, h), (0.24, -0.31, h)) for h in (0.55, 1.02, 1.62)], *[stand.tube((x, -0.31, h), (x, -0.262, h)) for x in (-0.13, 0.13) for h in (1.02, 1.62)])
    room.add('Stands', f'{name}_pads', 'rx_pad', *[stand.plate((-0.19, 0.19), (-0.262, -0.242), h) for h in ((0.96, 1.08), (1.54, 1.68))], stand.plate((-0.18, 0.18), (-0.16, 0.18), (0.034, 0.044)))
    room.add('Stands', f'{name}_foot', 'frame_structural', stand.plate((-0.265, 0.265), (-0.332, 0.20), (0.004, 0.034)), *wall_ties(room, stand, q))
    room.add('Stands', f'{name}_clamps', 'safety_orange', *[stand.plate((x-0.02, x+0.02), (-0.10, 0.10), (0.044, 0.075)) for x in (-0.175, 0.175)], stand.tube((-0.24, -0.31, bar), (0.24, -0.31, bar), radius=0.024),
             *[stand.tube((x, -0.31, bar), (x, -0.27, bar+0.03)) for x in (-0.24, 0.24)])
    room.add('Steps', f'{name}_step', 'rx_shelf', stand.plate((-0.17, 0.17), (0.22, 0.22+step), (0.004, 0.030)))
    room.add('Steps', f'{name}_edge', 'safety_orange', stand.plate((-0.17, 0.17), (0.18+step, 0.22+step), (0.030, 0.036)), *[stand.tube((x, 0.21, 0.022), (x+0.05, 0.21, 0.022), radius=0.015) for x in (-0.17, 0.12)])
    room.fixings += 4


def ring_exit(s):
    q = params(s, 'exit')
    room = room_for(s, STANDS, q, 'ring exit: two suit stands that hold a suit from the front and leave its back free, and the way up to the roof hatch')
    for number, place in enumerate(q['stands'], 1):
        suit_stand(room, f'stand_{number}', Stand(room, q['middle_m'], place), q)
    middle, wall = q['middle_m'], q['bay']['forward_u_m']
    ladder_a, rungs = middle+q['ladder_from_middle_m'], q['rung_heights_m']
    room.add('Ladder', 'rungs', 'safety_orange', *[room.rod([(wall-0.085, h, ladder_a-0.20), (wall-0.085, h, ladder_a+0.20)], 0.016, 8) for h in rungs])
    room.add('Ladder', 'brackets', 'rx_steel', *[room.rod([(wall-0.012, h, a), (wall-0.085, h, a)], 0.012, 6) for h in rungs for a in (ladder_a-0.19, ladder_a+0.19)])
    ends = room_ends(q)
    for name, a in (('spoke_side', ends[0]), ('far_side', ends[1])):
        room.add('Tether_Points', name, 'safety_orange', *[room.hoop(a+(0.05 if a == ends[0] else -0.05), (u, 1.98, 0.0), 'u', 0.04, 0.009, 14, 6) for u in (0.20, 1.10)])
        room.add('Tether_Points', f'{name}_plates', 'rx_steel', *[room.block((u-0.05, u+0.05), (1.93, 2.03), (a-0.012, a+0.012)) for u in (0.20, 1.10)])
    room.fixings += 4
    return room


FURNISHED = {STORES: ('stores', stores), POST: ('post', control_post), STANDS: ('exit', ring_exit)}


def register(assembly, name, furnish):
    pd.builder(assembly)(lambda s: furnish(s).elements)
    pd.CHECKS[assembly] = lambda s, elements: ring_rooms.failures(s, furnish(s), params(s, name))


for _assembly, (_name, _furnish) in FURNISHED.items():
    register(_assembly, _name, _furnish)
