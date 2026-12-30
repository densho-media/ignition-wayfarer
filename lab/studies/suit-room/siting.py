"""The six-suit drum beside the main airlock: its clearance to every built part, its passages, and a suited body on its way into the lock.

  /snap/bin/blender ... --python export_ship.py -- SHIP.npz
  python3 lab/studies/suit-room/siting.py SHIP.npz [--rooms results/rooms.json] [--out results/siting.json]
"""
import argparse
import itertools
import json
import math
from collections import deque
from pathlib import Path

import numpy as np

import bodies
from ship import Ship, on_radial, to_cylinder

HERE = Path(__file__).resolve().parent

WALL_M = 0.05
STRUCTURE_CLEARANCE_M = 0.15
DRUM_AXIS_YZ_M = (2.27, 1.31)
DRUM_AFT_FACE_X_M = 103.10
LOCK_PASSAGE_CLEAR_M = 1.10
LOCK_PASSAGE_LARGEST_M = 1.35
LOCK_PASSAGE_MEETS_LOCK_AT_RADIUS_M = 2.7
TRUNK_BRANCH_CLEAR_M = 0.75
SPINE_OUTER_RADIUS_M = 0.95
LOCK_X_M = 100.856
LOCK_ANGLE_DEG = 50.0
LOCK_CLEAR_RADIUS_M = 1.02
LOCK_CLEAR_FROM_TO_RADIUS_M = (1.35, 6.62)
NEIGHBOURS = ('Survival_Reserve', 'Dock_', 'Shield_', 'Fuel_Tank', 'Crew_Trunk', 'Structural_Spine', 'Hull_Forward_Collar', 'Arch_')
LOCK_PARTS = ('Airlock_EVA', 'Crew_Connector_Airlock_EVA')
TRUNK_PARTS = ('Crew_Trunk', 'Trunk_', 'Prod_TRK', 'Structural_Spine')


def drum(clear_radius_m, clear_height_m, aft_x_m=DRUM_AFT_FACE_X_M, axis=DRUM_AXIS_YZ_M):
    start = np.array([aft_x_m, *axis])
    return start, start + [clear_height_m + 2*WALL_M, 0, 0], clear_radius_m + WALL_M


def largest_drum_radius(ship, height_m):
    """The widest clear drum of this height that keeps the ship's clearance, moving its axis and its aft face."""
    best = (0.0, None)
    for x in (103.1, 103.3):
        for y in (2.23, 2.27, 2.31, 2.35):
            for z in (1.27, 1.31, 1.35, 1.39):
                start, end, _ = drum(0, height_m, x, (y, z))
                axis_gap, _ = ship.nearest(lambda p: to_cylinder(p, start, end, 1.0))
                if axis_gap + 1.0 - WALL_M - STRUCTURE_CLEARANCE_M > best[0]:
                    best = (axis_gap + 1.0 - WALL_M - STRUCTURE_CLEARANCE_M, [round(float(v), 2) for v in (x, y, z)])
    return dict(clear_radius_m=round(best[0], 2), aft_face_and_axis_m=best[1])


def trunk_branch(ship, lock, hatch, junction):
    """A shirt-sleeve way with one bend from the trunk's side to the passage, so the lock is never the only way out of the drum."""
    not_lock = [n for n in lock.names if not n.startswith(LOCK_PARTS)]
    best = dict(gap_m=-math.inf)
    for leave_angle, leave_x, bend_y, bend_z, meet_x in itertools.product((-20, -10), (100.7, 100.95), (2.1, 2.3, 2.5), (-0.2, 0.0, 0.2), (102.5, 102.7)):
        leave = on_radial(leave_angle, SPINE_OUTER_RADIUS_M, leave_x)
        bend = np.array([leave_x + 0.25, bend_y, bend_z])
        meet = hatch + (junction - hatch)*(meet_x - hatch[0])/(junction[0] - hatch[0])
        gaps = []
        for start, end in ((leave, bend), (bend, meet)):
            tunnel = lambda p: to_cylinder(p, start, end, TRUNK_BRANCH_CLEAR_M/2 + WALL_M)
            gaps += [ship.nearest(tunnel, ignore=TRUNK_PARTS), lock.nearest(tunnel, ignore=not_lock)]
        gap, part = min(gaps)
        if gap > best['gap_m']:
            best = dict(gap_m=gap, nearest=part, clear_m=TRUNK_BRANCH_CLEAR_M, points_m=[[round(float(v), 2) for v in q] for q in (leave, bend, meet)],
                        length_m=round(float(np.linalg.norm(bend - leave) + np.linalg.norm(meet - bend)), 2))
    return best


def body_samples(hull, count=4000):
    picks = np.random.default_rng(0).integers(0, len(hull.verts), (count, 2))
    share = np.random.default_rng(1).random((count, 1))
    return np.concatenate([hull.verts, share*hull.verts[picks[:, 0]] + (1 - share)*hull.verts[picks[:, 1]]])


