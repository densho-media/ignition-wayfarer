"""Detail pack ring_a_air_bay (docs/MODULES.md): RA.AIR, ring A's air unit in the bay at 150 degrees.

Seen from the corridor the parts stand from left to right in the order the air takes. Air ducts are pale, CO2 ochre, water blue, oxygen green and the
hydrogen that goes back to the water maker red. Each part is its own object, so that a machine panel can point at it or take it apart.
Owned with data/detail/ring_a_air_bay.toml.
"""
import math

import production_detail as pd
import ring_rooms

PACK, ASM = 'ring_a_air_bay', 'RA.AIR'
DUCT_U_M, DUCT_H_M, DUCT_R_M = 0.92, 2.27, 0.085
FRONT_U_M = 0.30


def name_plate(room, q, a, title):
    room.add('Lettering_Plates', title.replace(' ', '_'), 'placard', room.slab(a, (0.285, 2.03, 0.0), (0.012, 0.14, 0.055*len(title)+0.12)))
    room.text(title.replace(' ', '_'), 'gasket', title, 0.278, 2.03, a, q['name_height_m'])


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


def fan(room, q):
    a, h, r = q['fan_at_m'], 1.12, 0.47
    room.add('Fan', 'housing', 'ra5_shell', room.turned(a, (0.0, h, 0.0), 'u', [(r, 0.44), (r, 0.86), (0.26, 1.10)], 28), room.block((0.50, 1.10), (0.13, 0.75), (a-0.22, a+0.22)))
    room.add('Fan', 'inlet', 'ra5_dark', room.turned(a, (0.0, h, 0.0), 'u', [(r-0.03, 0.425), (r-0.03, 0.445)], 28))
    _, up, along = room.axes(a)
    middle = room.beside(a, 0.40, h, 0.0)
    blades = []
    for k in range(9):
        angle = math.tau*k/9
        out = tuple(up[i]*math.cos(angle)+along[i]*math.sin(angle) for i in range(3))
        side = pd.cross((1.0, 0.0, 0.0), out)
        chord = tuple(0.5*(1.0, 0.0, 0.0)[i]+0.866*side[i] for i in range(3))
        blades.append(pd.box(tuple(middle[i]+0.25*out[i] for i in range(3)), (out, chord, pd.cross(out, chord)), (0.34, 0.13, 0.008)))
    room.add('Fan_Wheel', 'blades', 'ra5_blade', *blades, room.turned(a, (0.0, h, 0.0), 'u', [(0.03, 0.31), (0.085, 0.345), (0.095, 0.43)], 16))
    room.add('Fan', 'rim', 'ra5_air', room.hoop(a, (0.43, h, 0.0), 'u', r, 0.035, 28), room.rod([(0.75, h+0.40, a), (0.75, 2.10, a), (DUCT_U_M, DUCT_H_M, a)], 0.10, 10))
    name_plate(room, q, a, 'FAN')


def trace_filter(room, q):
    a = q['filter_at_m']
    room.add('Trace_Filter', 'cabinet', 'panel_service', room.block((0.40, 1.16), (0.16, 1.92), (a-0.50, a+0.50)), bevel=0.012)
    sockets = [(h, side) for h in (0.46, 1.02, 1.58) for side in (-0.24, 0.24)]
    room.add('Trace_Filter', 'cartridges', 'ra5_air', *[room.turned(a, (0.0, h, side), 'u', [(0.185, 0.33), (0.20, 0.35), (0.20, 0.41)], 20) for h, side in sockets])
    room.add('Trace_Filter', 'grips', 'housing', *[room.slab(a, (0.315, h, side), (0.03, 0.035, 0.22)) for h, side in sockets])
    room.add('Trace_Filter', 'spout', 'ra5_air', room.rod([(DUCT_U_M, 1.90, a), (DUCT_U_M, DUCT_H_M, a)], 0.10, 10))
    name_plate(room, q, a, 'TRACE FILTER')


def co2_trap(room, q):
    a = q['trap_at_m']
    beds = (-0.51, -0.17, 0.17, 0.51)
    room.add('CO2_Trap', 'beds', 'ra5_air', *[room.turned(a, (0.62, 0.0, side), 'h', [(0.08, 0.30), (0.15, 0.38), (0.15, 1.66), (0.08, 1.74)], 18) for side in beds])
    room.add('CO2_Trap', 'bands', 'ra5_co2', *[room.turned(a, (0.62, h, side), 'h', [(0.158, -0.035), (0.158, 0.035)], 18) for side in beds for h in (0.55, 1.02, 1.49)])
    room.add('CO2_Trap', 'headers', 'ra5_shell', *[room.block((0.50, 0.74), h, (a-0.64, a+0.64)) for h in ((0.18, 0.30), (1.74, 1.85))])
    room.add('CO2_Trap', 'spout', 'ra5_air', room.rod([(DUCT_U_M, 1.80, a+0.34), (DUCT_U_M, DUCT_H_M, a+0.34)], 0.10, 10), room.block((0.74, 1.02), (1.75, 1.84), (a+0.22, a+0.46)))
    name_plate(room, q, a, 'CO2 TRAP')


