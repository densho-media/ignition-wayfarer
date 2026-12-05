"""Project FORTRESS, FX-S4b: the Fortress Principle on the released WSI-1.1 ship.

A study: numbers only, no geometry. It reads the released WSI-1.1 configuration (data/architecture/wsi_1_0*.json: the PSA member
export with its axial forces at the operating thrust, the tank farm, the equipment, the mass properties and the closure criteria) and
asks what the FORTRESS acceleration regimes (cruise 1.5 G, surge 3 G, emergency 10 G) demand of it, load path by load path, and
which structural principle carries them best. WSI-1.1 stays the production ship; every architecture here is a FORTRESS research
variant (Track F, PROTOTYPE), never a change to it.

Method (first order, stated): the member forces of a linear static model scale with the acceleration for the same mass
distribution, so the export at the operating thrust gives every member's force at any load. Alternatives are sized on the ship's
own axial load profile N(x) recovered from the export. Not a structural proof: no joints, fatigue, thermal stress or a new FE run.
Standard library only.
"""
import hashlib, json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
G0 = 9.80665
ARCH = ROOT / 'data' / 'architecture'

# Factors (Fortress Principle: design from the maximum operational load downward; the operational load is the LIMIT load)
FACTORS = {
    'ultimate': 1.4,        # PSA-D01 load rule for WSI-1.1 (limit x 1.4); NASA-STD-5001 class value for crewed structure (recalled)
    'proof': 1.1,           # proof test of the primary structure above limit (ESTIMATE, recalled practice 1.05 to 1.25)
    'buckling_lambda': 1.95,  # WSI-D5 / PSA: buckling factor on the operating thrust, 1.87 x DLF 1.04
    'class': 'ESTIMATE',
}
REGIMES = [   # FORTRESS drive regimes (lab/studies/fortress-propulsion); limit loads along the axis
    {'id': 'cruise', 'g': 1.5, 'lateral_g': 0.05, 'ramp_s': 60.0, 'what': 'cruise to 1.5 G (days)'},
    {'id': 'surge', 'g': 3.0, 'lateral_g': 0.1, 'ramp_s': 30.0, 'what': 'surge, 3 G for about an hour'},
    {'id': 'emergency', 'g': 10.0, 'lateral_g': 0.1, 'ramp_s': 20.0, 'what': 'emergency, 10 G for about a minute (onset 0.5 G/s)'},
]
# Materials for the alternatives (handbook values, recalled; WSI's own table is used for the WSI members)
MAT = {
    'cfrp_qi': {'name': 'CFRP quasi-isotropic, stiffened shell (Track R)', 'rho': 1580, 'E': 60e9, 'sc': 600e6, 'st': 800e6, 'track': 'R'},
    'cfrp_ud': {'name': 'CFRP unidirectional (IM7 class) struts, braced (Track R)', 'rho': 1580, 'E': 165e9, 'sc': 1600e6, 'st': 2700e6, 'track': 'R'},
    'cfrp_hm': {'name': 'CFRP high modulus (WSI rails, CFRPHM)', 'rho': 1650, 'E': 260e9, 'sc': 450e6, 'st': 1200e6, 'track': 'R'},
}
ASSUME = {
    'brace_share': 0.15,        # stays, battens and nodes of a braced (guyed) compression core, as a share of the core (ESTIMATE)
    'stiffened_knock': 0.85,    # stiffened shell reaches this share of the material's compression strength (ESTIMATE)
    'effective_length_K': 2.0,  # global buckling of the core, cantilever-equivalent (conservative; the ship is free-free under a follower thrust)
    'mount_c_per_g': 0.002,     # equipment mount mass per unit mass and ultimate G (launch practice: about 5 % at 25 G, recalled)
    'blade_areal_kg_m2': 10.0,  # radiator blade with spars (as in fortress-architecture)
    'farm_x0': 109.25,          # the farm's aft skirt deck (WSI tanks.supports)
    'ring_kg': 330_000.0,       # one habitat ring with its outfit (fortress-architecture; WSI ring structure 24.8 t + habitats)
    'ring_spokes': 6, 'stay_angle_deg': 45.0,
}


def load():
    w = json.loads((ARCH / 'wsi_1_0.json').read_text())
    st = json.loads((ARCH / 'wsi_1_0_structure.json').read_text())
    return w, st


