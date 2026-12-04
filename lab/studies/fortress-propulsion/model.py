"""Project FORTRESS, FX-S3: what the drive and the radiators must do for each acceleration regime.

A study: numbers only. Three regimes on one drive, each checked against the crew:
  cruise   the canon power-limited burn (canon exhaust velocity): four burns to and from 0.016 c, the acceleration rising as the
           ship empties
  surge    the same jet power into more reaction mass (FD-S1): short high-G manoeuvres, cooled by the added mass itself
  sprint   3 G held for days at the canon exhaust velocity: the power and heat-rejection gap, and what would close it (FD-S2)
Ship and drive relations come from lab/studies/fortress-envelopes/model.py (which reads data/wayfarer_3d.toml), crew limits from
lab/studies/human-acceleration/model.py. Standard library only.
"""
import hashlib, importlib.util, json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


env = _load('fortress_envelopes', 'lab/studies/fortress-envelopes/model.py')
hum = _load('human_acceleration', 'lab/studies/human-acceleration/model.py')
G0, C, SIGMA = env.G0, env.C, env.SIGMA

ASSUME = {   # PROTOTYPE study assumptions, not canon
    'coolant_MJ_kg': 40.0,          # hydrogen taken from storage to about 2,800 K before it joins the exhaust (sensible heat, ESTIMATE, recalled)
    'blade_T_limit_K': 2800.0,      # carbon-carbon in vacuum: sublimation, not melting, sets the limit (ESTIMATE, recalled)
    'burns': 4, 'cruise_c': 0.016,
}
POWER_ANCHORS = [   # Science Baseline: jet power per kilogram of engine or ship, as recalled (checked = 'recalled')
    {'id': 'P1', 'what': 'Staged-combustion chemical engine (engine alone)', 'MW_per_kg': 2.0, 'class': 'MEASURED', 'checked': 'recalled'},
    {'id': 'P2', 'what': 'Nuclear thermal rocket, tested reactor engine (engine alone)', 'MW_per_kg': 0.15, 'class': 'MEASURED', 'checked': 'recalled'},
    {'id': 'P3', 'what': 'Hall or ion thruster with its power system', 'MW_per_kg': 0.0001, 'class': 'MEASURED', 'checked': 'recalled'},
]
SURGE_CASES = [(3.0, 600.0), (3.0, 3600.0), (3.0, 86400.0), (5.0, 600.0), (10.0, 60.0), (10.0, 600.0)]


def cruise(v, mods_natural=(), mods_stack=None):
    """The four canon burns at constant heat-limited thrust: mass, acceleration range, duration, and the longest-lived steady load
    the crew model allows for that duration (lying the whole burn, and with 8 h a day upright)."""
    mods_stack = hum.MOD_ORDER if hasattr(hum, 'MOD_ORDER') else list(hum.MODS)
    F = env.drive_thrust(v); dv = ASSUME['cruise_c'] * C; m = v['departure_kg']; out = []
    for i in range(ASSUME['burns']):
        b = env.burn(v, m, dv)
        row = {'burn': i + 1, 'm0_t': b['m0_t'], 'm1_t': b['m1_t'], 'days': b['days'], 'g_start': b['g_start'], 'g_end': b['g_end'],
               'g_mean': 0.5 * (b['g_start'] + b['g_end'])}
        for label, mods in (('natural', list(mods_natural)), ('stack', list(mods_stack))):
            for up in (0, 8):
                row[f'limit_{label}_{up}h'] = hum.duty_limit(mods, up, b['days'])
        row['natural_ok_lying'] = row['limit_natural_0h'] >= row['g_end']
        row['natural_ok_8h'] = row['limit_natural_8h'] >= row['g_end']
        row['stack_ok_8h'] = row['limit_stack_8h'] >= row['g_end']
        out.append(row); m = b['m1_t'] * 1e3
    return out


def surge(v, mass_kg, g, seconds, bio):
    a = env.augmented(v, mass_kg, g, seconds)
    heat = v['hot_share'] * v['reject_W']                               # the drive's absorbed heat at full power
    carried = a['flow_kg_s'] * ASSUME['coolant_MJ_kg'] * 1e6            # what the added reaction mass can soak up on its way to the nozzle
    key = 'op_60s' if seconds <= 60 else 'op_1h' if seconds <= 3600 else 'op_1d'
    a.update({'coolant_W': carried, 'coolant_over_drive_heat': carried / heat,
              'natural_ok': bio['couch:natural'][key] >= g, 'stack_ok': bio['couch:stack'][key] >= g, 'crew_key': key})
    return a


