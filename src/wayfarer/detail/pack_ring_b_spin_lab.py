"""Detail pack ring_b_spin_lab (docs/MODULES.md): where a falling ball misses the plumb line, ring B at 75 degrees, beside the ring exit.

An arm holds a ball over a scale that is let into the deck along the ring's turning. The arm slides on its column, a small wheel on the bench shows
the ring from outside. Nothing here is painted with the answer.
Owned with data/detail/ring_b_spin_lab.toml.
"""
import math

import production_detail as pd
import ring_fittings as fit
import ring_rooms

PACK, LAB = 'ring_b_spin_lab', 'RB.SPIN.LAB'
FUNCTION = 'spin lab: let a ball go and see that the floor, not the ball, goes round'


def scale_on_the_deck(room, q):
    a, u, reach = q['drop_at_m'], q['drop_u_m'], q['scale_reach_m']
    room.add('Deck_Scale', 'strip', 'spin_pale', *[room.block((u-0.11, u+0.11), (0.0, 0.007), (a+0.05*k, a+0.05*(k+1))) for k in range(-round(reach/0.05), round(reach/0.05))])
    marks = range(-round(reach/0.05), round(reach/0.05)+1)
    length = lambda k: 0.10 if k % 10 == 0 else 0.07 if k % 2 == 0 else 0.035
    room.add('Deck_Scale', 'marks', 'spin_dark', *[room.block((u-0.11, u-0.11+length(k)), (0.007, 0.008), (a+0.05*k-0.002, a+0.05*k+0.002)) for k in marks if k])
    room.add('Deck_Scale', 'under_the_ball', 'spin_mark', room.block((u-0.11, u+0.11), (0.007, 0.0085), (a-0.006, a+0.006)))


def drop_stand(room, q):
    a, u, h = q['drop_at_m'], q['drop_u_m'], q['arm_height_m']
    room.add('Drop_Stand', 'column', 'spin_brass', room.block((1.22, 1.28), (0.05, 2.34), (a-0.035, a+0.035)))
    room.add('Drop_Stand', 'foot', 'frame_structural', room.block((1.05, 1.30), (0.0, 0.05), (a-0.22, a+0.22)))
    room.add('Drop_Stand', 'marks', 'spin_dark', *[room.block((1.216, 1.22), (0.10*k-0.002, 0.10*k+0.002), (a-0.035, a-0.035+(0.05 if k % 5 == 0 else 0.025))) for k in range(2, 23)])
    room.add('Drop_Stand', 'lugs', 'safety_orange', *[room.fixing(1.10, 0.05, a+d) for d in (-0.17, 0.17)], room.fixing(1.39, 2.10, a, True))
    room.add('Drop_Arm', 'arm', 'spin_dark', room.slab(a, ((u+0.075+1.20)/2, h+0.055, 0.0), (1.20-u-0.075, 0.030, 0.040)), room.slab(a, (1.25, h+0.055, 0.0), (0.10, 0.10, 0.11)))
    room.add('Drop_Arm', 'jaws', 'spin_mark', room.hoop(a, (u, h+0.055, 0.0), 'h', 0.062, 0.013, 24, 8))


def small_wheel(room, q):
    """The ring from outside, as big as a table: floor outward, people with their heads to the middle."""
    a, h, r = q['wheel_at_m'], q['wheel_height_m'], q['wheel_radius_m']
    fit.bench(room, 'wheel', (a-0.46, a+0.46), 0.84, 'spin_wood', 'panel_inhabited', 'frame_structural')
    room.add('Wheel_Stand', 'stand', 'spin_brass', room.rod([(1.24, 0.84, a), (1.24, h, a)], 0.018, 10), room.rod([(1.24, h, a), (1.05, h, a)], 0.012, 10))
    room.add('Small_Wheel', 'rim', 'spin_pale', *[room.hoop(a, (u, h, 0.0), 'u', r+0.012, 0.014, 48, 6) for u in (1.02, 1.05, 1.08)])
    room.add('Small_Wheel', 'spokes', 'spin_dark', *[pd.rod(room.beside(a, 1.05, h, 0.0), room.beside(a, 1.05, h+r*math.cos(t), r*math.sin(t)), 0.007, 6) for t in (0.0, math.tau/3, 2*math.tau/3)])
    people = [math.tau*(k+0.5)/6 for k in range(6)]
    room.add('Small_Wheel', 'people', 'spin_mark', *[pd.rod(room.beside(a, 1.045, h+(r-0.005)*math.cos(t), (r-0.005)*math.sin(t)), room.beside(a, 1.045, h+(r-0.075)*math.cos(t), (r-0.075)*math.sin(t)), 0.013, 8) for t in people])


def balls(room, q):
    a = q['balls_at_m']
    fit.bench(room, 'balls', (a-0.46, a+0.46), 0.84, 'spin_wood', 'panel_inhabited', 'frame_structural')
    places = [-0.33, -0.13, 0.08, 0.30]
    for name, material, radii in (('light', 'spin_cork', (0.045, 0.0, 0.075, 0.0)), ('heavy', 'spin_dark', (0.0, 0.045, 0.0, 0.075))):
        room.add('Ball_Rack', name, material, *[fit.ball(room, a+d, (1.06, 0.855+r, 0.0), r) for d, r in zip(places, radii) if r])
    room.add('Ball_Rack', 'cups', 'spin_brass', *[room.hoop(a+d, (1.06, 0.850, 0.0), 'h', 0.034, 0.008, 18, 6) for d in places])


def furnish(s):
    q = params(s)
    room = ring_rooms.Room(s, LAB, q['bay'], *q['along_m'], FUNCTION)
    a0, a1 = q['along_m']
    fit.wall_panel(room, 'grid_ground', 'spin_pale', (1.12, fit.BELOW_THE_NAME_M), (a0+0.10, a1-0.10))
    wall = fit.wall_u(room)-0.012
    first, last = math.ceil((a0+0.10-q['drop_at_m'])/0.25), math.floor((a1-0.10-q['drop_at_m'])/0.25)
    room.add('Wall_Grid', 'lines', 'spin_line', *[room.block((wall-0.002, wall), (1.12, fit.BELOW_THE_NAME_M), (q['drop_at_m']+0.25*k-0.002, q['drop_at_m']+0.25*k+0.002)) for k in range(first, last+1)],
             *[room.block((wall-0.002, wall), (h-0.002, h+0.002), (a0+0.10, a1-0.10)) for h in (1.25, 1.50, 1.75)])
    scale_on_the_deck(room, q)
    drop_stand(room, q)
    small_wheel(room, q)
    balls(room, q)
    return room


def params(s):
    q = pd.params(s, PACK)
    return dict(q['room'], bay=q['bay'])


pd.builder(LAB)(lambda s: furnish(s).elements)
pd.CHECKS[LAB] = lambda s, elements: ring_rooms.failures(s, furnish(s), params(s))
