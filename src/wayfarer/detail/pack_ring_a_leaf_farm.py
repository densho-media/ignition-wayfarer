"""Detail pack ring_a_leaf_farm (docs/MODULES.md): RA.LEAF, the leaf and fruit farm of ring A in the bay at 255 degrees.

Salad on the left, dwarf tomatoes on the right, as a visitor sees them from the corridor. Owned with data/detail/ring_a_leaf_farm.toml.
"""
import math

import farm_racks
import production_detail as pd
import ring_rooms

PACK, ASM = 'ring_a_leaf_farm', 'RA.LEAF'
LOOK = dict(tray='rl_tray', lid='rl_lid', lamp='rl_lamp', water='rl_water')


@farm_racks.grown(2, 3)
def lettuce(rng, root, rack):
    size, turn = rng.uniform(0.19, 0.23), rng.uniform(0, math.tau)
    leaves = [farm_racks.blade(rack, root, turn+math.tau*k/6, size, size*0.85, 0.50) for k in range(6)]
    heart = [farm_racks.blade(rack, root, turn+0.6+math.tau*k/2, size*0.75, size*0.55, 0.88) for k in range(1)]
    return {'rl_leaf_red' if rng.random() < 0.2 else 'rl_leaf': leaves, 'rl_heart': heart}


@farm_racks.grown(2, 2)
def tomato(rng, root, rack):
    u, h, a = root
    turn = rng.uniform(0, math.tau)
    leaves = [farm_racks.blade(rack, (u, h+0.05*(k//2), a), turn+k*2.4, 0.24-0.014*k, 0.13, 0.72) for k in range(7)]
    fruit = [farm_racks.ball(rack, (u+0.085*math.cos(turn+k*2.1), h+0.08+0.045*k, a+0.085*math.sin(turn+k*2.1)), 0.021) for k in range(3)]
    return {'rl_vine': leaves, 'rl_fruit' if rng.random() < 0.75 else 'rl_unripe': fruit}


def furnished(s):
    q = pd.params(s, PACK)
    room = ring_rooms.Room(s, ASM, q['bay'], *q['along_m'], 'leaf and fruit farm of ring A: five tiers of trays under lamps that can be dimmed')
    rack = farm_racks.Rack(room, q, LOOK)
    rack.build()
    half = q['sections']//2
    salad, fruit = ([p for p in rack.places() if (p[1] >= half) == left] for left in (True, False))
    rack.plant('Salad', 'salad', salad, lettuce, 2551)
    rack.plant('Tomatoes', 'tomatoes', fruit, tomato, 2552)
    farm_racks.control_board(room, q['board'], 'LEAF AND FRUIT')
    room.failures += farm_racks.furnished_failures(rack, [('Salad', salad, q['leaf_m2']), ('Tomatoes', fruit, q['fruit_m2'])])
    return room


@pd.builder(ASM)
def leaf_farm(s):
    return furnished(s).elements


pd.CHECKS[ASM] = lambda s, elements: ring_rooms.failures(s, furnished(s), pd.params(s, PACK))
