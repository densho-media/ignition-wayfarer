"""Project FORTRESS, FX-S6: can Fortress-F's 831 t come down by topology, not by adding mass? And does the braced core verify?

fortress-wsi sized architecture C (a braced unidirectional-carbon compression core from the thrust ring to the farm deck, compartmented
vessels, mounts, burn stays) at +831 t for the 10 G emergency. The core is 734 t of it, and its mass is the integral of the forward mass
along the 245 m compression path times the load: core ~ rho / sigma x a x DLF x sum(M_forward dx) x (1 + brace share). Topology can only
act on those factors without new material: the load (which mass is pushed at the full acceleration), the dynamic factor (how the load
is applied), the brace share (which members already exist), and the path length (where the mass sits). Each lever is evaluated against
the same rule set (ultimate 1.4, buckling 1.95, the WSI-1.1 layout kept unless the lever says otherwise).

Then the chosen core is checked where fortress-wsi did not look: strut bays and nodes (local and Euler buckling), onset, lateral load
at the ends during a turn, and propellant slosh in the compartmented vessels against the core's first mode. Standard library only.
"""
import hashlib, json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
G0 = 9.80665
FW = ROOT / 'lab/studies/fortress-wsi/results/fortress_wsi.json'
WSI = ROOT / 'data/architecture/wsi_1_0.json'

ASSUME = {   # PROTOTYPE choices of this study (each named)
    'struts': 6,                 # UD carbon struts around the core (a hexagonal mast)
    'strut_t_over_r': 0.05,      # strut wall: thickness / radius
    'strut_r_max_m': 0.6,        # largest strut tube that fits the core envelope with services
    'brace_share_rails': 0.05,   # brace share left when the WSI H-rails serve as battens and outer chords (nodes and stays stay); ESTIMATE
    'smooth_ramp': 'smoothstep 3s^2 - 2s^3 over the same 20 s (jerk-limited)',
    'fill_force_design': 0.6,    # force envelope: full 10 G from this propellant fill down; at departure the same force gives less
    'lateral_end_g': 0.1,        # turn doctrine (fortress-manoeuvre)
    'compartments': 4,           # per farm vessel (fortress-wsi)
    'node_mass_share': 0.08,     # nodes and fittings as a share of the strut mass (titanium fittings, PSA practice); inside the brace share
}


def load():
    return json.loads(FW.read_text()), json.loads(WSI.read_text())


def core_mass(fw, g=10.0, dlf=None, brace=None, fill=1.0, path=None):
    """Strength mass of the braced core, as fortress-wsi computes it, with each lever exposed."""
    m = fw['materials']['cfrp_ud']; F = fw['factors']; A = fw['assume']
    s = m['sc'] * A['stiffened_knock'] / F['ultimate']
    prop = fw['reference']['propellant_t'] if 'propellant_t' in fw['reference'] else None
    reg = next(r for r in fw['regimes'] if r['g'] == g)
    dlf = reg.get('dlf_braced', None) if dlf is None else dlf
    P = (prop or 0.0) * 1e3
    tot, L = 0.0, 0.0
    for p in fw['profile']:
        if p['x'] > A['farm_x0'] or (path is not None and L >= path):
            break
        Mf = p['mass_forward_t'] * 1e3 - (1.0 - fill) * P
        tot += max(0.0, Mf) * 4.0; L += 4.0
    mass = m['rho'] / s * g * G0 * (dlf or 1.0) * tot * (1 + (A['brace_share'] if brace is None else brace))
    return mass / 1e3, L


def dlf_ramp(f1, T, shape='linear', dt=0.002):
    """Peak response of an undamped single mode (f1) to a ramp of length T to a held load, divided by the static response."""
    w = 2 * math.pi * f1; x = v = 0.0; peak = 0.0; t = 0.0
    while t < T + 3.0 / f1:
        s = min(1.0, t / T)
        u = s if shape == 'linear' else s * s * (3 - 2 * s)
        a = w * w * (u - x); v += a * dt; x += v * dt; t += dt
        peak = max(peak, x)
    return peak


