"""Project FORTRESS, FX-S2: what a 10 G Wayfarer is from the load path down.

A study: numbers only, no geometry. First-order sizing of each load path as a function of the design acceleration, so the cost of
"build for the maximum load first" is visible item by item: the spine in tension or compression, the locked rings, the radiator
blades, the tanks. Ship values come from data/wayfarer_3d.toml; MATERIALS and ASSUME are stated here with their class.
Standard library only.

Not a structural proof: no dynamics, no joints, no fatigue, no thermal stress. A credible load path is not a strength result.
"""
import hashlib, json, math, tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
G0 = 9.80665

# Science Baseline materials: room-temperature handbook values as recalled (checked = 'recalled', FX-H2 style re-read pending).
# strength_t / strength_c are ultimate (composites) or yield (metals) in Pa; E in Pa; rho in kg/m3.
MATERIALS = {
    'cfrp_ud':  {'name': 'Carbon fibre, unidirectional (IM7 class)', 'rho': 1580, 'E': 165e9, 'strength_t': 2700e6, 'strength_c': 1600e6, 'class': 'MEASURED', 'checked': 'recalled'},
    'cfrp_qi':  {'name': 'Carbon fibre, quasi-isotropic laminate', 'rho': 1580, 'E': 60e9, 'strength_t': 800e6, 'strength_c': 600e6, 'class': 'MEASURED', 'checked': 'recalled'},
    'ti64':     {'name': 'Titanium Ti-6Al-4V', 'rho': 4430, 'E': 114e9, 'strength_t': 880e6, 'strength_c': 880e6, 'class': 'MEASURED', 'checked': 'recalled'},
    'alli2195': {'name': 'Aluminium-lithium 2195', 'rho': 2700, 'E': 76e9, 'strength_t': 500e6, 'strength_c': 500e6, 'class': 'MEASURED', 'checked': 'recalled'},
}
ASSUME = {   # every entry is a PROTOTYPE study assumption, not canon
    'safety_factor': 1.5,                # on ultimate / yield
    'shell_knockdown': 0.35,             # thin monocoque cylinder under axial compression, lower-bound practice (NASA SP-8007 range 0.2 to 0.5)
    'shell_classical': 0.605,            # sigma_cr = k * E * t / R for nu = 0.3
    'spine_radius_m': 6.0,
    'thrust_frame_m': 40.0,              # propellant sits within this length of the thrust structure (short load path)
    'stay_angle_deg': 45.0,              # burn stays from the ring rim forward to the spine
    'blade_areal_kg_m2': 10.0,           # radiator blade with its spars
    'blade_spar_depth_m': 0.5,
    'tank_head_m': 40.0,                 # tallest unbroken propellant column along the thrust
    'spoke_chords': 2,
}
G_CASES = [1.5, 3.0, 5.0, 10.0]
LAUNCH_ANCHORS = [   # what flight hardware is already built for (Science Baseline: 10 G equipment is ordinary; 10 G large structure is not)
    {'id': 'L1', 'what': 'Satellite primary structure, quasi-static design load on a medium launcher', 'g': '5 to 6 axial, about 2 lateral', 'class': 'MEASURED', 'checked': 'recalled'},
    {'id': 'L2', 'what': 'Crewed capsule, nominal ascent and entry', 'g': '3 to 4.5', 'class': 'MEASURED', 'checked': 'recalled'},
    {'id': 'L3', 'what': 'Crewed capsule, ballistic entry or launch abort', 'g': '8 to 15 for seconds', 'class': 'MEASURED', 'checked': 'recalled'},
    {'id': 'L4', 'what': 'Equipment mounting brackets, typical unit design factors', 'g': '10 to 25', 'class': 'MEASURED', 'checked': 'recalled'},
]


def spec():
    return tomllib.loads((ROOT / 'data' / 'wayfarer_3d.toml').read_text())


def ship(s):
    dep = s['physics']['departure_mass']; op = s['physics']['operating_point']; r = s['radiators']
    blade = r['physical_area']
    return {
        'length_m': 289.5,                                                         # ship.length (approved model)
        'departure_kg': 0.5 * (dep['lower_kg'] + dep['upper_kg']),
        'dry_kg': op['protected_and_operational_kg'] - 200_000.0,
        'ring_kg': 330_000.0, 'ring_radius_m': s['habitat']['outer_radius']['value'], 'spokes': s['habitat']['spokes']['per_ring'],
        'spoke_depth_m': max(s['habitat']['spokes']['depth_m']),
        'blade_length_m': 182.1494, 'blade_span_m': 30.5, 'blades': 3,
        'design_g': 1.5,
        'mission_mass_ratio': __import__('math').exp(4 * 0.016 * 299792458.0 / op['exhaust_velocity_m_s']),   # four burns at 0.016 c
    }


def allow(mat, mode):
    m = MATERIALS[mat]; return m['strength_t' if mode == 't' else 'strength_c'] / ASSUME['safety_factor']


