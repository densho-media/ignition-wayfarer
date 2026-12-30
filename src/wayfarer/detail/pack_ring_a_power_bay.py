"""Detail pack ring_a_power_bay (docs/MODULES.md): RA.POWER, the two power lines of ring A in the bay at 105 degrees.

Seen from the corridor line A stands on the left and line B on the right, each the mirror of the other: feed, breakers, bars. Between two fire walls the
tie joins them, over the survival pack. Line A is amber, line B blue. Each part is its own object, so that a machine panel can point at it or take it
apart. Owned with data/detail/ring_a_power_bay.toml.
"""
import machine_bays as bays
import production_detail as pd
import ring_rooms
import ring_services

PACK, ASM = 'ring_a_power_bay', 'RA.POWER'
LINE_INK = {'A': 'ra7_line_a', 'B': 'ra7_line_b'}
AWAY = {'A': 1.0, 'B': -1.0}
BARS_U_M = (0.76, 0.88, 1.00)
BARS_H_M = 2.26
FACE_U_M = 0.42


def feed(room, q, line):
    a, ink = q['feed_at_m'][line], LINE_INK[line]
    room.add(f'Feed_{line}', 'tank', 'ra7_shell', room.block((0.50, 1.10), (0.16, 1.46), (a-0.40, a+0.40)), bevel=0.015)
    room.add(f'Feed_{line}', 'fins', 'ra7_shell', *[room.slab(a, (0.43, 0.80, -0.36+0.06*k), (0.14, 1.04, 0.010)) for k in range(13)])
    room.add(f'Feed_{line}', 'band', ink, room.block((0.492, 1.108), (1.36, 1.42), (a-0.408, a+0.408)))
    for k, u in enumerate(BARS_U_M):
        side = -0.24+0.24*k
        room.add(f'Feed_{line}', f'bushing_{k}', 'ra7_insulator', room.turned(a, (u, 0.0, side), 'h', [(0.030, 1.45)]+[(0.066 if j % 2 else 0.040, 1.47+0.055*j) for j in range(6)]+[(0.025, 1.83)], 10))
        room.add(f'Feed_{line}', f'lead_{k}', 'ra7_copper', room.rod([(u, 1.82, a+side), (u, BARS_H_M, a+side)], 0.018, 6))
    room.add(f'Feed_{line}', 'cable', ink, room.rod([(0.62, 2.37, a+0.46*AWAY[line]), (0.62, 0.42, a+0.46*AWAY[line]), (0.62, 0.42, a+0.38*AWAY[line])], 0.045, 10))
    bays.name_plate(room, a, f'LINE {line}', q['name_height_m'])


def bars(room, q, line):
    from_a, to_a = q['feed_at_m'][line], q['tie_at_m']+0.20*AWAY[line]
    ends = tuple(sorted((from_a+0.24*AWAY[line], to_a)))
    room.add(f'Bars_{line}', 'copper', 'ra7_copper', *[room.block((u-0.006, u+0.006), (BARS_H_M-0.045, BARS_H_M+0.045), ends) for u in BARS_U_M])
    room.add(f'Bars_{line}', 'sleeves', LINE_INK[line], *[room.block((u-0.013, u+0.013), (BARS_H_M-0.052, BARS_H_M+0.052), (a-0.10, a+0.10))
                                                       for u in BARS_U_M for a in (from_a-0.50*AWAY[line], q['breakers_at_m'][line]-0.30*AWAY[line])])


