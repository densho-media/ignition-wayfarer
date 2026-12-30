"""MACHINE-RACKS: the frame and the name plates of the food machine bays of ring A (docs/MODULES.md), in the room coordinates of ring_rooms.py.

Standard library only.
"""


def name_plate(room, q, a, title):
    """The part's name over it, behind the clear front."""
    room.add('Lettering_Plates', title.replace(' ', '_'), 'placard', room.slab(a, (0.165, 2.10, 0.0), (0.012, 0.14, 0.055*len(title)+0.12)))
    room.text(title.replace(' ', '_'), 'gasket', title, 0.158, 2.10, a, q['name_height_m'])


def frame(room, q):
    """Portals at frame_at_m on both floor tracks and both wall tracks."""
    first, last = q['frame_at_m'][0]-0.03, q['frame_at_m'][-1]+0.03
    beams = [room.block(u, h, (first, last)) for u, h in (((0.095, 0.155), (0.05, 0.12)), ((1.03, 1.09), (0.05, 0.12)), ((0.18, 0.23), (2.18, 2.23)), ((1.20, 1.25), (2.18, 2.23)))]
    for a in q['frame_at_m']:
        width = (a-0.025, a+0.025)
        beams += [room.block((0.18, 0.23), (0.05, 2.18), width), room.block((1.20, 1.25), (0.05, 2.18), width), room.block((0.23, 1.20), (2.18, 2.22), width), room.block((0.23, 1.20), (0.06, 0.11), width)]
        beams += [room.block((1.25, 1.36), (h-0.025, h+0.025), width) for h in (0.50, 1.90)]
    room.add('Frame', 'beams', 'frame_structural', *beams)
    room.add('Frame', 'lugs', 'safety_orange', *[lug for a in q['frame_at_m'] for lug in (
        room.fixing(0.125, 0.0, a), room.fixing(1.06, 0.0, a), room.fixing(1.39, 0.50, a, True), room.fixing(1.39, 1.90, a, True))])
