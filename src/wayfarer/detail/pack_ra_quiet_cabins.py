"""Detail pack ra_quiet_cabins (docs/MODULES.md): RA15.QUIET, three quiet cabins in the bay at 15 degrees of ring A (issue #400).

Built in the bay frame by room_frame. Each cabin has a sliding door of its own family (`Door_1` to `Door_3`), so that the walk can close it, a front that carries its sign (`Front_1` to `Front_3`), a bed on four
soft mounts, a lee board and two straps for thrust and for the ring at rest, lined walls and a shelf. Owned with data/detail/ra_quiet_cabins.toml.
"""
import math

import production_detail as pd
import room_frame

PACK, ASM = 'ra_quiet_cabins', 'RA15.QUIET'


def cabins(q):
    """(from, to) along the ring of each cabin between its walls."""
    half = q['wall_m']/2
    edges = [q['room_a_m'][0], *(edge for wall in q['cabin_walls_a_m'] for edge in (wall-half, wall+half)), q['room_a_m'][1]]
    return list(zip(edges[::2], edges[1::2]))


def furnish(s):
    q = pd.params(s, PACK)
    room = room_frame.Room(s, ASM, 'RAQ', q)
    high = q['room_high_m']
    for number, wall in enumerate(q['cabin_walls_a_m'], 1):
        rail, thick = q['rail_h_m'], (wall-q['wall_m']/2, wall+q['wall_m']/2)
        room.add('Walls', f'Wall_{number}', 'raq_wall', 'cabin wall, two skins with a gap',
                 [room.arc((q['front_u_m'][1], q['rail_from_u_m']), (0.0, high), thick), room.arc((q['rail_from_u_m'], q['room_u_m'][1]), (0.0, rail[0]), thick),
                  room.arc((q['rail_from_u_m'], q['room_u_m'][1]), (rail[1], high), thick)], stops='whole')
    for number, (start, stop) in enumerate(cabins(q), 1):
        _front(room, number, start, stop)
        _door(room, number, start, stop)
        _bed(room, number, start, stop)
        _fittings(room, number, start, stop)
    return room


def _door_edges(q, start, stop):
    first = (start+stop)/2+q['door_from_middle_m']
    return first, first+q['door_clear_m'][0]


def _front(room, number, start, stop):
    q, family = room.params, f'Front_{number}'
    u, high, (first, last), top = q['front_u_m'], q['room_high_m'], _door_edges(q, start, stop), q['door_clear_m'][1]
    room.add(family, f'Front_{number}', 'raq_wall', 'cabin front towards the corridor',
             [room.arc(u, (0.0, high), (start, first)), room.arc(u, (0.0, high), (last, stop)), room.arc(u, (top, high), (first, last))], stops='each')
    face = (u[0]-0.006, u[1]+0.004)
    room.add(family, f'Door_Seal_{number}', 'raq_seal', 'soft seal round the door opening',
             [room.arc(face, (0.0, top), (first-0.03, first)), room.arc(face, (0.0, top), (last, last+0.03)), room.arc(face, (top, top+0.03), (first-0.03, last+0.03))])
    sign = room.stand(u[0], (start+first)/2)
    room.add(family, f'Front_Panel_{number}', 'raq_quilt', 'padded panel on the cabin front',
             room.arc((u[0]-0.008, u[0]), (0.14, 1.00), (start+0.05, first-0.07)), True)
    moon = [(0.09*math.cos(t), 0.09*math.sin(t)) for t in (math.radians(60+240*k/12) for k in range(13))]
    moon += [(0.045+0.0795*math.cos(t), 0.0795*math.sin(t)) for t in (math.radians(281-202*k/10) for k in range(1, 10))]
    room.add(family, f'Moon_{number}', 'raq_lamp', 'sign of a sleeping place', sign.slab([(0.24+x, 1.42+h) for x, h in moon], (-0.003, 0.0)), True)
    room.write(family, f'Number_{number}', 'raq_mark', str(number), sign, (-0.06, 1.42, -0.001), q['sign_m'])
    room.write(family, f'Sign_{number}', 'raq_mark', 'QUIET', sign, (0.0, 1.16, -0.001), q['sign_m']*0.6)