def wsi_materials(w):
    m = {x['id']: {'E': x['E_GPa'][0] * 1e9, 'F': x['Fcy_MPa'][0] * 1e6, 'Ft': (x.get('Fty_MPa') or x['Fcy_MPa'])[0] * 1e6, 'rho': x['rho']} for x in w['structural_materials']}
    m.setdefault('AL5083', {'E': 70e9, 'F': 125e6, 'Ft': 125e6, 'rho': 2660})      # tie ring alloy (not in the WSI table; lower handbook value)
    return m


def reference(w, st):
    """The load case of the member export: the departure ship at the operating thrust."""
    F = w['mission']['thrust_N']; m0 = w['ledger']['departure_t'] * 1e3; m1 = w['ledger']['end_of_mission_t'] * 1e3
    return {'thrust_N': F, 'departure_kg': m0, 'end_kg': m1, 'a_ref': F / m0, 'g_ref': F / m0 / G0, 'g_end': F / m1 / G0,
            'lambda_min': w['structure_summary']['lam_min'], 'f1_Hz': w['structure_summary']['f1_Hz'], 'structure_t': w['ledger']['structure_installed_t'],
            'dry_t': w['ledger']['dry_t'], 'propellant_t': w['ledger']['propellant_loaded_t'], 'length_m': w['dimensions']['ship_length_m']}


def members(w, st):
    """Each primary member's force at the reference load, its capacity (strength; local and Euler buckling in compression) and mass."""
    mats, N = wsi_materials(w), st['nodes']
    out = []
    for m in st['members']:
        if m['mat'] == 'IFACE':
            continue
        a, b = N[m['a']], N[m['b']]; L = math.dist(a, b); r, t = m['r'], m['t']; x = wsi = mats[m['mat']]
        A = 2 * math.pi * r * t; I = math.pi * r ** 3 * t
        if m['N_MN'] < 0:
            cap = min(math.pi ** 2 * x['E'] * I / L ** 2, A * min(x['F'], 0.605 * 0.35 * x['E'] * t / r))
            need = FACTORS['buckling_lambda']
        else:
            cap, need = A * x['Ft'], FACTORS['ultimate']
        out.append({'fam': m['fam'], 'x': 0.5 * (a[0] + b[0]), 'dx': abs(b[0] - a[0]), 'L': L, 'N': m['N_MN'] * 1e6, 'cap': cap, 'need': need,
                    'mass_kg': wsi['rho'] * A * L, 'E': wsi['E'], 'A': A, 'margin': cap / max(abs(m['N_MN']) * 1e6, 1.0)})
    return out


def profile(mem, ref, step=4.0):
    """N(x): the axial compression the structure carries through each station at the reference load, and the mass forward of it."""
    xs, out = [], []
    x = -135.0
    while x < 205.0:
        n = sum(m['N'] * m['dx'] / m['L'] for m in mem if m['x'] - m['dx'] / 2 < x < m['x'] + m['dx'] / 2)
        out.append({'x': x, 'N_ref': n, 'mass_forward_kg': -n / ref['a_ref']})
        x += step
    return out


def wsi_limits(mem, ref):
    """How far the released structure goes: the acceleration at which the first member reaches its required factor, full and empty."""
    worst = min(m['margin'] / m['need'] for m in mem)
    F_allow = ref['thrust_N'] * worst
    lam_F = ref['thrust_N'] * ref['lambda_min'] / FACTORS['buckling_lambda']        # PSA's own global buckling result
    F = min(F_allow, lam_F)
    return {'member_margin_over_need_min': worst, 'thrust_allowed_N': F, 'governed_by': 'global buckling (PSA lambda)' if lam_F < F_allow else 'member',
            'g_full': F / ref['departure_kg'] / G0, 'g_end': F / ref['end_kg'] / G0, 'drive_g_full': ref['g_ref'], 'drive_g_end': ref['g_end']}


def scaled_wsi(mem, ref, g, fill=1.0):
    """Architecture A: the released H-rail structure, every member resized to carry g (no change of principle).
    'thicken' keeps each tube's radius (mass grows with the load); 'reshape' lets radius and wall grow together (Euler members grow
    with the square root of the load). Fill is the propellant left (1 = departure)."""
    k = g / ref['g_ref'] * mass_scale(ref, fill)
    thick = reshape = 0.0
    for m in mem:
        u = k * m['need'] / m['margin']            # required capacity over present capacity
        thick += m['mass_kg'] * max(1.0, u)
        reshape += m['mass_kg'] * max(1.0, math.sqrt(u) if m['N'] < 0 else u)
    base = sum(m['mass_kg'] for m in mem)
    return {'members_t': base / 1e3, 'thicken_t': thick / 1e3, 'reshape_t': reshape / 1e3}


