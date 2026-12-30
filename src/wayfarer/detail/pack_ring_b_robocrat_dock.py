"""Detail pack ring_b_robocrat_dock (docs/MODULES.md): the place where a Robocrat docks instead of sleeping, ring B at 15 degrees.

The Robocrat stands awake in its dock and faces the corridor: power in, heat out, clamps that hold it under thrust. Around it the room it made
its own: a shelf with its things, a seat for whoever visits, and the bench where it services its own body. Head and eyes are parts of their own,
so the walk can turn the one and light the other.
Owned with data/detail/ring_b_robocrat_dock.toml.
"""
import math

import production_detail as pd
import ring_fittings as fit
import ring_rooms

PACK, DOCK = 'ring_b_robocrat_dock', 'RB.DOCK.ROOM'
FUNCTION = "dock of a Robocrat: power, cooling and a place of its own; it does not switch off here"

BACK_BEHIND_M = 0.19


def robocrat(room, q):
    a, u = q['robocrat_at_m'], q['robocrat_u_m']
    shell, joint = [], []
    for side in (-0.115, 0.115):
        shell += [room.slab(a, (u-0.05, 0.105, side), (0.27, 0.075, 0.115)), fit.limb(room, a, u, side, [(0.045, 0.17), (0.070, 0.30), (0.058, 0.49)]),
                  fit.limb(room, a, u, side, [(0.062, 0.57), (0.086, 0.72), (0.078, 0.90)])]
        joint += [fit.ball(room, a, (u, 0.155, side), 0.040), fit.ball(room, a, (u, 0.53, side), 0.058)]
    shell += [room.slab(a, (u, 0.965, 0.0), (0.20, 0.13, 0.33)), room.slab(a, (u, 1.445, 0.0), (0.25, 0.23, 0.41)), room.slab(a, (u+0.005, 1.275, 0.0), (0.22, 0.19, 0.33))]
    joint += [fit.limb(room, a, u, 0.0, [(0.095, 1.02), (0.080, 1.09), (0.095, 1.17)]), fit.limb(room, a, u, 0.0, [(0.050, 1.55), (0.045, 1.66)])]
    for side in (-0.265, 0.265):
        joint += [fit.ball(room, a, (u, 1.485, side), 0.070), fit.ball(room, a, (u, 1.175, side*1.04), 0.048), room.slab(a, (u-0.01, 0.835, side*1.04), (0.085, 0.13, 0.045))]
        shell += [fit.limb(room, a, u, side*1.02, [(0.052, 1.21), (0.060, 1.34), (0.052, 1.44)]), fit.limb(room, a, u, side*1.04, [(0.036, 0.90), (0.054, 1.05), (0.046, 1.14)])]
    room.add('Robocrat_Body', 'shell', 'dock_shell', *shell, bevel=0.028)
    room.add('Robocrat_Body', 'joints', 'dock_joint', *joint)
    room.add('Robocrat_Body', 'woven_belt', 'dock_weave', room.slab(a, (u+0.005, 1.215, 0.0), (0.236, 0.055, 0.346)), room.slab(a, (u-0.118, 1.10, -0.11), (0.012, 0.20, 0.055)))
    room.add('Robocrat_Head', 'skull', 'dock_shell', fit.limb(room, a, u, 0.0, [(0.060, 1.655), (0.108, 1.69), (0.122, 1.78), (0.108, 1.865), (0.055, 1.905)], 24))
    room.add('Robocrat_Head', 'face', 'dock_joint', room.slab(a, (u-0.102, 1.785, 0.0), (0.045, 0.085, 0.165)), bevel=0.012)
    room.add('Robocrat_Head', 'ears', 'dock_weave', *[room.turned(a, (u, 1.785, 0.0), 'a', [(0.034, side-0.011), (0.034, side+0.011)], 16) for side in (-0.125, 0.125)])
    room.add('Robocrat_Eyes', 'eyes', 'dock_eye', *[room.turned(a, (u-0.130, 1.79, side), 'u', [(0.021, -0.005), (0.021, 0.005)], 18) for side in (-0.045, 0.045)])


