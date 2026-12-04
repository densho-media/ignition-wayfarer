"""Project FORTRESS, FX-S1: the reference ship and its five acceleration envelopes.

A study: it computes numbers and changes no geometry. Every ship value is read from the approved model: data/wayfarer_3d.toml and,
since WSI-1.1 (main d4fbf6e, owner 2026-12-04), the architecture ledger that operating_point.mission() flies (departure, end mass,
the drive's power cap). The REFERENCE row is the pre-WSI parametric research ship (operating_point.research_mission), kept for
comparison with the studies run against it. The crew
limits come from lab/studies/human-acceleration/results/human_g.json. Standard library only.

Envelopes, kept apart (the mandate's Fortress Principle):
  structural   what the load path is proven for (a force through the thrust structure, and an inertial load on everything aboard)
  propulsion   what the drive can push: thrust = 2 x jet power / exhaust velocity, at the installed power
  thermal      what the radiators can reject: absorbed drive heat against the hot-loop share
  biological   what the crew can take for that long (natural and full Burn Stack, couch and upright)
  direction    along which axes each of the above holds
"""
import hashlib, json, math, sys, tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))
import architecture, operating_point  # noqa: E402  (pure modules of the approved model)
G0 = 9.80665
C = 299792458.0
SIGMA = 5.670374419e-8

# The two ships compared: the approved WSI-1.1 (Track F) and the pre-WSI parametric research ship (Track R) the earlier FORTRESS,
# Vertex and fusion studies were run against. Labels only; the numbers come from operating_point.
REFERENCE = {
    'main': {'label': 'Approved ship (main, WSI-1.1)', 'commit': 'd4fbf6e', 'status': 'APPROVED MODEL, Track F PROTOTYPE reference'},
    'wsi': {'label': 'Pre-WSI research ship', 'commit': 'e4532dc', 'status': 'RESEARCH, superseded as the flown ship',
            'note': 'operating_point.research_mission: parametric full return, protected + operational end mass'},
}
TARGETS = {'sustained_g': 3.0, 'emergency_g': 10.0, 'emergency_s': 60.0, 'structural_g': 10.0, 'cruise_c': 0.016, 'burns': 4}
G_SWEEP = [0.05, 0.1, 0.16, 0.5, 1.0, 1.5, 3.0, 5.0, 10.0]


def spec():
    return tomllib.loads((ROOT / 'data' / 'wayfarer_3d.toml').read_text())


def human():
    return json.loads((ROOT / 'lab' / 'studies' / 'human-acceleration' / 'results' / 'human_g.json').read_text())


def ship(s):
    """The values this study takes from the approved model, each with its key."""
    op = s['physics']['operating_point']; r = s['radiators']
    reject = r['emissivity']['value'] * SIGMA * r['temperature']['value'] ** 4 * r['effective_area']['value']
    m = operating_point.mission(s); cap = operating_point.power_cap_N(s); arch = architecture.enabled(s)
    return {
        'config': architecture.config(s)['provenance']['config_id'] if arch else 'parametric',
        'power_cap_N': cap,
        've': op['exhaust_velocity_m_s'], 'eta': op['directed_efficiency'], 'f_abs': op['absorbed_fraction'],
        'hot_share': op['hot_share'], 'reject_W': reject, 'area_m2': r['effective_area']['value'],
        'T_K': r['temperature']['value'], 'emissivity': r['emissivity']['value'],
        # WSI-1.1 structure is thrust-bounded (load rule, owner PSA-D01): its limit load is the drive's own thrust
        'design_thrust_N': cap if arch else s['propulsion']['design_thrust']['value'] * 1e6,
        'design_ref_kg': m['end_mass_kg'] if arch else s['propulsion']['design_thrust']['reference_mass_kg'],
        'design_g': s['first_ignition']['max_accel'] if 'first_ignition' in s else 1.5,
        'departure_kg': m['departure_mass_kg'], 'burnout_kg': m['end_mass_kg'],
        'length_m': architecture.config(s)['dimensions']['ship_length_m'] if arch else 289.5,
        'research_departure_kg': operating_point.research_mission(s)['departure_mass_kg'],
    }


# --- one drive, four relations -------------------------------------------------------------------------------------------------
def jet_power(thrust_N, ve): return 0.5 * thrust_N * ve
def fusion_power(thrust_N, ve, eta): return jet_power(thrust_N, ve) / eta
def absorbed(thrust_N, v): return v['f_abs'] * fusion_power(thrust_N, v['ve'], v['eta'])
def thermal_thrust(v): return 2 * v['eta'] * v['hot_share'] * v['reject_W'] / (v['f_abs'] * v['ve'])     # the heat-limited thrust
def drive_thrust(v): return min(thermal_thrust(v), v['power_cap_N'])   # the drive pushes at its power cap or the heat limit, the lower
def mass_ratio(dv, ve): return math.exp(dv / ve)


