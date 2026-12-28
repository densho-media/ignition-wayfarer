"""The DPA-4 leg flown again with the ship the website shows today (issue 56 of the 2026-12-24 visitor review). Standard library only.

    python3 lab/studies/mission-replay/today.py        writes results/leg_today.json, prints the headline (~5 s)

The clock, burn laws, interlocks, dust rules and the drawn geometry are replay.py's, unchanged. Only the ship and its drive differ: departure
and end mass, exhaust velocity, thrust and power come from the ship's operating point (src/wayfarer/operating_point.py), the same numbers the
other pages show, and the bow is today's front (issue 91: a steep cone behind two sacrificial layers on lances). The nozzle ratio of the wide plume is a pure angle and stays. results/dpa4.json (the 18,811 t ship) is kept unchanged: the
films and the dust studies cite it. Still not modelled here: the Stern Shield, so the dust counts stay those of bare faces.
"""
import json
import math

import replay as R
from ship_today import front_faces, inputs_hash, ship_values

RESULT = R.HERE / 'results' / 'leg_today.json'
EARLIER = R.HERE / 'results' / 'dpa4.json'
earlier_ship = R.ship
earlier_dust_step = R.dust_step


def dust_step_with_todays_front(front):
    def step(items, case, before, after, open_windows):
        met = earlier_dust_step(items, case, before, after, open_windows)
        if 'brow' in met:
            speed = max(0.5 * (before['v'] + after['v']), 1.0)
            segment = dict(phase=before['phase'], orient='ENGINE_FIRST' if before['body_deg'] > 90 else 'BOW_FIRST', r=max(0.5 * (before['r'] + after['r']), 0.05),
                           v=speed, ds=speed * (after['t'] - before['t']), dt=after['t'] - before['t'])
            stopped_J = R.P.bumper_defeat_energy(front['layer_standoff_m'], case)
            met['brow'] = sum(R.P.events(dict(items[0]['brow'], area_m2=face['area_m2']), [segment], stopped_J / math.cos(math.radians(face['slope_deg'])), case)
                              for face in front['faces'])
        return met
    return step


def ship():
    values, drive = ship_values(), earlier_ship()
    ve, departure_kg, end_kg = values['exhaust_m_s'], values['departure_kg'], values['end_kg']
    return {**drive, 've': ve, 'departure_t': departure_kg / 1e3, 'dry_t': end_kg / 1e3, 'ledger_end_t': end_kg / 1e3,
            'fusion_TW': drive['jet_TW'] * values['fusion_per_jet'], 'four_burn_v_c': ve * math.log(departure_kg / end_kg) / 4 / R.C, 'margin_t': 0.0,
            'flow_rated': 2 * drive['jet_TW'] * 1e12 / ve ** 2, 'rating_MN': 2 * drive['jet_TW'] * 1e6 / ve}


def design_thrust_MN(departure_t):
    return departure_t * 1e3 * R.sv('design_accel_g') * R.G0 / 1e6


def scenarios(departure_t):
    design_MN = design_thrust_MN(departure_t)
    return [dict(x, line=f'The same leg at a constant 0.25 g: {design_MN:.1f} MN at departure, almost twice the verified structural rating.')
            if x['profile'] == 'RATING' else x for x in R.SCENARIOS]


def build():
    today = ship()
    R.ship, R.SCENARIOS = (lambda: today), scenarios(today['departure_t'])
    R.dust_step = dust_step_with_todays_front(front_faces())
    out, _ = R.build()
    earlier = json.loads(EARLIER.read_text())
    out.pop('dpa1_comparison')
    out['study'] = 'lab/studies/mission-replay (the DPA-4 leg on the ship shown today)'
    out['inputs_hash'] = inputs_hash()
    out['sources']['design_accel_g']['why'] = (f'sizing of the Fiji engines (FT-P3-02, economy mode): {design_thrust_MN(today["departure_t"]):.1f} MN at '
                                               'departure mass, above the verified structural rating')
    out['earlier'] = {'drive': earlier['drive'], 'headline': earlier['headline'], 'inputs_hash': earlier['inputs_hash']}
    return out


def main():
    out = build()
    RESULT.write_text(json.dumps(out, separators=(',', ':')) + '\n')
    print(json.dumps({'drive': out['drive'], 'headline': out['headline'], 'checks': out['checks']}, indent=1))


if __name__ == '__main__':
    main()
