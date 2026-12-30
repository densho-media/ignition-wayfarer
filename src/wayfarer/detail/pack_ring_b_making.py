"""Detail pack ring_b_making (docs/MODULES.md): ring B's rooms for making, testing and training.

RB.MAKE.FABRICATION is one bench with the printer, the mill and the scanner in the order of the work; RB.MAKE.LATTICE the sample between two magnet poles;
RB.MAKE.DRONES a bench with one drone charging and one open, and a rack of arms; RB.MAKE.BURN four seats that face the bow round a plumb bob.
One band runs through all four at the same height, in the colour of the room. Owned with data/detail/ring_b_making.toml.
"""
import math

import production_detail as pd
import ring_rooms

PACK = 'ring_b_making'
END_GAP_M = 0.015
SHEET_M = 0.012


def params(s, room_name):
    q = pd.params(s, PACK)
    return dict(q[room_name], bay=q['bay'], wall=q['wall'])


def room_for(s, assembly, q, function):
    return ring_rooms.Room(s, assembly, q['bay'], *q['along_m'], function)


def wall_of(q):
    return q['bay']['forward_u_m']-0.0125


def mark_the_wall(room, q, colour, name, name_at_m):
    wall, (low, high), (first, last) = wall_of(q), q['wall']['band_height_m'], q['along_m']
    room.add('Band', 'band', colour, room.block((wall-SHEET_M, wall), (low, high), (first+END_GAP_M, last-END_GAP_M)))
    room.text('name', 'placard', name, wall-SHEET_M-0.0015, high+0.075, name_at_m, q['wall']['lettering_height_m'])


def lugs(room, name, spots):
    room.add('Fixings', name, 'safety_orange', *[room.fixing(u, 0.0, a) for u, a in spots])


def cabinet(room, name, u, h, a, door_h, door_a):
    """A machine's housing, open to the corridor where its door is; returns nothing, the door is glass."""
    u0, u1 = u
    room.add('Machines', f'{name}_housing', 'making_white', room.block((u1-0.04, u1), h, a), room.block(u, (h[1]-0.10, h[1]), a), room.block(u, (h[0], door_h[0]), a),
             room.block(u, (door_h[0], h[1]-0.10), (a[0], door_a[0])), room.block(u, (door_h[0], h[1]-0.10), (door_a[1], a[1])), room.block((u0, u0+0.04), (door_h[1], h[1]-0.10), door_a))
    room.add('Machines', f'{name}_chamber', 'making_dark', room.block((u1-0.05, u1-0.04), (door_h[0], h[1]-0.10), door_a))
    room.add('Machines', f'{name}_door_frame', 'making_steel', *[room.block((u0-0.014, u0), door_h, (x-0.018, x+0.018)) for x in door_a],
             *[room.block((u0-0.014, u0), (y-0.018, y+0.018), door_a) for y in door_h], room.rod([(u0-0.045, door_h[0]+0.10, door_a[1]-0.05), (u0-0.045, door_h[1]-0.10, door_a[1]-0.05)], 0.010, 8))


def sleeve(room, a, u, h, outer=0.060, bore=0.040, high=0.060):
    return room.turned(a, (u, 0.0, 0.0), 'h', [(bore, h+0.001), (outer, h+0.001), (outer, h+high), (bore, h+high), (bore, h+0.004)], 24)


