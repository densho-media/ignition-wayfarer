"""Detail pack ring_a_mushroom_bay (docs/MODULES.md): RA.MUSH, the mushroom bay of ring A at 285 degrees.

Seen from the corridor the parts stand from left to right in the order the leaves take: bin, steam drum, dark shelf where white threads run through
the bags, and the shelf where the mushrooms break out. Owned with data/detail/ring_a_mushroom_bay.toml.
"""
import math
import random

import production_detail as pd
import ring_rooms
from machine_racks import frame, name_plate

PACK, ASM = 'ring_a_mushroom_bay', 'RA.MUSH'


def leaf(rng, room, u, h, a, size):
    turn, lift = rng.uniform(0, math.tau), rng.uniform(-0.35, 0.35)
    ahead, aside = (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))
    corners = [(0.0, 0.0), (0.5, 0.33), (1.0, 0.0), (0.5, -0.33)]
    flat = [room.point(u+size*(ahead[0]*x+aside[0]*y), h+size*lift*x, a+size*(ahead[1]*x+aside[1]*y)) for x, y in corners]
    return flat+[room.point(u+size*ahead[0]*0.5, h+size*(lift*0.5+0.10), a+size*ahead[1]*0.5)], [(3, 2, 1, 0), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]


def leaf_bin(room, q):
    a, rng = q['bin_at_m'], random.Random(2851)
    half, low, high = 0.46, 0.16, 1.28
    room.add('Leaf_Bin', 'walls', 'panel_service', room.block((1.10, 1.14), (low, high), (a-half, a+half)), room.block((0.32, 1.14), (low-0.04, low), (a-half, a+half)),
             *[room.block((0.32, 1.10), (low, high), (a+side*half-0.015, a+side*half+0.015)) for side in (-1, 1)])
    room.add('Leaf_Bin', 'bars', 'rm_steel', *[room.rod([(0.33, h, a-half), (0.33, h, a+half)], 0.012, 6) for h in (0.36, 0.60, 0.84, 1.08, 1.26)])
    room.add('Leaf_Bin', 'heap', 'rm_leaf_dead', room.block((0.42, 1.09), (low, 1.10), (a-half+0.02, a+half-0.02)))
    leaves = {'rm_leaf_green': [], 'rm_leaf_dead': []}
    for k in range(120):
        front = k < 80
        u, h = (rng.uniform(0.375, 0.41), rng.uniform(low+0.04, 1.08)) if front else (rng.uniform(0.48, 1.0), rng.uniform(1.10, 1.15))
        at = a+rng.uniform(-half+0.16, half-0.16)
        size = rng.uniform(0.10, 0.15)
        if front:
            solid = room.slab(at, (u-0.01, h, 0.0), (0.008, size*0.55, size), 0.0, rng.uniform(-20, 20))
        else:
            solid = leaf(rng, room, u, h, at, size)
        leaves['rm_leaf_green' if k % 5 < 2 else 'rm_leaf_dead'].append(solid)
    for material, solids in leaves.items():
        room.add('Leaf_Bin', f'leaves_{material[8:]}', material, *solids)
    name_plate(room, q, a, 'DEAD LEAVES')


def steam_drum(room, q):
    a = q['drum_at_m']
    room.add('Steam_Drum', 'drum', 'rm_steel', room.turned(a, (0.0, 1.12, 0.0), 'u', [(0.30, 0.38), (0.43, 0.46), (0.43, 1.06), (0.30, 1.16)], 28))
    room.add('Steam_Drum', 'door', 'rm_shell', room.turned(a, (0.0, 1.12, 0.0), 'u', [(0.30, 0.33), (0.36, 0.36), (0.36, 0.40)], 28),
             *[room.block((0.52, 0.60), (0.11, 0.80), (a+d-0.05, a+d+0.05)) for d in (-0.28, 0.28)], *[room.block((0.92, 1.00), (0.11, 0.80), (a+d-0.05, a+d+0.05)) for d in (-0.28, 0.28)])
    room.add('Steam_Drum', 'wheel', 'safety_orange', room.hoop(a, (0.28, 1.12, 0.0), 'u', 0.15, 0.014, 20, 5), *[room.rod([(0.28, 1.12-0.15*math.cos(t), a-0.15*math.sin(t)), (0.28, 1.12+0.15*math.cos(t), a+0.15*math.sin(t))], 0.010, 5) for t in (0.3, 0.3+math.pi/2)],
             room.turned(a, (0.0, 1.12, 0.0), 'u', [(0.03, 0.26), (0.03, 0.34)], 10))
    room.add('Steam_Drum', 'steam', 'rm_steam', room.rod([(0.75, 1.52, a), (0.75, 1.95, a), (1.10, 1.95, a), (1.10, 1.95, a+0.40)], 0.035, 8))
    name_plate(room, q, a, 'STEAM')


