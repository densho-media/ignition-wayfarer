"""The radiation storm practice of the walk: data/simulations/wf_storm_practice.json (PROTOTYPE, SIMULATION_ONLY).

    python3 src/wayfarer/storm_practice.py       # writes the package

The storm is radiation_storm's, the refuge's door is spine_ways' and the order in which loads are shed is the ship's own (power.loads).
"""
import json
import sys
import tomllib
from pathlib import Path

import spec
import spine_ways

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'data/simulations/wf_storm_practice.json'

STORM, PLACE_IN_SPACE = '1972-08', 'earth'
LATE_H = 3.0
STARTS_AT = {'storm-ring-a': 'SECTOR_A3', 'storm-ring-b': 'SECTOR_B3', 'storm-spine': 95.0, 'storm-outside': 'RINGS'}
KEEPS_RUNNING = ('ESSENTIAL', 'MISSION')
LOADS = {'tanks': ('TMS.CRYOCOOLERS',), 'air': ('ECLSS.RING_AIR', 'TMS.RING_HEAT_PUMPS'), 'spin': ('STRUCT.ROTOR',),
         'garden': ('ECLSS.GARDEN',), 'work': ('HAB.HOTEL', 'MRO.DRONES_WORKSHOP')}


def has_to_run(s):
    priority = {load['id']: load['priority'] for load in s['power']['loads']['items']}
    must = {}
    for name, ids in LOADS.items():
        answers = {priority[i] in KEEPS_RUNNING for i in ids}
        if len(answers) != 1:
            raise ValueError(f'{name}: {ids} are not shed together')
        must[name] = answers.pop()
    return must


def door(s):
    port, turn, q = spine_ways.refuge_port(s), spine_ways.refuge_door_turn(s), spine_ways.table()['refuge_door']
    place = lambda out, aside=0.0: [round(v, 5) for v in spine_ways.at(port['azimuth'], port['x'], out, aside)]
    return dict(hinge_m=place(turn['hinge_out'], turn['aside']), seat_m=place(q['seat_out_m']), back_m=place(q['seat_out_m']+q['leaf_thickness_m']),
                radius_m=q['leaf_m']/2, opens_rad=round(turn['turn'], 5))


def package(s):
    stays = tomllib.loads((ROOT/'data/refuge_life.toml').read_text())['stay']
    return dict(schema=1, status='PROTOTYPE', use='SIMULATION_ONLY', frame='vehicle', source='src/wayfarer/storm_practice.py',
                storm=STORM, place_in_space=PLACE_IN_SPACE, late_h=LATE_H, lasts_h=stays['hours']['value'], starts_at=STARTS_AT,
                has_to_run=has_to_run(s), door=door(s))


def text(made):
    return json.dumps(made, separators=(',', ':'), sort_keys=True)+'\n'


if __name__ == '__main__':
    OUT.write_text(text(package(spec.load()[0])))
    print(OUT.read_text(), file=sys.stdout)
