"""Detail pack ring_a_atlas (docs/MODULES.md): RA.ATL, the Atlas in the bay at 45 degrees of ring A.

A long table holds one thing for each rule of the universe, each in a bayonet socket so that it stays put under spin and under thrust. The wall behind
it is a bare dark panel: the walk draws both rings on it and lights the bays a visitor has explored (godot/scripts/atlas/atlas_wall.gd).
Owned with data/detail/ring_a_atlas.toml.
"""
import math

import production_detail as pd
import ring_rooms

PACK, ASM = 'ring_a_atlas', 'RA.ATL'


def table(room, q):
    (u0, u1), top, reach = q['table_u_m'], q['table_height_m'], q['table_reach_m']
    room.add('Table', 'top', 'atl_wood', room.block((u0, u1), (top-0.045, top), (-reach, reach)), room.block((u0-0.012, u0), (top-0.12, top+0.004), (-reach, reach)))
    feet = [reach*(-0.94+1.88*k/4) for k in range(5)]
    middle = (u0+u1)/2
    room.add('Table_Frame', 'legs', 'frame_structural', *[room.block((middle-0.045, middle+0.045), (0.05, top-0.045), (a-0.03, a+0.03)) for a in feet],
             *[room.block((u0+0.04, u1+0.02), (0.0, 0.05), (a-0.04, a+0.04)) for a in feet], *[room.block((u1-0.02, 1.36), (0.50, 0.55), (a-0.03, a+0.03)) for a in feet],
             *[room.block((middle, u1), (0.50, 0.55), (a-0.03, a+0.03)) for a in feet])
    room.add('Table_Frame', 'lugs', 'safety_orange', *[lug for a in feet for lug in (room.fixing(middle-0.12, 0.0, a), room.fixing(middle+0.12, 0.0, a), room.fixing(1.39, 0.525, a, True))])
    hold_h, hold_u = top-0.110, u0-0.075
    ends = [-reach+2*reach*k/8 for k in range(9)]
    room.add('Table_Hold', 'rail', 'atl_brass', room.rod([(hold_u, hold_h, a) for a in ends], 0.016, 6), *[room.rod([(hold_u, hold_h, a), (u0, hold_h, a)], 0.010, 4) for a in ends[::2]])


def shield(room, a, u, h):
    yield 'atl_water', room.slab(a, (u, h+0.05, 0.0), (0.13, 0.08, 0.13))
    yield 'atl_steel', room.slab(a, (u, h+0.102, 0.0), (0.14, 0.018, 0.14))


def body(room, a, u, h):
    for k in range(7):
        yield 'atl_brass' if k % 2 else 'atl_steel', room.turned(a, (u, h, 0.0), 'h', [(0.030+0.004*k, 0.012+0.024*k), (0.030+0.004*k, 0.031+0.024*k)], 14)


def heat(room, a, u, h):
    yield 'atl_red', room.turned(a, (u, h, 0.0), 'h', [(0.035, 0.0), (0.035, 0.17)], 14)
    for k in range(5):
        yield 'atl_steel', room.turned(a, (u, h+0.03+0.032*k, 0.0), 'h', [(0.075, -0.004), (0.075, 0.004)], 14)


def leak(room, a, u, h):
    yield 'atl_steel', room.hoop(a, (u, h+0.10, 0.0), 'u', 0.072, 0.014, 16, 6)
    yield 'atl_water', room.turned(a, (u, h, 0.0), 'h', [(0.008, 0.012), (0.020, 0.026), (0.004, 0.066)], 12)


def plenty(room, a, u, h):
    for side, tall in ((-0.052, 0.15), (0.0, 0.10), (0.052, 0.045)):
        yield 'atl_amber', room.turned(a, (u, h, side), 'h', [(0.022, 0.0), (0.022, tall)], 12)


def mind(room, a, u, h):
    yield 'atl_steel', room.slab(a, (u, h+0.055, -0.045), (0.06, 0.09, 0.06))
    yield 'atl_brass', room.turned(a, (u, h, 0.045), 'h', [(0.030, 0.0), (0.018, 0.06), (0.018, 0.075), (0.036, 0.095), (0.036, 0.135), (0.012, 0.16)], 14)


def light(room, a, u, h):
    yield 'atl_dark', room.turned(a, (u, h, 0.0), 'h', [(0.035, 0.0), (0.028, 0.05)], 14)
    yield 'atl_pale', room.turned(a, (u, h, 0.0), 'h', [(0.018, 0.05), (0.052, 0.09), (0.052, 0.12), (0.018, 0.16)], 16)


def sense(room, a, u, h):
    yield 'atl_steel', room.turned(a, (u, h, 0.0), 'h', [(0.012, 0.0), (0.012, 0.07)], 10)
    yield 'atl_pale', room.turned(a, (u, h+0.115, 0.0), 'u', [(0.055, -0.02), (0.055, 0.02)], 14)
    yield 'atl_red', room.turned(a, (u, h+0.115, 0.0), 'u', [(0.024, -0.032), (0.024, -0.018)], 14)


