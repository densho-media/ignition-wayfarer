"""Suit rooms tested pose by pose: six suits in a ring or in two rows, and the smaller counts that follow if six do not fit.

Room frame: z along the ship towards the bow, so the aft wall is the floor and one layout serves weightlessness and thrust.
  python3 lab/studies/suit-room/rooms.py [--out results/rooms.json]
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import argparse
import json
import math
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import bodies
from bodies import PASS_CLEARANCE_M

HERE = Path(__file__).resolve().parent
PASSAGE_CLEAR_DIAMETER_M = 1.10
MODULE_ANGLES_DEG = range(90, 151, 5)
HELPER_REACH_M = 0.95
HELPER_STEP_M = 0.10
SERVICE_MODULE_ANGLE_DEG = 120
SERVICE_STANDOFF_M = 0.62
HELPER_YAWS_DEG = range(0, 360, 30)
DOOR_CLEAR_WIDTH_M = 0.96
TALL_STATURE_M = 1.90
VARIANT_SCALE = dict(instructor=1.0, newcomer=1.69/bodies.STATURE_M, tall=TALL_STATURE_M/bodies.STATURE_M)


def turned(point, yaw_deg):
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    return np.array([c*point[0] - s*point[1], s*point[0] + c*point[1]])


class RingRoom:
    """A drum with the suits facing outwards and their back hatches towards a free centre."""

    def __init__(self, count, radius_m, suit, twist_deg=0):
        self.name, self.count, self.radius_m, self.twist_deg = 'ring', count, radius_m, twist_deg
        pitch = 360/count
        reach = radius_m - PASS_CLEARANCE_M
        across, front = np.abs(suit.verts[:, 0]), -suit.verts[:, 1]
        stand_radius = (np.sqrt(np.maximum(reach**2 - across**2, 0)) - front).min()
        self.stands = [(90 + i*pitch + twist_deg, np.append(turned((0, -stand_radius), 90 + i*pitch), 0.0)) for i in range(count)]
        self.exit_centre = np.zeros(2)

    def wall_clearance(self, points):
        return self.radius_m - np.hypot(points[:, 0], points[:, 1])

    def grid(self):
        return -self.radius_m, self.radius_m, -self.radius_m, self.radius_m

    def area_m2(self):
        return math.pi*self.radius_m**2

    def size(self):
        return dict(clear_diameter_m=round(2*self.radius_m, 2), stand_twist_deg=self.twist_deg)


class RowRoom:
    """A rectangular room with two rows of suits facing the long walls and their back hatches towards a common aisle."""

    def __init__(self, count, pitch_m, aisle_m, end_m, suit):
        self.pitch_m, self.end_m = pitch_m, end_m
        self.name, self.count = 'rows', count
        per_row = count//2
        front, back = -suit.verts[:, 1].min(), suit.verts[:, 1].max()
        half_width = np.abs(suit.verts[:, 0]).max()
        self.width_m = 2*(PASS_CLEARANCE_M + front + back) + aisle_m
        self.length_m = (per_row - 1)*pitch_m + 2*(half_width + PASS_CLEARANCE_M + end_m)
        offset = aisle_m/2 + back
        xs = [-self.length_m/2 + half_width + PASS_CLEARANCE_M + end_m + i*pitch_m for i in range(per_row)]
        self.stands = [(0, np.array([x, -offset, 0.0])) for x in xs] + [(180, np.array([x, offset, 0.0])) for x in xs]
        self.aisle_m = aisle_m
        self.exit_centre = np.array([self.length_m/2 - DOOR_CLEAR_WIDTH_M/2 - PASS_CLEARANCE_M, 0.0])

    def wall_clearance(self, points):
        return np.minimum(self.length_m/2 - np.abs(points[:, 0]), self.width_m/2 - np.abs(points[:, 1]))

    def grid(self):
        return -self.length_m/2, self.length_m/2, -self.width_m/2, self.width_m/2

    def area_m2(self):
        return self.length_m*self.width_m

    def size(self):
        return dict(clear_length_m=round(float(self.length_m), 2), clear_width_m=round(float(self.width_m), 2), stand_pitch_m=self.pitch_m, aisle_m=self.aisle_m)


def placed_points(points, stand):
    yaw, position = stand
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return points @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + position


def clearance(room, points, radii, obstacles):
    lowest = (room.wall_clearance(points) - radii).min()
    for hull in obstacles:
        lowest = min(lowest, (hull.distance_to_points(points) - radii).min())
    return lowest


def helper_place(room, helper, opening, solid, points, radii, needed_m, reach_m=HELPER_REACH_M):
    """The best standing place for a second person within reach of the opening while everything in `points` moves past."""
    x0, x1, y0, y1 = room.grid()
    best = (-math.inf, None)
    for x in np.arange(x0 + 0.2, x1 - 0.1, HELPER_STEP_M):
        for y in np.arange(y0 + 0.2, y1 - 0.1, HELPER_STEP_M):
            if math.hypot(x - opening[0], y - opening[1]) > reach_m:
                continue
            for yaw in HELPER_YAWS_DEG:
                person = helper.placed(yaw, (x, y, 0.0))
                lowest = room.wall_clearance(person.verts).min()
                if lowest <= max(best[0], 0):
                    continue
                for hull in solid:
                    lowest = min(lowest, person.distance_to_hull(hull))
                    if lowest <= max(best[0], 0):
                        break
                else:
                    lowest = min(lowest, (person.distance_to_points(points) - radii).min())
                    if lowest > best[0]:
                        best = (lowest, dict(x_m=round(x, 2), y_m=round(y, 2), yaw_deg=yaw))
                if best[0] >= needed_m:
                    return best
    return best


def donning(room, suits, who, index, helped=True):
    """One wearer entering suit `index` through its open back while the other suits hang and a helper stands by."""
    stand = room.stands[index]
    scale = VARIANT_SCALE[who]
    others = [suits[who]['chamber'].placed(*s) for i, s in enumerate(room.stands) if i != index]
    frames = [bodies.capsule_points(bodies.body_capsules(p, scale)) for p in bodies.donning_poses()]
    local = np.concatenate([p for p, _ in frames])
    points = placed_points(local, stand)
    in_own_suit = local[:, 1] < bodies.OPENING_CENTRE_M[1]
    outside_suit = local[:, 1] > bodies.OPENING_CENTRE_M[1] + bodies.MODULE_SIZE_M[1]
    radii = np.concatenate([r for _, r in frames])
    own = suits[who]['chamber'].placed(*stand)
    results = []
    for angle in MODULE_ANGLES_DEG:
        module = bodies.open_module(angle).placed(*stand)
        lowest = clearance(room, points[~in_own_suit], radii[~in_own_suit], others)
        own_module = (module.distance_to_points(points[outside_suit]) - radii[outside_suit]).min()
        if own_module < 0:
            continue
        module_gap = min([room.wall_clearance(module.verts).min()] + [module.distance_to_hull(o) for o in others])
        results.append((min(lowest, module_gap), angle, lowest, module_gap, module, own_module))
    lowest, angle, body_gap, module_gap, module, own_module = max(results, key=lambda r: r[0])
    row = dict(module_angle_deg=angle, wearer_m=round(body_gap, 3), module_m=round(module_gap, 3), own_module_m=round(own_module, 3))
    if helped:
        opening = turned(bodies.OPENING_CENTRE_M[:2], stand[0]) + stand[1][:2]
        gap, place = helper_place(room, suits[who]['unsuited'], opening, others + [own, module], points[~in_own_suit], radii[~in_own_suit], PASS_CLEARANCE_M)
        row.update(helper_m=round(float(gap), 3) if place else None, helper=place)
        lowest = min(lowest, gap)
    row['lowest_m'] = round(float(lowest), 3) if math.isfinite(lowest) else None
    return row


def passing(room, suits, who):
    """Two shirt-sleeve people turning round each other in the free middle, back to back: they can change places anywhere on the way."""
    person = suits[who]['unsuited']
    hanging = [suits[who]['chamber'].placed(*s) for s in room.stands]
    half_gap = PASS_CLEARANCE_M/2 + person.verts[:, 1].max()
    lowest = math.inf
    for angle in range(0, 180, 15):
        for flip in (0, 180):
            yaw = angle + flip
            one = person.placed(yaw, np.append(turned((0, -half_gap), yaw), 0.0))
            lowest = min([lowest, room.wall_clearance(one.verts).min()] + [one.distance_to_hull(h) for h in hanging])
    return round(float(lowest), 3)


def leaving(room, suits, who, index):
    """A closed suit backing off its stand to the exit and turning there, past the suits that still hang."""
    yaw, position = room.stands[index]
    suit = suits[who]['chamber']
    others = [suit.placed(*s) for i, s in enumerate(room.stands) if i != index]
    gap = lambda turn, place: min([room.wall_clearance((moving := suit.placed(yaw + turn, np.append(place, 0.0))).verts).min()]
                                  + [moving.distance_to_hull(o) for o in others])
    backed = turned((0, 1), yaw)
    middle = position[:2] + backed*max(0.0, (room.exit_centre - position[:2]) @ backed)
    backing = [gap(0, position[:2] + t*(middle - position[:2])) for t in np.linspace(0, 1, 9)[1:]]
    along = [max(gap(turn, middle + t*(room.exit_centre - middle)) for turn in range(-90, 91, 30)) for t in np.linspace(0, 1, 9)]
    turning = [gap(turn, room.exit_centre) for turn in range(0, 360, 15)]
    return round(float(min(backing + along)), 3), round(float(min(turning)), 3)


def exit_gap(room, suits, who):
    """Room beside the exit: a round hatch in the end of a drum, or a door in the short wall at the end of an aisle."""
    if room.name == 'rows':
        return round((room.aisle_m - DOOR_CLEAR_WIDTH_M)/2 + PASS_CLEARANCE_M, 3)
    rim = [np.append(room.exit_centre + PASSAGE_CLEAR_DIAMETER_M/2*np.array([math.cos(a), math.sin(a)]), z)
           for a in np.linspace(0, math.tau, 72, endpoint=False) for z in np.linspace(0, 1.8, 10)]
    hanging = [suits[who]['chamber'].placed(*s) for s in room.stands]
    return round(float(min([room.wall_clearance(np.array(rim)).min()] + [h.distance_to_points(np.array(rim)).min() for h in hanging])), 3)


def suit_care(room, suits, who, index):
    """The leak and oxygen check beside a closed suit, and service at an open back while a second person has a place to stand."""
    stand = room.stands[index]
    suit, person = suits[who]['chamber'], suits[who]['unsuited']
    others = [suit.placed(*s) for i, s in enumerate(room.stands) if i != index]
    own = suit.placed(*stand)
    pack = turned((0, suit.verts[:, 1].max()), stand[0]) + stand[1][:2]
    nothing = np.array([[9.0, 9.0, 9.0]]), np.zeros(1)
    check, _ = helper_place(room, person, pack, others + [own], *nothing, PASS_CLEARANCE_M)
    module = bodies.open_module(SERVICE_MODULE_ANGLE_DEG).placed(*stand)
    technician = person.placed(stand[0], np.append(turned((0, SERVICE_STANDOFF_M), stand[0]) + stand[1][:2], 0.0))
    working = min([room.wall_clearance(technician.verts).min()] + [technician.distance_to_hull(h) for h in others + [own, module]])
    beside, _ = helper_place(room, person, pack, others + [own, module, technician], *nothing, PASS_CLEARANCE_M, reach_m=2.0)
    return dict(checker_m=round(float(check), 3), technician_m=round(float(working), 3), second_person_m=round(float(beside), 3))


def least_height_m(suits):
    tops = [suits[who]['chamber'].verts[:, 2].max() for who in suits]
    floors = [suits[who]['chamber'].verts[:, 2].min() for who in suits]
    for who in suits:
        for pose in bodies.donning_poses():
            points, radii = bodies.capsule_points(bodies.body_capsules(pose, VARIANT_SCALE[who]))
            tops.append((points[:, 2] + radii).max())
    return round(float(max(tops) - min(floors) + 2*PASS_CLEARANCE_M), 3)


def assess(room, suits, distinct):
    rows = {}
    for who in suits:
        hanging = [suits[who]['chamber'].placed(*s) for s in room.stands]
        between = min([a.distance_to_hull(b) for i, a in enumerate(hanging) for b in hanging[i + 1:]], default=math.inf)
        row = dict(between_suits_m=round(float(between), 3), two_people_passing_m=passing(room, suits, who), exit_hatch_m=exit_gap(room, suits, who))
        out = [leaving(room, suits, who, i) for i in distinct]
        row.update(suited_leaving_m=min(o[0] for o in out), suited_turning_m=min(o[1] for o in out))
        if min(v for v in row.values()) >= 0:
            row['donning'] = [dict(stand=i, **donning(room, suits, who, i)) for i in distinct]
            row['suit_care'] = [dict(stand=i, **suit_care(room, suits, who, i)) for i in distinct]
        rows[who] = row
    return rows


def lowest_of(assessment):
    values = []
    for row in assessment.values():
        values += [v for k, v in row.items() if k.endswith('_m')]
        values += [d['lowest_m'] if d['lowest_m'] is not None else -1 for d in row['donning']] if 'donning' in row else [-1]
        values += [v for d in row.get('suit_care', []) for k, v in d.items() if k.endswith('_m')]
    return round(float(min(values)), 3)


def widest(suits):
    return max((suits[w]['chamber'] for w in suits), key=lambda h: h.verts[:, 1].max() - h.verts[:, 1].min())


def enlarged(poses, factor):
    return {pose: bodies.Hull(h.verts*factor, np.column_stack([h.normals, h.offsets*factor])) for pose, h in poses.items()}


SUITS = bodies.envelopes()
TALL = dict(tall=enlarged(SUITS['instructor'], VARIANT_SCALE['tall']))


def candidate(suits, kind, *shape):
    return RingRoom(shape[0], shape[1], widest(suits), twist_deg=shape[2]) if kind == 'ring' else RowRoom(*shape, widest(suits))


def judged(job):
    suits = TALL if job[0] == 'tall' else SUITS
    room = candidate(suits, *job[1:])
    distinct = [0] if room.name == 'ring' else range(room.count//2)
    assessment = assess(room, suits, distinct)
    return dict(wearers=job[0], kind=room.name, suits=room.count, size=room.size(), floor_area_m2=round(room.area_m2(), 2), lowest_m=lowest_of(assessment), clearances=assessment)


def jobs():
    rings = [('ring', 6, r, t) for r in (1.25, 1.30, 1.35, 1.40, 1.45) for t in (0, -8, -15)]
    fewer = [('ring', n, r, t) for n, radii in ((4, (1.20, 1.25)), (3, (1.20, 1.25))) for r in radii for t in (0, -15)]
    rows = [('rows', 6, pitch, 0.96, end) for pitch in (0.75, 0.80) for end in (0.27, 0.32)]
    tall = [('ring', 6, r, t) for r in (1.35, 1.40, 1.45) for t in (-8, -15)]
    return [('as built', *j) for j in rows + rings + fewer] + [('tall', *j) for j in tall]


def smallest(results, kind, count):
    """The least floor area that keeps every clearance; a drum for six must also serve the tall crew."""
    passes = [r for r in results if (r['kind'], r['suits']) == (kind, count) and r['lowest_m'] >= PASS_CLEARANCE_M]
    tall = [r['size'] for r in passes if r['wearers'] == 'tall']
    fitting = [r for r in passes if r['wearers'] == 'as built' and ((kind, count) != ('ring', 6) or r['size'] in tall)]
    return min(fitting, key=lambda r: (r['floor_area_m2'], -r['lowest_m'])) if fitting else None


def study():
    with Pool() as pool:
        results = pool.map(judged, jobs(), chunksize=1)
    height = math.ceil(least_height_m(TALL)/0.05)*0.05
    best = {f'{kind}_{count}': smallest(results, kind, count) for kind, count in (('ring', 6), ('rows', 6), ('ring', 4), ('ring', 3))}
    tall = next(r for r in results if r['wearers'] == 'tall' and r['size'] == best['ring_6']['size'])
    for room in filter(None, best.values()):
        room['size']['clear_height_m'] = round(height, 2)
        room['clear_volume_m3'] = round(room['floor_area_m2']*height, 1)
    outline = [dict(wearers=r['wearers'], kind=r['kind'], suits=r['suits'], size=r['size'], floor_area_m2=r['floor_area_m2'], lowest_m=r['lowest_m']) for r in results]
    return dict(needed_clearance_m=PASS_CLEARANCE_M, least_height_m=least_height_m(SUITS), poses_per_donning=len(bodies.donning_poses()),
                chosen=best['ring_6'], smallest=best,
                tall_crew=dict(stature_m=TALL_STATURE_M, size=dict(tall['size']), lowest_m=tall['lowest_m'], clearances=tall['clearances'], least_height_m=least_height_m(TALL)), tried=outline)


def plain(value):
    return value.item() if isinstance(value, np.generic) else str(value)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=HERE/'results/rooms.json')
    args = parser.parse_args()
    result = study()
    args.out.write_text(json.dumps(result, indent=1, default=plain) + '\n')
    for key, room in result['smallest'].items():
        print(key, room and (room['size'], room['clear_volume_m3'], room['lowest_m']))
    for r in result['tried']:
        print(r['wearers'], r['kind'], r['suits'], r['size'], r['lowest_m'])
