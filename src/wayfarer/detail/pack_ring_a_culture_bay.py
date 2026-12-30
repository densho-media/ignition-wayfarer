"""Detail pack ring_a_culture_bay (docs/MODULES.md): RA.CULT, the culture bay of ring A at 225 degrees.

Seen from the corridor, left to right: algae in lit glass tubes, yeast in a brewing tank, cell protein in a stirred tank, and the shelf of jars they
end up in. Owned with data/detail/ring_a_culture_bay.toml.
"""
import math

import production_detail as pd
import ring_rooms
from machine_racks import frame, name_plate

PACK, ASM = 'ring_a_culture_bay', 'RA.CULT'


def algae(room, q):
    a, half = q['algae_at_m'], 0.95
    lines = [0.34+0.155*k for k in range(11)]
    room.add('Algae', 'tubes', 'rc_algae', *[room.rod([(0.42, h, a-half+0.10), (0.42, h, a+half-0.10)], 0.045, 10) for h in lines])
    room.add('Algae', 'bends', 'rc_glass', *[room.rod([(0.42, h, a+side*(half-0.10)), (0.42, h+0.045, a+side*(half-0.03)), (0.42, h+0.110, a+side*(half-0.03)), (0.42, h+0.155, a+side*(half-0.10))], 0.045, 8)
                                          for k, h in enumerate(lines[:-1]) for side in (1 if k % 2 else -1,)])
    room.add('Algae', 'lamps', 'rc_lamp', *[room.block((0.56, 0.575), (h-0.045, h+0.045), (a-half+0.12, a+half-0.12)) for h in [0.42+0.31*k for k in range(5)]])
    room.add('Algae', 'back', 'rc_shell', room.block((0.58, 0.62), (0.26, 1.98), (a-half+0.04, a+half-0.04)), *[room.block((0.62, 1.20), (0.30, 0.36), (a+d-0.03, a+d+0.03)) for d in (-0.7, 0.7)])
    room.add('Algae', 'pump', 'rc_steel', room.turned(a-0.62, (0.80, 0.0, 0.0), 'h', [(0.16, 0.38), (0.20, 0.44), (0.20, 0.80), (0.10, 0.90)], 16))
    name_plate(room, q, a, 'ALGAE')


def tank(room, family, a, u, radius, low, high, metal, content, window):
    room.add(family, 'vessel', metal, room.turned(a, (u, 0.0, 0.0), 'h', [(radius*0.25, low), (radius, low+0.28), (radius, high-0.12), (radius*0.55, high)], 26))
    room.add(family, 'legs', 'rc_shell', *[room.rod([(u+radius*0.86*math.cos(t), 0.11, a+radius*0.86*math.sin(t)), (u+radius*0.86*math.cos(t), low+0.36, a+radius*0.86*math.sin(t))], 0.022, 6) for t in (0.8, 2.35, 3.93, 5.5)],
             *[room.turned(a, (u, h, 0.0), 'h', [(radius+0.012, -0.02), (radius+0.012, 0.02)], 26) for h in (low+0.32, high-0.16)])
    middle, wide = (low+high)/2+0.05, window
    room.add(family, 'sight_glass', content, room.block((u-radius-0.014, u-radius*0.80), (middle-0.34, middle+0.34), (a-wide, a+wide)))
    room.add(family, 'sight_frame', 'rc_shell', *[room.block((u-radius-0.024, u-radius*0.80), h, (a-wide-0.03, a+wide+0.03)) for h in ((middle-0.37, middle-0.34), (middle+0.34, middle+0.37))],
             *[room.block((u-radius-0.024, u-radius*0.80), (middle-0.34, middle+0.34), (a+side*(wide+0.015)-0.015, a+side*(wide+0.015)+0.015)) for side in (-1, 1)])


def yeast(room, q):
    a = q['yeast_at_m']
    tank(room, 'Yeast', a, 0.68, 0.40, 0.24, 1.72, 'rc_copper', 'rc_yeast', 0.13)
    room.add('Yeast', 'gas_pipe', 'rc_steel', room.rod([(0.68, 1.70, a), (0.68, 1.98, a), (1.12, 1.98, a), (1.12, 1.98, a+0.55)], 0.03, 8))
    name_plate(room, q, a, 'YEAST')


def cell_protein(room, q):
    a = q['protein_at_m']
    tank(room, 'Cell_Protein', a, 0.68, 0.40, 0.24, 1.50, 'rc_steel', 'rc_protein', 0.13)
    room.add('Cell_Protein', 'stirrer', 'rc_shell', room.turned(a, (0.68, 0.0, 0.0), 'h', [(0.10, 1.50), (0.13, 1.54), (0.13, 1.84), (0.07, 1.90)], 16))
    room.add('Cell_Protein', 'feed', 'rc_water', room.rod([(0.68, 1.36, a-0.38), (0.68, 1.44, a-0.50), (0.68, 2.02, a-0.50), (1.12, 2.02, a-0.50)], 0.022, 8))
    name_plate(room, q, a, 'CELL PROTEIN')


def jars(room, q):
    a, half = q['jars_at_m'], 0.98
    floors = (0.42, 0.90, 1.38)
    room.add('Jars', 'shelves', 'rc_shell', *[room.block((0.30, 0.86), (h-0.03, h), (a-half, a+half)) for h in floors], *[room.block((0.80, 0.86), (0.12, 1.86), (a+side*half-0.02, a+side*half+0.02)) for side in (-1, 1)],
             *[room.block((0.86, 1.20), (h-0.03, h), (a+side*half-0.02, a+side*half+0.02)) for h in (0.42, 1.38) for side in (-1, 1)])
    room.add('Jars', 'bar', 'safety_orange', *[room.rod([(0.29, h+0.16, a-half), (0.29, h+0.16, a+half)], 0.009, 5) for h in floors])
    for h, material in zip(floors[::-1], ('rc_algae_dry', 'rc_yeast_dry', 'rc_protein_dry')):
        places = [(u, a-half+0.12+k*0.29) for u in (0.42, 0.66) for k in range(7)]
        room.add('Jars', material[3:], material, *[room.turned(at, (u, h, 0.0), 'h', [(0.100, 0.004), (0.100, 0.26), (0.070, 0.29)], 10) for u, at in places])
        room.add('Jars', material[3:]+'_lids', 'rc_steel', *[room.turned(at, (u, h, 0.0), 'h', [(0.076, 0.29), (0.076, 0.33)], 10) for u, at in places])
    name_plate(room, q, a, 'JARS')


def furnished(s):
    q = pd.params(s, PACK)
    room = ring_rooms.Room(s, ASM, q['bay'], *q['along_m'], 'culture bay of ring A: algae, yeast and cell protein in glass and steel')
    for part in (frame, algae, yeast, cell_protein, jars):
        part(room, q)
    return room


@pd.builder(ASM)
def culture_bay(s):
    return furnished(s).elements


pd.CHECKS[ASM] = lambda s, elements: ring_rooms.failures(s, furnished(s), pd.params(s, PACK))
