"""Furniture and round shapes that several rooms of ring B share (ring_rooms.Room): benches, seats, wall panels, balls and lathe-turned limbs. Standard library only."""
import math

WALL_LINING_M = 0.0125
BELOW_THE_NAME_M = 1.97          # the ship hangs a bay's name above it
SPHERE_BANDS = 8


def wall_u(room):
    return room.bay['forward_u_m']-WALL_LINING_M


def ball(room, a, centre, radius, sides=16):
    steps = [math.pi*k/SPHERE_BANDS for k in range(1, SPHERE_BANDS)]
    return room.turned(a, centre, 'h', [(radius*math.sin(t), -radius*math.cos(t)) for t in steps], sides)


def limb(room, a, u, across, stations, sides=16):
    """An upright round limb: stations of (radius, height)."""
    return room.turned(a, (u, 0.0, across), 'h', stations, sides)


def wall_panel(room, name, material, height, along):
    wall = wall_u(room)
    room.add('Wall_Panel', name, material, room.block((wall-0.012, wall), height, along))


def bench(room, name, along, height, top, front, frame, depth=(0.92, 1.30)):
    """A bench on legs with drawers under its top, fixed to the deck."""
    a0, a1 = along
    family = f'Bench_{name}'
    room.add(family, 'top', top, room.block(depth, (height-0.035, height), along), room.block((depth[0]-0.012, depth[0]), (height-0.055, height+0.010), along))
    room.add(family, 'drawers', front, room.block((depth[0]+0.03, depth[1]-0.02), (height-0.30, height-0.05), (a0+0.04, a1-0.04)))
    legs = (a0+0.06, a1-0.06)
    room.add(family, 'legs', frame, *[room.block((u-0.02, u+0.02), (0.0, height-0.035), (a-0.02, a+0.02)) for a in legs for u in (depth[0]+0.05, depth[1]-0.05)])
    room.add(family, 'lugs', 'safety_orange', *[room.fixing(depth[0]+0.11, 0.0, a) for a in legs])


def seat(room, name, a, u, cushion, shell, strap):
    """A seat that faces the bow: spin presses the sitter down into it, thrust back into it."""
    family = f'Seat_{name}'
    room.add(family, 'cushions', cushion, room.slab(a, (u+0.02, 0.50, 0.0), (0.42, 0.08, 0.44), 4), room.slab(a, (u-0.225, 0.85, 0.0), (0.07, 0.60, 0.42), 8), bevel=0.02)
    room.add(family, 'shell', shell, room.slab(a, (u-0.272, 0.86, 0.0), (0.02, 0.70, 0.46), 8), room.slab(a, (u, 0.445, 0.0), (0.44, 0.02, 0.46), 4))
    room.add(family, 'straps', strap, *[room.slab(a, (u-0.186, 0.85, side), (0.012, 0.58, 0.04), 8) for side in (-0.11, 0.11)])
    room.add(family, 'base', 'panel_machinery', limb(room, a, u, 0.0, [(0.16, 0.05), (0.06, 0.10), (0.06, 0.435)], 14), room.block((u-0.17, u+0.17), (0.0, 0.05), (a-0.16, a+0.16)))
    room.add(family, 'lugs', 'safety_orange', *[room.fixing(u, 0.0, a+d) for d in (-0.21, 0.21)])
