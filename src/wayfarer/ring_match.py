"""Two rings turning against each other: how much heavier one is when all bays are fitted, how the ship would turn with the difference, and the two
ways to close it, water into the lighter ring or a slower heavier one. Standard library only. Masses come from ring_bays.finished_mass (PROTOTYPE,
beside the present allowance); data/ring_trim.toml holds the rate. Godot repeats `advance` (godot/scripts/systems/ring_match.gd) and must reproduce
`checkpoints`.

Physics. A ring carries H = I w, the lighter and the heavier in opposite directions. What is left over, I_heavy w_heavy - I_light w_light, the ship
takes up and turns about its long axis at that momentum over its own roll inertia. Water m at radius r adds m r^2 to the lighter ring. Without its
bays each ring is taken as the same: the machines that the allowance already holds are taken out of both halves alike.

    python3 src/wayfarer/ring_match.py
"""
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
FILE = 'wf_ring_match.json'
TOLERANCE = 1e-9
WAYS = ('water', 'speed')
UNMATCHED = {'way': '', 'water_kg': 0.0, 'slower_rpm': 0.0}
RPM = math.tau/60


def ring_inertias(s):
    import habitat_ring
    import mass_model
    import ring_bays
    import ring_circulation
    finished = ring_bays.finished_mass(s)
    bay_r = ring_circulation.floor_r(s)-ring_bays.table(s)['clear_height_m']/2
    without_bays = mass_model.ring_balance(s)['ring_inertia_kg_m2']-finished['already_counted_kg']/2*habitat_ring.com(s)**2
    return {ring: without_bays+row['bays_kg']*bay_r**2 for ring, row in finished['rings'].items()}


def params(s, balance):
    import habitat_ring
    import mass_model
    inertias = ring_inertias(s)
    lighter, heavier = sorted(inertias, key=inertias.get)
    dynamics, water = habitat_ring.dynamics(s), balance['water']
    more = inertias[heavier]-inertias[lighter]
    rpm = dynamics['omega_rad_s']/RPM
    return {'lighter': lighter, 'heavier': heavier, 'inertia_kg_m2': inertias, 'rpm': rpm, 'water_radius_m': water['radius_m'],
            'water_needed_kg': more/water['radius_m']**2, 'slower_needed_rpm': rpm*more/inertias[heavier],
            'pump_kg_s': water['pump_kg_s'], 'motor_rpm_s': balance['match']['ring_motor_rpm_per_h']/3600,
            'allowed_residual_N_m_s': s['physics']['rotor_operations']['momentum_balance_tolerance']*dynamics['angular_momentum_each_N_m_s'],
            'ship_roll_inertia_kg_m2': mass_model.burn_states(s, steps=1)[0]['I_roll']}


def _toward(now, goal, by):
    return min(goal, now+by) if now < goal else max(goal, now-by)


def advance(p, state, seconds):
    return dict(state, water_kg=_toward(state['water_kg'], p['water_needed_kg'] if state['way'] == 'water' else 0.0, p['pump_kg_s']*seconds),
                slower_rpm=_toward(state['slower_rpm'], p['slower_needed_rpm'] if state['way'] == 'speed' else 0.0, p['motor_rpm_s']*seconds))


def left_over_n_m_s(p, state):
    light = (p['inertia_kg_m2'][p['lighter']]+state['water_kg']*p['water_radius_m']**2)*p['rpm']*RPM
    return p['inertia_kg_m2'][p['heavier']]*(p['rpm']-state['slower_rpm'])*RPM-light


def ship_turns_deg_h(p, state):
    return math.degrees(left_over_n_m_s(p, state)/p['ship_roll_inertia_kg_m2'])*3600


def matched(p, way):
    return advance(p, dict(UNMATCHED, way=way), math.inf)


REHEARSAL = [('', 0.0), ('water', 300.0), ('water', 7200.0), ('speed', 300.0), ('speed', 7200.0)]


def rehearse(p):
    state, out = dict(UNMATCHED), []
    for way, seconds in REHEARSAL:
        state = advance(p, dict(state, way=way), seconds)
        out.append(dict(state, seconds=seconds, left_over_n_m_s=left_over_n_m_s(p, state)))
    return out


def contract(root=ROOT):
    import ring_trim
    import spec
    p = params(spec.load(Path(root))[0], ring_trim.load(root))
    return {'schema': 'WF_RING_MATCH', 'version': 1, 'status': 'PROTOTYPE', 'params': p, 'tolerance': TOLERANCE, 'checkpoints': rehearse(p)}


def write(root, out):
    Path(out).write_text(json.dumps(contract(root), separators=(',', ':'))+'\n')


if __name__ == '__main__':
    shown = contract()['params']
    print(json.dumps(shown, indent=1))
    print(f"unmatched: {left_over_n_m_s(shown, UNMATCHED)/shown['allowed_residual_N_m_s']:.1f} times the allowed rest, the ship turns {ship_turns_deg_h(shown, UNMATCHED):.1f} deg an hour")