def bags(room, places, radius, height):
    return [room.turned(a, (u, h, 0.0), 'h', [(radius*0.86, 0.0), (radius, height-0.07), (radius*0.32, height+0.02)], 8) for u, h, a in places]


def shelf(room, name, a, half, floors):
    room.add(name, 'boards', 'rm_shelf', *[room.block((0.23, 1.20), (h-0.025, h), (a-half, a+half)) for h in floors])
    room.add(name, 'straps', 'rm_strap', *[room.rod([(0.235, h+0.20, a-half), (0.235, h+0.20, a+half)], 0.009, 4) for h in floors])


def dark_shelf(room, q):
    a, half, floors = q['threads_at_m'], q['shelf_half_m'], q['shelf_h_m']
    shelf(room, 'Thread_Shelf', a, half, floors)
    places = [(u, h, a-half+0.16+k*(2*half-0.32)/4) for h in floors for u in (0.40, 0.76) for k in range(5)]
    room.add('Thread_Shelf', 'bags', 'rm_threads', *bags(room, places, 0.115, 0.36))
    name_plate(room, q, a, 'WHITE THREADS')


def cluster(rng, room, u, h, a):
    """Oyster mushrooms leave the side of a bag toward the corridor, one cap above the other."""
    caps, stems = [], []
    for k in range(4):
        size, side, up = rng.uniform(0.065, 0.095), rng.uniform(-0.07, 0.07), 0.062*k-0.10
        out = u-rng.uniform(0.045, 0.075)
        caps.append(room.turned(a+side, (out, h+up, 0.0), 'h', [(0.012, -0.018), (size, 0.0), (size*0.80, 0.014)], 8))
        stems.append(room.rod([(u+0.01, h+up-0.04, a+side*0.4), (out, h+up-0.012, a+side)], 0.013, 3))
    return caps, stems


def fruit_shelf(room, q):
    a, half, floors, rng = q['fruit_at_m'], q['shelf_half_m'], q['shelf_h_m'], random.Random(2852)
    shelf(room, 'Mushroom_Shelf', a, half, floors)
    front = [(0.46, h, a-half+0.16+k*(2*half-0.32)/4) for h in floors for k in range(5)]
    room.add('Mushroom_Shelf', 'bags', 'rm_spent', *bags(room, front+[(u+0.35, h, at) for u, h, at in front], 0.115, 0.36))
    grown = [cluster(rng, room, u-0.10, h+0.19, at) for u, h, at in front]
    room.add('Mushrooms', 'caps', 'rm_cap', *[cap for caps, _ in grown for cap in caps])
    room.add('Mushrooms', 'stems', 'rm_threads', *[stem for _, stems in grown for stem in stems])
    room.add('Mushroom_Shelf', 'mist', 'rm_steam', room.rod([(1.10, 1.95, q['drum_at_m']+0.40), (1.12, 2.13, q['drum_at_m']+0.40)], 0.020, 6),
             room.rod([(1.12, 2.13, q['drum_at_m']+0.40), (1.12, 2.13, a), (1.12, 2.13, a-half+0.05)], 0.020, 6))
    name_plate(room, q, a, 'MUSHROOMS')


def furnished(s):
    q = pd.params(s, PACK)
    room = ring_rooms.Room(s, ASM, q['bay'], *q['along_m'], 'mushroom bay of ring A: dead leaves become food behind a clear front')
    for part in (frame, leaf_bin, steam_drum, dark_shelf, fruit_shelf):
        part(room, q)
    return room


@pd.builder(ASM)
def mushroom_bay(s):
    return furnished(s).elements


pd.CHECKS[ASM] = lambda s, elements: ring_rooms.failures(s, furnished(s), pd.params(s, PACK))
