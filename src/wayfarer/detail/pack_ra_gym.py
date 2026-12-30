"""Detail pack ra_gym (docs/MODULES.md): RA75.GYM, the gym in the second part of the bay at 75 degrees of ring A (issue #400).

Built in the bay frame by room_frame. The run itself happens on the deck and out into the corridor, because only a runner on the deck adds to the
ring's turn or takes from it; on a belt the body keeps the ring's speed. So the start line and the board over it are the heart of the room, and the
belt runner stands beside them. Orange is with the turn (growing angle in ring A), blue against it. Owned with data/detail/ra_gym.toml.
"""
import math

import production_detail as pd
import room_frame

PACK, ASM = 'ra_gym', 'RA75.GYM'


def furnish(s):
    room = room_frame.Room(s, ASM, 'RAG', pd.params(s, PACK))
    _start_line(room)
    _run_board(room)
    _belt_runner(room)
    _flywheel(room)
    _wall_bars(room)
    _weights(room)
    return room


def _arrow(room, u, tip, tail, wide):
    """A flat arrow on the deck from tail to tip along the ring."""
    h = (0.0, room.params['line_h_m'])
    way = math.copysign(1.0, tip-tail)
    neck = tip-way*wide*0.9
    shaft = room.arc((u-wide*0.18, u+wide*0.18), h, tuple(sorted((tail, neck))))
    flat = [(tip, 0.0), (neck, wide/2), (neck, -wide/2)]
    corners = [room.point(u+across, high, along) for high in h for along, across in flat]
    return [shaft, room_frame.closed(corners, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])]


def _start_line(room):
    q = room.params
    start, h = q['start_a_m'], (0.0, q['line_h_m'])
    room.add('Start', 'Start_Line', 'rag_mark', 'start line of the run', room.arc((-0.16, 0.10), h, (start-0.03, start+0.03)), True)
    for name, material, way in (('With', 'rag_with', 1.0), ('Against', 'rag_against', -1.0)):
        arrows = [solid for k in range(3) for solid in _arrow(room, -0.03, start+way*(0.62+0.52*k), start+way*(0.22+0.52*k), 0.24)]
        room.add('Start', f'Run_{name}', material, f'deck arrows of the run {name.lower()} the turn', arrows, True)


def _run_board(room):
    """The board over the belt: the ring, a runner on it each way, and what a runner weighs."""
    q = room.params
    wide, tall = q['board_m'][0]/2, q['board_m'][1]
    back = q['room_u_m'][1]
    board = room.stand(back-0.05, q['belt_a_m'], h=q['board_h_m'])
    room.add('Run_Board', 'Run_Board', 'rag_board', 'board of the run', board.box((-wide, wide), (0.0, tall), (0.0, 0.05)))
    ring = [board.hoop((0.0, tall/2, -0.002), 0.235, 0.215, 0.004, sides=36)]
    room.add('Run_Board', 'Board_Ring', 'rag_mark', 'the ring on the board', ring, True)
    for name, material, way, weighs in (('With', 'rag_with', 1.0, '0.73 g'), ('Against', 'rag_against', -1.0, '0.32 g')):
        arc = [(24, 78), (102, 156)][way < 0]
        tip = math.radians(arc[0] if way > 0 else arc[1])
        head = [(radius*math.cos(tip-way*back), radius*math.sin(tip-way*back)) for radius, back in ((0.30, 0.26), (0.255, 0.0), (0.345, 0.0))]
        sweep = (arc[0]+(8 if way > 0 else 0), arc[1]-(8 if way < 0 else 0))
        marks = [board.hoop((0.0, tall/2-0.02, -0.002), 0.31, 0.29, 0.004, sides=48, sweep_deg=sweep), board.slab([(x, tall/2-0.02+h) for x, h in head], (-0.004, 0.0))]
        room.add('Run_Board', f'Board_{name}', material, f'the run {name.lower()} the turn', marks, True)
        room.write('Run_Board', f'Board_{name}_Weight', material, weighs, board, (way*0.49, tall/2+0.02, -0.005), 0.115)
        room.write('Run_Board', f'Board_{name}_Name', 'rag_mark', name.upper(), board, (way*0.49, tall/2-0.13, -0.005), 0.075)
    room.write('Run_Board', 'Board_Standing', 'rag_mark', '0.50 g', board, (0.0, tall/2, -0.005), 0.085)


def _belt_runner(room):
    q = room.params
    long, deep, top = q['belt_m'][0]/2, q['belt_m'][1]/2, q['belt_top_m']
    belt = room.stand(q['belt_u_m'], q['belt_a_m'])
    room.add('Belt_Runner', 'Belt', 'rag_belt', 'running belt',
             [belt.box((-long+0.08, long-0.08), (top-0.03, top), (-deep+0.09, deep-0.09))]
             + [belt.rod((x, top-0.045, -deep+0.09), (x, top-0.045, deep-0.09), 0.045, 12) for x in (-long+0.08, long-0.08)])
    room.add('Belt_Runner', 'Belt_Sides', 'rag_frame', 'sides of the belt runner on soft mounts',
             [belt.box((-long, long), (0.05, top+0.012), z) for z in ((-deep, -deep+0.08), (deep-0.08, deep))]
             + [belt.box((x-0.06, x+0.06), (0.05, 0.10), (-deep, deep)) for x in (-long+0.35, long-0.35)])
    room.add('Belt_Runner', 'Belt_Mounts', 'rag_pad', 'soft mounts: the ring does not feel the steps',
             [belt.rod((x, -0.01, z), (x, 0.052, z), 0.045, 8) for x in (-long+0.12, long-0.12) for z in (-deep+0.05, deep-0.05)])
    posts = q['posts_h_m']
    room.add('Belt_Runner', 'Belt_Posts', 'rag_frame', 'posts and bar of the belt runner',
             [belt.rod((long-0.12, 0.10, z), (long-0.02, posts, z), 0.022, 8) for z in (-deep+0.03, deep-0.03)]
             + [belt.rod((long-0.02, posts, -deep+0.03), (long-0.02, posts, deep-0.03), 0.018, 8)]
             + [belt.rod((-0.10, 0.15, z), (-0.10, 0.95, z), 0.020, 8) for z in (-deep+0.02, deep-0.02)], stops='whole')
    room.add('Belt_Runner', 'Harness', 'rag_strap', 'harness and its cords: without spin they are what presses the runner to the belt',
             [belt.rod((-0.10, 0.93, side*(deep-0.02)), (-0.10, 1.00, side*0.16), 0.010, 6) for side in (-1, 1)]
             + [belt.hoop((-0.10, 1.00, 0.0), 0.175, 0.160, 0.09, 'h', 18)])


