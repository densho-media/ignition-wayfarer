"""Detail pack ring_b_signal_room (docs/MODULES.md): where the ship writes home, ring B at 30 degrees.

One line runs over the whole forward wall, the way of the light between the Earth and the ship. Before it stand two seats and a
desk with one key. The walk sends a spark along the line and turns the hands of the clock.
Owned with data/detail/ring_b_signal_room.toml.
"""
import math

import production_detail as pd
import ring_fittings as fit
import ring_rooms

PACK, SIGNAL = 'ring_b_signal_room', 'RB.SIGNAL.ROOM'
FUNCTION = 'signal room: laser link to the Earth, and the wait for its answer'


def light_way(room, q):
    wall, h, reach = fit.wall_u(room), q['way_height_m'], q['way_reach_m']
    fit.wall_panel(room, 'night', 'signal_night', (h-0.46, h+0.42), (-reach-0.52, reach+0.52))
    steps = 24
    along = [-reach+2*reach*k/steps for k in range(steps+1)]
    room.add('Light_Way', 'line', 'signal_line', room.rod([(wall-0.040, h, a) for a in along], 0.007, 6))
    room.add('Light_Way', 'marks', 'signal_line', *[room.block((wall-0.045, wall-0.012), (h-0.055, h+0.055), (a-0.004, a+0.004)) for a in along[2:-1:2]])
    stars = [(0.70*((k*0.754878) % 1.0)-0.36, -reach+0.25+(2*reach-0.5)*((k*0.569840) % 1.0)) for k in range(46)]
    room.add('Light_Way', 'stars', 'signal_star', *[room.turned(a, (wall-0.012, h+dh, 0.0), 'u', [(0.004+0.003*(k % 3), -0.004), (0.004+0.003*(k % 3), 0.0)], 6) for k, (dh, a) in enumerate(stars) if abs(dh) > 0.06])
    earth = -reach-0.22
    room.add('Way_Earth', 'sea', 'signal_sea', room.turned(earth, (wall-0.012, h, 0.0), 'u', [(0.135, -0.055), (0.185, -0.030), (0.200, 0.0)], 36))
    lands = [(0.055, -0.045, 0.058), (0.090, 0.025, 0.036), (-0.040, 0.050, 0.052), (-0.095, 0.020, 0.030), (-0.020, -0.088, 0.032)]
    room.add('Way_Earth', 'land', 'signal_land', *[room.turned(earth, (wall-0.012, h+dh, da), 'u', [(r, -0.060), (r, -0.050)], 9) for dh, da, r in lands])
    ship = reach+0.22
    room.add('Way_Ship', 'body', 'signal_shell', room.slab(ship, (wall-0.035, h, 0.0), (0.030, 0.034, 0.38)), room.slab(ship, (wall-0.035, h, -0.185), (0.032, 0.17, 0.020)),
             *[room.slab(ship, (wall-0.035, h, da), (0.032, 0.21, 0.018)) for da in (-0.09, -0.04)])
    room.add('Way_Ship', 'blades', 'signal_warm', room.slab(ship, (wall-0.032, h, 0.075), (0.020, 0.27, 0.080)))
    room.add('Way_Ship', 'engine', 'signal_warm', room.slab(ship, (wall-0.035, h, 0.185), (0.032, 0.075, 0.030)))


def desk(room, q):
    h = q['desk_height_m']
    fit.bench(room, 'signal', (-1.34, 1.34), h, 'signal_wood', 'signal_night', 'frame_structural')
    room.add('Signal_Console', 'boards', 'panel_machinery', *[room.slab(side, (1.13, h+0.085, 0.0), (0.26, 0.020, 0.74), 28) for side in (-0.74, 0.74)])
    room.add('Signal_Console', 'glass', 'signal_glass', *[room.slab(side, (1.125, h+0.098, 0.0), (0.21, 0.008, 0.66), 28) for side in (-0.74, 0.74)])
    room.add('Signal_Key', 'plate', 'signal_shell', room.turned(0.0, (1.07, h, 0.0), 'h', [(0.125, 0.0), (0.115, 0.022)], 32))
    room.add('Signal_Key', 'key', 'signal_warm', room.turned(0.0, (1.07, h, 0.0), 'h', [(0.075, 0.022), (0.075, 0.048), (0.060, 0.058)], 32))
    for side in (-1, 1):
        fit.seat(room, 'left' if side < 0 else 'right', side*q['seat_from_middle_m'], q['seat_u_m'], 'signal_cloth', 'signal_wood', 'signal_warm')


def telescope(room, q):
    """The spare of the laser telescopes that carry the ship's words, on its test stand."""
    a = -q['side_at_m']
    fit.bench(room, 'telescope', (a-0.60, a+0.60), 0.72, 'signal_wood', 'panel_inhabited', 'frame_structural')
    room.add('Laser_Telescope', 'barrel', 'signal_shell', room.turned(a, (1.10, 0.95, 0.0), 'a', [(0.095, -0.30), (0.105, -0.28), (0.105, 0.24), (0.120, 0.25), (0.120, 0.31)], 28))
    room.add('Laser_Telescope', 'lens', 'signal_glass', room.turned(a, (1.10, 0.95, 0.0), 'a', [(0.100, 0.31), (0.085, 0.318)], 28))
    room.add('Laser_Telescope', 'cradle', 'panel_machinery', *[room.slab(a, (1.10, 0.785, d), (0.18, 0.13, 0.035)) for d in (-0.17, 0.13)])


def letters(room, q):
    """Printed letters from home wait in their rack."""
    a = q['side_at_m']
    fit.bench(room, 'letters', (a-0.60, a+0.60), 0.72, 'signal_wood', 'panel_inhabited', 'frame_structural')
    room.add('Letter_Rack', 'rack', 'signal_wood', room.block((1.16, 1.28), (0.72, 0.735), (a-0.50, a+0.50)), *[room.block((1.16, 1.28), (0.72, 0.92), (a-0.50+0.25*k-0.006, a-0.50+0.25*k+0.006)) for k in range(5)])
    room.add('Letter_Rack', 'letters', 'signal_paper', *[room.slab(a, (1.20+0.022*(k % 3), 0.80+0.012*(k % 4), -0.375+0.25*(k//3)), (0.004, 0.13, 0.17), -9) for k in range(12)])


def furnish(s):
    q = params(s)
    room = ring_rooms.Room(s, SIGNAL, q['bay'], *q['along_m'], FUNCTION)
    light_way(room, q)
    desk(room, q)
    telescope(room, q)
    letters(room, q)
    return room


def params(s):
    q = pd.params(s, PACK)
    return dict(q['room'], bay=q['bay'])


pd.builder(SIGNAL)(lambda s: furnish(s).elements)
pd.CHECKS[SIGNAL] = lambda s, elements: ring_rooms.failures(s, furnish(s), params(s))
