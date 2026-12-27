"""How far the counts behind the new front could be off, on today's leg in expected dust (issue 91).

    python3 lab/studies/front-protection/certainty.py        writes results/certainty.json

Only the shield limit changes between rows; the leg, the dust and the limits are those of lab/studies/dust-shield-validity. `stack` is the same
grain model as lab/studies/dust-impacts with today's gap, for the dust page.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'dust-shield-validity'), str(HERE.parent / 'mission-replay')]
import ship_today  # noqa: E402
import validity as V  # noqa: E402


def defeat_energy_J(case, face, standoff_m):
    return V.exposure.bumper_defeat_energy(standoff_m, case) / math.cos(math.radians(face['slope_deg']))


def grains(limit_of_face, environment='NOMINAL'):
    return sum(V.grains_past_shield(limit_of_face(face), environment) * face['area_m2'] / V.bow_area_m2() for face in FRONT['faces'])


def same_energy(case, standoff_m):
    return lambda face: lambda speed_m_s: 2 * defeat_energy_J(case, face, standoff_m) / speed_m_s ** 2


def same_momentum_from_7_km_s(standoff_m):
    """At 7 km/s the layer must still break the grain up, which caps the stopped mass before the wide gap does."""
    anchor_m_s = V.ANCHOR_KM_S * 1e3
    stopped_kg = V.dust.largest_stopped(anchor_m_s, standoff_m=standoff_m)
    return lambda face: lambda speed_m_s: stopped_kg * anchor_m_s / speed_m_s


def dust_page_stack(standoff_m):
    """What lab/studies/dust-impacts gives for the same trip and grains when its layer stands at today's distance."""
    D, cruise_m_s = V.dust, V.dust.V_CRUISE
    trip, bow = D.mission()[0], dict(D.P.lead_item('Brow', D.BROW_AREA), leads='BOW_FIRST')
    grain = lambda mass_kg, speed_m_s: D.impact(mass_kg, speed_m_s, standoff_m=standoff_m)
    return {'stack': {**{k: v for k, v in D.STACK.items() if k != 'labels'}, 'standoff_m': standoff_m},
            'largest_stopped_kg': {f'{speed:.0f}': D.largest_stopped(speed, standoff_m=standoff_m) for speed in (7e3, 68.4e3, cruise_m_s)},
            'largest_stopped_cruise_range_kg': [pick(D.largest_stopped(cruise_m_s, case, standoff_m=standoff_m) for case in V.CASES) for pick in (min, max)],
            'grains_per_trip': {case: D.P.events(bow, trip, D.P.bumper_defeat_energy(standoff_m, case), case) for case in ('LOW', 'NOMINAL', 'JUSTIFIED', 'HIGH')},
            'checks': [{'m': mass_kg, 'v': speed_m_s, 'r': grain(mass_kg, speed_m_s)} for mass_kg, speed_m_s in D.CHECKS]}


FRONT = ship_today.front_faces()
STANDOFF_M = FRONT['layer_standoff_m']
ROWS = {'rule, HIGH damage': same_energy('HIGH', STANDOFF_M), 'rule, as published': same_energy('NOMINAL', STANDOFF_M), 'rule, LOW damage': same_energy('LOW', STANDOFF_M),
        'rule at 7 km/s, then same momentum': same_momentum_from_7_km_s(STANDOFF_M)}


def main():
    cruise = V.dust.V_CRUISE
    result = {'study': 'lab/studies/front-protection', 'inputs_hash': ship_today.inputs_hash(), 'dust': 'expected (NOMINAL)', 'fiction_counted': False,
              'layer_standoff_m': STANDOFF_M,
              'rows': {name: {'stopped_at_cruise_kg': min(limit(face)(cruise) for face in FRONT['faces']), 'grains_per_leg': grains(limit)} for name, limit in ROWS.items()},
              'dust_page': dust_page_stack(STANDOFF_M)}
    (HERE / 'results' / 'certainty.json').write_text(json.dumps(V.rounded(result), indent=1) + '\n')
    print(json.dumps({**result['rows'], **{k: v for k, v in result['dust_page'].items() if k != 'checks'}}, indent=1))


if __name__ == '__main__':
    main()
