"""Detail pack ring_a_waste (docs/MODULES.md): RA.WASTE, the waste bay of ring A at 210 degrees.

Seen from the corridor from left to right: sealed bin, dryer drum, cold plate with its drip tank, press and brick store. Brine comes in on the right
from the water bay and the water won back returns there. Each part is its own object, so that the machine panel can point at it. Owned with
data/detail/ring_a_waste.toml.
"""

import production_detail as pd
import ring_rooms

PACK, ASM = 'ring_a_waste', 'RA.WASTE'
DRYER_H_M, DRYER_R_M = 1.16, 0.50
BRINE_H_M, WATER_H_M = 2.30, 2.22
BRICK_M = (0.40, 0.18, 0.26)
SHELF_HEIGHTS_M = (0.30, 0.76, 1.22, 1.68)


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


def sealed_bin(room, q):
    a, r, u = q['bin_at_m'], 0.44, 0.80
    room.add('Bin', 'body', 'wst_shell', room.turned(a, (u, 0.0, 0.0), 'h', [(0.30, 0.16), (r, 0.28), (r, 1.44), (0.36, 1.52)], 26))
    room.add('Bin', 'bands', 'wst_steel', *[room.turned(a, (u, h, 0.0), 'h', [(r+0.012, -0.03), (r+0.012, 0.03)], 26) for h in (0.44, 1.34)],
             *[room.block((u+r-0.02, 1.20), (h-0.03, h+0.03), (a-0.16, a+0.16)) for h in (0.44, 1.34)])
    room.add('Bin', 'lid', 'wst_waste', room.turned(a, (u, 0.0, 0.0), 'h', [(0.38, 1.52), (0.38, 1.58), (0.22, 1.68)], 26))
    room.add('Bin', 'wheel', 'safety_orange', room.hoop(a, (u, 1.78, 0.0), 'h', 0.13, 0.014, 20, 6), room.rod([(u, 1.66, a), (u, 1.78, a)], 0.022, 8),
             *[room.slab(a, (u, 1.78, 0.0), size, 0.0) for size in ((0.26, 0.014, 0.022), (0.022, 0.014, 0.26))])
    room.add('Bin', 'mark', 'wst_waste', room.slab(a, (u-r-0.004, 0.90, 0.0), (0.014, 0.44, 0.12)))
    name_plate(room, q, a, 'SEALED BIN')


def dryer(room, q):
    a, h, r = q['dryer_at_m'], DRYER_H_M, DRYER_R_M
    room.add('Dryer', 'drum', 'wst_shell', room.turned(a, (0.0, h, 0.0), 'u', [(r-0.04, 0.46), (r, 0.50), (r, 1.06), (r-0.12, 1.14)], 30))
    room.add('Dryer', 'heater', 'wst_hot', *[room.hoop(a, (u, h, 0.0), 'u', r+0.022, 0.020, 30, 6) for u in (0.62, 0.72, 0.82, 0.92)])
    room.add('Dryer', 'rim', 'wst_steel', room.hoop(a, (0.45, h, 0.0), 'u', 0.36, 0.035, 28, 6))
    room.add('Dryer', 'inside', 'wst_dark', room.turned(a, (0.0, h, 0.0), 'u', [(0.34, 0.452), (0.34, 0.462)], 28))
    lumps = [(-0.22, -0.16), (-0.12, -0.24), (0.0, -0.27), (0.12, -0.23), (0.21, -0.15), (-0.08, -0.13), (0.07, -0.14), (0.24, -0.04), (0.17, 0.09)]
    room.add('Dryer', 'waste', 'wst_waste', *[room.turned(a, (0.0, h+up, side), 'u', [(0.02, 0.402), (0.055, 0.425), (0.055, 0.455)], 8) for side, up in lumps])
    room.add('Dryer', 'cradle', 'frame_structural', *[room.block((u-0.04, u+0.04), (0.13, 0.76), (a+d-0.05, a+d+0.05)) for u in (0.55, 1.02) for d in (-0.34, 0.34)],
             *[room.block((0.50, 1.08), (0.40, 0.46), (a+d-0.04, a+d+0.04)) for d in (-0.34, 0.34)])
    name_plate(room, q, a, 'DRYER')


def cold_plate(room, q):
    a = q['cold_plate_at_m']
    room.add('Cold_Plate', 'plates', 'wst_steel', *[room.slab(a, (0.74, 1.40, d), (0.56, 0.72, 0.014)) for d in (-0.36+0.08*k for k in range(10))])
    room.add('Cold_Plate', 'coolant', 'wst_water', *[room.rod([(u, h, a-0.44), (u, h, a+0.44)], 0.024, 8) for u in (0.56, 0.74, 0.92) for h in (1.18, 1.40, 1.62)])
    room.add('Cold_Plate', 'case', 'wst_shell', *[room.slab(a, (0.74, 1.40, d), (0.66, 0.84, 0.03)) for d in (-0.45, 0.45)], room.block((0.42, 1.06), (1.80, 1.85), (a-0.45, a+0.45)),
             *[room.block((u-0.03, u+0.03), (0.13, 1.00), (a+d-0.03, a+d+0.03)) for u in (0.46, 1.02) for d in (-0.44, 0.44)])
    room.add('Cold_Plate', 'tray', 'wst_dark', room.block((0.43, 1.05), (0.92, 0.97), (a-0.42, a+0.42)))
    room.add('Drip_Tank', 'tank', 'wst_water', room.turned(a, (0.74, 0.0, 0.0), 'h', [(0.18, 0.18), (0.27, 0.26), (0.27, 0.68), (0.06, 0.80), (0.06, 0.92)], 22))
    room.add('Drip_Tank', 'bands', 'wst_steel', *[room.turned(a, (0.74, h, 0.0), 'h', [(0.282, -0.02), (0.282, 0.02)], 22) for h in (0.34, 0.60)])
    name_plate(room, q, a, 'COLD PLATE')


