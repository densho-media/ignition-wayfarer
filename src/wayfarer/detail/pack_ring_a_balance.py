"""Detail pack ring_a_balance (docs/MODULES.md): RA.BAL, the balance bay of ring A at 135 degrees.

Seen from the corridor from left to right: the Workshop's water store, two pumps with a way to each of the three stores, and the ring's hub laid open on
a bench: magnet bearing, catch bearing, power gap and turning pipe. The hub is a model at no scale; its real ratings are OPEN. Each part is its own
object, so that the machine panel can point at it. Owned with data/detail/ring_a_balance.toml.
"""
import math

import production_detail as pd
import ring_rooms

PACK, ASM = 'ring_a_balance', 'RA.BAL'
WAYS = ('BERTHS', 'WORKSHOP', 'GARDEN')
WAY_HEIGHTS_M = (0.98, 1.20, 1.42)
PLATE_U_M = 0.26


def name_plate(room, q, a, title, h, u=PLATE_U_M):
    key = title.replace(' ', '_')
    room.add('Lettering_Plates', key, 'placard', room.slab(a, (u+0.006, h, 0.0), (0.012, 0.13, 0.055*len(title)+0.10)))
    room.text(key, 'gasket', title, u-0.001, h, a, q['name_height_m'])


def frame(room, q):
    first, last = q['frame_at_m'][0]-0.04, q['frame_at_m'][-1]+0.04
    beams = [room.block(u, (0.05, 0.13), (first, last)) for u in ((0.095, 0.155), (1.03, 1.09))]
    beams += [room.block((1.24, 1.30), h, (first, last)) for h in ((0.46, 0.54), (1.86, 1.94))]
    for a in q['frame_at_m']:
        width = (a-0.03, a+0.03)
        beams += [room.block((0.155, 1.30), (0.06, 0.12), width), room.block((1.24, 1.30), (0.12, 2.10), width)]
        beams += [room.block((1.30, 1.36), (h-0.03, h+0.03), width) for h in (0.50, 1.90)]
    room.add('Frame', 'beams', 'frame_structural', *beams)
    room.add('Frame', 'lugs', 'safety_orange', *[lug for a in q['frame_at_m'] for lug in (
        room.fixing(0.125, 0.0, a), room.fixing(1.06, 0.0, a), room.fixing(1.39, 0.50, a, True), room.fixing(1.39, 1.90, a, True))])


def water_store(room, q):
    a, r, (low, high) = q['store_at_m'], q['store_radius_m'], q['store_height_m']
    u = 0.72
    room.add('Water_Store', 'shell', 'rb_shell', room.turned(a, (u, 0.0, 0.0), 'h', [(0.30, low), (r, low+0.12), (r, high-0.12), (0.30, high)], 28))
    room.add('Water_Store', 'bands', 'rb_steel', *[room.turned(a, (u, h, 0.0), 'h', [(r+0.012, -0.03), (r+0.012, 0.03)], 28) for h in (0.44, 1.10, 1.76)])
    room.add('Water_Store', 'saddles', 'frame_structural', *[room.block((1.10, 1.26), (h-0.04, h+0.04), (a-0.20, a+0.20)) for h in (0.50, 1.88)])
    gauge_u = u-r-0.03
    room.add('Water_Store', 'gauge', 'rb_glass', room.rod([(gauge_u, 1.18, a), (gauge_u, 1.70, a)], 0.030, 10))
    room.add('Water_Store', 'level', 'rb_water', room.rod([(gauge_u, 0.50, a), (gauge_u, 1.18, a)], 0.030, 10))
    room.add('Water_Store', 'gauge_ends', 'rb_dark', *[room.block((gauge_u-0.04, u-r+0.04), (h-0.03, h+0.03), (a-0.045, a+0.045)) for h in (0.47, 1.73)])
    name_plate(room, q, a, 'WATER STORE', 1.88, u-r-0.035)


def pumps(room, q):
    a = q['pumps_at_m']
    room.add('Pumps', 'bench', 'panel_service', room.block((0.36, 1.16), (0.13, 0.30), (a-0.86, a+0.86)), bevel=0.01)
    room.add('Pumps', 'motors', 'rb_shell', *[room.turned(a+side, (0.70, 0.52, 0.0), 'a', [(0.13, 0.02), (0.16, 0.05), (0.16, 0.34), (0.10, 0.40)], 18) for side in (-0.78, 0.18)])
    room.add('Pumps', 'fins', 'rb_steel', *[room.turned(a+side+d, (0.70, 0.52, 0.0), 'a', [(0.185, -0.006), (0.185, 0.006)], 18) for side in (-0.78, 0.18) for d in (0.10, 0.16, 0.22, 0.28)])
    room.add('Pumps', 'housings', 'rb_water', *[room.turned(a+side, (0.70, 0.52, 0.0), 'a', [(0.20, 0.42), (0.20, 0.56)], 22) for side in (-0.78, 0.18)])
    room.add('Pumps', 'feet', 'frame_structural', *[room.block((0.60, 0.80), (0.30, 0.38), (a+side+0.06, a+side+0.32)) for side in (-0.78, 0.18)])