def sprint(v, mass_kg, g=3.0):
    """Sustained g at the canon exhaust velocity: the factor on power and heat, and three ways to reject the heat."""
    r = env.requirement(v, mass_kg, g); k = r['radiator_factor']
    flux = v['emissivity'] * SIGMA * v['T_K'] ** 4
    T_same_area = v['T_K'] * k ** 0.25
    return {'g': g, 'mass_t': mass_kg / 1e3, 'power_factor': r['power_factor'], 'jet_power_W': r['jet_power_W'], 'absorbed_W': r['absorbed_W'],
            'jet_MW_per_kg_dry': r['jet_power_W'] / v['burnout_kg'] / 1e6,
            'area_at_canon_T_m2': v['area_m2'] * k * v['hot_share'] + v['area_m2'] * (1 - v['hot_share']),
            'T_at_canon_area_K': T_same_area, 'T_within_limit': T_same_area <= ASSUME['blade_T_limit_K'],
            'absorbed_fraction_at_canon_blades': v['f_abs'] / k, 'flux_W_m2': flux,
            'days_to_cruise': ASSUME['cruise_c'] * C / (g * G0) / 86400}


def light_ship(v, g=3.0):
    """The mass at which the canon drive already gives g: what a 3 G vessel is without any new delta."""
    return {'g': g, 'mass_t': env.drive_thrust(v) / (g * G0) / 1e3, 'share_of_wayfarer_dry': env.drive_thrust(v) / (g * G0) / v['burnout_kg']}


def result():
    v = env.ship(env.spec()); bio = env.result()['biological']
    cr = cruise(v)
    out = {'study': 'fortress-propulsion', 'version': 1, 'assume': ASSUME, 'power_anchors': POWER_ANCHORS,
           'drive': {'thrust_N': env.drive_thrust(v), 'jet_power_W': env.jet_power(env.drive_thrust(v), v['ve']),
                     'jet_MW_per_kg_dry': env.jet_power(env.drive_thrust(v), v['ve']) / v['burnout_kg'] / 1e6,
                     'absorbed_fraction': v['f_abs'], 'hot_budget_W': v['hot_share'] * v['reject_W']},
           'cruise': cr, 'cruise_total_days': sum(b['days'] for b in cr),
           'surge': [surge(v, v['departure_kg'], g, s, bio) for g, s in SURGE_CASES],
           'surge_burnout': [surge(v, v['burnout_kg'], g, s, bio) for g, s in SURGE_CASES],
           'sprint': {'departure': sprint(v, v['departure_kg']), 'burnout': sprint(v, v['burnout_kg'])},
           'light_ship': light_ship(v)}
    out['inputs_hash'] = inputs_hash()
    return out


def inputs_hash():
    h = hashlib.sha256()
    for p in (Path(__file__), ROOT / 'data' / 'wayfarer_3d.toml', ROOT / 'data' / 'architecture' / 'wsi_1_0.json', ROOT / 'lab/studies/fortress-envelopes/model.py', ROOT / 'lab/studies/human-acceleration/model.py'):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'propulsion.json').write_text(json.dumps(r, indent=1) + '\n')
    print('drive', {k: f'{x:.3g}' for k, x in r['drive'].items()})
    for b in r['cruise']:
        print(f"burn {b['burn']}: {b['m0_t']:.0f}->{b['m1_t']:.0f} t, {b['days']:.2f} d, {b['g_start']:.2f}-{b['g_end']:.2f} G | natural lying {b['limit_natural_0h']} / 8h {b['limit_natural_8h']}, stack 8h {b['limit_stack_8h']}"
              f" | ok {b['natural_ok_lying']} {b['natural_ok_8h']} {b['stack_ok_8h']}")
    for s in r['surge']:
        print(f"surge {s['g']:g} G {s['seconds']:.0f} s: {s['propellant_t']:.0f} t ({s['propellant_fraction']*100:.1f} %), dv {(s['dv_m_s'] or float('nan'))/1e3:.0f} km/s, ve {s['ve_m_s']/1e3:.0f} km/s, coolant x{s['coolant_over_drive_heat']:.2f}, crew nat {s['natural_ok']} stack {s['stack_ok']}")
    for k, s in r['sprint'].items(): print('sprint', k, {a: (f'{b:.4g}' if isinstance(b, float) else b) for a, b in s.items()})
    print('light ship', r['light_ship'])