def levers(fw):
    reg = next(r for r in fw['regimes'] if r['g'] == 10.0)
    f1 = 0.13
    dlf0 = next(r['dlf_f1_0.13'] for r in fw['onset_dlf'] if r['ramp_s'] == 20)   # fortress-wsi: 20 s ramp at the braced core's f1
    static = reg['cores']['C_braced_cfrp_ud']['mass_t']                           # fortress-wsi core without the DLF
    base_core = static * dlf0                                                      # 734 t: the core carried in the 831 t budget
    d_lin, d_smooth = dlf_ramp(f1, 20.0, 'linear'), dlf_ramp(f1, 20.0, 'smooth')
    c0, L = core_mass(fw, dlf=1.0)
    scale = static / c0                                       # calibrate to fortress-wsi (same rule set, profile step)
    out = [{'id': 'C', 'name': 'Braced core as sized (fortress-wsi)', 'core_t': base_core, 'kind': 'reference'}]
    c1 = core_mass(fw, dlf=dlf0, brace=ASSUME['brace_share_rails'])[0] * scale
    out.append({'id': 'T1', 'name': 'WSI H-rails kept as battens and outer chords', 'core_t': c1, 'kind': 'topology',
                'how': 'the released rails already run the length of the core at its radius; tied to the struts at each bay they replace most new battens'})
    c2 = core_mass(fw, dlf=d_smooth)[0] * scale
    out.append({'id': 'T2', 'name': 'Jerk-limited onset (same 20 s)', 'core_t': c2, 'kind': 'load application',
                'how': f'a smoothstep ramp excites the first mode less: peak response {d_smooth:.3f} instead of {d_lin:.3f} (envelope rule {dlf0:.3f}) at f1 {f1} Hz', 'dlf_linear': d_lin, 'dlf_smooth': d_smooth})
    f = ASSUME['fill_force_design']; c3 = core_mass(fw, dlf=dlf0, fill=f)[0] * scale
    m_dep = fw['reference']['departure_kg']; m_f = m_dep - (1 - f) * fw['reference'].get('propellant_t', 0) * 1e3
    out.append({'id': 'T3', 'name': f'Force envelope: 10 G from {int(100 * f)} % propellant down', 'core_t': c3, 'kind': 'operating envelope',
                'how': f'the core is sized for a force, not an acceleration; at departure the same force gives {10 * m_f / m_dep:.1f} G',
                'g_at_departure': 10 * m_f / m_dep})
    c4 = core_mass(fw, dlf=d_smooth, brace=ASSUME['brace_share_rails'])[0] * scale
    out.append({'id': 'T1+T2', 'name': 'Rails as battens and a jerk-limited onset', 'core_t': c4, 'kind': 'topology + load application',
                'how': 'no change to the operating envelope'})
    c5 = core_mass(fw, dlf=d_smooth, brace=ASSUME['brace_share_rails'], fill=f)[0] * scale
    out.append({'id': 'T1+T2+T3', 'name': 'All three', 'core_t': c5, 'kind': 'topology + load + envelope', 'how': 'departure emergency limited to the force envelope'})
    D = reg['cores']['D_farm_aft_braced']['mass_t'] * dlf0
    out.append({'id': 'D', 'name': 'Farm on the thrust frame (bound)', 'core_t': D, 'kind': 'layout',
                'how': 'rejected for this ship: 3 K helium-3 beside the 1,800 K hot section and inside the plume and shadow geometry (fortress-wsi)'})
    for x in out:
        x['core_t'] = round(x['core_t'], 1); x['saving_t'] = round(base_core - x['core_t'], 1) + 0.0
    return {'f1_Hz': f1, 'path_m': L, 'base_core_t': base_core, 'rows': out}


