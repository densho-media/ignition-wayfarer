"""Detail pack ring_b_survival (docs/MODULES.md): the bays that keep ring B alive, each by the builder and the screen of its twin in ring A.

Only ring B's places, its lettering, the side its falling water lands on and the box of spare parts are its own. Owned with data/detail/ring_b_survival.toml.
"""
import math

import pack_ring_a_pantry as pantry
import production_detail as pd
import ring_rooms
from ring_twins import Twin, elements, params as twin_params, with_own_parameters

PACK = 'ring_b_survival'
TWINS = {t.assembly: t for t in (
    Twin('RB.EXIT.STORES', 'RA.EXIT.STORES', 'ring_a_exit', 'stores'),
    Twin('RB.EXIT.POST', 'RA.EXIT.POST', 'ring_a_exit', 'post'),
    Twin('RB.EXIT.STANDS', 'RA.EXIT.STANDS', 'ring_a_exit', 'exit'),
    Twin('RB.SAFE.A', 'RA.SAFE.A', 'ring_a_safety', 'a'),
    Twin('RB.SAFE.B', 'RA.SAFE.B', 'ring_a_safety', 'b'),
    Twin('RB.HEAT', 'RA.HEAT', 'ring_a_heat_bay'),
    Twin('RB.AIR', 'RA.AIR', 'ring_a_air_bay'),
    Twin('RB.CULT', 'RA.CULT', 'ring_a_culture_bay'),
    Twin('RB.LEAF', 'RA.LEAF', 'ring_a_leaf_farm'),
    Twin('RB.WATER', 'RA.WATER', 'ring_a_water'),
    Twin('RB.POWER', 'RA.POWER', 'ring_a_power_bay'),
    Twin('RB.PANTRY.A', 'RA.PANTRY.A', 'ring_a_pantry', 'first'),
    Twin('RB.PANTRY.B', 'RA.PANTRY.B', 'ring_a_pantry', 'second'),
    Twin('RB.BAL', 'RA.BAL', 'ring_a_balance'),
    Twin('RB.WSH', 'RA.WSH', 'ra_wash'),
)}
SPARES = 'RB.PANTRY.B'
FOOD_IN_THE_OPEN_BOX = tuple(f'Open_Box_{food}' for food in ('meal', 'grain', 'fruit'))


def own(s, assembly):
    return pd.params(s, PACK)['rooms'][assembly]


def words(s, assembly):
    return pd.params(s, PACK)['words'].get(assembly, {})


def params(s, assembly):
    return twin_params(s, TWINS[assembly], own(s, assembly))


def built(s, assembly):
    return elements(s, TWINS[assembly], own(s, assembly), words(s, assembly))


def fan_wheel(room, a, u, h):
    blades = [room.slab(a, (u, h+0.075*math.cos(t), 0.075*math.sin(t)), (0.012, 0.05, 0.05), 0.0) for t in (math.tau*k/8 for k in range(8))]
    return [room.turned(a, (u, h, 0.0), 'u', [(0.035, -0.03), (0.035, 0.03)], 16), room.hoop(a, (u, h, 0.0), 'u', 0.115, 0.010, 24, 6), *blades]


def spare_parts(s):
    """The open box of the second room: a fan wheel, two membrane rolls and a row of circuit cards, each in its own cut-out."""
    q = params(s, SPARES)
    room = ring_rooms.Room(s, SPARES, q['bay'], *q['along_m'], 'spares of ring B: what the machines of both rings are mended with, each part in its own cut-out')
    boxes = pantry.Boxes(room, q['rack'] | q)
    u, h, a = boxes.limits(*q['open_box'], q['rack']['pulled_m'])
    bed, wide = h[0]+pantry.WALL_M, a[1]-a[0]
    at = lambda share: a[0]+wide*share
    room.add('Open_Box', 'bed', 'gasket', room.block((u[0]+0.05, u[0]+0.55), (bed, bed+0.09), (a[0]+0.03, a[1]-0.03)))
    room.add('Open_Box', 'fan_wheel', 'ra5_blade', *fan_wheel(room, at(0.24), u[0]+0.12, bed+0.215))
    room.add('Open_Box', 'membrane_rolls', 'wtr_roll', *[room.turned(at(share), (u[0]+0.30, bed+0.15, 0.0), 'u', [(0.055, -0.19), (0.055, 0.19)], 18) for share in (0.53, 0.70)])
    room.add('Open_Box', 'circuit_cards', 'ra7_pack', *[room.slab(at(0.87), (u[0]+0.12+0.055*k, bed+0.19, 0.0), (0.006, 0.20, 0.11)) for k in range(5)])
    return room


def pantry_and_spares(s):
    colours = pd.params(s, PACK)['spares_colours']
    boxes = [dict(e, material=colours.get(e['material'], e['material'])) for e in built(s, SPARES) if not e['name'].endswith(FOOD_IN_THE_OPEN_BOX)]
    return boxes+spare_parts(s).elements


def screen(s, assembly, made):
    twin = TWINS[assembly]
    wrong = pd.CHECKS[twin.model](with_own_parameters(s, twin, own(s, assembly)), made)
    return wrong+spare_parts(s).failures if assembly == SPARES else wrong


for _assembly in TWINS:
    pd.builder(_assembly)(pantry_and_spares if _assembly == SPARES else lambda s, assembly=_assembly: built(s, assembly))
    pd.CHECKS[_assembly] = lambda s, made, assembly=_assembly: screen(s, assembly, made)
