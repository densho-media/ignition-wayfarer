"""WF-10 (#94): the #88/#93 Earth-Mars flight flown twice in one process, as released and with the #79 reconciled candidate's nominal
mass added (applied_nominal_t to departure and dry mass; same thrust cap, exhaust velocity, epoch and orbits). Read-only; ~10 s.

    python3 lab/studies/connected-experience/flight_delta.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'lab/studies/flight-state'))
import flight_state as F  # noqa: E402

KEEP = ('transfer_days', 'burn_h', 'coast_h', 'peak_speed_vs_earth_km_s', 'propellant_t', 'dhe3_burned_kg', 'ship_clock_behind_s')


def main():
    rwc = json.loads((ROOT / 'lab/variants/reconciled-wayfarer/results/reconciled.json').read_text())
    dm_t = rwc['mass']['applied_nominal_t']
    orig, out = F.ship, dict(source='lab/studies/flight-state flight_state.run (#88), unchanged code; mass patched in memory only',
                              dm_t=dm_t, status='ESTIMATE: the candidate mass is a lab figure, not a ledger change')
    try:
        for name, dm in (('production', 0.0), ('reconciled_nominal', dm_t * 1e3)):
            def ship(dm=dm):
                s = orig(); s['m0'] += dm; s['dry'] += dm
                return s
            F.ship = ship
            r = F.run(log=lambda *a: None, subprocess_check=False)
            out[name] = dict(m0_t=round(ship()['m0'] / 1e3, 2), **{k: r['summary'][k] for k in KEEP},
                             checks=f"{sum(c['result'] == 'PASS' for c in r['checks'])}/{len(r['checks'])} PASS",
                             fails=[c['check'] for c in r['checks'] if c['result'] != 'PASS'])
    finally:
        F.ship = orig
    p, c = out['production'], out['reconciled_nominal']
    out['delta'] = dict(burn_h=[round(b - a, 3) for a, b in zip(p['burn_h'], c['burn_h'])], coast_h=round(c['coast_h'] - p['coast_h'], 3),
                        propellant_t=round(c['propellant_t'] - p['propellant_t'], 3))
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'flight_delta.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out['delta']), p['checks'], c['checks'])


if __name__ == '__main__':
    main()
