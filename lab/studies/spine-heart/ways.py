"""Room left for people on every way of the spine plan.

  python3 lab/studies/spine-heart/ways.py
"""
import json
import math
import os
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np

from passage import BODIES, Way, bent, duct, room, verdict
from plan import AIRLOCK, AIRLOCK_OPENING, GALLERY, LOCK, REFUGE, STOREROOM, SUIT_ROOM, TRUNK

HERE = Path(__file__).resolve().parent
SUITED, CASUALTY, LITTER, PLAIN = ('suited person', 'suited casualty on a frame', 'person on a stiff litter', 'person without a suit')


def refuge_cavity():
    return room((REFUGE['aft_x_m'], REFUGE['inner_radius_m']), (REFUGE['forward_x_m'], REFUGE['outer_radius_m']), 0.9)


def trunk(aft_x_m, forward_x_m):
    return duct((aft_x_m, 0.0), (forward_x_m, 0.0), TRUNK['clear_radius_m'])


def into_the_lock():
    door = GALLERY['door_radius_m']
    hatch = duct((REFUGE['forward_x_m'] - 0.05, door), (LOCK['aft_x_m'] + 0.05, door), LOCK['door_clear_m']/2)
    lock = duct((LOCK['aft_x_m'], door), (LOCK['forward_x_m'], door), LOCK['clear_m']/2)
    return Way([refuge_cavity(), hatch, lock], (73.1, 0.9), (79.0, 3.1), (-90, 90)), (74.55, door, 0), (LOCK['aft_x_m'] + LOCK['length_m']/2, door, 0)


def into_the_trunk(gallery_clear_m, angle_deg, trunk_clear_radius_m):
    door, skin = GALLERY['door_radius_m'], TRUNK['skin_radius_m']
    slope = math.tan(math.radians(angle_deg))
    bend_x = GALLERY['meets_trunk_x_m'] - (door - skin)/slope
    line = [(77.0, door), (bend_x, door), (GALLERY['meets_trunk_x_m'] + skin/slope, 0.0)]
    spaces = bent(line, gallery_clear_m/2) + [duct((72.0, 0.0), (95.0, 0.0), trunk_clear_radius_m)]
    return Way(spaces, (77.9, -0.9), (86.5, 2.9), (-96, 12)), (79.2, door, 0), (85.2, 0.0, 0)


def through_a_side_port(port_x_m, port_clear_m, space, end):
    """From floating along the trunk, through a round port in its wall, into the room beside it."""
    port = duct((port_x_m, TRUNK['clear_radius_m'] - 0.25), (port_x_m, space['low'][1] + 0.05), port_clear_m/2)
    low = (min(port_x_m - 2.3, space['low'][0] - 0.1), -0.9)
    return Way([trunk(port_x_m - 6, port_x_m + 6), port, space], low, (port_x_m + 2.3, space['high'][1] + 0.1)), (port_x_m - 1.1, 0.0, 0), end


def trunk_to_airlock(opening_clear_m):
    x = AIRLOCK['x_m']
    port_x = x if opening_clear_m < 1.0 else AIRLOCK_OPENING['x_m']
    opening = duct((port_x, 0.55), (port_x, AIRLOCK['inner_radius_m'] + 0.05), opening_clear_m/2)
    chamber = duct((x, AIRLOCK['inner_radius_m']), (x, AIRLOCK['outer_radius_m']), AIRLOCK['clear_radius_m'])
    return Way([trunk(90.0, TRUNK['forward_x_m']), opening, chamber], (x - 3.0, -0.9), (x + 1.1, 5.0), (-90, 96)), (x - 1.8, 0.0, 0), (x, 3.4, 90)


def turned(points, first, second):
    """Points written in the plane of two directions, along the first."""
    first = first/np.linalg.norm(first)
    second = second - (second @ first)*first
    second = second/np.linalg.norm(second)
    return [((p - points[0]) @ first, (p - points[0]) @ second) for p in points]


def airlock_to_suit_room(passage_clear_m):
    azimuth = math.radians(AIRLOCK['azimuth_deg'])
    outward = np.array([0.0, math.cos(azimuth), math.sin(azimuth)])
    meets = np.array([AIRLOCK['x_m'], 0, 0]) + SUIT_ROOM['lock_passage_radius_m']*outward
    drum = np.array([SUIT_ROOM['aft_x_m'], *SUIT_ROOM['axis_yz_m']])
    _, (far, aside) = turned([meets, drum], outward, drum - meets)
    length = math.hypot(far, aside)
    along = np.array([far, aside])/length
    chamber = duct((-1.35, 0.0), (3.0, 0.0), AIRLOCK['clear_radius_m'])
    passage = duct((0.0, 0.0), along*(length + 0.05), passage_clear_m/2)
    start, end = along*length, along*(length + 2.3)
    drum_space = duct(start, end, SUIT_ROOM['clear_radius_m'])
    return Way([chamber, passage, drum_space], (-1.4, -1.1), (3.0, 4.9), (-6, 108)), (0.4, 0.0, 0), (*(along*(length + 1.15)), 96)


