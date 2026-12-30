"""The suit room's runtime package: data/simulations/wf_suit_room.json from data/suit_room.toml (PROTOTYPE, SIMULATION_ONLY).

    python3 src/wayfarer/suit_room.py       # writes the package and prints the room left along the suited way
"""
import json
import math
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/'data/suit_room.toml'
AIRLOCK = ROOT/'data/simulations/wf_eva_ops.json'
ENVELOPES = ROOT/'references/p1_eva_envelopes.json'
OUT = ROOT/'data/simulations/wf_suit_room.json'
FORWARD = (1.0, 0.0, 0.0)
AFT = (-1.0, 0.0, 0.0)


def add(a, b, share=1.0):
    return tuple(p + share*q for p, q in zip(a, b))


def minus(a, b):
    return add(a, b, -1.0)


def dot(a, b):
    return sum(p*q for p, q in zip(a, b))


def cross(a, b):
    return a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0]


def unit(a):
    return tuple(p/math.sqrt(dot(a, a)) for p in a)


def turned(point, angle_deg):
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    return c*point[0] - s*point[1], s*point[0] + c*point[1]


def airlock():
    """The airlock as the spacewalk has it: a point of the ship's axis under it, its outward direction and its passage."""
    package = json.loads(AIRLOCK.read_text())
    return dict(foot=(package['passage']['x'], 0.0, 0.0), outward=unit(vehicle(package['ship']['route']['rail_up'])), passage=package['passage'])


def vehicle(godot_axes):
    x, y, z = godot_axes
    return x, -z, y


def widest_suit():
    hulls = [variant['chamber']['verts'] for variant in json.loads(ENVELOPES.read_text())['variants'].values()]
    return max(hulls, key=lambda verts: max(v[1] for v in verts) - min(v[1] for v in verts))


def stand_radius_m(room, hull):
    reach = room['drum']['clear_radius_m'] - room['stands']['clearance_m']
    return min(math.sqrt(reach**2 - x*x) + y for x, y, _ in hull)


def stands(room, hull):
    """Where each suit hangs: the point under its soles' middle on the drum's floor and the way it faces, in (y, z) across the drum's axis."""
    ring, radius = room['stands'], stand_radius_m(room, hull)
    placed = []
    for i in range(ring['count']):
        angle = ring['first_deg'] + i*360/ring['count']
        placed.append(dict(at_yz_m=add(room['drum']['axis_yz_m'], turned((0.0, -radius), angle)), faces_yz=turned((0.0, -1.0), angle + ring['twist_deg'])))
    return placed


def hatch(room):
    drum = room['drum']
    return drum['aft_face_x_m'] + drum['wall_m'], *drum['axis_yz_m']


def junction(room, lock):
    return add(lock['foot'], lock['outward'], room['lock_passage']['meets_lock_at_radius_m'])


def eye_in_suit(room, pose):
    """(metres behind the suit's middle, metres above its soles) of the head for one pose of the climb."""
    lean, nod = math.radians(pose['lean_deg']), math.radians(pose['nod_deg'])
    back, up = pose['pelvis_m']
    torso, neck = room['wearer']['torso_m'], room['wearer']['neck_m']
    return back + torso*math.sin(lean) - neck*math.sin(nod), up + torso*math.cos(lean) + neck*math.cos(nod)


def body_point(room, eye, up):
    return add(eye, up, -room['wearer']['view_above_body_point_m'])


def eye_in_drum(room, stand, back_m, up_m):
    y, z = add(stand['at_yz_m'], stand['faces_yz'], -back_m)
    return hatch(room)[0] + room['stands']['clearance_m'] + up_m, y, z


def climb_way(room, stand):
    points = []
    for pose in room['climb']:
        points.append(dict(at_m=body_point(room, eye_in_drum(room, stand, *eye_in_suit(room, pose)), FORWARD), head=FORWARD, phase=pose['step']))
    return points


def distance_to_segment(at, start, end):
    along = minus(end, start)
    share = max(0.0, min(1.0, dot(minus(at, start), along)/dot(along, along)))
    return math.dist(at, add(start, along, share))


def lock_door_clearance_m(room, lock, steps=24):
    """Least gap from the airlock's sliding door in its pocket to the passage from the trunk and to the airlock's shell."""
    passage, doors = room['lock_passage'], room['sliding_doors']
    start = junction(room, lock)
    along = unit(minus(hatch(room), start))
    toward = tuple(passage['door_slides_toward'])
    aside = unit(add(toward, along, -dot(toward, along)))
    across = cross(aside, along)
    door = add(start, along, passage['door_from_junction_m'])
    radius, thick = passage['clear_m']/2 + doors['leaf_overlap_m'], doors['leaf_thick_m']/2 + doors['pocket_wall_m']
    half = radius + doors['pocket_wall_m']
    bends = [tuple(at) for at in room['trunk_passage']['points_m']]
    tube = room['trunk_passage']['clear_m']/2 + room['drum']['wall_m']
    gaps = []
    for i in range(steps + 1):
        for k in range(steps + 1):
            for side in (-thick, thick):
                at = add(add(add(door, aside, -half + (2*radius + 2*half)*i/steps), across, half*(2*k/steps - 1)), along, side)
                gaps += [distance_to_segment(at, *leg) - tube for leg in zip(bends, bends[1:])]
                gaps.append(distance_to_segment(at, lock['foot'], add(lock['foot'], lock['outward'], 10.0)) - lock['passage']['shell_radius_m'])
    return min(gaps)


def middle_of_the_drum(room):
    x, y, z = hatch(room)
    return x + room['stands']['clearance_m'] + eye_in_suit(room, room['climb'][0])[1], y, z


