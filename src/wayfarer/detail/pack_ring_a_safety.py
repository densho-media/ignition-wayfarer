"""Detail pack ring_a_safety (docs/MODULES.md): RA.SAFE.A and RA.SAFE.B, the two safety rooms of ring A beside its middle door at 180 degrees.

The same kit hangs in both, so that one is in reach whichever way the door is shut: masks above, then what a leak needs in the order of use, leak ear,
foam gun and air bottles, and the plates that close a hole for good. Owned with data/detail/ring_a_safety.toml.
"""
import production_detail as pd
import ring_rooms

PACK = 'ring_a_safety'
ROOMS = {'RA.SAFE.A': 'a', 'RA.SAFE.B': 'b'}
BOARD_U_M = 1.16


def params(s, assembly):
    q = pd.params(s, PACK)
    return dict(q, **q[ROOMS[assembly]])


def label(room, q, title, a, h, u):
    key = title.replace(' ', '_')
    room.add('Lettering_Plates', key, 'placard', room.slab(a, (u+0.006, h, 0.0), (0.012, 0.12, 0.055*len(title)+0.08)))
    room.text(key, 'gasket', title, u-0.001, h, a, q['name_height_m'])


def board(room, a0, a1):
    room.add('Board', 'board', 'rs_board', room.block((BOARD_U_M, BOARD_U_M+0.03), (0.12, 2.24), (a0, a1)), bevel=0.006)
    posts = (a0+0.10, a1-0.10)
    room.add('Rack', 'posts', 'frame_structural', *[room.block((BOARD_U_M+0.03, BOARD_U_M+0.09), (0.0, 2.24), (a-0.03, a+0.03)) for a in posts],
             *[room.block((BOARD_U_M+0.09, 1.36), (h-0.03, h+0.03), (a-0.03, a+0.03)) for a in posts for h in (0.50, 1.90)], *[room.block((0.72, BOARD_U_M+0.03), (0.05, 0.12), (a-0.03, a+0.03)) for a in posts],
             room.block((0.72, BOARD_U_M), (0.12, 0.15), (a0, a1)))
    room.add('Rack', 'lugs', 'safety_orange', *[lug for a in posts for lug in (room.fixing(0.80, 0.0, a), room.fixing(1.39, 0.50, a, True), room.fixing(1.39, 1.90, a, True))])


def masks(room, q, a0, a1):
    places = [a0+(a1-a0)*(k+0.5)/4 for k in range(4)]
    room.add('Masks', 'faces', 'rs_mask', *[room.turned(a, (0.0, 1.76, 0.0), 'u', [(0.105, 1.04), (0.125, 1.08), (0.125, BOARD_U_M)], 18) for a in places], *[room.turned(a, (0.0, 1.67, 0.0), 'u', [(0.035, 0.99), (0.045, 1.06)], 12) for a in places])
    room.add('Masks', 'visors', 'rs_visor', *[room.turned(a, (0.0, 1.78, 0.0), 'u', [(0.075, 1.015), (0.095, 1.045)], 18) for a in places])
    label(room, q, 'MASKS', (a0+a1)/2, 1.97, BOARD_U_M-0.03)


def leak_ear(room, q, a):
    room.add('Leak_Ear', 'horn', 'rs_ear', room.turned(a, (0.0, 1.30, 0.0), 'u', [(0.125, 0.92), (0.045, 1.04), (0.035, 1.10)], 20), room.rod([(1.08, 1.30, a), (1.08, 1.08, a)], 0.024, 10))
    room.add('Leak_Ear', 'rim', 'rs_steel', room.hoop(a, (0.92, 1.30, 0.0), 'u', 0.125, 0.008, 24, 6), room.block((1.09, BOARD_U_M), (1.27, 1.33), (a-0.03, a+0.03)))
    label(room, q, 'LISTEN', a, 1.51, BOARD_U_M-0.03)