def breakers(room, q, line):
    middle, ink = q['breakers_at_m'][line], LINE_INK[line]
    loads = [e['id'] for e in ring_services.EQUIPMENT if e['bus'] == line]
    room.add(f'Breakers_{line}', 'cabinet', 'ra7_shell', room.block((0.46, 1.12), (0.16, 1.92), (middle-0.60, middle+0.60)), bevel=0.012)
    room.add(f'Breakers_{line}', 'risers', 'ra7_copper', *[room.rod([(u, 1.90, middle), (u, BARS_H_M, middle)], 0.016, 6) for u in BARS_U_M])
    room.add(f'Breakers_{line}', 'band', ink, room.block((0.45, 1.128), (1.86, 1.90), (middle-0.608, middle+0.608)))
    drawers, windows, slots, levers = [], [], [], []
    for k, load in enumerate(loads):
        a, h = middle+(0.29 if k % 2 == 0 else -0.29), 1.56-0.54*(k//2)
        drawers.append(room.slab(a, (0.44, h, 0.0), (0.045, 0.47, 0.53)))
        slots.append(room.slab(a, (0.415, h-0.06, -0.14), (0.008, 0.26, 0.05)))
        windows.append(room.slab(a, (0.415, h-0.06, 0.12), (0.008, 0.10, 0.14)))
        levers += [room.rod([(0.42, h-0.06, a-0.14), (0.34, h+0.05, a-0.14)], 0.013, 5), room.slab(a, (0.335, h+0.06, -0.14), (0.034, 0.055, 0.13))]
        room.text(f'breaker_{load}', 'gasket', q['breaker_names'][load], 0.413, h+0.17, a, q['breaker_name_height_m'])
    room.add(f'Breakers_{line}', 'drawers', 'ra7_drawer', *drawers)
    room.add(f'Breakers_{line}', 'slots', 'ra7_dark', *slots)
    room.add(f'Breakers_{line}', 'windows', ink, *windows)
    room.add(f'Breaker_Levers_{line}', 'grips', 'safety_orange', *levers)
    bays.name_plate(room, middle, f'BREAKERS {line}', q['name_height_m'])


def tie(room, q):
    a = q['tie_at_m']
    room.add('Tie', 'board', 'ra7_shell', room.slab(a, (0.72, 1.30, 0.0), (0.06, 0.72, 0.80)))
    for line, way in AWAY.items():
        room.add('Tie', f'contacts_{line}', LINE_INK[line], *[room.slab(a, (0.655, h, 0.24*way), (0.07, 0.07, 0.10)) for h in (1.10, 1.30, 1.50)])
        room.add('Tie', f'leads_{line}', 'ra7_copper', *[room.rod([(0.655, h, a+0.28*way), (0.655, h, a+(0.34+0.03*k)*way), (u, BARS_H_M-0.04, a+(0.34+0.03*k)*way)], 0.012, 6)
                                                         for k, (h, u) in enumerate(zip((1.10, 1.30, 1.50), BARS_U_M))])
    room.add('Tie_Knife', 'blades', 'ra7_copper', *[room.rod([(0.60, h, a+0.24), (0.34, h, a+0.08)], 0.016, 6) for h in (1.10, 1.30, 1.50)])
    room.add('Tie_Knife', 'grip', 'safety_orange', room.rod([(0.34, 1.04, a+0.08), (0.34, 1.56, a+0.08)], 0.020, 8))
    room.add('Fire_Walls', 'plates', 'ra7_wall', *[room.slab(a, (0.76, 1.13, 0.56*way), (0.80, 1.90, 0.035)) for way in AWAY.values()], bevel=0.004)
    bays.name_plate(room, a, 'TIE', q['name_height_m'])


def survival_pack(room, q):
    a = q['tie_at_m']
    cells = [(h, side) for h in (0.31, 0.61) for side in (-0.24, 0.24)]
    room.add('Survival_Pack', 'cells', 'ra7_pack', *[room.slab(a, (0.72, h, side), (0.56, 0.26, 0.42)) for h, side in cells])
    room.add('Survival_Pack', 'grips', 'housing', *[room.rod([(0.44, h, a+side-0.10), (0.41, h, a+side-0.10), (0.41, h, a+side+0.10), (0.44, h, a+side+0.10)], 0.010, 5) for h, side in cells])
    room.add('Lettering_Plates', 'survival_pack', 'placard', room.slab(a, (0.425, 0.83, 0.0), (0.012, 0.11, 0.76)))
    room.text('survival_pack', 'gasket', 'SURVIVAL PACK', 0.418, 0.83, a, 0.055)


def furnished(s):
    q = pd.params(s, PACK)
    room = ring_rooms.Room(s, ASM, q['bay'], *q['along_m'], 'power lines of ring A: every breaker in view, held on the tracks in floor and forward wall')
    bays.frame(room, q['frame_at_m'])
    for line in AWAY:
        for part in (feed, bars, breakers):
            part(room, q, line)
    tie(room, q)
    survival_pack(room, q)
    return room


@pd.builder(ASM)
def power_lines(s):
    return furnished(s).elements


pd.CHECKS[ASM] = lambda s, elements: ring_rooms.failures(s, furnished(s), pd.params(s, PACK))
