"""Two suits and a two-person lock near the structural spoke at 60 degrees, with the hatch in the roof: beside the spoke or in the next bay.

The usable depth and the 2.30 m room of the 75 degree bay come from lab/studies/habitat-bays (#377).
Room frame: x along the ring, y along the ship towards the bow, z from the floor to the roof.
  python3 lab/studies/suit-room/ring_exit.py SHIP.npz [--out results/ring_exit.json]
"""
import argparse
import itertools
import json
import math
from dataclasses import dataclass
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import bodies
from bodies import PASS_CLEARANCE_M
from scipy.spatial import ConvexHull
from ship import Ship, on_radial, to_cylinder

HERE = Path(__file__).resolve().parent
WALL_M = 0.05
FLOOR_RADIUS_M = 28.152
ROOF_RADIUS_M = 25.05
INNER_HOOP_M = (24.50, 25.00)
WEB_ANGLE_DEG = 52.5
WEB_HALF_M = 0.15
NODE_ANGLE_DEG = 56.0
NEXT_WEB_ANGLE_DEG = 67.5
SPOKE_ANGLE_DEG = 60.0
SPOKE_RAIL_RADIUS_M = 0.12
CORRIDOR_SIDE_M = -0.325
PLANNED_FORWARD_EDGE_M = 1.60
CHECKED_FORWARD_EDGE_M = 1.41
NEXT_BAY_ROOM_M = 2.30
LIMP_CIRCLE_M = 1.299
RING_A_X_M = 64.056
SUITED_CIRCLE_M = 0.857
HANDS_AHEAD_CIRCLE_M = 1.074
HATCH_FRAME_M = 0.10
LEAF_OVERLAP_M = 0.05
LEAF_THICKNESS_M = 0.06
HATCH_CLEAR_M = (0.96, 1.00, 1.10, 1.20, 1.35)
CORRIDOR_DOOR_M = 0.75
CORRIDOR_WIDTH_M = 0.90
DOOR_HEIGHT_M = 2.00
DOOR_STANDING_DEPTH_M = 0.45
YAWS_DEG = range(0, 360, 30)
MODULE_ANGLES_DEG = (115, 150)
PLACE_STEP_M = 0.12
REFINING_TRIES = 1500
PLENTY_M = 0.15
ROOF_CUT_IGNORES = ('Ring_1_Hoop_Inner', 'Ring_1_Fill', 'Prod_RA_EXT_BLANKET', 'Human_')
ROOM_HEIGHT_M = FLOOR_RADIUS_M - ROOF_RADIUS_M
HALF_BAY_FLOOR_WIDTH_M = FLOOR_RADIUS_M*math.radians(NODE_ANGLE_DEG - WEB_ANGLE_DEG) - WEB_HALF_M - 2*WALL_M


@dataclass(frozen=True)
class Bay:
    """A room between two radial walls, so it narrows towards the roof."""
    name: str
    floor_width_m: float
    forward_edge_m: float
    from_web_deg: float

    @property
    def depth_m(self):
        return self.forward_edge_m - CORRIDOR_SIDE_M - WALL_M

    def width_m(self, height):
        return self.floor_width_m - height*(self.floor_width_m + WEB_HALF_M + 2*WALL_M)/FLOOR_RADIUS_M


BAYS = [Bay('beside the spoke, planned depth', HALF_BAY_FLOOR_WIDTH_M, PLANNED_FORWARD_EDGE_M, WEB_ANGLE_DEG),
        Bay('beside the spoke', HALF_BAY_FLOOR_WIDTH_M, CHECKED_FORWARD_EDGE_M, WEB_ANGLE_DEG),
        Bay('beside the spoke, 10 cm wider', HALF_BAY_FLOOR_WIDTH_M + 0.10, CHECKED_FORWARD_EDGE_M, WEB_ANGLE_DEG)] + \
       [Bay('next bay', width, CHECKED_FORWARD_EDGE_M, NEXT_WEB_ANGLE_DEG) for width in (1.70, 1.90, 2.10, NEXT_BAY_ROOM_M)]


def turn_matrix(yaw_deg):
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])


def either_suit():
    """One hull round both as-built suits, so that either can hang on either stand."""
    verts = np.concatenate([poses['chamber'].verts for poses in bodies.envelopes().values()])
    shell = ConvexHull(verts)
    return bodies.Hull(verts[shell.vertices], np.column_stack([shell.equations[:, :3], -shell.equations[:, 3]]))