def water_maker(room, q):
    a = q['water_at_m']
    room.add('Water_Maker', 'reactor', 'ra5_copper', room.turned(a, (0.60, 1.46, 0.0), 'a', [(0.07, -0.52), (0.15, -0.44), (0.15, 0.44), (0.07, 0.52)], 18))
    room.add('Water_Maker', 'fins', 'ra5_blade', *[room.turned(a, (0.60, 1.46, d), 'a', [(0.205, -0.007), (0.205, 0.007)], 18) for d in (-0.30, -0.18, -0.06, 0.06, 0.18, 0.30)])
    room.add('Water_Maker', 'tank', 'ra5_water', room.turned(a, (0.68, 0.0, 0.0), 'h', [(0.18, 0.16), (0.32, 0.26), (0.32, 0.88), (0.18, 0.98)], 22))
    room.add('Water_Maker', 'saddles', 'ra5_shell', room.block((0.56, 0.64), (0.98, 1.33), (a-0.04, a+0.04)), *[room.block((0.52, 0.68), (0.13, 1.31), (a+d-0.03, a+d+0.03)) for d in (-0.40, 0.40)],
             *[room.turned(a, (0.68, h, 0.0), 'h', [(0.332, -0.02), (0.332, 0.02)], 22) for h in (0.34, 0.80)])
    name_plate(room, q, a, 'WATER MAKER')


def oxygen_maker(room, q):
    a = q['oxygen_at_m']
    cells = [-0.42+0.07*k for k in range(13)]
    room.add('Oxygen_Maker', 'cells', 'ra5_oxygen', *[room.slab(a, (0.66, 1.08, d), (0.52, 0.58, 0.040)) for d in cells[::2]])
    room.add('Oxygen_Maker', 'plates', 'ra5_blade', *[room.slab(a, (0.66, 1.08, d), (0.56, 0.62, 0.022)) for d in cells[1::2]])
    ends = [room.slab(a, (0.66, 1.08, d), (0.62, 0.70, 0.05)) for d in (-0.48, 0.48)]
    ties = [room.rod([(u, h, a-0.52), (u, h, a+0.52)], 0.014, 6) for u in (0.39, 0.93) for h in (0.77, 1.39)]
    room.add('Oxygen_Maker', 'press', 'ra5_shell', *ends, *ties, room.block((0.42, 1.10), (0.13, 0.66), (a-0.48, a+0.48)), bevel=0.0)
    room.add('Oxygen_Maker', 'cylinders', 'ra5_air', *[room.turned(a, (0.70, 0.0, d), 'h', [(0.05, 1.42), (0.10, 1.49), (0.10, 1.86), (0.05, 1.92)], 14) for d in (-0.22, 0.22)])
    name_plate(room, q, a, 'OXYGEN MAKER')


def flows(room, q):
    fan_a, trap, water, oxygen = q['fan_at_m'], q['trap_at_m'], q['water_at_m'], q['oxygen_at_m']
    arrow = lambda u, h, a, r, way: room.turned(a, (u, h, 0.0), 'a', [(r, -0.05*way), (0.004, 0.09*way)], 8)
    room.add('Flows', 'air', 'ra5_air', room.rod([(DUCT_U_M, DUCT_H_M, fan_a-(fan_a-trap-0.34)*k/3) for k in range(4)], DUCT_R_M, 10))
    room.add('Flows', 'co2', 'ra5_co2', room.rod([(0.47, 1.795, trap), (0.40, 1.795, trap), (0.40, 1.795, water+0.62), (0.60, 1.46, water+0.62), (0.60, 1.46, water+0.50)], 0.028, 8),
             arrow(0.40, 1.795, (trap+water)/2, 0.065, -1))
    room.add('Flows', 'water', 'ra5_water', room.rod([(0.42, 0.40, water), (0.36, 0.40, water-0.10), (0.36, 0.40, oxygen+0.30), (0.45, 0.40, oxygen+0.30)], 0.028, 8),
             arrow(0.36, 0.40, (water+oxygen)/2, 0.065, -1))
    room.add('Flows', 'hydrogen', 'ra5_hydrogen', room.rod([(0.70, 1.70, oxygen+0.30), (0.40, 1.70, oxygen+0.42), (0.40, 1.70, water-0.62), (0.60, 1.46, water-0.62), (0.60, 1.46, water-0.50)], 0.022, 8),
             arrow(0.40, 1.70, (water+oxygen)/2, 0.055, 1))
    room.add('Flows', 'oxygen', 'ra5_oxygen', room.rod([(0.70, 1.90, oxygen-0.22), (0.70, 2.28, oxygen-0.22), (0.12, 2.28, oxygen-0.22)], 0.028, 8),
             room.turned(oxygen-0.22, (0.0, 2.28, 0.0), 'u', [(0.09, 0.02), (0.05, 0.12)], 12))


def furnished(s):
    q = pd.params(s, PACK)
    room = ring_rooms.Room(s, ASM, q['bay'], *q['along_m'], 'air unit of ring A: every part in view, held on the tracks in floor and forward wall')
    for part in (frame, fan, trace_filter, co2_trap, water_maker, oxygen_maker, flows):
        part(room, q)
    return room


@pd.builder(ASM)
def air_unit(s):
    return furnished(s).elements


pd.CHECKS[ASM] = lambda s, elements: ring_rooms.failures(s, furnished(s), pd.params(s, PACK))