def fabrication(s):
    q = params(s, 'fabrication')
    room = room_for(s, 'RB.MAKE.FABRICATION', q, 'fabrication bay: stock is printed, milled, measured and fitted on one bench')
    (u0, u1), bench, top, half = q['machine_u_m'], q['bench_height_m'], q['machine_top_m'], q['machine_long_m']/2
    mark_the_wall(room, q, 'making_amber', 'FABRICATION', -2.3)
    first, last = q['printer_at_m']-half-0.30, q['scanner_at_m']+half+0.30
    room.add('Bench', 'top', 'making_steel', room.block((u0-0.10, u1), (bench-0.04, bench), (first, last)))
    legs = [first+0.10+(last-first-0.20)*k/6 for k in range(7)]
    room.add('Bench', 'frame', 'frame_structural', *[room.block((u, u+0.05), (0.0, bench-0.04), (a-0.03, a+0.03)) for a in legs for u in (u0, u1-0.05)], room.block((u1-0.05, u1), (0.40, 0.45), (first+0.10, last-0.10)))
    lugs(room, 'bench', [(u, a+0.08*(-1 if a > 0 else 1)) for a in legs for u in (u0+0.03, u1-0.06)])
    drawers = [(a+0.06, b-0.06) for a, b in zip(legs, legs[1:])]
    room.add('Bench', 'drawers', 'panel_inhabited', *[room.block((u0+0.02, u1-0.08), (low, low+0.21), span) for span in drawers for low in (0.36, 0.59)])
    room.add('Bench', 'pulls', 'making_amber', *[room.block((u0+0.002, u0+0.02), (low+0.15, low+0.165), ((a+b)/2-0.09, (a+b)/2+0.09)) for a, b in drawers for low in (0.36, 0.59)])
    p = q['printer_at_m']
    cabinet(room, 'printer', (u0, u1), (bench, top), (p-half, p+half), (bench+0.12, bench+0.68), (p-0.42, p+0.42))
    bed = bench+0.16
    room.add('Printer', 'bed', 'making_steel', room.turned(p, (0.95, 0.0, 0.0), 'h', [(0.20, bench+0.12), (0.20, bed)], 28))
    room.add('Printer', 'part', 'making_part', sleeve(room, p, 0.95, bed, 0.12, 0.08, 0.10))
    room.add('Printer', 'gantry', 'making_dark', room.rod([(0.95, bed+0.40, p-0.41), (0.95, bed+0.40, p+0.41)], 0.018, 8), room.block((0.90, 1.00), (bed+0.30, bed+0.46), (p+0.05, p+0.15)))
    room.add('Printer', 'nozzle', 'making_copper', room.turned(p, (0.95, 0.0, 0.10), 'h', [(0.006, bed+0.115), (0.030, bed+0.20), (0.030, bed+0.30)], 12))
    hoppers = (p-half-0.16, p+half+0.16)
    room.add('Printer', 'stock', 'making_stock', *[room.turned(a, (0.92, 0.0, 0.0), 'h', [(0.10, bench+0.10), (0.10, bench+0.42)], 18) for a in hoppers])
    room.add('Printer', 'hoppers', 'making_steel', *[room.turned(a, (0.92, 0.0, 0.0), 'h', [(0.06, bench), (0.112, bench+0.03), (0.112, bench+0.10)], 18) for a in hoppers], *[room.turned(a, (0.92, 0.0, 0.0), 'h', [(0.112, bench+0.42), (0.112, bench+0.45), (0.05, bench+0.50)], 18) for a in hoppers])
    m = q['mill_at_m']
    cabinet(room, 'mill', (u0, u1), (bench, top), (m-half, m+half), (bench+0.12, bench+0.68), (m-0.42, m+0.42))
    room.add('Mill', 'table', 'making_steel', room.block((0.76, 1.14), (bench+0.12, bench+0.18), (m-0.34, m+0.34)), *[room.block((0.86, 1.04), (bench+0.18, bench+0.25), (m+d-0.03, m+d+0.03)) for d in (-0.16, 0.16)])
    room.add('Mill', 'part', 'making_part', sleeve(room, m, 0.95, bench+0.18, 0.12, 0.08, 0.09))
    room.add('Mill', 'spindle', 'making_dark', room.turned(m, (0.95, 0.0, 0.0), 'h', [(0.035, bench+0.46), (0.075, bench+0.50), (0.075, bench+0.74)], 18))
    room.add('Mill', 'cutter', 'making_amber', room.turned(m, (0.95, 0.0, 0.0), 'h', [(0.020, bench+0.24), (0.020, bench+0.46)], 10))
    c = q['scanner_at_m']
    room.add('Scanner', 'ring', 'making_white', room.hoop(c, (0.95, bench+0.44, 0.0), 'u', 0.33, 0.055, 32, 8))
    room.add('Scanner', 'light', 'making_green', room.hoop(c, (0.888, bench+0.44, 0.0), 'u', 0.33, 0.009, 32, 6))
    room.add('Scanner', 'foot', 'panel_machinery', room.block((0.80, 1.12), (bench, bench+0.07), (c-0.42, c+0.42)), room.block((0.92, 0.98), (bench+0.07, bench+0.30), (c-0.022, c+0.022)))
    room.add('Scanner', 'plate', 'making_steel', room.turned(c, (0.95, 0.0, 0.0), 'h', [(0.15, bench+0.30), (0.15, bench+0.32)], 24))
    room.add('Scanner', 'part', 'making_part', sleeve(room, c, 0.95, bench+0.32, 0.12, 0.08, 0.10))
    lamps = [room.block((u0+0.02, u0+0.07), (top-0.115, top-0.105), (a-0.36, a+0.36)) for a in (p, m)]
    room.add('Machines', 'lamps', 'making_lamp', *lamps)
    for name, a in (('PRINT', p), ('MILL', m)):
        room.text(f'label_{name.lower()}', 'placard', name, u0-0.0015, top-0.05, a, 0.055)
    room.text('label_scan', 'placard', 'SCAN', 0.7985, bench+0.035, c, 0.045)
    return room


