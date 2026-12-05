"""Project FORTRESS, FD-S2: what 3 G held for days would take (Science Baseline / Fiction Delta, steps 1 to 7).

A study: numbers only, no geometry. On the released WSI-1.1 ship (data/architecture/wsi_1_0.json and the operating point of
data/wayfarer_3d.toml) it asks what limits a sustained 3 G burn, how large the gap is, which architectures could close it, which
smallest set of advances does, and what those advances do to the rest of the ship.

Core relation (rocket equation with a power-limited drive). Holding acceleration a at mass m needs jet power P = m a ve / 2. The power
system (drive, hot loop, radiators) has a specific power alpha (jet watts per kilogram). For a mission of n burns of delta-v dv each,
flown at constant a, the departure mass is
    m0 = m_rest * R^n / (1 - (a ve / (2 alpha)) R^n - f_t (R^n - 1))      with R = exp(dv / ve)
(f_t: tankage per tonne of propellant). It closes only if the denominator is positive. At fixed alpha the exhaust velocity that
needs the least specific power is ve = n dv: the canon exhaust velocity is that optimum already, so the gap lies in alpha.
Standard library only.
"""
import hashlib, json, math, tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
G0, C, SIGMA = 9.80665, 299792458.0, 5.670374419e-8

# What scales with the drive's power in the WSI-1.1 ledger (rows by name); the rest of the dry ship does not
POWER_ROWS = {'drive': ['drive_package'], 'thermal': ['hot loop H6a', 'radiators_thermal', 'H6a section S0', 'HOT forward-pointing fin manifolds']}
ASSUME = {
    'blade_T_limit_K': 2600.0,      # refractory carbon / carbide blade with a pressurised lithium loop, Track F ceiling (ESTIMATE)
    'mass_cap_factor': 1.25,        # a sprint ship may be at most this much heavier at departure than WSI-1.1 (design choice)
    'sprint_g': 3.0,
}


def load():
    w = json.loads((ROOT / 'data' / 'architecture' / 'wsi_1_0.json').read_text())
    s = tomllib.loads((ROOT / 'data' / 'wayfarer_3d.toml').read_text())
    return w, s


def ship(w, s):
    op = s['physics']['operating_point']; L = w['ledger']
    rows = {r['item']: r['t'] for r in L['rows']}
    pick = lambda keys: sum(t for k, t in rows.items() if any(k in item for item in [k] for k2 in keys if k.startswith(k2)))
    m = {grp: sum(t for item, t in rows.items() if any(item.startswith(k) for k in keys)) for grp, keys in POWER_ROWS.items()}
    F = w['mission']['thrust_N']; ve = op['exhaust_velocity_m_s']
    P = 0.5 * F * ve
    prop = L['propellant_loaded_t']; tank = L['tankage_t']
    return {'departure_t': L['departure_t'], 'dry_t': L['dry_t'], 'end_t': L['end_of_mission_t'], 'propellant_t': prop, 'tankage_t': tank,
            'tank_per_prop': tank / prop, 'drive_t': m['drive'], 'thermal_t': m['thermal'], 'thrust_N': F, 've': ve, 'jet_W': P,
            'eta': op['directed_efficiency'], 'f_abs': op['absorbed_fraction'], 'T_K': s['radiators']['temperature']['value'],
            'alpha_W_kg': P / ((m['drive'] + m['thermal']) * 1e3), 'alpha_drive_W_kg': P / (m['drive'] * 1e3), 'alpha_thermal_W_kg': P / (m['thermal'] * 1e3),
            'rest_t': L['dry_t'] - tank - m['drive'] - m['thermal'], 'burns': w['mission']['burns'],
            'dv_m_s': w['mission']['velocity_c'] * C}


def departure(v, a, alpha, ve=None, dv=None, n=None, extra_t=0.0):
    """Departure mass (t) of the whole mission flown at constant acceleration a with power-system specific power alpha; None if it
    does not close."""
    ve = ve or v['ve']; dv = dv or v['dv_m_s']; n = n or v['burns']
    Rn = math.exp(n * dv / ve)
    den = 1 - (a * ve / (2 * alpha)) * Rn - v['tank_per_prop'] * (Rn - 1)
    return (v['rest_t'] + extra_t) * Rn / den if den > 0 else None