def dock(room, q):
    a, u = q['robocrat_at_m'], q['robocrat_u_m']
    back = u+BACK_BEHIND_M
    room.add('Dock', 'back', 'panel_machinery', room.block((back, 1.30), (0.06, 2.12), (a-0.44, a+0.44)), bevel=0.02)
    room.add('Dock', 'step', 'frame_structural', room.block((u-0.27, 1.30), (0.0, 0.065), (a-0.50, a+0.50)))
    room.add('Dock', 'cushion', 'dock_weave', room.block((back-0.045, back), (1.18, 1.56), (a-0.17, a+0.17)), room.block((back-0.045, back), (0.88, 1.04), (a-0.15, a+0.15)))
    arms = [room.block((u-0.02, back), (h-0.03, h+0.03), (min(a+side, a+side+math.copysign(0.03, side)), max(a+side, a+side+math.copysign(0.03, side))))
            for h, reach in ((1.31, 0.355), (0.965, 0.340)) for side in (-reach, reach)]
    room.add('Dock_Clamps', 'arms', 'safety_orange', *arms)
    room.add('Dock_Power', 'cable', 'dock_copper', room.rod([(back, 1.72, a+0.30), (back-0.10, 1.66, a+0.27), (back-0.12, 1.50, a+0.12), (u+0.12, 1.46, a+0.08)], 0.014, 8))
    room.add('Dock_Cooling', 'cold', 'dock_cold', room.rod([(back, 0.76, a-0.30), (back-0.09, 0.80, a-0.24), (u+0.09, 0.95, a-0.08)], 0.013, 8))
    room.add('Dock_Cooling', 'warm', 'dock_warm', room.rod([(u+0.09, 1.00, a+0.08), (back-0.09, 0.84, a+0.24), (back, 0.76, a+0.32), (1.16, 0.76, a+0.50)], 0.013, 8))
    fins = [room.block((1.04, 1.29), (0.46, 1.50), (a+0.54+0.045*k, a+0.548+0.045*k)) for k in range(9)]
    room.add('Dock_Cooling', 'fins', 'dock_warm', *fins)
    room.add('Dock_Cooling', 'fin_rails', 'frame_structural', *[room.block((1.10, 1.24), (h-0.015, h+0.015), (a+0.52, a+0.93)) for h in (0.445, 1.515)])
    room.add('Dock', 'lamps', 'dock_lamp', room.block((back-0.012, back), (2.00, 2.04), (a-0.32, a+0.32)))
    room.add('Dock', 'lugs', 'safety_orange', *[room.fixing(1.20, 0.065, a+side) for side in (-0.47, 0.47)], *[room.fixing(1.39, h, a+side, True) for h in (0.30, 1.80) for side in (-0.35, 0.35)])


def own_things(room, q):
    """What it keeps: books, stones, a plant, a string instrument it is learning."""
    a0, a1 = q['shelf_m']
    wall = fit.wall_u(room)
    heights = (1.16, 1.56, 1.96)
    room.add('Own_Shelf', 'boards', 'dock_wood', *[room.block((1.14, wall), (h-0.022, h), (a0, a1)) for h in heights], *[room.block((1.14, wall), (1.14, 2.20), (a-0.012, a+0.012)) for a in (a0, a1)])
    room.add('Own_Shelf', 'rails', 'dock_copper', *[room.rod([(1.15, h+0.07, a0), (1.15, h+0.07, a1)], 0.006, 6) for h in heights])
    colours = {name: [] for name in ('dock_weave', 'dock_cold', 'dock_shell')}
    for k in range(13):
        h, wide = heights[0], 0.032+0.010*(k % 3)
        colours[list(colours)[k % 3]].append(room.slab(a0+0.08+0.052*k, (1.28, h+0.115+0.012*(k % 4), 0.0), (0.15, 0.23+0.024*(k % 4), wide)))
    for name, books in colours.items():
        room.add('Own_Shelf', f'books_{name}', name, *books)
    pot = a1-0.24
    room.add('Own_Shelf', 'pot', 'dock_weave', fit.limb(room, pot, 1.27, 0.0, [(0.055, heights[0]), (0.080, heights[0]+0.13)]))
    leaves = [room.rod([(1.27, heights[0]+0.12, pot), (1.27+0.08*math.cos(t), heights[0]+0.25+0.02*(k % 3), pot+0.13*math.sin(t))], 0.013, 5) for k, t in enumerate(math.tau*k/7 for k in range(7))]
    room.add('Own_Shelf', 'plant', 'dock_leaf', *leaves)
    room.add('Own_Shelf', 'stones', 'dock_joint', *[fit.ball(room, a0+0.18+0.17*k, (1.27, heights[1]+0.03+0.008*k, 0.0), 0.034+0.008*k, 10) for k in range(4)])
    neck = a1-0.34
    room.add('Own_Shelf', 'instrument', 'dock_wood', room.turned(neck-0.18, (1.29, heights[1]+0.15, 0.0), 'u', [(0.125, -0.035), (0.125, 0.035)], 20), room.block((1.25, 1.275), (heights[1]+0.13, heights[1]+0.17), (neck-0.08, neck+0.30)))
    room.add('Own_Shelf', 'lugs', 'safety_orange', *[room.fixing(1.39, 1.30, a, True) for a in (a0+0.10, a1-0.10)])
    middle = (a0+a1)/2
    room.add('Visitor_Seat', 'cushion', 'dock_weave', room.block((0.86, 1.28), (0.40, 0.47), (middle-0.62, middle+0.62)), bevel=0.02)
    room.add('Visitor_Seat', 'chest', 'dock_wood', room.block((0.88, 1.28), (0.05, 0.40), (middle-0.60, middle+0.60)))
    room.add('Visitor_Seat', 'lugs', 'safety_orange', *[room.fixing(0.81, 0.0, middle+side) for side in (-0.45, 0.45)])