def mass_scale(ref, fill):
    """Member forces at a fill level relative to departure (the farm empties; first order: the forward load falls with the propellant)."""
    fwd = ref['departure_kg'] - 0.0
    return (ref['departure_kg'] - (1 - fill) * ref['propellant_t'] * 1e3) / fwd


def core(prof, ref, g, mat, braced, farm_aft=False):
    """Architectures B to D: one continuous compression core from the thrust ring to the farm deck, sized at the ultimate load.
    Strength mass: integral of rho * N(x) / sigma. Global stability: the core radius at which a strength-sized tube of that length
    stays stable (cantilever-equivalent K); a braced core is held at short intervals by stays and only pays the brace share.
    farm_aft: the propellant stands on the thrust frame instead of 240 m forward (research only; conflicts listed in NOTES)."""
    a = g * G0; m = MAT[mat]; s = m['sc'] * ASSUME['stiffened_knock'] / FACTORS['ultimate']
    mass, Lc, Nmax, prop = 0.0, 0.0, 0.0, ref['propellant_t'] * 1e3
    for p in prof:
        if p['x'] > ASSUME['farm_x0']:
            break
        Mf = p['mass_forward_kg'] - (prop if farm_aft else 0.0)
        N = max(0.0, Mf) * a
        mass += m['rho'] * N * 4.0 / s; Lc += 4.0; Nmax = max(Nmax, N)
    R = ASSUME['effective_length_K'] * Lc / math.pi * math.sqrt(2 * s * FACTORS['buckling_lambda'] / (FACTORS['ultimate'] * m['E']))
    if braced:
        mass *= 1 + ASSUME['brace_share']
    E_A = Nmax / s * m['E']                         # axial stiffness of the strength-sized core at its root
    return {'material': mat, 'braced': braced, 'farm_aft': farm_aft, 'length_m': Lc, 'root_force_limit_MN': Nmax / 1e6,
            'mass_t': mass / 1e3, 'stable_radius_m': None if braced else R, 'EA_N': E_A}


def dlf(ramp_s, f1_hz):
    """Dynamic load factor of an undamped mode under a linear ramp to a held load: 1 + |sin(pi tau)| / (pi tau), tau = ramp x f1.
    The envelope 1 + 1 / (pi tau) is used (phase not controlled). A jerk-limited (smoothstep) ramp is lower still."""
    tau = ramp_s * f1_hz
    return 1.0 + 1.0 / (math.pi * tau) if tau > 0 else 2.0


def f1_needed(ramp_s, dlf_max=1.05):
    return 1.0 / (math.pi * (dlf_max - 1.0) * ramp_s)


def f1_scaled(ref, EA_new_N, EA_ref_N):
    """First axial mode of an alternative: f scales with the square root of the axial stiffness at the same mass distribution."""
    r = EA_new_N / EA_ref_N
    return {'EA_ref_N': EA_ref_N, 'ratio': r, 'f1_full_Hz': ref['f1_Hz']['1.0'] * math.sqrt(r)}


def EA_at(mem, x=0.0):
    """Axial stiffness of the released structure through a station: E A cos^2 of every member crossing it."""
    return sum(m['E'] * m['A'] * (m['dx'] / m['L']) ** 2 for m in mem if m['x'] - m['dx'] / 2 < x < m['x'] + m['dx'] / 2)


def tanks(w, g):
    """The farm: 13 vessels standing on their aft skirts, each a 95 m column along the thrust. Wall over propellant at the aft dome
    is 2 a h rho_wall / sigma (independent of the propellant density); intermediate bulkheads cut the column."""
    v = w['tanks']['vessels']; h = max(x['x'][1] - x['x'][0] for x in v); prop = sum(x['loaded_t'] for x in v)
    m = MAT['cfrp_qi']; s = m['st'] / FACTORS['ultimate']; a = g * G0
    out = {}
    for n in (1, 2, 4, 8):
        hb = h / n
        bottom = 2 * a * hb * m['rho'] / s
        out[str(n)] = {'compartments': n, 'head_m': hb, 'wall_over_propellant_bottom': bottom, 'wall_over_propellant_mean': bottom / 2,
                       'extra_wall_t': bottom / 2 * prop}
    dome = {k: max(x['loaded_t'] for x in v) * 1e3 * a / 1e6 for k in ('max_vessel_limit_MN',)}
    return {'column_m': h, 'propellant_t': prop, 'by_compartments': out, 'skirt_load_limit_MN': prop * 1e3 * a / 1e6, **dome}