def baseline(v):
    """Steps 1 and 2: the limit and the gap on the released ship."""
    a3 = ASSUME['sprint_g'] * G0
    need = v['departure_t'] * 1e3 * a3
    return {'drive_g_departure': v['thrust_N'] / (v['departure_t'] * 1e3 * G0), 'drive_g_end': v['thrust_N'] / (v['end_t'] * 1e3 * G0),
            'thrust_needed_N': need, 'power_factor_departure': need / v['thrust_N'], 'power_factor_end': v['end_t'] * 1e3 * a3 / v['thrust_N'],
            'jet_needed_W': 0.5 * need * v['ve'],
            'power_system_share_now': (v['drive_t'] + v['thermal_t']) / v['departure_t'],
            'power_system_share_at_3g_same_alpha': v['departure_t'] * 1e3 * a3 * v['ve'] / 2 / v['alpha_W_kg'] / (v['departure_t'] * 1e3),
            'days_per_burn_now': None, 'days_per_burn_3g': v['dv_m_s'] / a3 / 86400}


def alternatives(v):
    """Step 3: the architectures, each with what it gives."""
    a3 = ASSUME['sprint_g'] * G0; out = []
    # (a) the ship that canon power already pushes at 3 G
    out.append({'id': 'light', 'what': 'a vessel light enough for the canon drive', 'mass_t': v['thrust_N'] / a3 / 1e3,
                'verdict': 'a 740 t vessel is not Wayfarer: 13 % of its dry ship'})
    # (b) surge trade (FD-S1): same power, lower ve; a day at 3 G
    P = v['jet_W']; m = v['departure_t'] * 1e3; F = m * a3; ve = 2 * P / F; flow = F / ve
    out.append({'id': 'surge_day', 'what': 'the surge trade held for a day (more reaction mass, same power)', 've_m_s': ve,
                'reaction_mass_t': flow * 86400 / 1e3, 'verdict': 'needs three times the ship in reaction mass per day'})
    # (c) any exhaust velocity at today's (canon) specific power
    best = min(((departure(v, a3, v['alpha_W_kg'], ve=x * 1e6), x) for x in range(2, 80)), key=lambda t: t[0] or 1e18)
    out.append({'id': 've_scan', 'what': 'any exhaust velocity at the canon specific power', 'closes': best[0] is not None,
                'verdict': 'no exhaust velocity closes the mission at 3 G with the canon power system'})
    # (d) sprint only while light (last burn): power factor at the end of the mission
    out.append({'id': 'late_sprint', 'what': '3 G only near the end of the mission', 'power_factor': v['end_t'] * 1e3 * a3 / v['thrust_N'],
                'verdict': 'still eight times the drive'})
    # (e) fewer, faster burns do not help: the energy of a burn does not depend on a; only the time does
    out.append({'id': 'energy', 'what': 'jet energy of a burn is independent of the acceleration', 'jet_energy_J': 0.5 * (v['departure_t'] - v['departure_t'] / math.exp(v['dv_m_s'] / v['ve'])) * 1e3 * v['ve'] ** 2,
                'verdict': 'propellant and fuel are unchanged: sustained G is purely a power and heat problem'})
    return out


def optimum_ve(v):
    """The exhaust velocity that minimises the specific power needed: n dv (d/dve of ve exp(n dv / ve) = 0)."""
    return {'ve_opt_m_s': v['burns'] * v['dv_m_s'], 've_canon_m_s': v['ve'], 'ratio': v['ve'] / (v['burns'] * v['dv_m_s']),
            'alpha_min_for_closure_W_kg': ASSUME['sprint_g'] * G0 * v['burns'] * v['dv_m_s'] * math.e / 2}


def structure_extra(g):
    """The braced-core increment of lab/studies/fortress-wsi for the regime at or above g (first order)."""
    fw = json.loads((ROOT / 'lab' / 'studies' / 'fortress-wsi' / 'results' / 'fortress_wsi.json').read_text())
    return next(r['budget_C']['added_dry_t'] for r in fw['regimes'] if r['g'] >= g)


def required_alpha(v, g, cap=None):
    """Step 4: the specific power at which the mission at g closes within cap x the WSI-1.1 departure mass (bisection, log)."""
    cap = cap or ASSUME['mass_cap_factor']; a = g * G0; target = cap * v['departure_t']; ex = structure_extra(g)
    lo, hi = v['alpha_W_kg'], v['alpha_W_kg'] * 1e4
    for _ in range(200):
        mid = math.sqrt(lo * hi); m0 = departure(v, a, mid, extra_t=ex)
        lo, hi = (mid, hi) if m0 is None or m0 > target else (lo, mid)
    m0 = departure(v, a, hi, extra_t=ex)
    return {'g': g, 'cap_factor': cap, 'structure_added_t': ex, 'alpha_W_kg': hi, 'factor_over_canon': hi / v['alpha_W_kg'], 'departure_t': m0,
            'power_system_t': m0 * 1e3 * a * v['ve'] / 2 / hi / 1e3, 'jet_W': m0 * 1e3 * a * v['ve'] / 2}


