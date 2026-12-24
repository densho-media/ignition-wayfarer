"""The hub common-mode runaway (S2 of model.py) flown by the ship as published: departure mass, drive power, exhaust velocity, tanks and
radiators of data/wayfarer_3d.toml. model.py keeps the heavier 91 MN study ship it was reviewed on; the website page
engineering/first-ignition/ plays this file, so its numbers are the ones every other page shows.

    python3 lab/studies/first-ignition-d/ship.py

The mechanism is unchanged: each lattice settles at saturation, (150/132)^4 of rated power, at constant exhaust velocity.
"""
import hashlib
import json
import math
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for folder in (HERE, ROOT / 'src/wayfarer'):
    sys.path.insert(0, str(folder))
import model
import operating_point
import spec as ship_spec

G0, C, DAY_S = model.G0, model.C, 86400.0
RESULT = HERE / 'results' / 'ship.json'
PAIR_CUT_DAYS = (4.0, 10.0, 20.0)


def plant():
    spec = ship_spec.load(ROOT)[0]
    report = operating_point.report(spec); burn, mission = report['operating_point'], report['mission']
    register = tomllib.loads((ROOT / 'data/technology_register.toml').read_text())
    hot_loop = next(entry for table in register.values() if isinstance(table, list) for entry in table if entry.get('id') == 'FT-15')
    return {'source': 'data/wayfarer_3d.toml through operating_point.report; radiator ceiling from technology register FT-15',
            'engines': model.D['engines'], 'partner_lag_s': model.D['partner_lag_s'],
            'departure_t': burn['departure_mass_kg'] / 1e3, 'dry_t': mission['end_mass_kg'] / 1e3,
            'jet_W': burn['peak_jet_power_W'], 've_m_s': burn['exhaust_velocity_m_s'], 'thrust_N': burn['peak_thrust_N'],
            'hot_T_K': spec['radiators']['temperature']['value'], 'ceiling_K': hot_loop['adopted']['hot_T_K'],
            'absorbed_W': burn['peak_absorbed_heat_W'], 'other_hot_W': burn['other_hot_loads_allowance_W'],
            'hot_capacity_W': burn['ideal_rejection_W'], 'planned_burn_d': burn['duration_d'], 'planned_g': burn['accel_g'],
            'crew': spec['crew']['rated_occupancy']['value'], 'mission_v_c': spec['mission']['target_speed']['value']}


def day_and_speed_at_mass(P, power, mass_t):
    flow = 2 * power * P['jet_W'] / P['ve_m_s'] ** 2
    return (P['departure_t'] - mass_t) * 1e3 / flow / DAY_S, P['ve_m_s'] * math.log(P['departure_t'] / mass_t) / C


def loop_temperature_K(P, power, area=1.0):
    return P['hot_T_K'] * ((power * P['absorbed_W'] + P['other_hot_W']) / (P['hot_capacity_W'] * area)) ** 0.25


def result():
    P = plant(); k = model.K
    for key in ('departure_t', 'dry_t', 'jet_W', 've_m_s', 'thrust_N'):
        model.D[key] = P[key]
    to_empty = model.burn(lambda t: k)
    to_mission = model.burn(lambda t: k, stop_v_c=P['mission_v_c'])
    last_stop_day, last_stop_v_c = day_and_speed_at_mass(P, k, math.sqrt(P['departure_t'] * P['dry_t']))
    cuts = []
    for day in PAIR_CUT_DAYS:
        cut = model.burn(lambda t: k if t < day * DAY_S else k / 2, stop_v_c=P['mission_v_c'])
        cuts.append({'cut_pair_day': day, 'days_to_0016c': cut['duration_d']})
    T = loop_temperature_K(P, k)
    return {'study': 'first-ignition-d/ship', 'status': 'CANDIDATE (not canon)', 'plant': P, 'k_sat': k,
            'runaway': {'g_start': to_empty['g_start'], 'g_end': to_empty['g_peak'], 'days_to_empty': to_empty['duration_d'],
                        'days_to_0016c': to_mission['duration_d'], 'thrust_N': k * P['thrust_N']},
            'latest_stop': {'day': last_stop_day, 'v_c': last_stop_v_c,
                            'g': k * P['thrust_N'] / (math.sqrt(P['departure_t'] * P['dry_t']) * 1e3) / G0},
            'heat': {'T_K': T, 'ceiling_K': P['ceiling_K'], 'area_loss_to_ceiling': 1 - (T / P['ceiling_K']) ** 4},
            'pair_cut': cuts, 'inputs_hash': inputs_hash(P)}


def inputs_hash(P):
    h = hashlib.sha256()
    for path in (Path(__file__), HERE / 'model.py'):
        h.update(path.read_bytes())
    h.update(json.dumps(P, sort_keys=True).encode())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    out = result(); RESULT.write_text(json.dumps(out, indent=1) + '\n'); print(json.dumps(out, indent=1))