def coarse(hull):
    """A larger, simpler hull for searching: fewer face planes can only shorten a clearance."""
    kept = []
    for index in np.lexsort(np.round(hull.normals, 1).T):
        if all(hull.normals[index] @ hull.normals[k] < 0.97 for k in kept):
            kept.append(index)
    return bodies.Hull(hull.verts, np.column_stack([hull.normals, hull.offsets])[kept])


def allowed(points, radii, bay):
    """The positions (x and y intervals) at which a shape keeps its clearance to the tapering side walls and to both ends."""
    half = bay.width_m(points[:, 2])/2 - radii - PASS_CLEARANCE_M
    end = bay.depth_m/2 - radii - PASS_CLEARANCE_M
    x = (-half - points[:, 0]).max(), (half - points[:, 0]).min()
    y = (-end - points[:, 1]).max(), (end - points[:, 1]).min()
    return (x, y) if x[0] <= x[1] and y[0] <= y[1] else None


def places(interval):
    (x0, x1), (y0, y1) = interval
    line = lambda a, b: np.linspace(a, b, max(1, math.ceil((b - a)/PLACE_STEP_M) + 1)) if b > a else np.array([a])
    return itertools.product(line(x0, x1), line(y0, y1))


def donning_sweep(scale):
    frames = [bodies.capsule_points(bodies.body_capsules(p, scale)) for p in bodies.donning_poses()]
    points, radii = np.concatenate([p for p, _ in frames]), np.concatenate([r for _, r in frames])
    outside = points[:, 1] > bodies.OPENING_CENTRE_M[1]
    keys = np.unique(np.round(np.column_stack([points, radii])[outside]/0.05).astype(int), axis=0, return_index=True)[1]
    return points[outside][keys], radii[outside][keys]


def shapes(hull, points, radii):
    """Every turn of the donning stand and the module that can stand in the room, with the interval of places it may take."""
    for yaw, angle in itertools.product(YAWS_DEG, MODULE_ANGLES_DEG):
        turn = turn_matrix(yaw)
        module = bodies.open_module(angle)
        solid = np.concatenate([hull.verts, module.verts, points]) @ turn
        yield yaw, angle, module, solid, np.concatenate([np.zeros(len(hull.verts) + len(module.verts)), radii])


def doorway_gap(stills, bay):
    """Room beside the corridor door and the place to stand behind it; the door takes the best position in the aft wall."""
    free = bay.width_m(DOOR_HEIGHT_M) - CORRIDOR_DOOR_M
    best = -math.inf
    for left in np.linspace(-bay.width_m(DOOR_HEIGHT_M)/2, free/2 - CORRIDOR_DOOR_M/2, 5):
        way = bodies.box((left, -bay.depth_m/2, 0), (1, 0, 0), (0, 1, 0), (CORRIDOR_DOOR_M, DOOR_STANDING_DEPTH_M, DOOR_HEIGHT_M))
        best = max(best, min(way.distance_to_hull(s) for s in stills))
    return best


def refined(best, judged, hull, points, radii, bay):
    """Small random moves from the best pair on the coarse grid."""
    chance = np.random.default_rng(378)
    if best[1] is None:
        return best
    for attempt in range(REFINING_TRIES):
        reach = 1.0 if attempt < REFINING_TRIES/2 else 0.3
        pair = []
        for yaw, angle, place in best[1]:
            moved = (yaw + chance.normal(0, 8*reach), min(150, max(100, angle + chance.normal(0, 8*reach))), place + [*chance.normal(0, 0.05*reach, 2), 0])
            solid = np.concatenate([hull.verts, bodies.open_module(moved[1]).verts, points]) @ turn_matrix(moved[0])
            interval = allowed(solid, np.concatenate([np.zeros(len(solid) - len(points)), radii]), bay)
            pair.append(moved if interval and all(low <= at <= high for at, (low, high) in zip(moved[2], interval)) else None)
        if None not in pair:
            best = max(best, (judged(*pair, best[0]), tuple(pair)), key=lambda t: t[0])
    return best


