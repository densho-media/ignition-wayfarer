"""How much of the sky each seat of the refuge sees through less than 20 g/cm2, with every door open or shut.

  python3 lab/studies/spine-heart/shelter.py
"""
import json
import math
import os
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np

from plan import GALLERY, LOCK, REFUGE, TRUNK, TRUNK_DOOR

HERE = Path(__file__).resolve().parent
WATER_G_CM3, ALUMINIUM_G_CM3 = 1.0, 2.70
SPINE_WALL_M = 0.0385
NEEDED_G_CM2 = 20.0
ROUNDING_G_CM2 = 0.4
DIRECTIONS, STEP_M, REACH_M = 6000, 0.005, 7.0
LEAF_DEPTH_M = 0.10
SHIELDED, PLAIN, OPEN = 20.5, 5.0, 0.0
CASES = {
    'built ship, no doors': dict(lock_hole=False, trunk_door=OPEN),
    'both shut, both with 20 g/cm2': dict(lock_hole=True, lock_leaf=SHIELDED, trunk_door=SHIELDED),
    'both shut, lock leaf 20, trunk leaf 10': dict(lock_hole=True, lock_leaf=SHIELDED, trunk_door=10.3),
    'both shut, plain leaves': dict(lock_hole=True, lock_leaf=PLAIN, trunk_door=PLAIN),
    'lock door open, trunk door shut (10)': dict(lock_hole=True, lock_leaf=OPEN, trunk_door=10.3),
    'lock door shut (20), trunk door open': dict(lock_hole=True, lock_leaf=SHIELDED, trunk_door=OPEN),
    'both open': dict(lock_hole=True, lock_leaf=OPEN, trunk_door=OPEN),
}


def sky(count):
    k = np.arange(count) + 0.5
    along, turn = 1 - 2*k/count, math.pi*(1 + math.sqrt(5))*k
    across = np.sqrt(1 - along**2)
    return np.stack([along, across*np.cos(turn), across*np.sin(turn)], 1)


def density(points, lock_hole, trunk_door, lock_leaf=0.0):
    """g/cm3 at every point: the water shell, the spine's wall and the two leaves; nothing else is credited."""
    x, y, z = points[..., 0], points[..., 1], points[..., 2]
    r = np.hypot(y, z)
    azimuth = math.radians(GALLERY['azimuth_deg'])
    from_lock_axis = np.hypot(y - GALLERY['door_radius_m']*math.cos(azimuth), z - GALLERY['door_radius_m']*math.sin(azimuth))
    from_port_axis = np.hypot(x - REFUGE['port_x_m'], z)
    shell = REFUGE['shell_m']
    inside_length = (x > REFUGE['aft_x_m'] - shell) & (x < REFUGE['shell_end_x_m'])
    ends = inside_length & ((x < REFUGE['aft_x_m']) | (x > REFUGE['forward_x_m'])) & (r > REFUGE['inner_radius_m']) & (r < REFUGE['outer_radius_m'] + shell)
    if lock_hole:
        ends &= ~((x > REFUGE['forward_x_m']) & (from_lock_axis < LOCK['door_clear_m']/2))
    shell_wall = inside_length & (r > REFUGE['outer_radius_m']) & (r < REFUGE['outer_radius_m'] + shell)
    port = (y > 0) & (from_port_axis < REFUGE['port_clear_m']/2)
    spine = (r > TRUNK['skin_radius_m'] - SPINE_WALL_M) & (r < TRUNK['skin_radius_m']) & ~port
    found = WATER_G_CM3*(ends | shell_wall) + ALUMINIUM_G_CM3*spine
    door = (y > TRUNK_DOOR['seat_radius_m']) & (y < TRUNK_DOOR['seat_radius_m'] + LEAF_DEPTH_M) & (from_port_axis < TRUNK_DOOR['leaf_m']/2)
    found = found + door*trunk_door/(LEAF_DEPTH_M*100)
    if lock_hole:
        leaf = (x < REFUGE['forward_x_m']) & (x > REFUGE['forward_x_m'] - LEAF_DEPTH_M) & (from_lock_axis < LOCK['leaf_m']/2)
        found = found + leaf*lock_leaf/(LEAF_DEPTH_M*100)
    return found


def seat_sky(task):
    case, seat_deg = task
    turn = math.radians(seat_deg)
    eye = np.array([REFUGE['port_x_m'], REFUGE['seat_body_radius_m']*math.cos(turn), REFUGE['seat_body_radius_m']*math.sin(turn)])
    travel = np.arange(STEP_M/2, REACH_M, STEP_M)
    passed = np.concatenate([density(eye + rays[:, None]*travel[:, None], **CASES[case]).sum(1)*STEP_M*100 for rays in np.array_split(sky(DIRECTIONS), 12)])
    return float((passed < NEEDED_G_CM2 - ROUNDING_G_CM2).mean()), float((passed < NEEDED_G_CM2/2 - ROUNDING_G_CM2).mean()), float(passed.min())


def main():
    tasks = [(case, seat) for case in CASES for seat in REFUGE['seats_deg']]
    with Pool(4) as workers:
        found = workers.map(seat_sky, tasks, chunksize=3)
    result = {}
    for case in CASES:
        rows = [row for (name, _), row in zip(tasks, found) if name == case]
        result[case] = dict(sky_below_20_percent_mean=round(float(100*np.mean([r[0] for r in rows])), 2), sky_below_20_percent_worst_seat=round(100*max(r[0] for r in rows), 2),
                            sky_below_10_percent_mean=round(float(100*np.mean([r[1] for r in rows])), 2), thinnest_g_cm2=round(min(r[2] for r in rows), 1))
        print(f'{case:42}', result[case])
    (HERE/'results'/'shelter.json').write_text(json.dumps(result, indent=1) + '\n')


if __name__ == '__main__':
    main()
