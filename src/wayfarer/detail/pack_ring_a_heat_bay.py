"""Detail pack ring_a_heat_bay (docs/MODULES.md): RA.HEAT, the machine that carries ring A's heat to its rim, in the bay at 165 degrees.

Seen from the corridor the parts stand from left to right in the order the heat takes. Cold coolant is blue, warm coolant amber, the hot line to the
rim red. Each part is its own object, so that a machine panel can point at it or take it apart. Owned with data/detail/ring_a_heat_bay.toml.
"""
import machine_bays as bays
import production_detail as pd
import ring_rooms

PACK, ASM = 'ring_a_heat_bay', 'RA.HEAT'
PIPE_R_M = 0.034
WARM_U_M, COLD_U_M = 0.44, 0.58
COLD_BELOW_WARM_M = 0.24
VESSEL_ENDS = {1: ([(WARM_U_M, 1.42, -0.22), (WARM_U_M, 0.74, -0.22), (0.60, 0.68, -0.22)], [(0.72, 0.78, -0.02), (0.72, 1.18, -0.02), (COLD_U_M, 1.18, 0.10)]),
               2: ([(WARM_U_M, 0.66, 0.10), (0.60, 0.66, 0.0)], [(0.70, 0.42, 0.0), (COLD_U_M, 0.42, 0.10)])}      # of loop 1 and 2: (u, height, along from the vessel's end)


def cooler(room, q):
    a = q['cooler_at_m']
    room.add('Cooler', 'cabinet', 'ra6_shell', room.block((0.52, 1.14), (0.16, 1.92), (a-0.62, a+0.62)), bevel=0.012)
    room.add('Cooler', 'mouth', 'ra6_air', room.hoop(a, (0.50, 1.42, 0.0), 'u', 0.41, 0.035, 24), room.turned(a, (0.0, 1.42, 0.0), 'u', [(0.40, 0.505), (0.40, 0.525)], 28))
    room.add('Cooler_Fan', 'wheel', 'ra6_blade', *bays.fan_wheel(room, a, 0.475, 1.42, 0.38))
    room.add('Cooler', 'fins', 'ra6_blade', *[room.slab(a, (0.44, 0.66, -0.50+0.05*k), (0.14, 0.50, 0.007)) for k in range(21)])
    room.add('Cooler', 'coil', 'ra6_cold', *[room.rod([(0.44, h, a-0.55), (0.44, h, a+0.55)], 0.016, 8) for h in (0.48, 0.60, 0.72, 0.84)])
    room.add('Cooler', 'drip_tray', 'ra6_air', room.block((0.36, 0.52), (0.33, 0.36), (a-0.56, a+0.56)), room.rod([(0.42, 0.33, a+0.40), (0.42, 0.27, a+0.40)], 0.014, 8))
    room.add('Cooler', 'drip_bottle', 'ra6_water', room.turned(a, (0.42, 0.0, 0.40), 'h', [(0.06, 0.15), (0.07, 0.16), (0.07, 0.25), (0.03, 0.275)], 14))
    bays.name_plate(room, a, 'CABIN COOLER', q['name_height_m'])


def loops(room, q):
    pump_a, from_a, to_a = q['pumps_at_m'], q['cooler_at_m']-0.62, q['heat_pump_at_m']+0.60
    for number, h in enumerate(q['loop_h_m'], 1):
        cold_h = h-COLD_BELOW_WARM_M
        into_vessel, out_of_vessel = VESSEL_ENDS[number]
        room.add('Loops', f'warm_{number}', 'ra6_warm', room.rod([(0.60, h, from_a), (WARM_U_M, h, from_a-0.10), (WARM_U_M, h, pump_a), *[(u, up, to_a+along) for u, up, along in into_vessel]], PIPE_R_M, 8),
                 bays.arrow(room, pump_a-0.52, WARM_U_M, h, 0.07, -1))
        room.add('Loops', f'cold_{number}', 'ra6_cold', room.rod([*[(u, up, to_a+along) for u, up, along in out_of_vessel], (COLD_U_M, cold_h, pump_a), (COLD_U_M, cold_h, from_a-0.10), (0.70, cold_h, from_a)], PIPE_R_M, 8),
                 bays.arrow(room, pump_a+0.52, COLD_U_M, cold_h, 0.07, 1))
        room.add(f'Pump_{number}', 'body', 'ra6_shell', room.turned(pump_a, (0.0, h, -0.12), 'u', [(0.10, 0.36), (0.17, 0.39), (0.17, 0.50), (0.11, 0.53), (0.11, 0.98), (0.07, 1.02)], 20),
                 room.block((0.62, 0.92), (h-0.20, h-0.08), (pump_a-0.20, pump_a-0.04)), room.block((0.62, 0.92), (h-0.26, h-0.20), (pump_a-0.72, pump_a+0.70)))
        room.add(f'Pump_{number}', 'stop_wheel', 'safety_orange', *bays.hand_wheel(room, pump_a+0.34, 0.325, h, 0.12), room.rod([(0.325, h, pump_a+0.34), (WARM_U_M, h, pump_a+0.34)], 0.016, 8))
        room.add('Lettering_Plates', f'loop_{number}', 'placard', room.slab(pump_a, (0.325, h+0.30, 0.0), (0.012, 0.15, 0.46)))
        room.text(f'loop_{number}', 'gasket', f'LOOP {number}', 0.318, h+0.30, pump_a, q['name_height_m'])
    bays.name_plate(room, pump_a, 'COOLANT PUMPS', q['name_height_m'])


