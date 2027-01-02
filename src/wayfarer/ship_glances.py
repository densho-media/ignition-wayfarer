"""What the whole ship shows at a glance in a handful of sample moments (#445), for the picture of the ship until a visit carries a live state.

Every moment is a state of the one ship (ship_state, #440): kept on its reference voyages, or reached from one of them by operations the ship
really has. No number is made here; the file holds Ship.glance() as it stands.

    python3 src/wayfarer/ship_glances.py            # writes data/simulations/wf_ship_glances.json
    python3 src/wayfarer/ship_glances.py --check    # says whether the file still is what the ship gives
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import ship_state   # noqa: E402

OUTPUT = ROOT/'data/simulations/wf_ship_glances.json'
SCHEMA = 'WF_SHIP_GLANCES'
VERSION = 1
NOTICE = 'PROTOTYPE. Sample moments of the ship, not the state of a visit. A null is a value nobody knows.'
SIGNIFICANT_DIGITS = 9
WAITS_WITHIN_S = 30*ship_state.DAY_S
LOOK_EVERY_S = ship_state.HOUR_S

MOMENTS = {
    'yard': ('calm', 'at_the_yard'),
    'burn': ('calm', 'in_the_burn'),
    'mars': ('calm', 'arrived_mars'),
    'blade': ('blade', 'after_blade_stops'),
    'blade_answered': ('blade', 'after_crew_answers'),
    'fan_a': ('calm', 'in_the_burn', ['part_fails', 'A.CO2.FAN']),
    'pump_b': ('calm', 'in_the_burn', ['part_fails', 'B.P1.PUMP']),
    'converter': ('calm', 'in_the_burn', ['part_fails', 'BC-A']),
    'two_faults': ('blade', 'after_blade_stops', ['part_fails', 'B.CO2.FAN']),
}
WAITING = {
    'bad_air_a': ('calm', 'in_the_burn', [['part_fails', 'A.CO2.FAN']]),
    'no_water_b': ('calm', 'arrived_mars', [['machine_closed', 'B', 'WATER', True]]),
}


def operated(ship, operations):
    for operation in operations:
        refused = ship.operate(*operation)
        if refused:
            raise RuntimeError(f'{operation}: {refused}')
    return ship


def until_it_waits(ship):
    ends_s = ship.now_s + WAITS_WITHIN_S
    while not ship.waits_for:
        if ship.now_s >= ends_s:
            raise RuntimeError('the ship never waits for anybody')
        ship.advance(ship.now_s + LOOK_EVERY_S)
    return ship


def rounded(value):
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    if isinstance(value, list):
        return [rounded(v) for v in value]
    return float(f'{value:.{SIGNIFICANT_DIGITS}g}') if isinstance(value, float) else value


def glances(parts, voyages):
    def at(voyage, state):
        return ship_state.Ship.restored(parts, voyages[voyage]['states'][state])

    moments = {name: operated(at(voyage, state), operations) for name, (voyage, state, *operations) in MOMENTS.items()}
    moments.update({name: until_it_waits(operated(at(voyage, state), operations)) for name, (voyage, state, operations) in WAITING.items()})
    return dict(schema=SCHEMA, version=VERSION, source=parts['source'], notice=NOTICE, water_short_days=parts['doc']['people_wait']['water_left_days'],
                food_short_days=parts['doc']['people_wait']['food_left_days'], warm_limit_C=parts['services']['T_max'] - 273.15,
                headache_co2=parts['headache_co2'], moments={name: ship.glance() for name, ship in moments.items()})


def made():
    return rounded(glances(ship_state.joined_parts(), json.loads(ship_state.OUTPUT.read_text())['voyages']))


def main(arguments):
    now = made()
    if '--check' in arguments:
        same = json.loads(OUTPUT.read_text()) == now
        print('the glances are what the ship gives' if same else 'STALE: run python3 src/wayfarer/ship_glances.py')
        return 0 if same else 1
    OUTPUT.write_text(json.dumps(now, separators=(',', ':')) + '\n')
    print(f'wrote {OUTPUT.relative_to(ROOT)}: {", ".join(now["moments"])}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