def _flywheel(room):
    """Rowing and squats against a flywheel: half the weight, but the same inertia, so it works at every weight and without spin."""
    q = room.params
    radius = q['flywheel_r_m']
    machine = room.stand(0.93, q['flywheel_a_m'])
    room.add('Flywheel', 'Flywheel_Base', 'rag_frame', 'base of the flywheel machine',
             [machine.box((-0.42, 0.42), (-0.006, 0.07), (-0.33, 0.33)), machine.box((0.26, 0.42), (0.07, 0.95), (-0.07, 0.07)), machine.box((0.24, 0.44), (0.95, 1.00), (-0.10, 0.10))], stops='whole')
    room.add('Flywheel', 'Flywheel', 'rag_wheel', 'flywheel',
             [machine.hoop((0.34, 0.07+radius+0.05, side*0.12), radius, radius-0.075, 0.05, 'z', 20) for side in (-1, 1)]
             + [machine.box((0.34-0.02, 0.34+0.02), (0.13, 0.13+2*radius-0.02), (side*0.12-0.012, side*0.12+0.012)) for side in (-1, 1)]
             + [machine.rod((0.34, 0.07+radius+0.05, -0.16), (0.34, 0.07+radius+0.05, 0.16), 0.025, 8)])
    room.add('Flywheel', 'Flywheel_Strap', 'rag_strap', 'pull strap', [machine.rod((0.26, 0.90, 0.0), (-0.12, 0.78, 0.0), 0.011, 5), machine.rod((-0.12, 0.78, -0.24), (-0.12, 0.78, 0.24), 0.016, 8)])
    room.add('Flywheel', 'Flywheel_Hooks', 'rag_with', 'hooks that hold the bar', [machine.box((-0.16, -0.08), (0.07, 0.765), (z-0.012, z+0.012)) for z in (-0.20, 0.20)])
    room.add('Flywheel', 'Foot_Plates', 'rag_pad', 'foot plates with toe straps', [machine.box((-0.38, -0.22), (0.07, 0.085), z) for z in ((-0.29, -0.07), (0.07, 0.29))])


def _wall_bars(room):
    q = room.params
    first, last = q['bars_a_m']
    bars = room.stand(1.24, (first+last)/2)
    half = (last-first)/2
    heights = [0.20+q['bar_pitch_m']*k for k in range(11)]
    room.add('Wall_Bars', 'Bar_Stiles', 'rag_wood', 'stiles of the wall bars', [bars.box((x-0.02, x+0.02), (-0.004, 2.24), (-0.03, 0.06)) for x in (-half+0.02, half-0.02)], stops='whole')
    room.add('Wall_Bars', 'Bars', 'rag_wood', 'wall bars: a hold at every height, also without spin', [bars.rod((-half+0.02, h, 0.0), (half-0.02, h, 0.0), 0.018, 6) for h in heights])


def _weights(room):
    """Three balls, each in its own latched cup: they weigh half as much here and are as hard to stop as ever."""
    rack = room.stand(1.13, -0.02)
    room.add('Weights', 'Weight_Rack', 'rag_frame', 'latched rack for the weight balls',
             [rack.box((-0.15, 0.15), (h, h+0.02), (-0.15, 0.15)) for h in (0.12, 0.52, 0.86-0.02)] + [rack.box((x-0.015, x+0.015), (-0.004, 0.86), (0.12, 0.15)) for x in (-0.135, 0.135)], stops='whole')
    balls, bands = [], []
    for h, radius in ((0.14, 0.125), (0.54, 0.105)):
        balls.append(rack.turned((0.0, h-radius*0.09, 0.0), [(radius*math.sin(math.radians(t)), radius*(1-math.cos(math.radians(t)))) for t in (25, 50, 75, 105, 130, 155)], 14))
        band = (h+radius*0.85, h+radius*1.05)
        bands += [rack.box((-0.15, 0.15), band, (-0.15, -0.142))] + [rack.box((x-0.004, x+0.004), band, (-0.15, 0.12)) for x in (-0.146, 0.146)]
    room.add('Weights', 'Weight_Balls', 'rag_pad', 'weight balls', balls, True)
    room.add('Weights', 'Weight_Latches', 'rag_with', 'latch bands', bands)


@pd.builder(ASM)
def gym_elements(s):
    return furnish(s).elements


pd.CHECKS[ASM] = lambda s, els: room_frame.screen(furnish(s))