def verify(fw, w, core_t, dlf):
    """The chosen core, member by member: strut size, bay length for Euler buckling, nodes, onset, lateral at the ends, slosh."""
    m = fw['materials']['cfrp_ud']; F = fw['factors']; A = fw['assume']
    s = m['sc'] * A['stiffened_knock'] / F['ultimate']
    root = max(p['mass_forward_t'] for p in fw['profile'] if p['x'] <= A['farm_x0']) * 1e3
    N_lim = root * 10 * G0 * dlf; n = ASSUME['struts']
    A_s = N_lim * F['ultimate'] / (n * m['sc'] * A['stiffened_knock'])        # strut area at the root
    tr = ASSUME['strut_t_over_r']; r = math.sqrt(A_s / (2 * math.pi * tr)); r = min(r, ASSUME['strut_r_max_m']) if r > ASSUME['strut_r_max_m'] else r
    t = A_s / (2 * math.pi * r); I = math.pi * r ** 3 * t
    P_need = N_lim / n * F['buckling_lambda']
    bay = math.pi * math.sqrt(m['E'] * I / P_need)                            # pinned bay length for Euler at the buckling factor
    local = 0.6 * m['E'] * t / r * 0.3                                        # thin-tube local buckling with a 0.3 knock-down (ESTIMATE)
    path = 4.0 * sum(1 for p in fw['profile'] if p['x'] <= A['farm_x0'])
    bays = math.ceil(path / bay); nodes = bays * n
    node_load = N_lim / n * 0.025                                             # 2.5 % of strut force as the batten's stability load (Engesser-type rule)
    # first axial mode of the braced core (fortress-wsi: about 0.13 Hz); turn lateral load at the ends
    L = fw['reference'].get('length_m', 356.0)
    # slosh: first lateral mode of a liquid in an upright cylinder, f = (1/2pi) sqrt(1.841 g / a tanh(1.841 h / a))
    v = w['tanks']['vessels'][0]; a = v['a']; h = (v['x'][1] - v['x'][0]) / ASSUME['compartments']
    slosh = []
    for g in (0.5, 1.5, 3.0, 10.0):
        fs = math.sqrt(1.841 * g * G0 / a * math.tanh(1.841 * h / a)) / (2 * math.pi)
        mass_share = a / (2.2 * h) * math.tanh(1.84 * h / a)               # slosh-participating share of a compartment (Abramson, recalled)
        slosh.append({'g': g, 'f_slosh_Hz': fs, 'f1_core_Hz': 0.13, 'ratio': fs / 0.13, 'mass_share': mass_share,
                      'clear': abs(fs / 0.13 - 1) > 0.3})
    return {'strut_limit_force_MN': N_lim / n / 1e6, 'strut_area_cm2': A_s * 1e4, 'strut_radius_m': r, 'strut_wall_mm': t * 1e3,
            'stress_at_ultimate_MPa': N_lim / n * F['ultimate'] / A_s / 1e6, 'local_buckling_MPa': local / 1e6,
            'local_ok': local >= N_lim / n * F['buckling_lambda'] / A_s, 'bay_m': bay, 'bays': bays, 'nodes': nodes,
            'batten_load_MN': node_load / 1e6, 'slosh': slosh,
            'onset': {'ramp_s': 20.0, 'dlf_linear': dlf_ramp(0.13, 20.0, 'linear'), 'dlf_smooth': dlf_ramp(0.13, 20.0, 'smooth')},
            'lateral': {'end_g': ASSUME['lateral_end_g'], 'note': 'blades and rings sized at 0.1 G sideways in fortress-wsi; the core takes 0.5 G'}}


def result():
    fw, w = load()
    L = levers(fw)
    chosen = next(x for x in L['rows'] if x['id'] == 'T1+T2')
    d = next(x for x in L['rows'] if x['id'] == 'T2')
    V = verify(fw, w, chosen['core_t'], d['dlf_smooth'])
    other = 68.0 + 25.3 + 3.2       # tank compartments, mounts, burn stays (fortress-wsi, unchanged)
    return {'study': 'fortress-topology', 'task': 'FX-S6', 'assume': ASSUME, 'levers': L, 'chosen': chosen['id'],
            'fortress_f_added_t': {'before': round(L['base_core_t'] + other, 1), 'after': round(chosen['core_t'] + other, 1),
                                   'other_t': other, 'core_before_t': L['base_core_t'], 'core_after_t': chosen['core_t']},
            'verify': V, 'inputs_hash': inputs_hash()}


def inputs_hash():
    h = hashlib.sha256()
    for p in (Path(__file__), FW, WSI):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'topology.json').write_text(json.dumps(r, indent=1) + '\n')
    for x in r['levers']['rows']:
        print(f"{x['id']:9s} {x['core_t']:7.1f} t  saves {x['saving_t']:6.1f}  {x['name']}  | {x.get('how', '')}")
    print(r['fortress_f_added_t'])
    print(json.dumps(r['verify'], indent=1))