def deltas(v, k):
    """Step 5: share the factor k between the drive (power per drive mass) and heat rejection (absorbed fraction and blade
    temperature). Heat rejection improves by (T / T0)^4 / (f / f0); the drive by its own factor. The combined specific power is
    the harmonic sum of the two masses."""
    md, mt = v['drive_t'], v['thermal_t']; Tk = (ASSUME['blade_T_limit_K'] / v['T_K']) ** 4
    rows = []
    for f_cut in (1.0, 2.0, 4.0, 8.0):
        kt = Tk * f_cut                                   # thermal mass per jet watt falls by kt
        # need (md + mt) / (md / kd + mt / kt) = k  ->  kd
        rest = (md + mt) / k - mt / kt
        kd = md / rest if rest > 0 else None
        rows.append({'blade_T_K': ASSUME['blade_T_limit_K'], 'temperature_gain': Tk, 'absorbed_fraction_cut': f_cut, 'absorbed_fraction': v['f_abs'] / f_cut,
                     'thermal_gain': kt, 'drive_gain_needed': kd})
    return rows


def consequences(v, req):
    """Step 6: what the sprint ship changes elsewhere (first order; the structural increment from lab/studies/fortress-wsi)."""
    fw = json.loads((ROOT / 'lab' / 'studies' / 'fortress-wsi' / 'results' / 'fortress_wsi.json').read_text())
    surge = next(r for r in fw['regimes'] if r['id'] == 'surge')
    a = ASSUME['sprint_g'] * G0; m0 = req['departure_t']
    P = req['jet_W']; heat = P / v['eta'] * v['f_abs']
    return {'jet_PW': P / 1e15, 'fusion_PW': P / v['eta'] / 1e15, 'absorbed_heat_at_canon_fraction_GW': heat / 1e9,
            'structure_added_t': surge['budget_C']['added_dry_t'], 'crew': 'Burn Stack lying down (natural crew limit for a week lying: 1.86 G; stack 5.2 G)',
            'propellant': 'unchanged per tonne of ship (burn energy does not depend on the acceleration)',
            'days_saved_per_burn': v['dv_m_s'] / (v['thrust_N'] / (v['departure_t'] * 1e3)) / 86400 - v['dv_m_s'] / a / 86400,
            'neutron_and_photon_load': 'scales with the fusion power: the shadow shield and the L2 section see the same factor as the jet power',
            'mission_time_saved_days': None}


def result():
    w, s = load(); v = ship(w, s)
    req = {f'{g:g}': required_alpha(v, g) for g in (1.5, 3.0)}
    k = req['3']['factor_over_canon']
    out = {'study': 'fortress-sprint', 'version': 1, 'assume': ASSUME, 'ship': v, 'baseline': baseline(v), 'alternatives': alternatives(v),
           'optimum_ve': optimum_ve(v), 'required': req, 'deltas': deltas(v, k), 'consequences': consequences(v, req['3'])}
    out['inputs_hash'] = inputs_hash()
    return out


def inputs_hash():
    h = hashlib.sha256()
    for p in (Path(__file__), ROOT / 'data' / 'architecture' / 'wsi_1_0.json', ROOT / 'data' / 'wayfarer_3d.toml',
              ROOT / 'lab' / 'studies' / 'fortress-wsi' / 'results' / 'fortress_wsi.json'):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'sprint.json').write_text(json.dumps(r, indent=1) + '\n')
    v, b = r['ship'], r['baseline']
    print(f"power system {v['drive_t']:.0f} + {v['thermal_t']:.0f} t for {v['jet_W']/1e12:.0f} TW jet: alpha {v['alpha_W_kg']/1e6:.0f} MW/kg; rest {v['rest_t']:.0f} t")
    print(f"drive {b['drive_g_departure']:.3f}..{b['drive_g_end']:.3f} G; 3 G needs x{b['power_factor_departure']:.1f} (x{b['power_factor_end']:.1f} at the end); "
          f"power system at today's alpha would be {b['power_system_share_at_3g_same_alpha']*100:.0f} % of the ship")
    for a in r['alternatives']: print(' -', a['id'], a['verdict'])
    o = r['optimum_ve']; print(f"ve optimum {o['ve_opt_m_s']/1e6:.2f} Mm/s vs canon {o['ve_canon_m_s']/1e6:.2f}; alpha for bare closure {o['alpha_min_for_closure_W_kg']/1e6:.0f} MW/kg")
    for g, q in r['required'].items(): print(f"{g} G within {q['cap_factor']}x mass: alpha x{q['factor_over_canon']:.1f}, departure {q['departure_t']:.0f} t, power system {q['power_system_t']:.0f} t, jet {q['jet_W']/1e15:.2f} PW")
    for d in r['deltas']: print('  delta', d)
    print(r['consequences'])