def ways(room, q):
    a, store_edge = q['pumps_at_m'], q['store_at_m']-q['store_radius_m']+0.03
    left, right = a+0.67, a-0.29
    room.add('Ways', 'riser', 'rb_water', room.rod([(0.70, 0.72, right), (0.70, 1.55, right)], 0.045, 10), room.rod([(0.70, 0.72, left), (0.70, 1.55, left)], 0.045, 10),
             *[room.rod([(0.70, h, right-0.38), (0.70, h, left+0.16)], 0.032, 10) for h in WAY_HEIGHTS_M],
             room.rod([(0.70, WAY_HEIGHTS_M[1], left+0.16), (0.70, WAY_HEIGHTS_M[1], store_edge)], 0.032, 10),
             room.rod([(0.70, WAY_HEIGHTS_M[2], left+0.16), (1.18, WAY_HEIGHTS_M[2], left+0.16), (1.18, 2.24, left+0.16), (1.18, 2.24, q['along_m'][1]-0.03)], 0.032, 10),
             room.rod([(0.70, WAY_HEIGHTS_M[0], right-0.38), (1.18, WAY_HEIGHTS_M[0], right-0.38), (1.18, 2.24, right-0.38), (1.18, 2.24, q['along_m'][0]+0.03)], 0.032, 10))
    room.add('Ways', 'holders', 'rb_steel', *[room.block((1.15, 1.21), (2.10, 2.20), (at-0.03, at+0.03)) for at in q['frame_at_m'] if abs(at-a) > 1.0])
    room.add('Valves', 'bodies', 'rb_shell', *[room.block((0.62, 0.78), (h-0.06, h+0.06), (a+0.10, a+0.28)) for h in WAY_HEIGHTS_M])
    room.add('Valves', 'wheels', 'safety_orange', *[room.hoop(a+0.19, (0.52, h, 0.0), 'u', 0.075, 0.012, 18, 6) for h in WAY_HEIGHTS_M],
             *[room.slab(a+0.19, (0.52, h, 0.0), (0.012, 0.14, 0.018), 0.0) for h in WAY_HEIGHTS_M], *[room.rod([(0.52, h, a+0.19), (0.63, h, a+0.19)], 0.012, 6) for h in WAY_HEIGHTS_M])
    for title, h in zip(WAYS, WAY_HEIGHTS_M):
        room.add('Lettering_Plates', title, 'placard', room.slab(a-0.02, (0.60, h, -0.30), (0.012, 0.12, 0.50)))
        room.text(title, 'gasket', title, 0.593, h, a-0.32, q['name_height_m'])
    name_plate(room, q, a+0.19, 'PUMPS', 0.215, 0.345)


def ring_plan(room, q):
    a, h, u = q['pumps_at_m'], 1.78, 0.50
    room.add('Ring_Plan', 'plate', 'panel_machinery', room.slab(a, (u+0.02, h, 0.0), (0.02, 0.50, 0.66)), room.block((u+0.03, 1.24), (h-0.03, h+0.03), (a-0.03, a+0.03)), bevel=0.008)
    room.add('Ring_Plan', 'ring', 'placard', room.hoop(a, (u, h, 0.0), 'u', 0.20, 0.012, 36, 6), room.hoop(a, (u, h, 0.0), 'u', 0.05, 0.010, 18, 6))
    room.add('Ring_Plan', 'sign_arms', 'bracket', *[room.block((0.36, 1.26), (2.10, 2.13), (a+side-0.015, a+side+0.015)) for side in (-0.30, 0.30)],
             *[room.block((1.24, 1.26), (1.94, 2.13), (a+side-0.015, a+side+0.015)) for side in (-0.30, 0.30)])
    around = [(math.cos(math.tau*k/3), math.sin(math.tau*k/3)) for k in range(3)]
    room.add('Ring_Plan', 'stores', 'rb_water', *[room.turned(a, (u, h+0.165*up, 0.165*along), 'u', [(0.045, -0.02), (0.045, 0.008)], 16) for up, along in around])