def envelopes(v, mass_kg):
    """Acceleration limits in G at one ship mass. None is OPEN (no number exists), never zero."""
    F_th = drive_thrust(v)
    return {
        'mass_t': mass_kg / 1e3,
        'structural_axial_g': min(v['design_g'], v['design_thrust_N'] / (mass_kg * G0)),   # equipment proof load, and the thrust-structure force
        'structural_equipment_g': v['design_g'],
        'structural_force_g': v['design_thrust_N'] / (mass_kg * G0),
        'structural_lateral_g': None,
        'propulsion_g': F_th / (mass_kg * G0),            # the drive at its power cap (below the heat limit on WSI-1.1)
        'thermal_g': thermal_thrust(v) / (mass_kg * G0),
        'thrust_N': F_th,
    }


def requirement(v, mass_kg, g, ve=None):
    """What holding g at this mass asks of the drive, the radiators and the structure, at exhaust velocity ve (default: canon)."""
    ve = ve or v['ve']; F = g * G0 * mass_kg; q = v['f_abs'] * fusion_power(F, ve, v['eta'])
    return {'g': g, 'mass_t': mass_kg / 1e3, 've_m_s': ve, 'thrust_N': F, 'jet_power_W': jet_power(F, ve),
            'fusion_power_W': fusion_power(F, ve, v['eta']), 'absorbed_W': q,
            'power_factor': F / drive_thrust(v) * ve / v['ve'],
            'radiator_factor': q / (v['hot_share'] * v['reject_W']),
            'structure_force_factor': F / v['design_thrust_N'], 'structure_g_factor': g / v['design_g'],
            'flow_kg_s': F / ve}


def augmented(v, mass_kg, g, seconds):
    """The same installed jet power, more reaction mass: thrust up, exhaust velocity down (F = 2P/ve). Physics allows the trade;
    whether the Fiji / Vertex nozzle can load extra mass into the exhaust is a Fiction Delta (FD-S1), not shown here."""
    P = jet_power(drive_thrust(v), v['ve']); F = g * G0 * mass_kg; ve = 2 * P / F; flow = F / ve
    return {'g': g, 'seconds': seconds, 'mass_t': mass_kg / 1e3, 've_m_s': ve, 've_over_canon': ve / v['ve'], 'flow_kg_s': flow,
            'propellant_t': flow * seconds / 1e3, 'propellant_fraction': flow * seconds / mass_kg,
            # more reaction mass than the ship carries: the surge cannot be flown at this mass with this drive power
            'feasible': flow * seconds < mass_kg,
            'dv_m_s': -ve * math.log(1 - flow * seconds / mass_kg) if flow * seconds < mass_kg else None}


def burn(v, m0, dv, thrust_N=None, g=None):
    """One burn to dv from mass m0: at constant thrust (power-limited) or at constant acceleration g (thrust follows the mass)."""
    ve = v['ve']; m1 = m0 / mass_ratio(dv, ve)
    if g is None:
        F = thrust_N or drive_thrust(v); t = (m0 - m1) / (F / ve)
        return {'mode': 'constant thrust', 'm0_t': m0 / 1e3, 'm1_t': m1 / 1e3, 'days': t / 86400, 'g_start': F / m0 / G0, 'g_end': F / m1 / G0,
                'distance_AU': (ve * t - ve * (m1 / (F / ve)) * math.log(m0 / m1)) / 1.495978707e11, 'peak_power_factor': 1.0}
    t = dv / (g * G0)
    return {'mode': 'constant acceleration', 'm0_t': m0 / 1e3, 'm1_t': m1 / 1e3, 'days': t / 86400, 'g_start': g, 'g_end': g,
            'distance_AU': 0.5 * dv * t / 1.495978707e11, 'peak_power_factor': g * G0 * m0 / drive_thrust(v)}


def reach(v, g, days, burns):
    """Where a sustained burn of g for that long leads: speed, and the mass ratio per burn and for the mission."""
    dv = g * G0 * days * 86400
    return {'g': g, 'days': days, 'dv_m_s': dv, 'dv_c': dv / C, 'mass_ratio_burn': mass_ratio(dv, v['ve']),
            'mass_ratio_mission': mass_ratio(burns * dv, v['ve'])}