# --- the spine ------------------------------------------------------------------------------------------------------------------
def spine(v, g, mat, mode, layout='stacked'):
    """Mass of the axial primary structure carrying the dry ship along the spine at g.

    layout 'stacked': the propellant sits on the thrust frame, the spine carries the dry mass spread evenly over the rest of the
    length. layout 'uniform': the whole departure mass spread evenly over the full length (the long-ship worst case).
    mode 't' tension (strength only), 'c_stiffened' compression at the strength limit (ideal stiffening), 'c_monocoque' thin shell
    with the buckling knockdown. Load at station x from the far end: P(x) = g * mass beyond x."""
    a = g * G0; m = MATERIALS[mat]
    if layout == 'stacked': M, L = v['dry_kg'], v['length_m'] - ASSUME['thrust_frame_m']
    else: M, L = v['departure_kg'], v['length_m']
    P0 = M * a                                                       # at the thrust end
    if mode in ('t', 'c_stiffened'):
        s_allow = allow(mat, 't' if mode == 't' else 'c')
        mass = m['rho'] * P0 * L / (2 * s_allow)                     # integral of rho * P(x)/sigma with P linear in x
        t_root = P0 / (2 * math.pi * ASSUME['spine_radius_m'] * s_allow)
    else:
        k = ASSUME['shell_knockdown'] * ASSUME['shell_classical'] / ASSUME['safety_factor']
        tb = lambda P: math.sqrt(P / (2 * math.pi * k * m['E']))     # buckling wall, independent of the radius
        ts = lambda P: P / (2 * math.pi * ASSUME['spine_radius_m'] * allow(mat, 'c'))
        n = 400; mass = 0.0
        for i in range(n):
            P = P0 * (1 - (i + 0.5) / n); mass += m['rho'] * 2 * math.pi * ASSUME['spine_radius_m'] * max(tb(P), ts(P)) * L / n
        t_root = max(tb(P0), ts(P0))
    return {'g': g, 'material': mat, 'mode': mode, 'layout': layout, 'root_force_N': P0, 'root_wall_mm': t_root * 1e3, 'mass_t': mass / 1e3,
            'share_of_carried': mass / M}


def stability_radius(v, mat='cfrp_qi', layout='stacked'):
    """Global buckling of a strength-sized spine tube under its own distributed axial load (cantilever, critical total load
    7.84 E I / L^2). With the wall sized by strength, I = R^2 P / (2 sigma), so the least stable radius depends on the length and
    the material only, not on the load: R = L * sqrt(2 sigma / (7.84 E))."""
    L = v['length_m'] - ASSUME['thrust_frame_m'] if layout == 'stacked' else v['length_m']
    R = L * math.sqrt(2 * allow(mat, 'c') / (7.84 * MATERIALS[mat]['E']))
    return {'material': mat, 'layout': layout, 'length_m': L, 'radius_m': R, 'radius_over_length': R / L}


# --- the locked rings -----------------------------------------------------------------------------------------------------------
def ring(v, g, mat='cfrp_ud'):
    """A stopped ring under thrust: the rim hangs sideways off the hub. Either the spokes bend (two chords at the spoke depth), or
    burn stays run from the rim forward to the spine and carry it in tension."""
    a = g * G0; n = v['spokes']; R = v['ring_radius_m']; share = v['ring_kg'] / n
    Mb = share * a * R                                               # root bending moment per spoke, rim mass lumped at the rim (upper bound)
    chord_force = Mb / v['spoke_depth_m']
    A = chord_force / allow('cfrp_qi', 'c')                          # the compression chord governs
    bend_mass = ASSUME['spoke_chords'] * A * R * MATERIALS['cfrp_qi']['rho'] * n * (2 / 3)   # chord area tapering with the moment
    th = math.radians(ASSUME['stay_angle_deg']); T = share * a / math.sin(th); Ls = R / math.cos(th)
    stay_mass = T / allow(mat, 't') * Ls * MATERIALS[mat]['rho'] * n
    return {'g': g, 'spoke_root_moment_MNm': Mb / 1e6, 'chord_force_MN': chord_force / 1e6, 'bending_spokes_t': bend_mass / 1e3,
            'stay_tension_MN': T / 1e6, 'stays_t': stay_mass / 1e3, 'spoke_compression_from_stay_MN': share * a / math.tan(th) / 1e6, 'spine_axial_at_stay_anchor_MN': share * a * n / 1e6}


# --- the radiator blades --------------------------------------------------------------------------------------------------------
def blades(v, g_axial, g_lateral):
    """Blades run along the thrust axis: thrust loads them in their own plane (root shear), a lateral load bends them out of plane."""
    m_len = ASSUME['blade_areal_kg_m2'] * v['blade_span_m']           # kg per metre of blade length
    shear = m_len * g_axial * G0                                     # N per metre of root line
    moment = m_len * g_lateral * G0 * v['blade_span_m'] / 2          # N m per metre of root line
    chord = moment / ASSUME['blade_spar_depth_m']
    area = chord / allow('cfrp_qi', 'c')
    spar_areal = 2 * area * MATERIALS['cfrp_qi']['rho'] * (2 / 3)   # kg per m2 of blade: two chords, tapered with the moment
    return {'g_axial': g_axial, 'g_lateral': g_lateral, 'blade_t': m_len * v['blade_length_m'] / 1e3, 'root_shear_kN_m': shear / 1e3,
            'root_moment_kNm_m': moment / 1e3, 'spar_areal_kg_m2': spar_areal, 'spar_share_of_blade': spar_areal / ASSUME['blade_areal_kg_m2']}