def two_suits(bay):
    """The best standing places for two suits so that each can be put on while the other hangs there or its wearer already stands in it."""
    hull = either_suit()
    points, radii = donning_sweep(1.0)
    simple = coarse(hull)
    options = []
    for yaw, angle, module, solid, reach in shapes(hull, points, radii):
        interval = allowed(solid, reach, bay)
        if interval:
            for place in places(interval):
                options.append((yaw, angle, np.array([*place, 0.0])))
    one_suit = len(options)
    best = (-math.inf, None)
    cache = {}

    def swept(option):
        key = (option[0], option[1], *np.round(option[2], 3))
        if key not in cache:
            turn = turn_matrix(option[0])
            cache[key] = points @ turn + option[2], bodies.open_module(option[1]).placed(option[0], option[2]), simple.placed(option[0], option[2])
        return cache[key]

    def gap(option, other):
        body, module, _ = swept(option)
        _, _, still = swept(other)
        near = still.distance_to_points(body) - radii
        return min(near.min(), module.distance_to_hull(still))

    def judged(a, b, target):
        lowest = swept(a)[2].distance_to_hull(swept(b)[2])
        if lowest > target:
            lowest = min(lowest, doorway_gap((swept(a)[2], swept(b)[2]), bay))
        for one, other in ((a, b), (b, a)):
            if lowest <= target:
                break
            lowest = min(lowest, gap(one, other))
        return lowest

    for a, b in itertools.combinations(options, 2):
        if np.hypot(*(a[2] - b[2])[:2]) >= 0.5:
            lowest = judged(a, b, best[0])
            best = max(best, (lowest, (a, b)), key=lambda t: t[0])
        if best[0] >= PLENTY_M:
            break
    best = refined(best, judged, hull, points, radii, bay) if best[0] < PLENTY_M else best
    return dict(room=bay.name, depth_m=round(bay.depth_m, 3), width_at_floor_m=round(bay.width_m(0), 2), width_at_roof_m=round(bay.width_m(ROOM_HEIGHT_M), 2),
                places_for_one_donning=one_suit, two_suits_lowest_m=round(float(best[0]), 3) if best[1] else None,
                stands=best[1] and [dict(yaw_deg=round(float(o[0]), 1), module_angle_deg=round(float(o[1])), x_m=round(float(o[2][0]), 3), y_m=round(float(o[2][1]), 3)) for o in best[1]])


def verified(chosen, bay):
    """The chosen stands again with every pose point and every face of the hulls."""
    hull = either_suit()
    frames = [bodies.capsule_points(bodies.body_capsules(p)) for p in bodies.donning_poses()]
    points, radii = np.concatenate([p for p, _ in frames]), np.concatenate([r for _, r in frames])
    outside = points[:, 1] > bodies.OPENING_CENTRE_M[1]
    points, radii = points[outside], radii[outside]
    walls = lambda at, r: min((bay.width_m(at[:, 2])/2 - np.abs(at[:, 0]) - r).min(), (bay.depth_m/2 - np.abs(at[:, 1]) - r).min())
    places = [(s['yaw_deg'], np.array([s['x_m'], s['y_m'], 0.0])) for s in chosen['stands']]
    hung = [hull.placed(*p) for p in places]
    rows = []
    for index, (yaw, place) in enumerate(places):
        other = hung[1 - index]
        module = bodies.open_module(chosen['stands'][index]['module_angle_deg']).placed(yaw, place)
        body = points @ turn_matrix(yaw) + place
        rows.append(dict(suit_to_wall_m=walls(hung[index].verts, 0), wearer_to_wall_m=walls(body, radii), wearer_to_other_suit_m=(other.distance_to_points(body) - radii).min(),
                         module_to_wall_m=walls(module.verts, 0), module_to_other_suit_m=module.distance_to_hull(other)))
    between = dict(between_suits_m=hung[0].distance_to_hull(hung[1]), beside_door_m=doorway_gap(hung, bay))
    return dict(donning=[{k: round(float(v), 3) for k, v in row.items()} for row in rows], **{k: round(float(v), 3) for k, v in between.items()})


