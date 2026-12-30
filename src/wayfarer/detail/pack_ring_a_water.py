"""Detail pack ring_a_water (docs/MODULES.md): RA.WATER, the water bay of ring A at 195 degrees.

Seen from the corridor the parts stand from left to right in the order the water takes: used-water tank, pump, membrane tubes, spare rolls, tester and
clean tank. Used water is brown, clean water blue. What the membranes hold back leaves on the left, towards the waste bay. Each part is its own
object, so that the machine panel can point at it. Owned with data/detail/ring_a_water.toml.
"""
import math

import production_detail as pd
import ring_rooms

PACK, ASM = 'ring_a_water', 'RA.WATER'
TUBE_U_M = (0.56, 0.90)
TUBE_HEIGHTS_M = (0.50, 0.84, 1.18)
OPEN_ROLL_H_M = 1.62
CLEAN_H_M, USED_H_M, BRINE_H_M = 2.24, 0.30, 2.30


def name_plate(room, q, a, title):
    key = title.replace(' ', '_')
    room.add('Lettering_Plates', key, 'placard', room.slab(a, (0.285, 2.03, 0.0), (0.012, 0.14, 0.055*len(title)+0.12)))
    room.text(key, 'gasket', title, 0.278, 2.03, a, q['name_height_m'])


def frame(room, q):
    first, last = q['frame_at_m'][0]-0.04, q['frame_at_m'][-1]+0.04
    beams = [room.block(u, h, (first, last)) for u, h in (((0.095, 0.155), (0.05, 0.13)), ((1.03, 1.09), (0.05, 0.13)), ((0.30, 0.35), (2.11, 2.17)), ((1.20, 1.25), (2.11, 2.17)))]
    for a in q['frame_at_m']:
        width = (a-0.025, a+0.025)
        beams += [room.block((0.30, 0.35), (0.13, 2.11), width), room.block((1.20, 1.25), (0.13, 2.11), width), room.block((0.155, 1.03), (0.06, 0.12), width),
                  room.block((1.09, 1.25), (0.06, 0.13), width), room.block((0.35, 1.20), (2.115, 2.165), width)]
        beams += [room.block((1.25, 1.36), (h-0.025, h+0.025), width) for h in (0.50, 1.90)]
    room.add('Frame', 'beams', 'frame_structural', *beams)
    room.add('Frame', 'lugs', 'safety_orange', *[lug for a in q['frame_at_m'] for lug in (
        room.fixing(0.125, 0.0, a), room.fixing(1.06, 0.0, a), room.fixing(1.39, 0.50, a, True), room.fixing(1.39, 1.90, a, True))])


def tank(room, q, family, a, title, liquid, level):
    r, (low, high), u = q['tank_radius_m'], q['tank_height_m'], 0.78
    room.add(family, 'shell', 'wtr_shell', room.turned(a, (u, 0.0, 0.0), 'h', [(0.24, low), (r, low+0.14), (r, high-0.14), (0.24, high)], 20))
    room.add(family, 'bands', 'wtr_steel', *[room.turned(a, (u, h, 0.0), 'h', [(r+0.012, -0.03), (r+0.012, 0.03)], 20) for h in (0.46, 1.58)],
             *[room.block((u+r-0.02, 1.20), (h-0.03, h+0.03), (a-0.16, a+0.16)) for h in (0.46, 1.58)])
    gauge_u = u-r-0.045
    room.add(family, 'gauge', 'wtr_glass', room.rod([(gauge_u, level, a), (gauge_u, 1.62, a)], 0.032, 10))
    room.add(family, 'level', liquid, room.rod([(gauge_u, 0.42, a), (gauge_u, level, a)], 0.032, 10))
    room.add(family, 'gauge_ends', 'wtr_dark', *[room.block((gauge_u-0.035, u-r+0.03), (h-0.03, h+0.03), (a-0.045, a+0.045)) for h in (0.40, 1.64)])
    name_plate(room, q, a, title)


def used_tank(room, q):
    tank(room, q, 'Used_Tank', q['used_tank_at_m'], 'USED WATER', 'wtr_used', 0.86)


def clean_tank(room, q):
    tank(room, q, 'Clean_Tank', q['clean_tank_at_m'], 'CLEAN WATER', 'wtr_water', 1.24)