def hub(room, q):
    (first, last), h, u = q['hub_from_to_m'], q['hub_height_m'], q['hub_u_m']
    pitch = (last-first)/4
    magnet, catch, power, pipe = (last-pitch*(k+0.5) for k in range(4))
    middle = (first+last)/2
    room.add('Hub_Bench', 'bench', 'panel_service', room.block((0.36, 1.16), (0.13, 0.62), (first, last)), bevel=0.01)
    room.add('Hub_Bench', 'stands', 'frame_structural', *[room.block((u-0.05, u+0.05), (0.62, h), (a-0.025, a+0.025)) for a in (first+0.02, (catch+power)/2, last-0.02)])
    room.add('Hub_Shaft', 'still_axle', 'rb_steel', room.rod([(u, h, first+0.01), (u, h, pipe+0.17)], 0.10, 18), room.rod([(u, h, power+0.05), (u, h, last-0.01)], 0.10, 18))

    room.add('Magnet_Bearing', 'coils', 'rb_magnet', *[room.slab(magnet, (u+0.185*math.cos(t), h+0.185*math.sin(t), 0.0), (0.10, 0.10, 0.20)) for t in (k*math.tau/8 for k in range(8))])
    room.add('Magnet_Bearing', 'ring', 'rb_steel', *[room.hoop(magnet+d, (u, h, 0.0), 'a', 0.29, 0.022, 32, 6) for d in (-0.11, 0.0, 0.11)])

    room.add('Catch_Bearing', 'races', 'rb_steel', *[room.hoop(catch+d, (u, h, 0.0), 'a', r, 0.016, 28, 6) for d in (-0.05, 0.05) for r in (0.135, 0.265)])
    room.add('Catch_Bearing', 'balls', 'safety_orange', *[room.turned(catch, (u+0.20*math.cos(t), h+0.20*math.sin(t), 0.0), 'a', [(0.012, -0.043), (0.034, -0.026), (0.043, 0.0), (0.034, 0.026), (0.012, 0.043)], 10) for t in (k*math.tau/12 for k in range(12))])

    room.add('Power_Gap', 'coils', 'rb_copper', *[room.hoop(power+d, (u, h, 0.0), 'a', r, 0.020, 28, 6) for d in (-0.05, 0.05) for r in (0.15, 0.20, 0.25)])
    room.add('Power_Gap', 'plates', 'rb_dark', *[room.turned(power+d, (u, h, 0.0), 'a', [(0.29, -0.012), (0.29, 0.012)], 28) for d in (-0.085, 0.085)])
    room.add('Power_Gap', 'cables', 'rb_copper', *[room.rod([(u, h-0.24, power+d), (u, h-0.24, power+2.2*d), (u, 0.62, power+2.2*d)], 0.016, 6) for d in (-0.085, 0.085)])

    room.add('Turning_Pipe', 'sleeves', 'rb_shell', *[room.turned(pipe+d, (u, h, 0.0), 'a', [(0.17, -0.035), (0.17, 0.035)], 24) for d in (-0.13, 0.0, 0.13)])
    room.add('Turning_Pipe', 'seals', 'safety_orange', *[room.hoop(pipe+d, (u, h, 0.0), 'a', 0.17, 0.010, 24, 6) for d in (-0.065, 0.065)])
    room.add('Turning_Pipe', 'water', 'rb_water', room.rod([(u, h+0.15, pipe), (u, h+0.40, pipe), (1.18, h+0.40, pipe)], 0.032, 10), room.rod([(u, 0.62, pipe), (u, h-0.15, pipe)], 0.032, 10))
    for a, title in ((magnet, 'MAGNETS'), (catch, 'CATCHER'), (power, 'POWER'), (pipe, 'WATER')):
        name_plate(room, q, a, title, 0.40, 0.345)
    name_plate(room, q, middle, 'HUB OF THE RING', 1.90)
    room.add('Lettering_Plates', 'hub_arm', 'bracket', room.block((PLATE_U_M+0.012, 1.26), (1.87, 1.91), (middle-0.02, middle+0.02)))


def furnished(s):
    q = pd.params(s, PACK)
    room = ring_rooms.Room(s, ASM, q['bay'], *q['along_m'], 'balance bay of ring A: water store, pumps and the opened hub, held on the tracks in floor and forward wall')
    for part in (frame, water_store, pumps, ways, ring_plan, hub):
        part(room, q)
    return room


@pd.builder(ASM)
def balance_bay(s):
    return furnished(s).elements


pd.CHECKS[ASM] = lambda s, elements: ring_rooms.failures(s, furnished(s), pd.params(s, PACK))