def spare_arm(room, a, h):
    wall = fit.wall_u(room)
    at = lambda along: room.turned(a, (wall-0.10, h, 0.0), 'a', along, 16)
    room.add('Spare_Arm', 'shell', 'dock_shell', at([(0.036, -0.24), (0.056, -0.08), (0.048, 0.06)]))
    room.add('Spare_Arm', 'joints', 'dock_joint', fit.ball(room, a, (wall-0.10, h, 0.10), 0.048), room.slab(a, (wall-0.10, h, -0.31), (0.045, 0.085, 0.13)),
             *[room.slab(a, (wall-0.10, h+0.030-0.020*k, -0.415), (0.016, 0.014, 0.09)) for k in range(4)])
    room.add('Spare_Arm', 'hooks', 'dock_copper', *[room.block((wall-0.16, wall), (h-0.075, h-0.060), (a+d-0.010, a+d+0.010)) for d in (-0.18, 0.05)])


def service(room, q):
    a0, a1 = q['bench_m']
    middle, wall = (a0+a1)/2, fit.wall_u(room)
    fit.bench(room, 'service', (a0, a1), 0.88, 'dock_wood', 'panel_inhabited', 'frame_structural')
    fit.wall_panel(room, 'tools', 'panel_machinery', (1.16, 1.96), (a0, a1))
    spare_arm(room, middle-0.30, 1.72)
    tools = [room.rod([(wall-0.030, 1.62, middle+0.30+0.10*k), (wall-0.030, 1.62-0.16-0.03*(k % 2), middle+0.30+0.10*k)], 0.010+0.003*(k % 3), 8) for k in range(5)]
    room.add('Service_Tools', 'tools', 'dock_copper', *tools)
    room.add('Service_Tools', 'cups', 'dock_joint', *[room.turned(middle-0.62+0.17*k, (wall, 1.34, 0.0), 'u', [(0.050, -0.055), (0.050, -0.012)], 16) for k in range(8)])
    room.add('Service_Arm', 'arm', 'dock_joint', room.rod([(1.02, 2.40, a0-0.02), (1.02, 2.14, a0-0.02), (0.94, 2.06, a0+0.42), (0.98, 1.62, a0+0.60)], 0.026, 10))
    room.add('Service_Arm', 'joints', 'dock_shell', *[fit.ball(room, a, (u, h, 0.0), 0.044, 12) for u, h, a in ((1.02, 2.14, a0-0.02), (0.94, 2.06, a0+0.42), (0.98, 1.62, a0+0.60))])


def furnish(s):
    q = params(s)
    room = ring_rooms.Room(s, DOCK, q['bay'], *q['along_m'], FUNCTION)
    dock(room, q)
    robocrat(room, q)
    own_things(room, q)
    service(room, q)
    room.text('dock', 'dock_shell', 'ROBOCRAT DOCK', q['robocrat_u_m']+BACK_BEHIND_M-0.001, 2.078, q['robocrat_at_m'], 0.05)
    return room


def params(s):
    q = pd.params(s, PACK)
    return dict(q['room'], bay=q['bay'])


pd.builder(DOCK)(lambda s: furnish(s).elements)
pd.CHECKS[DOCK] = lambda s, elements: ring_rooms.failures(s, furnish(s), params(s))