def foam(room, q, a):
    room.add('Foam_Gun', 'can', 'rs_foam', room.turned(a, (1.00, 0.0, 0.0), 'h', [(0.05, 0.86), (0.095, 0.90), (0.095, 1.20), (0.05, 1.25)], 18))
    room.add('Foam_Gun', 'gun', 'rs_mask', room.rod([(1.00, 1.24, a), (1.00, 1.32, a), (0.78, 1.32, a)], 0.026, 10), room.rod([(0.93, 1.30, a), (0.90, 1.18, a)], 0.018, 8))
    room.add('Foam_Gun', 'nozzle', 'rs_foam', room.turned(a, (0.0, 1.32, 0.0), 'u', [(0.020, 0.70), (0.040, 0.78)], 12))
    room.add('Foam_Gun', 'strap', 'rs_strap', room.turned(a, (1.00, 1.05, 0.0), 'h', [(0.101, -0.02), (0.101, 0.02)], 18), room.block((1.09, BOARD_U_M), (1.03, 1.07), (a-0.03, a+0.03)))
    label(room, q, 'FOAM', a, 1.51, BOARD_U_M-0.03)


def air(room, q, places):
    room.add('Air_Bottles', 'bottles', 'rs_air', *[room.turned(a, (0.99, 0.0, 0.0), 'h', [(0.115, 0.15), (0.115, 1.24), (0.045, 1.34)], 20) for a in places])
    room.add('Air_Bottles', 'shoulders', 'rs_oxygen', *[room.turned(a, (0.99, 0.0, 0.0), 'h', [(0.118, 1.10), (0.118, 1.22)], 20) for a in places])
    room.add('Air_Bottles', 'valves', 'rs_steel', *[room.turned(a, (0.99, 0.0, 0.0), 'h', [(0.022, 1.34), (0.022, 1.40)], 10) for a in places], *[room.hoop(a, (0.92, 1.37, 0.0), 'u', 0.032, 0.007, 14, 6) for a in places],
             *[room.rod([(0.92, 1.37, a), (0.99, 1.37, a)], 0.008, 6) for a in places])
    room.add('Air_Bottles', 'straps', 'rs_strap', *[room.block((0.865, BOARD_U_M), (h, h+0.05), (places[0]-0.13, places[-1]+0.13)) for h in (0.42, 0.90)])
    label(room, q, 'NEW AIR', sum(places)/2, 1.51, BOARD_U_M-0.03)


def plates(room, q, a):
    room.add('Repair_Plates', 'plates', 'rs_steel', *[room.slab(a, (0.98+0.035*k, 0.42, 0.0), (0.012, 0.42, 0.42)) for k in range(4)], bevel=0.004)
    room.add('Repair_Plates', 'holder', 'rs_mask', room.block((0.94, 1.14), (0.15, 0.24), (a-0.23, a+0.23)))
    label(room, q, 'PLATES', a, 0.72, BOARD_U_M-0.03)


def furnished(s, assembly):
    q = params(s, assembly)
    room = ring_rooms.Room(s, assembly, q['bay'], *q['along_m'], 'safety room of ring A: one kit against a leak on each side of the middle door, in the order of use')
    a0, a1 = q['along_m'][0]+0.03, q['along_m'][1]-0.03
    board(room, a0, a1)
    masks(room, q, a0, a1)
    leak_ear(room, q, a1-0.24)
    foam(room, q, a1-0.62)
    air(room, q, (a0+0.17, a0+0.43))
    plates(room, q, a1-0.42)
    return room


def failures(s, assembly):
    q, room = params(s, assembly), furnished(s, assembly)
    in_the_way = sorted({e['name'] for e in room.elements for p in e.get('vs') or [] if p[0] < q['way_through_u_m']})
    return ring_rooms.failures(s, room, q)+[f'{name} stands in the way through the room' for name in in_the_way]


for _assembly in ROOMS:
    pd.builder(_assembly)(lambda s, assembly=_assembly: furnished(s, assembly).elements)
    pd.CHECKS[_assembly] = lambda s, elements, assembly=_assembly: failures(s, assembly)