def _door(room, number, start, stop):
    """The leaf stands open, behind the front beside its opening."""
    q = room.params
    first, last = _door_edges(q, start, stop)
    wide, inner = last-first+0.04, q['front_u_m'][1]+0.006
    u, a = (inner, inner+q['door_leaf_m']), (first-wide+0.02, first+0.02)
    family = f'Door_{number}'
    room.add(family, f'Door_{number}', 'raq_door', 'sliding cabin door, open', room.arc(u, (0.008, q['door_clear_m'][1]+0.03), a), bevel_m=0.004, stops='whole')
    pull = room.stand(u[1], a[1]-0.09)
    room.add(family, f'Door_Pull_{number}', 'raq_frame', 'door pull',
             [pull.rod((0.0, 0.92, 0.018), (0.0, 1.22, 0.018), 0.009), pull.box((-0.012, 0.012), (0.93, 0.96), (0.0, 0.018)), pull.box((-0.012, 0.012), (1.18, 1.21), (0.0, 0.018))])
    room.add(family, f'Door_Latch_{number}', 'raq_mount', 'latch that holds the door under thrust and without spin', pull.box((-0.05, 0.05), (1.28, 1.35), (0.0, 0.014)))
    track = q['door_clear_m'][1]+0.032
    room.add('Walls', f'Door_Track_{number}', 'raq_frame', 'door track', [room.arc((q['front_u_m'][1], u[1]+0.012), (track, track+0.035), (a[0], last+0.02)),
                                                                        room.arc((u[1]+0.001, u[1]+0.012), (0.0, 0.010), (a[0], last+0.02))])


def _bed(room, number, start, stop):
    q = room.params
    long, deep = q['bed_m'][0]/2, q['bed_m'][1]/2
    bed = room.stand(q['bed_u_m'], (start+stop)/2)
    radius, mount_h = q['mount_m']
    top, soft = q['bed_top_m'], q['bed_top_m']+q['mattress_m']
    family = f'Bed_{number}'
    corners = [(x, z) for x in (-long+0.16, long-0.16) for z in (-deep+0.11, deep-0.11)]
    room.add('Fittings', f'Soft_Mounts_{number}', 'raq_mount', 'soft mounts between the bed and the deck',
             [bed.rod((x, h, z), (x, h+0.030, z), radius*wide, 6) for x, z in corners for h, wide in ((0.004, 1.0), (0.052, 0.85), (0.100, 1.0))]
             + [bed.rod((x, -0.02, z), (x, mount_h+0.004, z), radius*0.45, 5) for x, z in corners])
    room.add('Fittings', f'Bed_Tray_{number}', 'raq_frame', 'bed tray',
             [bed.box((-long, long), (mount_h, top), (-deep, deep)), bed.box((-long, -long+0.03), (top, soft+0.22), (-deep, deep))], stops='whole')
    room.add(family, f'Lee_Board_{number}', 'raq_door', 'lee board: under thrust the aft wall is down and this board carries the sleeper',
             bed.slab([(-long+0.03, top), (long, top), (long, soft+0.05), (long-0.62, soft+0.05), (long-0.74, soft+0.20), (-long+0.03, soft+0.20)], (-deep, -deep+0.028)), bevel_m=0.004)
    room.add(family, f'Mattress_{number}', 'raq_linen', 'mattress and pillow',
             [bed.box((-long+0.03, long-0.01), (top, soft), (-deep+0.03, deep-0.01)), bed.box((-long+0.06, -long+0.42), (soft, soft+0.09), (-deep+0.12, deep-0.10))], True, 0.015, stops='whole')
    room.add(family, f'Blanket_{number}', 'raq_blanket', 'blanket', bed.box((-long+0.62, long-0.03), (soft-0.05, soft+0.030), (-deep+0.029, deep)), True, 0.012)
    room.add('Fittings', f'Straps_{number}', 'raq_strap', 'sleep straps for the time without spin',
             [bed.box((x-q['strap_w_m']/2, x+q['strap_w_m']/2), (soft+0.030, soft+0.036), (-deep+0.028, deep+0.004)) for x in q['strap_x_m']]
             + [bed.box((x-q['strap_w_m']/2, x+q['strap_w_m']/2), (mount_h+0.02, soft+0.036), (deep, deep+0.006)) for x in q['strap_x_m']])