def trunk_way(room, lock):
    """Head first from the trunk's axis round the airlock into the middle of the drum."""
    leave, bend, meet = map(tuple, room['trunk_passage']['points_m'])
    axis = leave[0], 0.0, 0.0
    middle = middle_of_the_drum(room)
    aside, across = unit(minus(leave, axis)), unit(minus(bend, leave))
    ahead, into = unit(minus(meet, bend)), unit(minus(hatch(room), junction(room, lock)))
    way = [(axis, AFT, 'trunk'), (add(axis, aside, 0.3), unit(add(AFT, aside)), 'turn'), (add(axis, aside, 0.6), aside, 'hatch'),
           (leave, unit(add(aside, across)), 'passage'), (add(leave, minus(bend, leave), 0.8), across, 'passage'), (bend, unit(add(across, ahead)), 'passage'),
           (add(bend, minus(meet, bend), 0.6), ahead, 'passage'), (meet, unit(add(ahead, into)), 'passage'),
           (hatch(room), unit(add(into, FORWARD)), 'room'), (body_point(room, middle, FORWARD), FORWARD, 'room')]
    return [dict(at_m=at, head=head, phase=phase) for at, head, phase in way]


def suited_middle_above_soles_m(hull):
    return (max(v[2] for v in hull) + min(v[2] for v in hull))/2


def suited_poses(room, lock, hull, stand):
    """The closed suit's middle and head direction from its stand, soles first through the floor hatch, into the airlock with the head outboard."""
    half = suited_middle_above_soles_m(hull)
    floor_x, *axis_yz = hatch(room)
    level = floor_x + room['stands']['clearance_m'] + half
    start, corner = hatch(room), junction(room, lock)
    back, outward = unit(minus(start, corner)), lock['outward']
    end_r = lock['passage']['suit_up_r_m'] - (eye_above_middle_m(room, half) - room['wearer']['view_above_body_point_m'])
    way = [((level, *stand['at_yz_m']), FORWARD, 'stand'), ((level, *axis_yz), FORWARD, 'room'), (add(start, FORWARD, 0.3), unit(add(FORWARD, back)), 'room'),
           (add(corner, back, 1.9), back, 'passage'), (add(corner, back, 0.45), back, 'passage')]
    way += [(add(corner, back, 0.25*(1 - share)), unit(add(tuple(p*(1 - share) for p in back), outward, share)), 'airlock') for share in (0.35, 0.65)]
    way += [(corner, outward, 'airlock'), (add(lock['foot'], outward, end_r), outward, 'airlock')]
    return way


def eye_above_middle_m(room, half):
    return eye_in_suit(room, room['climb'][-1])[1] - half


def suited_way(room, lock, hull, stand):
    ahead_of_middle = eye_above_middle_m(room, suited_middle_above_soles_m(hull))
    return [dict(at_m=body_point(room, add(middle, head, ahead_of_middle), head), head=head, phase=phase) for middle, head, phase in suited_poses(room, lock, hull, stand)]


def along(way_m, position):
    a, b = way_m
    span = minus(b, a)
    share = min(max(dot(minus(position, a), span)/dot(span, span), 0.0), 1.0)
    return math.dist(position, add(a, span, share))


def spaces(room, lock):
    """The free cylinders a suited body moves through: (ends of the axis, clear radius)."""
    drum, start = room['drum'], hatch(room)
    passage = lock['passage']
    return [((start, add(start, FORWARD, drum['clear_height_m'])), drum['clear_radius_m']), ((start, junction(room, lock)), room['lock_passage']['clear_m']/2),
            (tuple(add(lock['foot'], lock['outward'], passage[r]) for r in ('inner_bulkhead_r_m', 'outer_bulkhead_r_m')), passage['clear_radius_m'])]


def room_along(way, free, samples=12):
    """The least distance between the moving eye and the nearest wall."""
    least = math.inf
    for a, b in zip(way, way[1:]):
        for i in range(samples + 1):
            position = add(a['at_m'], minus(b['at_m'], a['at_m']), i/samples)
            least = min(least, max(radius - along(axis, position) for axis, radius in free))
    return least


def rounded(value):
    if isinstance(value, dict):
        return {key: rounded(part) for key, part in value.items()}
    if isinstance(value, (list, tuple)):
        return [rounded(part) for part in value]
    return round(value, 4) if isinstance(value, float) else value


def package():
    room, lock, hull = tomllib.loads(SOURCE.read_text()), airlock(), widest_suit()
    placed = stands(room, hull)
    kept = {part: room[part] for part in ('contract', 'status', 'drum', 'pace', 'under_thrust', 'back_hatch', 'sliding_doors')}
    return rounded(dict(kept, generated_by='src/wayfarer/suit_room.py', soles_above_floor_m=room['stands']['clearance_m'],
                        stands=[dict(stand, climb=climb_way(room, stand), suited=suited_way(room, lock, hull, stand)) for stand in placed],
                        lock_passage=dict(room['lock_passage'], hatch_m=hatch(room), junction_m=junction(room, lock)),
                        trunk_passage=dict(room['trunk_passage'], way=trunk_way(room, lock))))


if __name__ == '__main__':
    made = package()
    OUT.write_text(json.dumps(made, indent=1) + '\n')
    lock = airlock()
    room = tomllib.loads(SOURCE.read_text())
    print('stand radius %.3f m, least room round the eye %.2f m' % (stand_radius_m(room, widest_suit()), min(room_along(s['suited'], spaces(room, lock)) for s in made['stands'])))