def heat_pump(room, q):
    a = q['heat_pump_at_m']
    room.add('Heat_Pump', 'cold_vessel', 'ra6_shell', bays.drum(room, a, (0.72, 0.58, 0.0), 'a', 0.24, 0.66))
    room.add('Heat_Pump', 'cold_bands', 'ra6_cold', *[room.turned(a, (0.72, 0.58, d), 'a', [(0.25, -0.035), (0.25, 0.035)], 20) for d in (-0.42, 0.0, 0.42)])
    room.add('Heat_Pump', 'hot_vessel', 'ra6_shell', bays.drum(room, a, (0.72, 1.62, 0.0), 'a', 0.21, 0.66))
    room.add('Heat_Pump', 'hot_bands', 'ra6_hot', *[room.turned(a, (0.72, 1.62, d), 'a', [(0.22, -0.035), (0.22, 0.035)], 20) for d in (-0.42, 0.0, 0.42)])
    room.add('Heat_Pump', 'compressor', 'ra6_blade', room.turned(a, (0.66, 0.0, 0.0), 'h', [(0.10, 0.80), (0.20, 0.86), (0.20, 1.24), (0.13, 1.30), (0.10, 1.42)], 22))
    room.add('Heat_Pump', 'feet', 'ra6_shell', *[room.block((0.52, 0.92), (0.13, 0.40), (a+d-0.05, a+d+0.05)) for d in (-0.42, 0.42)], *[room.block((0.80, 0.88), (0.74, 1.46), (a+d-0.04, a+d+0.04)) for d in (-0.42, 0.42)])
    bays.name_plate(room, a, 'HEAT PUMP', q['name_height_m'])


def rim_line(room, q):
    a, pump_a = q['rim_at_m'], q['heat_pump_at_m']
    room.add('Rim_Line', 'hot', 'ra6_hot', room.rod([(0.60, 1.62, pump_a-0.62), (0.60, 1.62, pump_a-0.80), (0.42, 1.78, a+0.48), (0.42, 1.78, a+0.36), (0.42, 0.03, a+0.36)], 0.045, 12))
    room.add('Rim_Line', 'back', 'ra6_warm', room.rod([(0.42, 0.03, a-0.36), (0.42, 1.92, a-0.36), (0.80, 1.98, a), (0.80, 1.98, pump_a-0.76), (0.80, 1.72, pump_a-0.62)], 0.036, 10))
    room.add('Rim_Line', 'floor_flanges', 'ra6_shell', *[room.turned(a, (0.42, 0.0, d), 'h', [(0.10, 0.006), (0.10, 0.041)], 16) for d in (-0.36, 0.36)])
    room.add('Rim_Panel', 'face', 'ra6_black', room.slab(a, (0.62, 1.06, 0.0), (0.030, 1.36, 1.02)))
    room.add('Rim_Panel', 'tubes', 'ra6_hot', *[room.rod([(0.42, h, a+0.36), (0.585, h, a+0.36), (0.585, h, a-0.36), (0.42, h, a-0.36)], 0.014, 8) for h in (0.52, 0.79, 1.06, 1.33, 1.60)])
    room.add('Rim_Panel', 'stand', 'ra6_shell', *[room.block((0.635, 0.70), (0.13, 1.74), (a+d-0.03, a+d+0.03)) for d in (-0.40, 0.40)])
    bays.name_plate(room, a, 'TO THE RIM', q['name_height_m'])


def furnished(s):
    q = pd.params(s, PACK)
    room = ring_rooms.Room(s, ASM, q['bay'], *q['along_m'], 'heat path of ring A: every part in view, held on the tracks in floor and forward wall')
    bays.frame(room, q['frame_at_m'])
    for part in (cooler, loops, heat_pump, rim_line):
        part(room, q)
    return room


@pd.builder(ASM)
def heat_machine(s):
    return furnished(s).elements


pd.CHECKS[ASM] = lambda s, elements: ring_rooms.failures(s, furnished(s), pd.params(s, PACK))