def _fittings(room, number, start, stop):
    q = room.params
    middle, back, shelf = (start+stop)/2, q['room_u_m'][1], q['shelf_h_m']
    lining = [room.arc((back-0.030, back), (1.04, shelf-0.05), (start+0.05+k*0.52, start+0.05+k*0.52+0.50)) for k in range(4)]
    lining += [room.arc((back-0.030, back), (shelf+0.30, 2.30), (start+0.05+k*0.52, start+0.05+k*0.52+0.50)) for k in range(4)]
    head = room.stand(q['bed_u_m'], start)
    lining += [head.box((0.0, 0.030), (h, h+0.56), (-0.34, 0.34)) for h in (1.04, 1.64)]
    foot = room.stand(q['bed_u_m'], stop)
    lining += [foot.box((-0.030, 0.0), (h, h+0.56), (-0.34, 0.34)) for h in (1.04, 1.64)]
    room.add('Lining', f'Lining_{number}', 'raq_quilt', 'quilted lining that swallows sound', lining, True)
    room.add('Fittings', f'Shelf_{number}', 'raq_door', 'shelf with a lip for the time without spin',
             [room.arc((back-0.24, back), (shelf, shelf+0.022), (start+0.30, stop-0.20)), room.arc((back-0.24, back-0.225), (shelf, shelf+0.075), (start+0.30, stop-0.20))], stops='whole')
    kept = room.stand(back-0.12, middle)
    room.add('Lining', f'Shelf_Boxes_{number}', 'raq_blanket', 'soft boxes, strapped to the shelf',
             [kept.box((x, x+0.30), (shelf+0.0, shelf+0.20), (-0.10, 0.09)) for x in (-0.62, -0.28, 0.40)], True, 0.012)
    room.add('Fittings', f'Shelf_Strap_{number}', 'raq_strap', 'strap over the shelf boxes', kept.box((-0.64, 0.72), (shelf+0.09, shelf+0.12), (-0.106, -0.099)))
    lamp = room.stand(back-0.05, start+0.62)
    room.add('Fittings', f'Lamp_Arm_{number}', 'raq_frame', 'reading lamp', [lamp.rod((0.0, 1.38, 0.05), (0.0, 1.38, -0.10), 0.010), lamp.rod((0.0, 1.38, -0.10), (0.0, 1.32, -0.16), 0.040, 12)])
    room.add('Fittings', f'Lamp_{number}', 'raq_lamp', 'warm reading light', lamp.rod((0.0, 1.32, -0.16), (0.0, 1.314, -0.166), 0.034, 12))
    room.add('Fittings', f'Air_Outlet_{number}', 'raq_seal', 'lined air outlet: wide and slow, so the air is not heard',
             [room.arc((0.30+k*0.09, 0.36+k*0.09), (2.35, 2.40), (middle-0.36, middle+0.36)) for k in range(4)])
    room.add('Fittings', f'Air_Outlet_Frame_{number}', 'raq_frame', 'frame of the air outlet',
             [room.arc((0.27, 0.66), (2.36, 2.40), t) for t in ((middle-0.40, middle-0.36), (middle+0.36, middle+0.40))])


@pd.builder(ASM)
def cabin_elements(s):
    return furnish(s).elements


pd.CHECKS[ASM] = lambda s, els: room_frame.screen(furnish(s))