def lattice(s):
    q = params(s, 'lattice')
    room = room_for(s, 'RB.MAKE.LATTICE', q, 'lattice lab: a small sample is warmed between two magnet poles, behind a guard')
    mark_the_wall(room, q, 'making_sample', 'LATTICE LAB', -2.3)
    u, h, gap = q['stand_u_m'], q['sample_height_m'], q['pole_gap_m']
    edge = q['sample_edge_m']/2
    room.add('Sample', 'sample', 'making_sample', *[room.slab(0.0, (u+x*edge*0.7, h+y*edge*0.7, z*edge*0.7), (edge*0.55,)*3) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)])
    room.add('Sample', 'holder', 'making_copper', room.turned(0.0, (u, 0.0, 0.0), 'h', [(0.030, 0.72), (0.030, h-edge*1.1)], 12), *[room.hoop(0.0, (u, h+d, 0.0), 'h', edge*1.9, 0.006, 24, 6) for d in (-0.05, 0.0, 0.05)])
    for name, side, colour in (('north', -1, 'making_north'), ('south', 1, 'making_south')):
        room.add('Magnet', f'pole_{name}', colour, room.turned(0.0, (u, h, 0.0), 'a', [(0.10, side*gap/2), (0.17, side*(gap/2+0.07)), (0.17, side*(gap/2+0.30))], 28))
        room.add('Magnet', f'coil_{name}', 'making_copper', *[room.hoop(0.0, (u, h, side*(gap/2+0.11+0.045*k)), 'a', 0.21, 0.021, 28, 6) for k in range(4)])
    back = gap/2+0.30
    room.add('Magnet', 'yoke', 'making_steel', *[room.block((u-0.16, u+0.16), (0.62, h+0.20), (side*(back+0.07)-0.07, side*(back+0.07)+0.07)) for side in (-1, 1)], room.block((u-0.16, u+0.16), (0.62, 0.72), (-back, back)))
    room.add('Magnet', 'stand', 'panel_machinery', room.block((u-0.22, u+0.24), (0.05, 0.62), (-back-0.10, back+0.10)))
    room.add('Guard', 'rail', 'service_ochre', room.rod([(0.62, 0.05, -0.92), (0.62, 0.96, -0.92), (0.62, 0.96, 0.92), (0.62, 0.05, 0.92)], 0.017, 8), room.rod([(0.62, 0.55, -0.92), (0.62, 0.55, 0.92)], 0.011, 6))
    lugs(room, 'stand', [(at_u, a) for at_u in (u-0.27, u+0.29) for a in (-0.45, 0.45)])
    lugs(room, 'guard', [(0.62, -0.99), (0.62, 0.99)])
    d = q['desk_at_m']
    room.add('Desk', 'body', 'panel_inhabited', room.block((0.86, 1.28), (0.05, 0.72), (d-0.75, d+0.75)))
    room.add('Desk', 'top', 'making_dark', room.slab(d, (1.02, 0.80, 0.0), (0.46, 0.05, 1.50), 14), bevel=0.01)
    room.add('Desk', 'screens', 'making_glass', *[room.slab(d, (1.01, 0.832, side), (0.30, 0.008, 0.56), 14) for side in (-0.36, 0.36)])
    room.add('Desk', 'way_of_the_sample', 'making_sample', *[room.slab(d, (1.01+0.018*(k-3)*(1 if k < 5 else 0.4), 0.838+0.0045*(k-3)*(1 if k < 5 else 0.4), -0.56+0.057*k), (0.010, 0.004, 0.062), 14) for k in range(8)])
    room.add('Desk', 'shut_off', 'making_north', room.turned(d, (0.93, 0.0, 0.0), 'h', [(0.045, 0.795), (0.045, 0.85), (0.030, 0.862)], 18))
    lugs(room, 'desk', [(0.81, d-0.55), (0.81, d+0.55)])
    e = q['shelf_at_m']
    room.add('Samples', 'shelves', 'making_white', *[room.block((1.04, 1.29), (y, y+0.025), (e-0.80, e+0.80)) for y in (0.42, 0.80, 1.18, 1.56)], *[room.block((1.04, 1.29), (0.05, 1.70), (x-0.0125, x+0.0125)) for x in (e-0.81, e, e+0.81)])
    boxes = [(y, e-0.62+0.31*k) for y in (0.445, 0.825, 1.205) for k in range(5) if abs(-0.62+0.31*k) > 0.05]
    room.add('Samples', 'boxes', 'making_dark', *[room.block((1.08, 1.24), (y, y+0.16), (x-0.095, x+0.095)) for y, x in boxes])
    room.add('Samples', 'samples', 'making_sample', *[room.block((1.072, 1.08), (y+0.05, y+0.11), (x-0.03, x+0.03)) for y, x in boxes[::3]])
    room.add('Samples', 'cold_samples', 'making_south', *[room.block((1.072, 1.08), (y+0.05, y+0.11), (x-0.03, x+0.03)) for k, (y, x) in enumerate(boxes) if k % 3])
    lugs(room, 'shelf', [(0.99, e-0.75), (0.99, e+0.75)])
    return room