def round_the_airlock(passage_clear_m, bend):
    """The suit room's own passage, one bend at a time: out of the trunk, and its bend half way."""
    a, b, c = (np.array(p) for p in SUIT_ROOM['trunk_passage_m'])
    if bend == 'out of the trunk':
        angle = math.acos((b - a)[0]/np.linalg.norm(b - a))
        way = np.array([math.cos(angle), math.sin(angle)])
        spaces = [trunk(90.0, TRUNK['forward_x_m']), duct((a[0], 0.0), np.array([a[0], 0.0]) + 3.6*way, passage_clear_m/2)]
        return Way(spaces, (98.0, -0.9), (102.0, 3.4), (-90, 96)), (99.8, 0.0, 0), (a[0] + 2.3*way[0], 2.3*way[1], round(math.degrees(angle)))
    a = a - (b - a)/np.linalg.norm(b - a)*0.9
    line = turned([a, b, c], b - a, c - b)
    angle = math.degrees(math.atan2(line[2][1] - line[1][1], line[2][0] - line[1][0]))
    middle = np.array(line[1])
    ahead = np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
    spaces = bent([line[0], line[1], middle + ahead*2.6], passage_clear_m/2)
    return Way(spaces, (-0.1, -0.6), (line[1][0] + 1.0, 2.6), (-6, 96)), (1.1, 0.0, 0), (*(middle + ahead*1.25), angle)


def past_a_trunk_hatch():
    hatch, clear = TRUNK['hatch_x_m'][2], TRUNK['hatch_clear_m']
    leaf_face_m, arrest_rail_m = 0.47, 0.55
    spaces = [room((72.0, -arrest_rail_m), (hatch - 0.05, 0.75), 0.8), duct((hatch - 0.3, 0.0), (hatch + 0.3, 0.0), clear/2), room((hatch + 0.05, -arrest_rail_m), (90.0, leaf_face_m), 0.8)]
    return Way(spaces, (hatch - 3.0, -0.9), (hatch + 3.0, 0.9), (-30, 30)), (hatch - 1.6, 0.0, 0), (hatch + 1.6, 0.0, 0)


def store_space():
    return room((STOREROOM['aft_x_m'], STOREROOM['inner_radius_m']), (STOREROOM['forward_x_m'], STOREROOM['outer_radius_m']), 1.1)


def checks():
    refuge_end = (74.55, 2.1, 0)
    store_end = (77.85, 2.6, 0)
    found = [('refuge to lock', f"door {LOCK['door_clear_m']:.2f} m", into_the_lock, (), (SUITED, CASUALTY, LITTER))]
    for clear in (1.10, 1.20, 1.35):
        for angle in (30, 45, 90):
            found.append(('gallery to trunk', f'{clear:.2f} m at {angle} degrees', into_the_trunk, (clear, angle, TRUNK['clear_radius_m']), (SUITED, CASUALTY, LITTER)))
    found.append(('gallery to trunk', '1.20 m at 30 degrees, trunk 0.25 m narrower for the ladder', into_the_trunk, (1.20, 30, TRUNK['clear_radius_m'] - 0.25), (SUITED, CASUALTY, LITTER)))
    for clear in (0.90, 1.00):
        found.append(('trunk to refuge', f'port {clear:.2f} m', through_a_side_port, (REFUGE['port_x_m'], clear, refuge_cavity(), refuge_end), (SUITED, CASUALTY, LITTER, PLAIN)))
    found.append(('trunk to storeroom', 'port 0.90 m', through_a_side_port, (STOREROOM['port_x_m'], 0.90, store_space(), store_end), (SUITED, CASUALTY, LITTER, PLAIN)))
    for clear in (0.90, 1.10, 1.20, 1.35):
        found.append(('trunk to airlock', f'opening {clear:.2f} m', trunk_to_airlock, (clear,), (SUITED, CASUALTY, LITTER, PLAIN)))
    for clear in (1.10, 1.20, 1.35):
        found.append(('airlock to suit room', f'passage {clear:.2f} m', airlock_to_suit_room, (clear,), (SUITED, CASUALTY, LITTER)))
    found.append(('along the trunk', 'hatch 1.10 m, past the ladder and the parked leaf', past_a_trunk_hatch, (), (SUITED, CASUALTY, LITTER)))
    for bend in ('out of the trunk', 'bend half way'):
        for clear in (0.75, 0.90):
            found.append(('suit room to trunk, round the airlock', f'passage {clear:.2f} m, {bend}', round_the_airlock, (clear, bend), (PLAIN, LITTER, 'rescuer, drawn in')))
    return found


def checked(check):
    way_name, size, build, values, bodies = check
    way, start, end = build(*values)
    room_left = {body: way.best(body, start, end) for body in bodies}
    return dict(way=way_name, size=size, room_left_m=room_left, verdict={body: verdict(m) for body, m in room_left.items()})


def main():
    with Pool(4) as workers:
        rows = workers.map(checked, checks(), chunksize=1)
    (HERE/'results').mkdir(exist_ok=True)
    (HERE/'results'/'ways.json').write_text(json.dumps(rows, indent=1) + '\n')
    for row in rows:
        print(f"{row['way']:38} {row['size']:58} " + '  '.join(f'{b}: {m:+.2f}' for b, m in row['room_left_m'].items()))


if __name__ == '__main__':
    main()