# --- the tanks ------------------------------------------------------------------------------------------------------------------
def tank(g, head_m=None, mat='cfrp_qi'):
    """Hydrostatic head under thrust. For a cylinder the wall mass over the propellant mass is 2 a h rho_wall / sigma at the bottom,
    whatever the propellant density; averaged over the height it is half of that."""
    h = head_m or ASSUME['tank_head_m']; a = g * G0
    bottom = 2 * a * h * MATERIALS[mat]['rho'] / allow(mat, 't')
    return {'g': g, 'head_m': h, 'wall_over_propellant_bottom': bottom, 'wall_over_propellant_mean': bottom / 2}


def result():
    s = spec(); v = ship(s)
    sp = {f'{g:g}': {f'{mode}:{mat}:{lay}': spine(v, g, mat, mode, lay)
                     for mode, mat in (('t', 'cfrp_ud'), ('c_stiffened', 'cfrp_qi'), ('c_monocoque', 'cfrp_qi'), ('c_stiffened', 'ti64'), ('c_monocoque', 'alli2195'))
                     for lay in ('stacked', 'uniform')} for g in G_CASES}
    rg = {f'{g:g}': ring(v, g) for g in G_CASES}
    bl = {'axial': {f'{g:g}': blades(v, g, 0.0) for g in G_CASES}, 'lateral': {f'{g:g}': blades(v, 0.0, g) for g in (0.05, 0.1, 0.5, 1.0, 3.0)}}
    tk = {f'{g:g}': tank(g) for g in G_CASES}
    prop = v['departure_kg'] - v['dry_kg']
    budget = {}
    for g in G_CASES:
        k = f'{g:g}'
        low = sp[k]['c_stiffened:cfrp_qi:stacked']['mass_t'] + 2 * rg[k]['stays_t'] + tk[k]['wall_over_propellant_mean'] * prop / 1e3
        high = sp[k]['c_monocoque:cfrp_qi:stacked']['mass_t'] + 2 * rg[k]['bending_spokes_t'] + tk[k]['wall_over_propellant_bottom'] * prop / 1e3
        budget[k] = {'low_t': low, 'high_t': high, 'low_share_of_dry': low * 1e3 / v['dry_kg'], 'high_share_of_dry': high * 1e3 / v['dry_kg'],
                     'departure_cost_low_t': low * v['mission_mass_ratio'], 'departure_cost_high_t': high * v['mission_mass_ratio']}
    out = {'study': 'fortress-architecture', 'version': 1, 'ship': v, 'materials': MATERIALS, 'assume': ASSUME, 'g_cases': G_CASES,
           'launch_anchors': LAUNCH_ANCHORS, 'spine': sp,
           'stability': {f'{m}:{l}': stability_radius(v, m, l) for m in ('cfrp_qi', 'ti64') for l in ('stacked', 'uniform')}, 'ring': rg, 'blades': bl, 'tank': tk, 'budget': budget,
           'departure_per_dry': v['mission_mass_ratio']}
    out['inputs_hash'] = inputs_hash()
    return out


def inputs_hash():
    h = hashlib.sha256()
    for p in (Path(__file__), ROOT / 'data' / 'wayfarer_3d.toml'): h.update(p.read_bytes())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'architecture.json').write_text(json.dumps(r, indent=1) + '\n')
    for g in ('1.5', '3', '10'):
        print(f'--- {g} G')
        for k, x in r['spine'][g].items(): print(f"  spine {k:34s} {x['mass_t']:8.1f} t  wall {x['root_wall_mm']:6.1f} mm  {x['share_of_carried']*100:5.1f} %")
        x = r['ring'][g]; print(f"  ring: bending spokes {x['bending_spokes_t']:.1f} t, stays {x['stays_t']:.2f} t (tension {x['stay_tension_MN']:.1f} MN each)")
        x = r['tank'][g]; print(f"  tank wall/propellant {x['wall_over_propellant_mean']*100:.2f} to {x['wall_over_propellant_bottom']*100:.2f} %")
        x = r['budget'][g]; print(f"  budget {x['low_t']:.0f} to {x['high_t']:.0f} t ({x['low_share_of_dry']*100:.0f} to {x['high_share_of_dry']*100:.0f} % of dry)")
    for g, x in r['blades']['lateral'].items(): print(f"blade lateral {g} G: moment {x['root_moment_kNm_m']:.1f} kNm/m, spars {x['spar_share_of_blade']*100:.1f} % of blade")
    for k, x in r['stability'].items(): print(f"stable strength-sized spine {k}: radius {x['radius_m']:.1f} m ({x['radius_over_length']*100:.1f} % of length)")
    print('blade axial 10 G root shear', r['blades']['axial']['10']['root_shear_kN_m'], 'kN/m')