def rover(room, a, u, h, lid_lift):
    """The habitat's service rover in outline: chassis, wheels and lid; its own model is in drone_bodies.py."""
    wheels = [room.turned(a+x, (u+y, h+0.055, 0.0), 'u', [(0.055, -0.02), (0.055, 0.02)], 16) for x in (-0.15, 0.15) for y in (-0.15, 0.15)]
    name = 'open' if lid_lift else 'shut'
    room.add('Drones', f'wheels_{name}', 'gasket', *wheels)
    room.add('Drones', f'chassis_{name}', 'making_dark', room.block((u-0.125, u+0.125), (h+0.06, h+0.16), (a-0.22, a+0.22)))
    low = h+0.16+lid_lift
    room.add('Drones', f'lid_{name}', 'making_white', room.block((u-0.15, u+0.15), (low, low+0.03), (a-0.23, a+0.23)), room.block((u-0.09, u+0.09), (low+0.03, low+0.12), (a-0.17, a+0.02)))
    room.add('Drones', f'mast_{name}', 'making_steel', room.rod([(u, low+0.03, a+0.18), (u, low+0.17, a+0.18)], 0.010, 8), room.block((u-0.035, u+0.035), (low+0.17, low+0.21), (a+0.16, a+0.20)))
    if lid_lift:
        for part, colour, x in (('battery', 'making_amber', -0.145), ('drives', 'making_stock', 0.0), ('brain', 'making_green', 0.145)):
            room.add('Drones', part, colour, room.block((u-0.10, u+0.10), (h+0.16, h+0.20), (a+x-0.062, a+x+0.062)))
        room.add('Drones', 'lid_stays', 'making_steel', *[room.rod([(u+y, h+0.16, a+x), (u+y, low, a+x)], 0.006, 6) for x in (-0.215, 0.215) for y in (-0.115, 0.115)])


def arm(room, a, u, h):
    return [room.rod([(u, h, a), (u, h+0.17, a), (u-0.10, h+0.30, a)], 0.016, 8), room.rod([(u-0.10, h+0.30, a-0.03), (u-0.17, h+0.32, a-0.03)], 0.007, 6), room.rod([(u-0.10, h+0.30, a+0.03), (u-0.17, h+0.32, a+0.03)], 0.007, 6),
            room.rod([(u-0.10, h+0.30, a-0.035), (u-0.10, h+0.30, a+0.035)], 0.012, 8)]