def weight(room, a, u, h):
    yield 'atl_steel', room.hoop(a, (u, h+0.095, 0.0), 'u', 0.078, 0.010, 18, 5)
    yield 'atl_steel', room.rod([(u, h, a), (u, h+0.17, a)], 0.005, 6)
    yield 'atl_amber', room.turned(a, (u, h+0.042, 0.045), 'h', [(0.006, -0.018), (0.018, -0.010), (0.018, 0.010), (0.006, 0.018)], 12)


def thrust(room, a, u, h):
    yield 'atl_steel', room.turned(a, (u, h, 0.0), 'h', [(0.070, 0.0), (0.050, 0.045), (0.020, 0.085), (0.036, 0.115), (0.036, 0.165)], 14)


def printed(room, a, u, h):
    yield 'atl_steel', room.turned(a, (u, h+0.07, -0.045), 'a', [(0.060, -0.022), (0.060, -0.016)], 14)
    yield 'atl_amber', room.turned(a, (u, h+0.07, -0.045), 'a', [(0.045, -0.016), (0.045, 0.016)], 14)
    yield 'atl_steel', room.turned(a, (u, h+0.07, -0.045), 'a', [(0.060, 0.016), (0.060, 0.022)], 14)
    yield 'atl_amber', room.slab(a, (u, h+0.030, 0.045), (0.055, 0.05, 0.055))


def lattice(room, a, u, h):
    ends = (-0.055, 0.0, 0.055)
    for x in ends:
        for y in ends:
            yield 'atl_brass', pd.rod(room.beside(a, u+x, h+0.01, y), room.beside(a, u+x, h+0.15, y), 0.005, 4)
            yield 'atl_brass', pd.rod(room.beside(a, u-0.07, h+0.08+x, y), room.beside(a, u+0.07, h+0.08+x, y), 0.005, 4)


THINGS = {'SHIELD': shield, 'BODY': body, 'HEAT': heat, 'LEAK': leak, 'PLENTY': plenty, 'MIND': mind, 'LIGHT': light, 'SENSE': sense, 'WEIGHT': weight, 'THRUST': thrust,
          'PRINT': printed, 'LATTICE': lattice}


def things(room, q):
    top, r, u = q['table_height_m'], q['socket_radius_m'], sum(q['table_u_m'])/2+0.02
    pitch = 2*(q['table_reach_m']-0.22)/(len(q['things'])-1)
    solids = {}
    for k, name in enumerate(q['things']):
        a = q['table_reach_m']-0.22-pitch*k
        solids.setdefault('atl_dark', []).append(room.turned(a, (u, 0.0, 0.0), 'h', [(r+0.012, top-0.002), (r+0.012, top+0.010), (r, top+0.014)], 16))
        solids.setdefault('atl_brass', []).append(room.hoop(a, (u, top+0.012, 0.0), 'h', r+0.010, 0.006, 16, 3))
        for material, solid in THINGS[name](room, a, u, top+0.014):
            solids.setdefault(material, []).append(solid)
        room.text(name, 'placard', name, q['table_u_m'][0]-0.0135, top-0.045, a, q['name_height_m'])
    for material, made in solids.items():
        room.add('Things', material, material, *made)


def wall_map(room, q):
    (low, high), reach = q['map_height_m'], q['map_reach_m']
    wall = q['bay']['forward_u_m']
    room.add('Ring_Map', 'panel', 'atl_dark', room.slab(0.0, (wall-0.075, (low+high)/2, 0.0), (0.03, high-low, 2*reach)))
    bars = [((low+high)/2, high-low+0.06, side*(reach+0.015), 0.03) for side in (-1, 1)]
    room.add('Map_Frame', 'frame', 'atl_brass', *[room.slab(0.0, (wall-0.078, h, across), (0.042, tall, wide)) for h, tall, across, wide in bars],
             *[room.slab(0.0, (wall-0.078, h, 0.0), (0.042, 0.03, 2*reach)) for h in (low-0.015, high+0.015)])
    room.add('Map_Frame', 'posts', 'frame_structural', *[room.slab(0.0, (wall-0.04, h, across), (0.04, 0.06, 0.06)) for h in (low+0.12, high-0.12) for across in (-reach*0.8, 0.0, reach*0.8)])


def furnished(s):
    q = pd.params(s, PACK)
    room = ring_rooms.Room(s, ASM, q['bay'], *q['along_m'], 'Atlas: a table with one thing to pick up for every rule of the universe, held on the tracks in floor and forward wall')
    for part in (table, things, wall_map):
        part(room, q)
    return room


@pd.builder(ASM)
def atlas(s):
    return furnished(s).elements


pd.CHECKS[ASM] = lambda s, elements: ring_rooms.failures(s, furnished(s), pd.params(s, PACK))