def blades(g_axial, g_lateral, length_m=172.27, span_m=30.5):
    m_len = ASSUME['blade_areal_kg_m2'] * span_m
    shear = m_len * g_axial * G0
    moment = m_len * g_lateral * G0 * span_m / 2
    spar = 2 * moment / 0.5 / (MAT['cfrp_qi']['sc'] / FACTORS['ultimate']) * MAT['cfrp_qi']['rho'] * (2 / 3) * FACTORS['ultimate']
    return {'blade_t': m_len * length_m / 1e3, 'root_shear_kN_m': shear / 1e3, 'root_moment_kNm_m': moment / 1e3, 'spar_share': spar / ASSUME['blade_areal_kg_m2']}


def equipment(w, g):
    eq = [e for e in w['equipment'] if e.get('mass_t') and not e['id'].startswith('FARM')]
    M = sum(e['mass_t'] for e in eq)
    env = next(l['axial_g'] for l in w['load_cases'] if l['id'] == 'LC-ENV')
    c = ASSUME['mount_c_per_g']
    return {'equipment_t': M, 'design_envelope_g': env, 'load_factor_over_envelope': g / env,
            'mount_share_now': c * env * FACTORS['ultimate'], 'mount_share_at_g': c * g * FACTORS['ultimate'],
            'added_mount_t': M * c * (g - env) * FACTORS['ultimate'], 'heaviest': max(eq, key=lambda e: e['mass_t'])['id']}


def rings(g):
    """The habitat rings stopped and locked for a burn: six tension burn stays per ring (fortress-architecture), at the WSI ring radius."""
    a = g * G0; n = ASSUME['ring_spokes']; th = math.radians(ASSUME['stay_angle_deg']); R = 30.0; share = ASSUME['ring_kg'] / n
    T = share * a / math.sin(th); Ls = R / math.cos(th)
    mass = T * FACTORS['ultimate'] / MAT['cfrp_ud']['st'] * Ls * MAT['cfrp_ud']['rho'] * n * 2
    return {'stay_tension_limit_MN': T / 1e6, 'stays_two_rings_t': mass / 1e3, 'ring_to_core_limit_MN': ASSUME['ring_kg'] * a / 1e6}


def result():
    w, st = load(); ref = reference(w, st); mem = members(w, st); prof = profile(mem, ref)
    lim = wsi_limits(mem, ref); EA_ref = EA_at(mem, 0.0)
    regimes = []
    rocket = ref['departure_kg'] / ref['end_kg']
    for R in REGIMES:
        g = R['g']
        A = scaled_wsi(mem, ref, g * dlf(R['ramp_s'], ref['f1_Hz']['1.0']))
        cores = {
            'B_keel_cfrp_qi': core(prof, ref, g, 'cfrp_qi', braced=False),
            'C_braced_cfrp_ud': core(prof, ref, g, 'cfrp_ud', braced=True),
            'D_farm_aft_braced': core(prof, ref, g, 'cfrp_ud', braced=True, farm_aft=True),
        }
        for k, c in cores.items():
            if c['farm_aft']:        # the mass distribution changes: the stiffness scaling does not apply; the WSI mode is kept
                c['f1_Hz'], c['EA_ratio'] = None, None
            else:
                fs = f1_scaled(ref, c['EA_N'], EA_ref); c['f1_Hz'] = fs['f1_full_Hz']; c['EA_ratio'] = fs['ratio']
            c['dlf'] = dlf(R['ramp_s'], c['f1_Hz'] or ref['f1_Hz']['1.0'])
            c['ramp_for_dlf_1.05_s'] = 1.0 / (math.pi * 0.05 * (c['f1_Hz'] or ref['f1_Hz']['1.0']))
            c['mass_t_with_dlf'] = c['mass_t'] * c['dlf']
        regimes.append({**R, 'dlf_wsi': dlf(R['ramp_s'], ref['f1_Hz']['1.0']), 'f1_needed_for_dlf_1.05_Hz': f1_needed(R['ramp_s']),
                        'A_scaled_wsi': A, 'cores': cores, 'tanks': tanks(w, g), 'blades_axial': blades(g, 0.0), 'blades_lateral': blades(0.0, R['lateral_g']),
                        'equipment': equipment(w, g), 'rings': rings(g)})
    for r in regimes:
        b = r['cores']['C_braced_cfrp_ud']
        added = (b['mass_t_with_dlf'] + r['tanks']['by_compartments']['4']['extra_wall_t'] + r['equipment']['added_mount_t'] + r['rings']['stays_two_rings_t'])
        r['budget_C'] = {'added_dry_t': added, 'share_of_dry': added / ref['dry_t'], 'departure_cost_rocket_t': added * rocket, 'departure_cost_integrated_t': added * 3.9}
        a = r['A_scaled_wsi']
        r['budget_A'] = {'added_dry_t': a['reshape_t'] - a['members_t'], 'thicken_added_t': a['thicken_t'] - a['members_t']}
    onset = [{'ramp_s': t, **{f'dlf_f1_{f}': round(dlf(t, f), 3) for f in (0.105, 0.13, 0.32)}} for t in (5, 10, 20, 30, 60, 120)]
    out = {'study': 'fortress-wsi', 'onset_dlf': onset, 'version': 1, 'config': w['provenance']['config_id'], 'track': 'F research variant (PROTOTYPE); WSI-1.1 unchanged',
           'factors': FACTORS, 'assume': ASSUME, 'materials': MAT, 'reference': ref, 'wsi_limits': lim,
           'profile': [{'x': p['x'], 'N_ref_MN': round(p['N_ref'] / 1e6, 3), 'mass_forward_t': round(p['mass_forward_kg'] / 1e3, 1)} for p in prof],
           'farm_share_forward_of_deck': next(p for p in prof if p['x'] >= 100)['mass_forward_kg'] / ref['departure_kg'],
           'regimes': regimes, 'rocket_ratio': rocket}
    out['inputs_hash'] = inputs_hash()
    return out