def result():
    s = spec(); v = ship(s); h = human(); head = h['headline']
    dv = TARGETS['cruise_c'] * C
    masses = {'main_departure': v['departure_kg'], 'main_burnout': v['burnout_kg'], 'wsi_departure': v['research_departure_kg'],
              'design_reference': v['design_ref_kg']}
    env = {k: envelopes(v, m) for k, m in masses.items()}
    bio = {k: {'op_60s': head[k]['op_60s'], 'op_1h': head[k]['op_1h'], 'op_1d': head[k]['op_1d'], 'op_7d': head[k]['op_7d']}
           for k in ('couch:natural', 'couch:stack', 'upright:natural', 'upright:stack')}
    req = {k: {f'{g:g}': requirement(v, m, g) for g in (1.5, TARGETS['sustained_g'], TARGETS['emergency_g'])}
           for k, m in masses.items() if k != 'design_reference'}
    gaps = {}
    for k in ('main_departure', 'wsi_departure'):
        m = masses[k]; e = env[k]
        gaps[k] = {
            'sustained_3g': {'limit': 'propulsion (the drive at its power cap, just under the heat the radiators reject)',
                             'have_g': e['propulsion_g'], 'power_factor': requirement(v, m, 3)['power_factor'],
                             'radiator_factor': requirement(v, m, 3)['radiator_factor'],
                             'structure_force_factor': requirement(v, m, 3)['structure_force_factor'],
                             'crew_natural_ok': bio['couch:natural']['op_1d'] >= 3, 'crew_stack_ok': bio['couch:stack']['op_7d'] >= 3},
            'emergency_10g_60s': {'structure_force_factor': requirement(v, m, 10)['structure_force_factor'],
                                  'structure_g_factor': 10 / v['design_g'], 'power_factor_canon_ve': requirement(v, m, 10)['power_factor'],
                                  'augmented': augmented(v, m, 10, TARGETS['emergency_s']),
                                  'crew_natural_ok': bio['couch:natural']['op_60s'] >= 10, 'crew_stack_ok': bio['couch:stack']['op_60s'] >= 10},
        }
    burns = {
        'main_today': burn(v, masses['main_departure'], dv),
        'wsi_today': burn(v, masses['wsi_departure'], dv),
        'main_1p5g': burn(v, masses['main_departure'], dv, g=1.5),
        'main_3g': burn(v, masses['main_departure'], dv, g=3.0),
        'wsi_3g': burn(v, masses['wsi_departure'], dv, g=3.0),
    }
    out = {
        'study': 'fortress-envelopes', 'version': 1, 'targets': TARGETS, 'reference': REFERENCE, 'ship': v, 'masses_kg': masses,
        'drive': {'thrust_N': drive_thrust(v), 'thermal_thrust_N': thermal_thrust(v), 'power_cap_N': v['power_cap_N'],
                  'jet_power_W': jet_power(drive_thrust(v), v['ve']),
                  'fusion_power_W': fusion_power(drive_thrust(v), v['ve'], v['eta']), 'hot_budget_W': v['hot_share'] * v['reject_W'],
                  'flow_kg_s': drive_thrust(v) / v['ve'], 've_c': v['ve'] / C},
        'envelopes': env, 'biological': bio, 'requirements': req, 'gaps': gaps, 'burns': burns,
        'reach': {'3g_days_to_cruise': dv / (3 * G0) / 86400, '3g_7p55d': reach(v, 3, 7.55, TARGETS['burns']),
                  'cruise': reach(v, 1, dv / G0 / 86400, TARGETS['burns'])},
        'direction': {
            'thrust_axis': '+X (bow) only: the drive pushes along the spine; braking turns the ship, it does not reverse the thrust',
            'crew': 'couch limits hold chest-to-back along the thrust; upright limits are head-to-foot. Couches must face the thrust at every burn station (REQ-S1).',
            'lateral': 'OPEN: no lateral or bending proof load exists in the approved model; steering is held to 5 % differential thrust (PROTOTYPE)',
            'rings': 'stopped and locked before high thrust (owner rule); a ring kept spinning under 1.5 g is a diagnostic case only',
        },
    }
    out['inputs_hash'] = inputs_hash()
    return out


def inputs_hash():
    h = hashlib.sha256()
    for p in (Path(__file__), ROOT / 'data' / 'wayfarer_3d.toml', ROOT / 'data' / 'architecture' / 'wsi_1_0.json', ROOT / 'lab' / 'studies' / 'human-acceleration' / 'results' / 'human_g.json'):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result()
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'envelopes.json').write_text(json.dumps(r, indent=1) + '\n')
    d = r['drive']; print(f"thermal thrust {d['thermal_thrust_N']/1e6:.2f} MN, jet power {d['jet_power_W']/1e12:.0f} TW, hot budget {d['hot_budget_W']/1e9:.2f} GW")
    for k, e in r['envelopes'].items():
        print(f"{k:18s} {e['mass_t']:8.0f} t  structural {e['structural_axial_g']:.3f} G  propulsion/thermal {e['propulsion_g']:.3f} G")
    for k, g in r['gaps'].items():
        a = g['emergency_10g_60s']['augmented']
        print(f"{k}: 3 G needs power x{g['sustained_3g']['power_factor']:.1f}, thrust structure x{g['sustained_3g']['structure_force_factor']:.1f}; "
              f"10 G/60 s structure x{g['emergency_10g_60s']['structure_force_factor']:.1f}, augmented ve {a['ve_m_s']/1e3:.0f} km/s, {a['propellant_t']:.0f} t")
    for k, b in r['burns'].items():
        print(f"{k:11s} {b['days']:6.2f} d  {b['g_start']:.3f}-{b['g_end']:.3f} G  {b['distance_AU']:.2f} AU  peak power x{b['peak_power_factor']:.1f}")
    print(r['reach'])