def hatch(clear_m, stands, bay):
    """A round roof hatch: does its frame fit between the side walls, and can one suited person rise through it while the other stands by?"""
    stills = [either_suit().placed(s['yaw_deg'], (s['x_m'], s['y_m'], 0.0)) for s in stands]
    frame = clear_m/2 + HATCH_FRAME_M
    spare_x = bay.width_m(ROOM_HEIGHT_M)/2 - frame
    spare_y = bay.depth_m/2 - frame
    ring = [(math.cos(a), math.sin(a)) for a in np.linspace(0, math.tau, 48, endpoint=False)]
    column = np.array([[SUITED_CIRCLE_M/2*c, SUITED_CIRCLE_M/2*s, z] for c, s in ring for z in np.linspace(0, ROOM_HEIGHT_M, 32)])
    best = (-math.inf, None)
    for x in np.linspace(-max(spare_x, 0), max(spare_x, 0), 7):
        for y in np.linspace(-max(spare_y, 0), max(spare_y, 0), 13):
            rising = max(s.distance_to_points(column + [x, y, 0]).min() for s in stills)
            best = max(best, (rising, (round(float(x), 2), round(float(y), 2))), key=lambda t: t[0])
    leaf_bottom = ROOM_HEIGHT_M - 0.08 - (clear_m + 2*LEAF_OVERLAP_M)
    head = max(s.verts[:, 2].max() for s in stills)
    return dict(clear_m=clear_m, frame_between_walls_m=round(2*min(spare_x, spare_y), 3), suited_body_m=round(clear_m - SUITED_CIRCLE_M, 3),
                hands_ahead_m=round(clear_m - HANDS_AHEAD_CIRCLE_M, 3), limp_body_m=round(clear_m - LIMP_CIRCLE_M, 3), rising_past_the_other_m=round(float(best[0]), 3), centre_xy_m=best[1],
                inward_leaf_above_heads_m=round(float(leaf_bottom - head), 3))


def beside_the_spoke(ship_path, centre_xy_m, clear_m, bay):
    from_web = WEB_HALF_M + WALL_M + bay.width_m(ROOM_HEIGHT_M)/2 + centre_xy_m[0]
    angle = bay.from_web_deg + math.degrees(from_web/INNER_HOOP_M[0])
    along = RING_A_X_M + CORRIDOR_SIDE_M + WALL_M + bay.depth_m/2 + centre_xy_m[1]
    ship = Ship(ship_path, (62, 0, 17), (66.5, 17, 26), ROOF_CUT_IGNORES)
    gap, part = ship.nearest(lambda p: to_cylinder(p, on_radial(angle, 25.0, along), on_radial(angle, 22.0, along), HANDS_AHEAD_CIRCLE_M/2))
    rail = 2*INNER_HOOP_M[0]*math.sin(math.radians(abs(SPOKE_ANGLE_DEG - angle))/2) - SPOKE_RAIL_RADIUS_M - clear_m/2
    frame = clear_m + 2*HATCH_FRAME_M
    return dict(hatch_angle_deg=round(angle, 2), rim_to_spoke_rail_m=round(rail, 2), free_way_out_3_m_m=gap, nearest_part=part,
                hoop_width_cut_m=round(frame, 2), hoop_width_m=4.0, hoop_depth_cut_m=INNER_HOOP_M[1] - INNER_HOOP_M[0])


def study(ship_path):
    with Pool() as pool:
        rooms = pool.map(two_suits, BAYS, chunksize=1)
    smallest = next((r for r in rooms if r['room'] == 'next bay' and r['two_suits_lowest_m'] and r['two_suits_lowest_m'] >= PASS_CLEARANCE_M), None)
    chosen, bay = rooms[-1], BAYS[-1]
    hatches = [hatch(d, chosen['stands'], bay) for d in HATCH_CLEAR_M]
    recommended = max((h for h in hatches if min(h['frame_between_walls_m'], h['rising_past_the_other_m']) >= PASS_CLEARANCE_M), key=lambda h: h['clear_m'])
    suited = bodies.envelopes()['instructor']['chamber'].verts
    length = float(suited[:, 2].max() - suited[:, 2].min())
    return dict(room_height_m=round(ROOM_HEIGHT_M, 2),
                separate_store_and_lock=dict(suited_passage_needs_m=round(SUITED_CIRCLE_M + 2*PASS_CLEARANCE_M, 3), bulkhead_door_m=CORRIDOR_DOOR_M, corridor_m=CORRIDOR_WIDTH_M),
                rooms=rooms, smallest_next_bay_room=smallest,
                chosen=dict(chosen, clear_volume_m3=round((chosen['width_at_floor_m'] + chosen['width_at_roof_m'])/2*bay.depth_m*ROOM_HEIGHT_M, 1)),
                verified=verified(chosen, bay), hatches=hatches, recommended_hatch=recommended,
                outside=beside_the_spoke(ship_path, recommended['centre_xy_m'], recommended['clear_m'], bay),
                thrust_aft_down=dict(room_height_then_m=round(bay.depth_m, 3), suited_person_m=round(length, 3), headroom_m=round(bay.depth_m - length, 3)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('ship')
    parser.add_argument('--out', type=Path, default=HERE/'results/ring_exit.json')
    args = parser.parse_args()
    result = study(args.ship)
    args.out.write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))