def inputs_hash():
    h = hashlib.sha256()
    for p in (Path(__file__), ARCH / 'wsi_1_0.json', ARCH / 'wsi_1_0_structure.json'):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'fortress_wsi.json').write_text(json.dumps(r, indent=1) + '\n')
    ref, lim = r['reference'], r['wsi_limits']
    print(f"WSI-1.1: {ref['departure_kg']/1e6:.2f} kt, thrust {ref['thrust_N']/1e6:.1f} MN, drive {ref['g_ref']:.3f}..{ref['g_end']:.3f} G; structure allows "
          f"{lim['g_full']:.2f} G full / {lim['g_end']:.2f} G empty ({lim['governed_by']}); farm forward of the deck {r['farm_share_forward_of_deck']*100:.0f} %")
    for R in r['regimes']:
        A = R['A_scaled_wsi']
        print(f"--- {R['id']} {R['g']} G: DLF WSI {R['dlf_wsi']:.2f}, f1 for DLF 1.05 {R['f1_needed_for_dlf_1.05_Hz']:.2f} Hz")
        print(f"  A scaled WSI members {A['members_t']:.0f} t -> thicken {A['thicken_t']:.0f} t / reshape {A['reshape_t']:.0f} t")
        for k, c in R['cores'].items():
            print(f"  {k:22s} {c['mass_t']:7.0f} t (x DLF {c['dlf']:.2f} = {c['mass_t_with_dlf']:.0f} t)  root {c['root_force_limit_MN']:.0f} MN  R_stable {c['stable_radius_m'] and round(c['stable_radius_m'],1)} m  f1 {c['f1_Hz'] and round(c['f1_Hz'],3)} Hz")
        t = R['tanks']['by_compartments']
        print(f"  tanks wall/prop mean 1 comp {t['1']['wall_over_propellant_mean']*100:.1f} %, 4 comp {t['4']['wall_over_propellant_mean']*100:.2f} % ({t['4']['extra_wall_t']:.0f} t); skirts {R['tanks']['skirt_load_limit_MN']:.0f} MN")
        e = R['equipment']; print(f"  equipment {e['equipment_t']:.0f} t at {e['load_factor_over_envelope']:.1f}x its envelope, mounts +{e['added_mount_t']:.0f} t; rings stays {R['rings']['stays_two_rings_t']:.1f} t")
        print(f"  blades lateral {R['lateral_g']} G spars {R['blades_lateral']['spar_share']*100:.1f} %; budget C +{R['budget_C']['added_dry_t']:.0f} t dry ({R['budget_C']['share_of_dry']*100:.0f} %), departure +{R['budget_C']['departure_cost_rocket_t']:.0f}..{R['budget_C']['departure_cost_integrated_t']:.0f} t")