def drones(s):
    q = params(s, 'drones')
    room = room_for(s, 'RB.MAKE.DRONES', q, 'drone dock: the inside drones charge, are opened and get new arms here')
    mark_the_wall(room, q, 'making_green', 'DRONE DOCK', -2.3)
    (u0, u1), bench = q['bench_u_m'], q['bench_height_m']
    first, last = q['drone_at_m'][0]-0.75, q['drone_at_m'][1]+0.85
    room.add('Bench', 'top', 'making_steel', room.block((u0, u1), (bench-0.05, bench), (first, last)))
    legs = [first+0.12+(last-first-0.24)*k/3 for k in range(4)]
    room.add('Bench', 'legs', 'frame_structural', *[room.block((u, u+0.05), (0.0, bench-0.05), (a-0.03, a+0.03)) for a in legs for u in (u0+0.03, u1-0.08)])
    lugs(room, 'bench', [(u0+0.055, a+0.085) for a in legs[:-1]]+[(u0+0.055, legs[-1]-0.085)])
    room.add('Bench', 'lockers', 'panel_inhabited', *[room.block((u0+0.09, u1-0.10), (0.12, bench-0.09), (a+0.05, b-0.05)) for a, b in zip(legs, legs[1:])])
    room.add('Bench', 'pulls', 'making_green', *[room.block((u0+0.07, u0+0.09), (bench-0.20, bench-0.185), ((a+b)/2-0.10, (a+b)/2+0.10)) for a, b in zip(legs, legs[1:])])
    charging, opened = q['drone_at_m']
    u = (u0+u1)/2
    room.add('Dock', 'pads', 'making_dark', *[room.block((u-0.24, u+0.24), (bench, bench+0.015), (a-0.36, a+0.36)) for a in (charging, opened)])
    room.add('Dock', 'charging', 'making_green', *[room.block((u-0.24, u-0.225), (bench+0.015, bench+0.022), (charging-0.36, charging+0.36))])
    room.add('Dock', 'working', 'making_amber', *[room.block((u-0.24, u-0.225), (bench+0.015, bench+0.022), (opened-0.36, opened+0.36))])
    rover(room, charging, u, bench+0.015, 0.0)
    rover(room, opened, u, bench+0.015, 0.17)
    room.add('Dock', 'clamps', 'safety_orange', *[room.block((u+y-0.02, u+y+0.02), (bench+0.015, bench+0.05), (a+x-0.02, a+x+0.02)) for a in (charging, opened) for x in (-0.27, 0.27) for y in (-0.18, 0.18)])
    room.add('Dock', 'plug', 'making_copper', room.rod([(u1-0.04, bench, charging+0.45), (u1-0.04, bench+0.20, charging+0.45), (u+0.10, bench+0.12, charging+0.26)], 0.009, 8))
    room.add('Arms', 'loose_arm', 'making_amber', *arm(room, opened+0.55, u+0.05, bench+0.0))
    r = q['arm_rack_at_m']
    room.add('Arms', 'rack', 'making_white', room.block((1.24, 1.29), (0.30, 1.70), (r-0.80, r+0.80)), *[room.block((1.02, 1.24), (y-0.025, y), (r-0.80, r+0.80)) for y in (0.42, 1.18)])
    spots = [(y, r-0.60+0.30*k) for y in (0.42, 1.18) for k in range(5)]
    room.add('Arms', 'arms', 'making_steel', *[solid for y, a in spots for solid in arm(room, a, 1.17, y)])
    room.add('Arms', 'mounts', 'making_green', *[room.turned(a, (1.17, 0.0, 0.0), 'h', [(0.040, y), (0.040, y+0.025)], 12) for y, a in spots])
    room.add('Arms', 'feet', 'frame_structural', *[room.block((1.05, 1.29), (0.0, 0.30), (r+d-0.03, r+d+0.03)) for d in (-0.72, 0.72)])
    lugs(room, 'rack', [(1.10, r-0.64), (1.10, r+0.64)])
    room.text('label_charge', 'placard', 'CHARGING', u0-0.0015, bench-0.025, charging, 0.035)
    room.text('label_open', 'placard', 'OPEN', u0-0.0015, bench-0.025, opened, 0.035)
    return room