def way_into_lock(suit, spaces, passage_start, junction, lock_axis):
    """A search over position and tilt: does a rigid suited body get from the drum's hatch into the lock, head outboard, with 5 cm to spare?"""
    inward = (junction - passage_start)/np.linalg.norm(junction - passage_start)
    sideways = np.cross(-inward, lock_axis)
    sideways /= np.linalg.norm(sideways)
    end_angle = math.acos(np.clip(-inward @ lock_axis, -1, 1))
    points = body_samples(suit) - [0, 0, (suit.verts[:, 2].max() + suit.verts[:, 2].min())/2]
    path = [passage_start - inward*t for t in np.arange(1.4, 0, -0.05)] + \
           [passage_start + inward*t for t in np.arange(0, np.linalg.norm(junction - passage_start) + 0.01, 0.05)] + \
           [junction + lock_axis*t for t in np.arange(0.05, 1.01, 0.05)]
    tilts = np.linspace(0, end_angle, 13)
    margins = np.full((len(path), len(tilts)), -9.0)
    for i, centre in enumerate(path):
        for j, tilt in enumerate(tilts):
            head = math.cos(tilt)*-inward + math.sin(tilt)*np.cross(sideways, -inward)
            back = np.cross(head, sideways)
            world = centre + points @ np.stack([sideways, back, head])
            margins[i, j] = np.max([-to_cylinder(world, *s) for s in spaces], axis=0).min()
    return widest_path(margins), math.degrees(end_angle)


def widest_path(margins):
    for level in sorted(set(np.round(margins.ravel(), 3)), reverse=True):
        free = margins >= level
        if not (free[0, 0] and free[-1, -1]):
            continue
        seen, queue = {(0, 0)}, deque([(0, 0)])
        while queue:
            i, j = queue.popleft()
            for step in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1), (i + 1, j + 1), (i + 1, j - 1)):
                if 0 <= step[0] < free.shape[0] and 0 <= step[1] < free.shape[1] and free[step] and step not in seen:
                    seen.add(step)
                    queue.append(step)
        if (free.shape[0] - 1, free.shape[1] - 1) in seen:
            return round(float(level), 3)
    return None


def study(ship_path, room):
    lock_angle, lock_x = LOCK_ANGLE_DEG, LOCK_X_M
    radius, height = room['clear_diameter_m']/2, room['clear_height_m']
    start, end, outer = drum(radius, height)
    ship = Ship(ship_path, (96, -7, -7), (110, 7, 7), ('Human_',) + LOCK_PARTS)
    lock = Ship(ship_path, (96, -7, -7), (110, 7, 7), ('Human_',))
    to_drum = lambda p: to_cylinder(p, start, end, outer)
    gaps = {}
    for family in NEIGHBOURS + ('Airlock_EVA',):
        others = [n for n in lock.names if not n.startswith(family)]
        if len(others) < len(lock.names):
            gaps[family] = lock.nearest(to_drum, ignore=others)[0]
    nearest, part = ship.nearest(to_drum)
    junction = on_radial(lock_angle, LOCK_PASSAGE_MEETS_LOCK_AT_RADIUS_M, lock_x)
    hatch = start + [WALL_M, 0, 0]
    passages = {}
    for clear in (LOCK_PASSAGE_CLEAR_M, LOCK_PASSAGE_LARGEST_M):
        gap, blocker = ship.nearest(lambda p: to_cylinder(p, hatch, junction, clear/2 + WALL_M))
        passages[f'lock_{clear:.2f}_m'] = dict(gap_m=gap, nearest=blocker)
    passages['trunk_branch'] = trunk_branch(ship, lock, hatch, junction)
    outward = on_radial(lock_angle, 1.0, 0.0)
    spaces = [(hatch - [0.05, 0, 0], end, radius),
              (hatch - 0.4*(junction - hatch)/np.linalg.norm(junction - hatch), junction, LOCK_PASSAGE_CLEAR_M/2),
              (on_radial(lock_angle, LOCK_CLEAR_FROM_TO_RADIUS_M[0], lock_x), on_radial(lock_angle, LOCK_CLEAR_FROM_TO_RADIUS_M[1], lock_x), LOCK_CLEAR_RADIUS_M)]
    entering = {}
    for who, poses in bodies.envelopes().items():
        margin, turn = way_into_lock(poses['chamber'], spaces, hatch, junction, outward)
        entering[who] = margin
    return dict(drum=dict(aft_face_x_m=start[0], forward_face_x_m=round(end[0], 3), axis_yz_m=DRUM_AXIS_YZ_M, clear_radius_m=radius, clear_height_m=height,
                          from_ship_axis_m=round(math.hypot(*DRUM_AXIS_YZ_M), 2), angle_deg=round(math.degrees(math.atan2(*DRUM_AXIS_YZ_M[::-1])), 1),
                          nearest_m=nearest, nearest_part=part, needed_m=STRUCTURE_CLEARANCE_M),
                gaps_by_family_m=gaps, largest_drum_that_fits=largest_drum_radius(ship, height),
                passages=passages, passage_length_outside_lock_m=round(float(np.linalg.norm(junction - hatch)*(hatch[0] - lock_x - 1.10)/(hatch[0] - lock_x)), 2),
                suited_body_into_lock=dict(least_margin_m=entering, turn_deg=round(turn), needed_m=bodies.PASS_CLEARANCE_M))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('ship')
    parser.add_argument('--rooms', type=Path, default=HERE/'results/rooms.json')
    parser.add_argument('--out', type=Path, default=HERE/'results/siting.json')
    args = parser.parse_args()
    room = json.loads(args.rooms.read_text())['chosen']['size'] if args.rooms.exists() else dict(clear_diameter_m=2.6, clear_height_m=2.2)
    result = study(args.ship, room)
    args.out.write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))
