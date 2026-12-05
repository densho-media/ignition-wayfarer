"""Project FORTRESS, FX-S7: Fortress-S beyond the 12.7x finding. What would 3 G for days buy, and which lever could deliver it?

fortress-sprint found that 3 G for whole burns needs 12.7 times the canon specific power. That is a finding, not a delta to adopt.
This study asks what the capability buys (mission time, reach, escape), then tests every lever the mandate names: propulsion (power,
exhaust velocity, the FD-S1 trade, beamed power), structure, thermal (absorbed fraction, radiator temperature), and mission
architecture (when and how often the 3 G is flown). Physics fixed: jet power P = m a ve / 2, the rocket equation, sigma T^4.

Drive inputs: FDA Phase III CP1 reverse sizing (f02bb7a, working values) IMPORTED as constants; fortress-sprint for the canon ship.
Standard library only.
"""
import hashlib, json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
G0, C, YEAR = 9.80665, 299792458.0, 365.25 * 86400
SPRINT = ROOT / 'lab/studies/fortress-sprint/results/sprint.json'

# FDA Phase III CP1 reverse sizing (accel at departure -> departure mass, thrust, fusion power, days per burn), working values; IMPORTED
FDA_ROWS = [  # g, departure_t, thrust_MN, fusion_TW, burn1_days, verdict
    (0.5, 19684.1, 96.52, 1158.3, 10.02, 'closes with FT-15 extended to 2,546 K'),
    (1.0, 21239.6, 208.29, 2499.6, 5.01, 'no blade temperature closes; surge or emergency only'),
    (1.5, 21615.1, 317.96, 3815.7, 3.34, 'no blade temperature closes; surge or emergency only'),
    (3.0, 22629.5, 665.76, 7989.6, 1.67, 'no blade temperature closes; surge or emergency only'),
]
FDA_REF = {'absorbed_share': 4e-5, 'hot_T_K': 2546.3, 'hot_ceiling_K': 3000.0, 'hot_capacity_W': 54.346e9, 'jet_W_0p5g': 926.6e12,
           'surge_3g_t_per_h': 708.1, 'source': 'FDA Phase III CP1 (claude/cloud/fiji-drive-architecture f02bb7a), reverse_sizing and modes'}
MISSION = {'v_c': 0.016, 'burns': 4, 'distance_ly': 0.048}      # about 3,000 AU each way: a six-year round trip at 0.016 c, the narrative's mission length (PROTOTYPE; owner 2026-11-27: the six years are narrative only)


def time_cost(g):
    """Mission time lost to finite acceleration: each burn of length T costs T/2 against an instant change of speed."""
    v = MISSION['v_c'] * C; T = v / (g * G0)        # a constant-acceleration approximation of the burn
    lost = MISSION['burns'] * T / 2
    cruise = 2 * MISSION['distance_ly'] * C * YEAR / v
    return {'g': g, 'burn_days': T / 86400, 'lost_days': lost / 86400, 'mission_days': (cruise + lost) / 86400, 'lost_share': lost / (cruise + lost)}


def heat_at(row):
    g, dep, F, fus, days, verdict = row
    q = FDA_REF['absorbed_share'] * fus * 1e12
    T_need = FDA_REF['hot_T_K'] * (q / (FDA_REF['absorbed_share'] * 1158.3e12)) ** 0.25        # same blade area as the 0.5 g ship
    return {'g': g, 'departure_t': dep, 'fusion_TW': fus, 'absorbed_GW': q / 1e9, 'T_same_area_K': T_need,
            'area_factor_at_ceiling': q / (FDA_REF['hot_capacity_W'] * (FDA_REF['hot_ceiling_K'] / FDA_REF['hot_T_K']) ** 4), 'burn_days': days, 'fda_verdict': verdict}