def practice_seat(room, name, a, u):
    """Faces the bow: under spin it carries from below, under thrust from behind."""
    room.add('Seats', f'cushions_{name}', 'making_cushion', room.slab(a, (u+0.02, 0.50, 0.0), (0.44, 0.08, 0.46), 4), room.slab(a, (u-0.235, 0.86, 0.0), (0.075, 0.66, 0.44), 8), room.slab(a, (u-0.300, 1.30, 0.0), (0.075, 0.18, 0.26), 8), bevel=0.02)
    room.add('Seats', f'shell_{name}', 'making_white', room.slab(a, (u-0.285, 0.92, 0.0), (0.02, 0.86, 0.50), 8), room.slab(a, (u, 0.445, 0.0), (0.46, 0.02, 0.50), 4))
    room.add('Seats', f'straps_{name}', 'making_strap', *[room.slab(a, (u-0.193, 0.86, side), (0.012, 0.66, 0.045), 8) for side in (-0.11, 0.11)], room.slab(a, (u+0.05, 0.545, 0.0), (0.05, 0.012, 0.47), 4))
    room.add('Seats', f'base_{name}', 'panel_machinery', room.turned(a, (u, 0.0, 0.0), 'h', [(0.17, 0.05), (0.07, 0.10), (0.07, 0.43)], 14), room.block((u-0.24, u+0.18), (0.0, 0.05), (a-0.17, a+0.17)))
    room.add('Seats', f'lugs_{name}', 'safety_orange', *[room.fixing(u+0.05, 0.0, a+d) for d in (-0.22, 0.22)])


def wall_arrow(room, a, h, wall, down):
    """An arrow on the forward wall: to the floor, or the disc of an arrow that comes out of the wall toward the aft wall."""
    u = (wall-SHEET_M, wall-0.002)
    if down:
        return [room.block(u, (h-0.06, h+0.24), (a-0.035, a+0.035)), *[room.block(u, (h-0.20+0.02*k, h-0.18+0.02*k), (a-0.014*(k+0.5), a+0.014*(k+0.5))) for k in range(8)]]
    return [room.hoop(a, (wall-0.012, h, 0.0), 'u', 0.18, 0.010, 32, 6), room.turned(a, (0.0, h, 0.0), 'u', [(0.045, wall-SHEET_M), (0.045, wall-0.002)], 20)]


def burn(s):
    q = params(s, 'burn')
    room = room_for(s, 'RB.MAKE.BURN', q, 'burn deck: seats to practise the moment when the engine fires and down moves from the floor to the aft wall')
    mark_the_wall(room, q, 'making_strap', 'BURN DECK', -2.3)
    wall = wall_of(q)
    for k, a in enumerate(q['seats_at_m']):
        practice_seat(room, 'abcd'[k], a, q['seat_u_m'])
    room.add('Foot_Rest', 'bar', 'making_steel', *[room.rod([(1.18, 0.26, a-0.30), (1.18, 0.26, a+0.30)], 0.020, 8) for a in q['seats_at_m']], *[room.block((1.16, wall-0.03), (0.235, 0.285), (a+d-0.015, a+d+0.015)) for a in q['seats_at_m'] for d in (-0.27, 0.27)])
    room.add('Foot_Rest', 'plates', 'panel_machinery', *[room.block((wall-0.03, wall), (0.12, 0.40), (a-0.32, a+0.32)) for a in q['seats_at_m']])
    u, h = q['plumb_u_m'], q['plumb_height_m']
    room.add('Plumb', 'line', 'making_steel', room.rod([(u, h+0.05, 0.0), (u, 2.36, 0.0)], 0.004, 6), room.turned(0.0, (u, 0.0, 0.0), 'h', [(0.07, 2.36), (0.07, 2.40)], 20))
    room.add('Plumb', 'ball', 'making_amber', room.turned(0.0, (u, h, 0.0), 'h', [(0.055*math.sin(math.pi*(k+0.5)/8)+0.001, -0.055*math.cos(math.pi*(k+0.5)/8)) for k in range(8)], 18))
    room.add('Arrows', 'spin', 'making_south', *wall_arrow(room, -1.72, 1.52, wall, True))
    room.add('Arrows', 'thrust', 'making_amber', *wall_arrow(room, 1.72, 1.52, wall, False))
    room.text('label_spin', 'placard', 'RING TURNS: DOWN', wall-0.0015, 1.24, -1.72, 0.05)
    room.text('label_thrust', 'placard', 'ENGINE FIRES: AFT', wall-0.0015, 1.24, 1.72, 0.05)
    return room


for _name, _furnish in (('fabrication', fabrication), ('lattice', lattice), ('drones', drones), ('burn', burn)):
    _assembly = f'RB.MAKE.{_name.upper()}'
    pd.builder(_assembly)(lambda s, furnish=_furnish: furnish(s).elements)
    pd.CHECKS[_assembly] = lambda s, elements, name=_name, furnish=_furnish: ring_rooms.failures(s, furnish(s), params(s, name))
