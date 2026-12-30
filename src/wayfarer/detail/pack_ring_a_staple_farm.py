"""Detail pack ring_a_staple_farm (docs/MODULES.md): RA.STAPLE, the staple farm of ring A in the bay at 270 degrees.

Potatoes on four tiers, wheat on one, one tray cut open to show the tubers, and the scale the harvest is weighed on.
Owned with data/detail/ring_a_staple_farm.toml.
"""
import math

import farm_racks
import production_detail as pd
import ring_rooms

PACK, ASM = 'ring_a_staple_farm', 'RA.STAPLE'
LOOK = dict(tray='staple_tray', lid='staple_lid', lamp='staple_lamp', water='staple_water')


@farm_racks.grown(2, 2)
def potato(rng, root, rack):
    turn = rng.uniform(0, math.tau)
    leaves = [farm_racks.blade(rack, root, turn+k*2.4, 0.34-0.018*k, 0.19, 0.45+0.08*k) for k in range(6)]
    flower = [farm_racks.ball(rack, (root[0], root[1]+0.24, root[2]), 0.016)] if rng.random() < 0.3 else []
    return {'staple_leaf': leaves} | ({'staple_flower': flower} if flower else {})


@farm_racks.grown(2, 7)
def wheat(rng, root, rack):
    u, h, a = root
    stalks, ears = [], []
    for k in range(2):
        lean = rng.uniform(-0.02, 0.02)
        at = (u+rng.uniform(-0.05, 0.05), h, a+rng.uniform(-0.03, 0.03))
        stalks.append(farm_racks.blade(rack, at, rng.uniform(0, math.tau), 0.23, 0.030, 0.97))
        ears.append(rack.room.rod([(at[0]+lean, h+0.17, at[2]), (at[0]+lean*1.5, h+0.265, at[2])], 0.011, 3))
    return {'staple_stalk': stalks, 'staple_ear': ears}


def tubers(room, rack, q):
    """One tray shows what grows under its lid: a low front behind two bars."""
    tier, section = q['window']
    h, a = rack.floors[tier], rack.span(section)
    lumps = []
    for k in range(9):
        at = a[0]+(a[1]-a[0])*(k+0.5)/9
        lumps.append(room.turned(at, (rack.front-0.030, h+0.040+0.012*(k % 2), 0.0), 'a', [(0.012, -0.045), (0.028, -0.02), (0.027, 0.02), (0.010, 0.045)], 7))
    room.add('Tubers', 'tubers', 'staple_potato', *lumps)
    room.add('Tubers', 'bars', 'staple_steel', *[room.rod([(rack.front-0.068, at, a[0]), (rack.front-0.068, at, a[1])], 0.004, 4) for at in (h+0.012, h+0.085)])


def scale(room, rack, q):
    a, u, h = q['a_m'], q['u_m'], q['h_m']
    room.add('Scale', 'plate', 'housing', room.slab(a, (u, h, 0.0), (0.30, 0.035, 0.46)), room.slab(a, (u+0.13, h-0.09, 0.0), (0.04, 0.15, 0.10)), bevel=0.006)
    room.add('Scale', 'pan', 'staple_steel', room.slab(a, (u, h+0.026, 0.0), (0.26, 0.012, 0.42)))
    rim = [room.slab(a, (u+x, h+0.095, y), size) for x, y, size in ((-0.115, 0.0, (0.008, 0.13, 0.38)), (0.115, 0.0, (0.008, 0.13, 0.38)), (0.0, -0.19, (0.23, 0.13, 0.008)), (0.0, 0.19, (0.23, 0.13, 0.008)))]
    room.add('Scale', 'basket', 'staple_basket', *rim)
    room.add('Scale', 'harvest', 'staple_potato', *[room.turned(a, (u-0.06+0.06*(k % 3), h+0.075+0.05*(k // 6), -0.13+0.065*(k % 5)), 'a', [(0.012, -0.04), (0.032, -0.015), (0.030, 0.02), (0.010, 0.042)], 7) for k in range(12)])
    room.add('Scale', 'strap', 'safety_orange', room.slab(a, (u, h+0.165, 0.0), (0.25, 0.006, 0.05)))
    room.add('Scale', 'arm', 'frame_structural', room.slab(a, (rack.front-0.012, h-0.13, 0.0), (0.024, 0.07, 1.10)))


def furnished(s):
    q = pd.params(s, PACK)
    room = ring_rooms.Room(s, ASM, q['bay'], *q['along_m'], 'staple farm of ring A: potatoes and wheat under lamps, and the scale for the harvest')
    rack = farm_racks.Rack(room, q, LOOK)
    rack.build()
    potatoes, grain = ([p for p in rack.places() if (p[0] == q['wheat_tier']) == is_wheat] for is_wheat in (False, True))
    rack.plant('Potatoes', 'potatoes', potatoes, potato, 2701)
    rack.plant('Wheat', 'wheat', grain, wheat, 2702)
    tubers(room, rack, q)
    scale(room, rack, q['scale'])
    farm_racks.control_board(room, q['board'], 'POTATOES, WHEAT')
    room.failures += farm_racks.furnished_failures(rack, [('Potatoes', potatoes, q['potato_m2']), ('Wheat', grain, q['wheat_m2'])])
    return room


@pd.builder(ASM)
def staple_farm(s):
    return furnished(s).elements


pd.CHECKS[ASM] = lambda s, elements: ring_rooms.failures(s, furnished(s), pd.params(s, PACK))