def levers():
    sp = json.loads(SPRINT.read_text()); out = []
    h3 = heat_at(FDA_ROWS[3]); h05 = heat_at(FDA_ROWS[0])
    out.append({'id': 'power', 'lever': 'More drive power (the reverse sizing)', 'result': f'{h3["fusion_TW"] / h05["fusion_TW"]:.1f}x the 0.5 g fusion power; '
                f'absorbed {h3["absorbed_GW"]:.0f} GW needs {h3["T_same_area_K"]:,.0f} K on the same blades or {h3["area_factor_at_ceiling"]:.1f}x the blade area at 3,000 K',
                'closes': False, 'class': 'THEORY'})
    out.append({'id': 've', 'lever': 'Another exhaust velocity', 'result': f'the optimum for the mission is {sp["optimum_ve"]["ratio"]:.3f}x canon: canon ve is already optimal; lowering it raises the propellant faster than it lowers the power',
                'closes': False, 'class': 'THEORY'})
    sd = next(a for a in sp['alternatives'] if a['id'] == 'surge_day')
    out.append({'id': 'fds1', 'lever': 'The FD-S1 trade held for days', 'result': f'{FDA_REF["surge_3g_t_per_h"] * 24:,.0f} t of reaction mass a day at the 0.5 g ship\'s power (fortress-sprint on WSI: {sd["reaction_mass_t"]:,.0f} t a day)',
                'closes': False, 'class': 'THEORY'})
    d = sp['deltas']
    out.append({'id': 'thermal', 'lever': 'Absorb less, run hotter', 'result': f'with blades at 2,600 K, cutting the absorbed fraction 4x still needs {d[2]["drive_gain_needed"]:.1f}x the drive specific power, 8x needs {d[3]["drive_gain_needed"]:.1f}x',
                'closes': False, 'class': 'FICTION DELTA (not adopted)'})
    out.append({'id': 'structure', 'lever': 'Structure', 'result': f'{sp["required"]["3"]["structure_added_t"]:.0f} t: not the limit (the braced core of Fortress-F already carries 10 G)',
                'closes': True, 'class': 'THEORY'})
    out.append({'id': 'beamed', 'lever': 'Beamed power from outside the ship (departure only)', 'result':
                f'moves the {h3["fusion_TW"] / 1000:.0f} PW plant and its radiators off the ship, but needs a beam source of petawatts held on the ship across 1.67 days and about '
                f'{0.5 * 3 * G0 * (1.67 * 86400) ** 2 / 1.496e11:,.0f} AU; nothing at the return end', 'closes': False, 'class': 'SPECULATIVE (Track R direction, sent to the Fiji Drive study)'})
    out.append({'id': 'mission', 'lever': 'Mission architecture: what 3 G buys', 'result': '', 'closes': None, 'class': 'THEORY'})
    return out


def result():
    tc = [time_cost(g) for g in (0.14, 0.5, 1.0, 1.5, 3.0)]
    L = levers()
    m = next(x for x in L if x['id'] == 'mission'); a, b = tc[1], tc[-1]
    m['result'] = (f'at 0.5 g the four burns cost {a["lost_days"]:.0f} days of a {a["mission_days"] / 365.25:.1f}-year round trip ({100 * a["lost_share"]:.1f} %); '
                   f'3 g saves {a["lost_days"] - b["lost_days"]:.0f} days ({100 * (a["lost_share"] - b["lost_share"]):.1f} % of the trip)')
    return {'study': 'fortress-s', 'task': 'FX-S7', 'fda': FDA_REF, 'fda_rows': [heat_at(r) for r in FDA_ROWS], 'mission': MISSION, 'time_cost': tc, 'levers': L,
            'verdict': 'Fortress-S is not a ship to build: holding 3 G for days is a power and heat problem that no exhaust velocity, structure, '
                       f'or mission timing closes, and it saves {a["lost_days"] - b["lost_days"]:.0f} days ({100 * (a["lost_share"] - b["lost_share"]):.1f} %) of a six-year trip against the 0.5 g design. '
                       '3 G stays a surge of Fortress-F (FD-S1, about an hour). '
                       'Fortress-S is kept as a named technology requirement: specific power x7 with a 4x cut of the absorbed fraction, or beamed power at departure.',
            'inputs_hash': inputs_hash()}


def inputs_hash():
    h = hashlib.sha256()
    for p in (Path(__file__), SPRINT):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'fortress_s.json').write_text(json.dumps(r, indent=1) + '\n')
    for x in r['time_cost']:
        print(f"{x['g']:4.2f} g burn {x['burn_days']:6.1f} d lost {x['lost_days']:6.1f} d share {100 * x['lost_share']:.2f} %  trip {x['mission_days'] / 365.25:.1f} y")
    for x in r['fda_rows']:
        print(x)
    for x in r['levers']:
        print(f"{x['id']:9s} {x['closes']!s:5s} {x['result']}")
    print(r['verdict'])