def pump(room, q):
    a = q['pump_at_m']
    room.add('Pump', 'bench', 'panel_service', room.block((0.46, 1.10), (0.13, 0.52), (a-0.34, a+0.34)), bevel=0.01)
    room.add('Pump', 'motor', 'wtr_shell', room.turned(a, (0.74, 0.0, 0.0), 'h', [(0.15, 0.98), (0.19, 1.02), (0.19, 1.46), (0.12, 1.54)], 20))
    room.add('Pump', 'fins', 'wtr_steel', *[room.turned(a, (0.74, h, 0.0), 'h', [(0.215, -0.007), (0.215, 0.007)], 14) for h in (1.10, 1.18, 1.26, 1.34, 1.42)])
    room.add('Pump', 'housing', 'wtr_used', room.turned(a, (0.74, 0.0, 0.0), 'h', [(0.16, 0.52), (0.26, 0.60), (0.26, 0.80), (0.10, 0.94), (0.10, 0.98)], 22))
    room.add('Pump', 'gauge', 'wtr_steel', room.turned(a, (0.0, 1.70, 0.0), 'u', [(0.10, 0.40), (0.10, 0.46)], 20), room.rod([(0.46, 1.70, a), (0.74, 1.70, a), (0.74, 1.52, a)], 0.014, 6))
    room.add('Pump', 'gauge_face', 'placard', room.turned(a, (0.0, 1.70, 0.0), 'u', [(0.085, 0.392), (0.085, 0.401)], 20))
    room.add('Pump', 'gauge_hand', 'safety_orange', room.slab(a, (0.388, 1.725, 0.02), (0.006, 0.07, 0.012)))
    name_plate(room, q, a, 'PUMP')


def membranes(room, q):
    first, last = q['membranes_from_to_m']
    middle = (first+last)/2
    tubes = [(u, h) for u in TUBE_U_M for h in TUBE_HEIGHTS_M]
    long = (last-first)/2-0.08
    room.add('Membranes', 'tubes', 'wtr_shell', *[room.turned(middle, (u, h, 0.0), 'a', [(0.10, -long), (0.135, -long+0.03), (0.135, long-0.03), (0.10, long)], 12) for u, h in tubes])
    room.add('Membranes', 'caps', 'wtr_water', *[room.turned(middle, (u, h, side*(long-0.11)), 'a', [(0.15, -0.035), (0.15, 0.035)], 12) for u, h in tubes for side in (-1, 1)])
    room.add('Membranes', 'rack', 'frame_structural', *[room.block((0.42, 1.04), (h-0.18, h-0.14), (a-0.03, a+0.03)) for h in TUBE_HEIGHTS_M for a in (middle-0.4, middle+0.4)],
             *[room.block((u, u+0.04), (0.13, 1.40), (a-0.03, a+0.03)) for u in (0.39, 1.04) for a in (middle-0.4, middle+0.4)],
             room.block((0.39, 1.08), (1.40, 1.44), (first+0.10, last-0.10)))
    room.add('Membranes', 'manifolds', 'wtr_used', room.rod([(0.73, 0.36, last), (0.73, 1.36, last)], 0.036, 8), *[room.rod([(u, h, last-0.07), (u, h, last), (0.73, h, last)], 0.022, 6) for u, h in tubes])
    room.add('Membranes', 'clean_manifolds', 'wtr_water', room.rod([(0.73, 0.36, first), (0.73, 1.36, first)], 0.036, 8), *[room.rod([(u, h, first+0.07), (u, h, first), (0.73, h, first)], 0.022, 6) for u, h in tubes])
    opened_roll(room, middle)
    name_plate(room, q, middle, 'MEMBRANES')


def opened_roll(room, a):
    """One roll cut open on top of the rack: sheets wound round the pipe that collects the clean water, with slime on the outermost."""
    u, h = 0.66, OPEN_ROLL_H_M
    room.add('Opened_Roll', 'sheets', 'wtr_roll', *[room.turned(a, (u, h, 0.0), 'a', [(r, -0.44+step), (r, 0.44)], 22) for r, step in ((0.160, 0.0), (0.125, -0.07), (0.090, -0.14))])
    room.add('Opened_Roll', 'core', 'wtr_water', room.rod([(u, h, a-0.68), (u, h, a+0.50)], 0.034, 12))
    room.add('Opened_Roll', 'slime', 'wtr_slime', *[room.slab(a, (u-0.163*math.cos(t), h+0.163*math.sin(t), d), (0.016, 0.045, 0.06), tilt_deg=-math.degrees(t)) for t, d in (
        (0.1, 0.30), (0.5, 0.36), (-0.3, 0.38), (0.8, 0.22), (0.3, 0.16), (-0.1, 0.10), (0.6, 0.02))])
    room.add('Opened_Roll', 'cradle', 'wtr_steel', *[room.block((u-0.12, u+0.12), (1.44, 1.50), (a+d-0.03, a+d+0.03)) for d in (-0.34, 0.34)])