def press(room, q):
    a = q['press_at_m']
    room.add('Press', 'yoke', 'frame_structural', *[room.block((0.50, 1.06), h, (a-0.50, a+0.50)) for h in ((0.13, 0.46), (1.70, 1.86))])
    room.add('Press', 'columns', 'wst_steel', *[room.rod([(u, 0.46, a+d), (u, 1.70, a+d)], 0.040, 12) for u in (0.56, 1.00) for d in (-0.42, 0.42)])
    room.add('Press', 'ram', 'wst_steel', room.rod([(0.78, 0.98, a), (0.78, 1.40, a)], 0.075, 18))
    room.add('Press', 'cylinder', 'wst_shell', room.turned(a, (0.78, 0.0, 0.0), 'h', [(0.16, 1.28), (0.16, 1.70)], 22))
    room.add('Press', 'plate', 'safety_orange', room.block((0.52, 1.04), (0.90, 0.98), (a-0.34, a+0.34)))
    room.add('Press', 'mould', 'wst_dark', *[room.block((0.54, 1.02), (0.46, 0.66), (a+d-0.02, a+d+0.02)) for d in (-0.27, 0.27)], room.block((1.00, 1.04), (0.46, 0.66), (a-0.25, a+0.25)))
    room.add('Press', 'brick', 'wst_brick', room.block((0.56, 0.98), (0.47, 0.84), (a-0.24, a+0.24)))
    name_plate(room, q, a, 'PRESS')


def brick_store(room, q):
    first, last = q['bricks_from_to_m']
    middle = (first+last)/2
    deep, tall, wide = BRICK_M
    room.add('Brick_Store', 'shelves', 'frame_structural', *[room.block((0.40, 1.16), (h-0.03, h), (first, last)) for h in SHELF_HEIGHTS_M], *[room.block((0.40, 1.16), (0.13, 1.94), (a-0.014, a+0.014)) for a in (first, last)])
    room.add('Brick_Store', 'bricks', 'wst_brick', *[room.slab(middle, (0.46+deep/2, h+0.002+tall*(level+0.5)+0.004*level, (place-1.5)*(wide+0.03)), (deep, tall-0.004, wide))
                                                  for h, levels in zip(SHELF_HEIGHTS_M, (2, 2, 2, 1)) for level in range(levels) for place in range(4) if (h, place) != (SHELF_HEIGHTS_M[3], 0)])
    room.add('Brick_Store', 'straps', 'safety_orange', *[room.block((0.425, 0.440), (h+0.16, h+0.20), (first, last)) for h in SHELF_HEIGHTS_M[:3]], room.block((0.425, 0.440), (SHELF_HEIGHTS_M[3]+0.08, SHELF_HEIGHTS_M[3]+0.12), (first, last)))
    name_plate(room, q, middle, 'BRICK STORE')


def flows(room, q):
    dried, cooled, edge = q['dryer_at_m'], q['cold_plate_at_m'], q['along_m']
    arrow = lambda u, h, a, r, way: room.turned(a, (u, h, 0.0), 'a', [(r, -0.05*way), (0.004, 0.09*way)], 8)
    room.add('Flows', 'vapour', 'wst_vapour', room.rod([(0.78, DRYER_H_M+DRYER_R_M-0.02, dried), (0.78, 1.94, dried), (0.78, 1.94, cooled+0.20), (0.78, 1.84, cooled+0.20)], 0.055, 10), arrow(0.78, 1.94, (dried+cooled)/2, 0.10, -1))
    room.add('Flows', 'water', 'wst_water', room.rod([(0.52, 0.30, cooled-0.10), (0.42, 0.30, cooled-0.30), (0.42, 0.30, cooled-0.50), (0.42, WATER_H_M, cooled-0.50), (0.42, WATER_H_M, edge[0]+0.03)], 0.032, 8), arrow(0.42, WATER_H_M, -2.0, 0.07, -1))
    room.add('Flows', 'brine', 'wst_brine', room.rod([(0.98, BRINE_H_M, edge[0]+0.03), (0.98, BRINE_H_M, dried-0.18), (0.98, DRYER_H_M+0.40, dried-0.18)], 0.022, 8), arrow(0.98, BRINE_H_M, -1.0, 0.055, 1))
    room.add('Flows', 'chute', 'wst_waste', room.rod([(0.80, 0.60, q['bin_at_m']-0.40), (0.80, 0.60, dried+0.62), (0.80, 0.90, dried+0.40)], 0.075, 10))


def furnished(s):
    q = pd.params(s, PACK)
    room = ring_rooms.Room(s, ASM, q['bay'], *q['along_m'], 'waste bay of ring A: bin, dryer, cold plate, press and brick store, held on the tracks in floor and forward wall')
    for part in (frame, sealed_bin, dryer, cold_plate, press, brick_store, flows):
        part(room, q)
    return room


@pd.builder(ASM)
def waste_bay(s):
    return furnished(s).elements


pd.CHECKS[ASM] = lambda s, elements: ring_rooms.failures(s, furnished(s), pd.params(s, PACK))
