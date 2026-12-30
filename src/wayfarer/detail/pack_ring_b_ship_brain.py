"""Detail pack ring_b_ship_brain (docs/MODULES.md): the computers that feel the ship, ring B at 45 degrees, behind the bay's clear front.

A drawing of the ship runs along the wall with a feeling point on each part. From every point a fibre runs to the three thinkers in the middle, which
count as one only when they agree. A repair crawler waits beside them: feeling is the brain's, mending is not.
Owned with data/detail/ring_b_ship_brain.toml.
"""
import math

import production_detail as pd
import ring_fittings as fit
import ring_rooms

PACK, BRAIN = 'ring_b_ship_brain', 'RB.BRAIN.MACHINE'
FUNCTION = 'ship brain: three computers that compare what the sensors of the whole ship feel; it reports and repairs nothing'
CLS = 'ENGINEERING_FLEXIBLE'


def ship_on_the_wall(room, q):
    wall, h, half = fit.wall_u(room), q['ship_height_m'], q['ship_half_length_m']
    fit.wall_panel(room, 'dark', 'brain_dark', (1.05, fit.BELOW_THE_NAME_M), (-half-0.35, half+0.35))
    u, at = wall-0.055, lambda share: share*half
    flat = lambda share, up, tall, wide: room.slab(at(share), (u, h+up, 0.0), (0.045, tall, wide))
    room.add('Ship_Model', 'spine', 'brain_ship', room.block((u-0.018, u+0.018), (h-0.018, h+0.018), (at(-0.92), at(0.90))))
    room.add('Ship_Model', 'shield', 'brain_ship', flat(-0.97, 0.0, 0.60, 0.07), flat(-0.92, 0.0, 0.30, 0.05))
    room.add('Ship_Model', 'rings', 'brain_ring', *[flat(share, up, 0.12, 0.13) for share in (-0.62, -0.50) for up in (-0.24, 0.24)], *[flat(share, 0.0, 0.48, 0.022) for share in (-0.62, -0.50)])
    room.add('Ship_Model', 'tanks', 'brain_ship', *[flat(0.02+0.17*k, up, 0.085, 0.36) for k in range(3) for up in (-0.075, 0.075)])
    room.add('Ship_Model', 'blades', 'brain_warm', *[flat(0.62, up, 0.20, 0.62) for up in (-0.20, 0.20)])
    room.add('Ship_Model', 'engine', 'brain_ship', *[flat(0.96, up, 0.12, 0.17) for up in (-0.09, 0.09)])


def nerves(room, q):
    """One feeling point and one fibre for each part: along the ship as a share of its half length, and up from its middle."""
    wall, h, half = fit.wall_u(room), q['ship_height_m'], q['ship_half_length_m']
    points = [(share*half, up) for share, up in q['feels_at']]
    u = wall-0.092
    room.add('Feeling_Points', 'points', 'brain_nerve', *[room.turned(a, (u, h+up, 0.0), 'u', [(0.026, -0.010), (0.026, 0.010)], 16) for a, up in points])
    thinkers = q['thinkers_at_m']
    fibres = []
    for a, up in points:
        to = min(thinkers, key=lambda t: abs(t-a*0.4))
        lane = 1.02+0.007*len(fibres)
        over = to+a*0.03
        fibres += [room.rod([(u, h+up, a), (u, lane, a), (u, lane, over)], 0.006, 5), room.rod([(u, lane, over), (q['thinker_u_m'], lane, over), (q['thinker_u_m'], q['thinker_top_m'], to)], 0.006, 5)]
    room.add('Nerves', 'fibres', 'brain_nerve', *fibres)


