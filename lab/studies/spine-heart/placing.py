"""How far the planned lock and gallery stay from the built ship, and which parts they cut.

  python3 lab/studies/spine-heart/placing.py SHIP.npz
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from plan import FURNITURE, FURNITURE_BOX, FURNITURE_BUILT, GALLERY, LOCK, REFUGE, SHELTER_FRAME, STOREROOM, TRUNK

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'suit-room'))
from ship import Ship, on_radial, to_cylinder

WALL_M = 0.05
NEEDED_M = 0.15
CUT_OR_JOINED = ('Refuge_', 'Survival_Refuge', 'Crew_Trunk', 'Trunk_', 'Prod_TRK', 'Structural_Spine', 'Crew_Refuge')
PEOPLE = ('Human_', 'Body_Envelope', 'Storeroom_Cont')


def legs(angle_deg, clear_m=None):
    at = lambda x, r: on_radial(angle_deg, r, x)
    door, gallery = GALLERY['door_radius_m'], (clear_m or GALLERY['clear_m'])/2 + WALL_M
    bend, end = at(GALLERY['bend_x_m'], door), at(GALLERY['meets_trunk_x_m'], TRUNK['skin_radius_m'])
    return dict(lock=(at(REFUGE['shell_end_x_m'] + 0.01, door), at(LOCK['vestibule_end_x_m'], door), LOCK['clear_m']/2 + WALL_M),
                gallery=(at(LOCK['vestibule_end_x_m'], door), bend, gallery), descent=(bend, end, gallery))


def nearest_parts(ship, angle_deg):
    return {name: ship.nearest(lambda p: to_cylinder(p, *leg)) for name, leg in legs(angle_deg).items()}


def parts_cut(whole):
    """Built parts inside the lock's door in the refuge wall or the gallery's mouth in the trunk."""
    door, azimuth = GALLERY['door_radius_m'], GALLERY['azimuth_deg']
    hole = (on_radial(azimuth, door, REFUGE['forward_x_m'] - 0.10), on_radial(azimuth, door, REFUGE['shell_end_x_m']), LOCK['door_clear_m']/2 + WALL_M)
    bend, end = (np.array(p) for p in legs(azimuth)['descent'][:2])
    way = (end - bend)/np.linalg.norm(end - bend)
    mouth = (end - way*0.6, end + way*(0.27/math.sin(math.radians(GALLERY['angle_deg']))), GALLERY['clear_m']/2 + WALL_M)
    cut = []
    for index, name in enumerate(whole.names):
        corners = whole.triangles[whole.owner == index]
        points = np.concatenate([corners.reshape(-1, 3), corners.mean(1), (corners + np.roll(corners, 1, axis=1)).reshape(-1, 3)/2])
        if not name.startswith(PEOPLE) and min(to_cylinder(points, *space).min() for space in (hole, mouth)) < 0:
            cut.append(name)
    return sorted(cut)


def frame_members_hit(azimuth_deg):
    """Booked but undrawn tubes of the shelter frame that run through the planned openings."""
    frame, radius = SHELTER_FRAME, SHELTER_FRAME['tube_radius_m']
    beside = lambda r, a, b: r*abs(math.sin(math.radians((a - b + 180) % 360 - 180))) if abs((a - b + 180) % 360 - 180) < 90 else 9.0
    lock_outer = LOCK['door_clear_m']/2 + WALL_M
    links = [a for a in frame['links_deg'] if beside(GALLERY['door_radius_m'], a, azimuth_deg) < radius + lock_outer]
    port_r = REFUGE['port_clear_m']/2 + WALL_M
    port = [a for a in frame['spokes_deg'] if math.hypot(0, beside(REFUGE['inner_radius_m'], a, REFUGE['port_azimuth_deg'])) < radius + port_r]
    body_gap = min(beside(GALLERY['door_radius_m'], a, azimuth_deg) for a in frame['spokes_deg']) - radius - 0.857/2
    clear_port_x = frame['spoke_x_m'] + radius + port_r
    return dict(links_cut_deg=links, spokes_across_the_trunk_port_deg=port, room_between_spokes_for_a_suit_m=round(body_gap, 2), port_x_clear_of_spokes_m=round(clear_port_x, 2))


def furniture_gaps():
    """Least gap between neighbouring boxes on one end wall, and between the boxes and the lock's leaf when it is shut and when it is parked."""
    half = math.degrees(math.atan2(FURNITURE_BOX['width_m']/2, FURNITURE_BOX['inner_radius_m']))
    boxes = FURNITURE | FURNITURE_BUILT
    apart = lambda a, b: abs((a - b + 180) % 360 - 180)
    at_inner = lambda degrees: round(math.radians(degrees)*FURNITURE_BOX['inner_radius_m'], 2)
    pairs = [apart(a, b) - 2*half for n, (end, a) in boxes.items() for m, (other, b) in boxes.items() if n < m and end == other]
    leaf_turn = 2*math.degrees(math.asin((LOCK['leaf_m'] + 0.05)/2/GALLERY['door_radius_m']))
    leaf_half = math.degrees(math.asin(LOCK['leaf_m']/2/GALLERY['door_radius_m']))
    parked = GALLERY['azimuth_deg'] - leaf_turn
    forward = [a for end, a in boxes.values() if end == 'forward']
    return dict(between_boxes_m=at_inner(min(pairs)), leaf_parks_at_deg=round(parked, 1), leaf_turns_through_deg=180,
                shut_leaf_to_boxes_m=at_inner(min(apart(a, GALLERY['azimuth_deg']) for a in forward) - half - leaf_half),
                parked_leaf_to_boxes_m=at_inner(min(apart(a, parked) for a in forward) - half - leaf_half))


def main():
    low, high = (76.0, -6.0, -6.0), (84.9, 6.0, 6.0)
    beside = Ship(sys.argv[1], low, high, CUT_OR_JOINED + PEOPLE)
    whole = Ship(sys.argv[1], (75.5, -3.2, -3.2), (84.9, 3.2, 3.2))
    round_the_spine = []
    for angle in range(0, 360, 15):
        found = nearest_parts(beside, angle)
        leg = min(found, key=lambda k: found[k][0])
        round_the_spine.append(dict(azimuth_deg=angle, gap_m=round(found[leg][0], 2), leg=leg, nearest=found[leg][1]))
    result = dict(needed_gap_m=NEEDED_M, chosen=nearest_parts(beside, GALLERY['azimuth_deg']), round_the_spine=round_the_spine,
                  parts_cut=parts_cut(whole), undrawn_frame=frame_members_hit(GALLERY['azimuth_deg']), furniture=furniture_gaps(),
                  refuge_to_storeroom_m=round(STOREROOM['aft_x_m'] - 0.05 - REFUGE['shell_end_x_m'], 2))
    (HERE/'results'/'placing.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