def spares(room, q):
    a = q['spares_at_m']
    places = [(h, side) for h in (0.46, 0.92, 1.38, 1.80) for side in (-0.19, 0.19)]
    room.add('Spares', 'shelves', 'frame_structural', *[room.block((0.40, 1.14), (h-0.18, h-0.15), (a-0.40, a+0.40)) for h, side in places if side > 0], *[room.block((0.40, 1.14), (0.13, 1.96), (a+d-0.012, a+d+0.012)) for d in (-0.40, 0.40)])
    room.add('Spares', 'rolls', 'wtr_roll', *[room.turned(a, (0.0, h, side), 'u', [(0.145, 0.42), (0.145, 1.10)], 16) for h, side in places])
    room.add('Spares', 'cores', 'wtr_water', *[room.turned(a, (0.0, h, side), 'u', [(0.034, 0.39), (0.034, 0.43)], 8) for h, side in places])
    room.add('Spares', 'windings', 'wtr_dark', *[room.hoop(a, (0.418, h, side), 'u', 0.09, 0.006, 14, 3) for h, side in places])
    room.add('Spares', 'straps', 'safety_orange', *[room.slab(a, (0.392, h, 0.0), (0.008, 0.035, 0.80)) for h in (0.46, 0.92, 1.38, 1.80)])
    name_plate(room, q, a, 'SPARES')


def tester(room, q):
    a = q['tester_at_m']
    room.add('Tester', 'cabinet', 'panel_service', room.block((0.46, 1.10), (0.13, 1.86), (a-0.23, a+0.23)), bevel=0.012)
    room.add('Tester', 'glass', 'wtr_glass', room.rod([(0.40, 1.10, a), (0.40, 1.62, a)], 0.045, 12))
    room.add('Tester', 'sample', 'wtr_water', room.rod([(0.40, 0.74, a), (0.40, 1.10, a)], 0.045, 12))
    room.add('Tester', 'ends', 'wtr_dark', *[room.block((0.35, 0.47), (h-0.03, h+0.03), (a-0.06, a+0.06)) for h in (0.72, 1.64)])
    room.add('Tester', 'lamps', 'wtr_water', room.slab(a, (0.452, 1.36, 0.14), (0.012, 0.07, 0.07)))
    room.add('Tester', 'alarm', 'safety_orange', room.slab(a, (0.452, 1.24, 0.14), (0.012, 0.07, 0.07)))
    name_plate(room, q, a, 'TESTER')


def flows(room, q):
    used, pumped, (first, last) = q['used_tank_at_m'], q['pump_at_m'], q['membranes_from_to_m']
    clean, tested = q['clean_tank_at_m'], q['tester_at_m']
    edge = q['along_m']
    arrow = lambda u, h, a, r: room.turned(a, (u, h, 0.0), 'a', [(r, 0.05), (0.004, -0.09)], 8)
    room.add('Flows', 'used', 'wtr_used', room.rod([(0.55, USED_H_M, used-0.30), (0.40, USED_H_M, used-0.36), (0.40, USED_H_M, pumped+0.40), (0.40, 0.70, pumped+0.36), (0.60, 0.70, pumped+0.18)], 0.034, 6),
             room.rod([(0.60, 0.70, pumped-0.18), (0.40, 0.70, pumped-0.36), (0.40, USED_H_M, pumped-0.40), (0.40, USED_H_M, last+0.04), (0.73, 0.40, last)], 0.034, 6), arrow(0.40, USED_H_M, last+0.24, 0.07))
    room.add('Flows', 'clean', 'wtr_water', room.rod([(0.73, 1.36, first), (0.73, CLEAN_H_M, first), (0.73, CLEAN_H_M, tested), (0.73, 1.84, tested)], 0.034, 6),
             room.rod([(0.60, 0.40, tested-0.22), (0.40, 0.30, tested-0.30), (0.40, 0.30, clean+0.40), (0.55, 0.30, clean+0.28)], 0.034, 6),
             room.rod([(0.78, 1.84, clean), (0.78, CLEAN_H_M, clean), (0.78, CLEAN_H_M, edge[0]+0.03)], 0.034, 6), arrow(0.73, CLEAN_H_M, (first+tested)/2, 0.07))
    room.add('Flows', 'brine', 'wtr_dark', room.rod([(0.95, 1.36, last-0.14), (0.95, BRINE_H_M, last-0.14), (0.95, BRINE_H_M, edge[1]-0.03)], 0.022, 8))


def furnished(s):
    q = pd.params(s, PACK)
    room = ring_rooms.Room(s, ASM, q['bay'], *q['along_m'], 'water bay of ring A: every part in the order of the water, held on the tracks in floor and forward wall')
    for part in (frame, used_tank, pump, membranes, spares, tester, clean_tank, flows):
        part(room, q)
    return room


@pd.builder(ASM)
def water_bay(s):
    return furnished(s).elements


pd.CHECKS[ASM] = lambda s, elements: ring_rooms.failures(s, furnished(s), pd.params(s, PACK))