def thinkers(room, q):
    u, top = q['thinker_u_m'], q['thinker_top_m']
    for k, a in enumerate(q['thinkers_at_m']):
        family = f'Thinker_{k+1}'
        plates = [room.turned(a, (u, 0.22+0.072*j, 0.0), 'h', [(0.17, 0.0), (0.185, 0.008), (0.185, 0.030), (0.17, 0.038)], 28) for j in range(int((top-0.30)/0.072))]
        room.add(family, 'plates', 'brain_glass', *plates)
        room.add(family, 'heart', 'brain_nerve', fit.limb(room, a, u, 0.0, [(0.070, 0.17), (0.070, top-0.05)], 16))
        room.add(family, 'posts', 'brain_brass', *[fit.limb(room, a, u+0.20*math.cos(t), 0.20*math.sin(t), [(0.009, 0.14), (0.009, top-0.02)], 8) for t in (0.6, 2.2, 4.1, 5.7)])
        room.add(family, 'caps', 'panel_machinery', fit.limb(room, a, u, 0.0, [(0.24, 0.05), (0.22, 0.14)], 28), fit.limb(room, a, u, 0.0, [(0.21, top-0.05), (0.18, top)], 28))
        room.add(family, 'foot', 'frame_structural', room.block((u-0.27, u+0.27), (0.0, 0.05), (a-0.25, a+0.25)))
        room.add(family, 'lugs', 'safety_orange', *[room.fixing(u+d, 0.05, a+0.20) for d in (-0.21, 0.21)])


def racks(room, q):
    """Memory and switching on both sides, each drawer to be pulled out alone."""
    for k, (a0, a1) in enumerate(q['racks_m']):
        family = f'Memory_{k+1}'
        room.add(family, 'case', 'panel_machinery', room.block((0.62, 1.28), (0.06, 0.92), (a0, a1)))
        drawers = [(row, col) for row in range(5) for col in range(2)]
        wide = (a1-a0)/2
        room.add(family, 'drawers', 'brain_dark', *[room.block((0.600, 0.62), (0.10+0.162*row, 0.245+0.162*row), (a0+wide*col+0.015, a0+wide*(col+1)-0.015)) for row, col in drawers])
        room.add(family, 'lights', 'brain_nerve', *[room.block((0.592, 0.600), (0.165+0.162*row, 0.180+0.162*row), (a0+wide*col+0.05, a0+wide*col+0.05+0.05*(1+(row+2*col) % 4))) for row, col in drawers])
        room.add(family, 'lugs', 'safety_orange', *[room.fixing(0.95, 0.0, a) for a in (a0+0.05, a1-0.05)])
    ends = q['racks_m'][0][0], q['racks_m'][-1][1]
    middles = [ends[0]+(ends[1]-ends[0])*k/8 for k in range(9)]
    room.add('Brain_Cooling', 'cold', 'brain_cold', room.rod([(1.32, 0.18, a) for a in middles], 0.024, 8))
    room.add('Brain_Cooling', 'warm', 'brain_warm', room.rod([(1.32, 0.30, a) for a in middles], 0.024, 8))


def crawler(room, q):
    a, u = q['crawler_at_m'], 0.20
    room.add('Repair_Crawler', 'body', 'brain_brass', room.slab(a, (u, 0.34, 0.0), (0.20, 0.085, 0.32)), bevel=0.02)
    room.add('Repair_Crawler', 'legs', 'brain_ship', *[room.rod([(u+side*0.09, 0.34, a+d), (u+side*0.17, 0.42, a+d*1.25), (u+side*0.15, 0.255, a+d*1.5)], 0.011, 6) for side in (-1, 1) for d in (-0.12, 0.0, 0.12)])
    room.add('Repair_Crawler', 'eye', 'brain_warm', fit.ball(room, a, (u-0.03, 0.395, -0.10), 0.030, 12))
    room.add('Repair_Crawler', 'arm', 'brain_ship', room.rod([(u, 0.38, a+0.10), (u-0.02, 0.50, a+0.12), (u-0.06, 0.47, a+0.24)], 0.012, 6))
    room.add('Repair_Crawler', 'perch', 'panel_machinery', room.block((u-0.18, u+0.18), (0.05, 0.245), (a-0.24, a+0.24)))
    room.add('Repair_Crawler', 'lugs', 'safety_orange', *[room.fixing(u, 0.0, a+d) for d in (-0.18, 0.18)])


def furnish(s):
    q = params(s)
    room = ring_rooms.Room(s, BRAIN, q['bay'], *q['along_m'], FUNCTION, CLS)
    ship_on_the_wall(room, q)
    nerves(room, q)
    thinkers(room, q)
    racks(room, q)
    crawler(room, q)
    return room


def params(s):
    q = pd.params(s, PACK)
    return dict(q['machine'], bay=q['bay'])


pd.builder(BRAIN)(lambda s: furnish(s).elements)
pd.CHECKS[BRAIN] = lambda s, elements: ring_rooms.failures(s, furnish(s), params(s))
