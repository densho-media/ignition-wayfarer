"""MACHINE-BAYS: the open frame, the name plates and the small shapes that the machine bays of the habitat rings share (ring_rooms). Standard library only."""
import math

import ring_rooms

FLOOR_BEAMS_U_M = (0.125, 1.06)
FRONT_POST_U_M, BACK_POST_U_M = (0.30, 0.35), (1.20, 1.25)
POST_FOOT_M, POST_HEAD_M = 0.13, 2.11
BEAM_HALF_M = 0.025
WALL_LUGS_H_M = (0.50, 1.90)
PLATE_U_M, PLATE_H_M = 0.285, 2.03


def frame(room, at_m):
    """Posts at at_m on two floor beams, held on the bay's tracks in floor and forward wall."""
    ends = (min(at_m)-0.04, max(at_m)+0.04)
    beams = [room.block((u-0.03, u+0.03), (0.05, POST_FOOT_M), ends) for u in FLOOR_BEAMS_U_M]
    beams += [room.block(u, (POST_HEAD_M, POST_HEAD_M+0.06), ends) for u in (FRONT_POST_U_M, BACK_POST_U_M)]
    for a in at_m:
        width = (a-BEAM_HALF_M, a+BEAM_HALF_M)
        beams += [room.block(u, (POST_FOOT_M, POST_HEAD_M), width) for u in (FRONT_POST_U_M, BACK_POST_U_M)]
        beams += [room.block((0.155, 1.03), (0.06, 0.12), width), room.block((1.09, 1.25), (0.06, POST_FOOT_M), width), room.block((0.35, 1.20), (2.115, 2.165), width)]
        beams += [room.block((1.25, 1.36), (h-BEAM_HALF_M, h+BEAM_HALF_M), width) for h in WALL_LUGS_H_M]
    room.add('Frame', 'beams', 'frame_structural', *beams)
    room.add('Frame', 'lugs', 'safety_orange', *[lug for a in at_m for lug in (
        *[room.fixing(u, 0.0, a) for u in FLOOR_BEAMS_U_M], *[room.fixing(1.39, h, a, True) for h in WALL_LUGS_H_M])])


def name_plate(room, a, title, letters_m):
    key = title.replace(' ', '_')
    room.add('Lettering_Plates', key, 'placard', room.slab(a, (PLATE_U_M, PLATE_H_M, 0.0), (0.012, 0.14, 0.73*letters_m*len(title)+0.12)))
    room.text(key, 'gasket', title, PLATE_U_M-0.007, PLATE_H_M, a, letters_m)


def hand_wheel(room, a, u, h, radius_m):
    """A stop valve's wheel on its stem, turned from the corridor."""
    spokes = [room.slab(a, (u, h, 0.0), size) for size in ((0.014, 2*radius_m, 0.022), (0.014, 0.022, 2*radius_m))]
    return [room.hoop(a, (u, h, 0.0), 'u', radius_m, 0.014, 20), room.turned(a, (u, h, 0.0), 'u', [(0.03, -0.012), (0.03, 0.012)], 12), *spokes]


def arrow(room, a, u, h, radius_m, way):
    """Which way a pipe along the ring runs: way 1 toward growing a, -1 toward falling a."""
    return room.turned(a, (u, h, 0.0), 'a', [(radius_m, -0.05*way), (0.004, 0.09*way)], 8)


def drum(room, a, centre, axis, radius_m, half_m, shoulder_m=0.06, sides=20):
    """A closed vessel with rounded ends about an axis through centre."""
    return room.turned(a, centre, axis, [(0.55*radius_m, -half_m), (radius_m, shoulder_m-half_m), (radius_m, half_m-shoulder_m), (0.55*radius_m, half_m)], sides)


def fan_wheel(room, a, u, h, radius_m, blades=9):
    _, up, along = room.axes(a)
    middle = room.beside(a, u, h, 0.0)
    out = []
    for k in range(blades):
        angle = math.tau*k/blades
        reach = tuple(up[i]*math.cos(angle)+along[i]*math.sin(angle) for i in range(3))
        side = ring_rooms.pd.cross((1.0, 0.0, 0.0), reach)
        chord = tuple(0.5*(1.0, 0.0, 0.0)[i]+0.866*side[i] for i in range(3))
        out.append(ring_rooms.pd.box(tuple(middle[i]+0.55*radius_m*reach[i] for i in range(3)), (reach, chord, ring_rooms.pd.cross(reach, chord)), (0.72*radius_m, 0.28*radius_m, 0.008)))
    return out+[room.turned(a, (u, h, 0.0), 'u', [(0.03, -0.09), (0.18*radius_m, -0.055), (0.2*radius_m, 0.03)], 16)]
