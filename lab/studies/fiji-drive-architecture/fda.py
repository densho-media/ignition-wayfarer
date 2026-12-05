"""FDA Phase I: Fiji Drive Architecture and Capability Study (owner brief 2026-12-05 07:09Z). Research only.

One coupled first-order model of the released WSI-1.1 ship and its drive, used for every candidate and every acceleration scenario with the
same mass and energy definitions. Nothing here changes data/, src/ or the production ship. Standard library only.

    python3 lab/studies/fiji-drive-architecture/fda.py           # writes results/fda.json and prints the headline tables

Evidence classes on every block: CANON (owner workbook rows), WSI (released WSI-1.1 ledger / data), DERIVED (computed here from those),
THEORY (textbook physics), LITERATURE (recalled published values, not re-read here), IMPORTED (an earlier Wayfarer study's result),
PROTOTYPE (a choice made here, to be replaced), FICTION (a Track F assumption that needs a technology-register entry).
"""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'src'/'wayfarer'))
import operating_point as op  # noqa: E402
import spec  # noqa: E402

OUT = Path(__file__).resolve().parent/'results'/'fda.json'
G0 = 9.80665
C = 299792458.0
DAY = 86400.0
AU = 1.495978707e11
SIGMA = 5.670374419e-8
MU0 = 4e-7*math.pi
MEV = 1.602176634e-13
KEV_J = 1.602176634e-16

SCENARIOS_G = [0.13573, 0.25, 0.5, 1.0, 1.5]      # brief section 6: study scenarios, not requirements
CRUISE_CAP_G = 1.5                                  # FORTRESS doctrine: cruise up to 1.5 G (fortress-propulsion decisions); owner 2026-11-04 ceiling


# ---------------------------------------------------------------- inputs from the released ship -------------------------------------

def load():
    s = spec.load()[0]
    arch = json.loads((ROOT/'data/architecture/wsi_1_0.json').read_text())
    return s, arch




def wsi_rows(arch):
    L = arch['ledger']
    for k, v in L.items():
        if isinstance(v, list) and v and isinstance(v[0], dict) and 'item' in v[0]:
            return v
    raise KeyError('ledger rows')


def baseline(s, arch):
    """The WSI-1.1 operating point and the ledger split the closure scales (WSI + DERIVED)."""
    rows = wsi_rows(arch)

    def row(start):
        hits = [r['t'] for r in rows if r['item'].startswith(start)]
        if not hits:
            raise KeyError(start)
        return sum(hits)
    L = arch['ledger']; R = arch['radiators']['layout']
    b = op.burn(s); m = op.mission(s); q = s['physics']['operating_point']
    hot_capacity = R['per_m_hot_W']*R['hot_length_m']
    s0_credit = [v for k, v in arch['thermal_ledger']['hot_reserve_items'] if k.startswith('Aft HOT sheet')][0]
    hot_reserve = arch['thermal_ledger']['hot_reserve_nominal_W']
    hot_rows = {'hot loop H6a': row('hot loop H6a'), 'H6a section S0': row('H6a section S0'), 'HOT fin manifolds': row('HOT forward-pointing'),
                'radiators_thermal (historical)': row('radiators_thermal')}
    hot_t = sum(hot_rows.values())
    struct_fe = row('PSA: FE members')
    drive_pkg = row('drive_package')
    tank = row('tankage')
    resid = row('propellant residual')
    dry = L['dry_t']
    fixed = dry-drive_pkg-hot_t-struct_fe-tank
    P_jet = b['peak_jet_power_W']; P_fus = b['peak_fusion_power_W']; Q = b['peak_absorbed_heat_W']
    other_hot = hot_capacity-Q
    return dict(
        evidence='WSI (ledger, operating_point) + DERIVED',
        departure_t=L['departure_t'], dry_t=dry, end_t=L['end_of_mission_t'], propellant_usable_t=L['propellant_usable_t'],
        propellant_loaded_t=L['propellant_loaded_t'], residual_t=resid, tankage_t=tank, drive_package_t=drive_pkg,
        hot_system_t=hot_t, hot_rows_t=hot_rows, structure_fe_t=struct_fe, fixed_other_t=fixed,
        tank_per_loaded=tank/L['propellant_loaded_t'], residual_per_usable=resid/L['propellant_usable_t'],
        thrust_N=b['peak_thrust_N'], ve_m_s=q['exhaust_velocity_m_s'], eta=q['directed_efficiency'], f_abs=q['absorbed_fraction'],
        jet_W=P_jet, fusion_W=P_fus, absorbed_W=Q, mass_flow_kg_s=b['peak_mass_flow_kg_s'],
        reacted_fuel_kg_s=P_fus/q['dhe3_specific_energy_J_kg'], he3_kg_s=P_fus/q['dhe3_specific_energy_J_kg']*q['he3_mass_share'],
        isp_s=q['exhaust_velocity_m_s']/G0, ve_c=q['exhaust_velocity_m_s']/C,
        accel_departure_g=b['accel_g'][0], burn1_days=b['duration_d'], burn1_distance_AU=b['distance_AU'],
        mass_ratio_per_burn=m['mass_ratio_per_burn'], dv_per_burn_m_s=b['delta_v_m_s'],
        hot_capacity_W=hot_capacity, hot_budget_drive_W=b['hot_budget_W'], ideal_rejection_W=b['ideal_rejection_W'],
        s0_credit_W=s0_credit, hot_reserve_W=hot_reserve, hot_reserve_without_s0_W=hot_reserve-s0_credit,
        other_hot_load_W=other_hot, k_rad_kg_per_W=hot_t*1e3/hot_capacity,
        hot_T_K=R['T_K']['HOT'], hot_flux_W_m2_planform=R['per_m_hot_W']/(len(R['blades'])*R['width_m']),
        specific_jet_power_canon_W_kg=P_jet/(drive_pkg*1e3),
        structural_ultimate_g_departure=b['peak_thrust_N']*1.4/(L['departure_t']*1e3*G0),
        structural_stability_g_departure=b['peak_thrust_N']*1.95/(L['departure_t']*1e3*G0),
        design_thrust_SE_MN=s['propulsion']['design_thrust']['value'],
        note='fixed_other_t is everything in the WSI-1.1 dry mass that the closure does not scale: habitat, rings, ECLSS, L1-L3 power, storage, '
             'non-FE structure rows (R3 fittings, hardening, casing, rings), services, operating inventory, margins.')


# ---------------------------------------------------------------- established-physics limits ----------------------------------------

BH = {   # Bosch & Hale, Nucl. Fusion 32 (1992) 611, Table VII (same coefficients as lab/variants/fiji-drive/fiji_budget.py)
    'DHe3': dict(BG=68.7508, mrc2=1124572.0, C=(5.51036e-10, 6.41918e-3, -2.02896e-3, -1.91080e-5, 1.35776e-4, 0.0, 0.0)),
    'DDn': dict(BG=31.3970, mrc2=937814.0, C=(5.43360e-12, 5.85778e-3, 7.68222e-3, 0.0, -2.96400e-6, 0.0, 0.0)),
    'DDp': dict(BG=31.3970, mrc2=937814.0, C=(5.65718e-12, 3.41267e-3, 1.99167e-3, 0.0, 1.05060e-5, 0.0, 0.0)),
}


def reactivity(kind, T_keV):
    b = BH[kind]; c1, c2, c3, c4, c5, c6, c7 = b['C']; T = T_keV
    theta = T/(1-T*(c2+T*(c4+T*c6))/(1+T*(c3+T*(c5+T*c7))))
    xi = (b['BG']**2/(4*theta))**(1/3)
    return c1*theta*math.sqrt(xi/(b['mrc2']*T**3))*math.exp(-3*xi)*1e-6


def plasma_split(Ti=100.0, Te=100.0, he3_to_d=1.0, synch=0.01):
    """Fractions of gross fusion power by carrier (THEORY; bremsstrahlung NRL formulary with a relativistic correction; D-D both branches,
    bred tritium exhausted, as canon ROOT-02)."""
    nD = 1.0; nHe = he3_to_d; ne = nD+2*nHe; zeff = (nD+4*nHe)/ne
    r_dhe = nD*nHe*reactivity('DHe3', Ti); r_n = nD*nD/2*reactivity('DDn', min(Ti, 100.0)); r_p = nD*nD/2*reactivity('DDp', min(Ti, 100.0))
    p_ch = r_dhe*18.353*MEV+r_n*0.82*MEV+r_p*4.03*MEV; p_n = r_n*2.45*MEV; p_f = p_ch+p_n
    p_br = 5.35e-37*zeff*ne*ne*math.sqrt(Te)*(1+1.78*(Te/511.0)**1.34)
    return dict(Ti_keV=Ti, Te_keV=Te, he3_to_d=he3_to_d, neutron=p_n/p_f, bremsstrahlung=p_br/p_f, synchrotron=synch,
                radiated=p_n/p_f+p_br/p_f+synch, charged=1-p_n/p_f-p_br/p_f-synch, sigma_v_DHe3=reactivity('DHe3', Ti))


def physics_limits(s, base):
    q = s['physics']['operating_point']; eps = q['dhe3_specific_energy_J_kg']; eta = q['directed_efficiency']; ve = base['ve_m_s']
    reacted_share = ve**2/(2*eta*eps)
    mission_jet_J = base['propellant_usable_t']*1e3*ve**2/2
    splits = [plasma_split(T, T, r) for T, r in [(70, 1.0), (100, 1.0), (100, 2.5), (150, 1.0)]]
    hot_ion = plasma_split(150, 80, 1.0)
    return dict(
        evidence='THEORY + DERIVED',
        reacted_mass_share_of_exhaust=reacted_share,
        ve_max_burnup_0_8_m_s=math.sqrt(2*eta*eps*0.8), ve_max_all_fuel_m_s=math.sqrt(2*eta*eps), ve_max_eta1_m_s=math.sqrt(2*eps),
        canon_ve_share_of_fuel_limit=ve/math.sqrt(2*eta*eps),
        mission_jet_energy_J=mission_jet_J, mission_fusion_energy_J=mission_jet_J/eta,
        mission_reacted_dhe3_t=mission_jet_J/eta/eps/1e3, mission_reacted_he3_t=mission_jet_J/eta/eps*q['he3_mass_share']/1e3,
        relativistic_jet_correction=1/math.sqrt(1-(ve/C)**2)-1-0.5*(ve/C)**2,
        plasma_splits=splits, hot_ion_split=hot_ion,
        statements=[
            'Thrust, exhaust velocity and power are one relation: P_jet = F ve / 2. At fixed ve, power and heat scale with acceleration and ship mass.',
            'At fixed ve and fixed mission delta-v the propellant and the total fusion energy of a mission do not depend on acceleration: '
            'acceleration is a power, heat and dry-mass problem, not an energy problem.',
            've cannot exceed sqrt(2 eta eps x reacted share): about 21,300 km/s at burnup 0.8 and 23,800 km/s with an all-fuel exhaust at eta 0.8. '
            'The canon 19,201 km/s is 81 % of the all-fuel limit, so ve has little room to grow.',
            'Magnetic fields act on charged particles only. Bremsstrahlung, synchrotron light and D-D neutrons leave the burn in straight lines; '
            'whatever hardware they hit absorbs part of them (established physics, Fiji 20_PROPULSION LOCKED PHYSICS row).',
        ])


# ---------------------------------------------------------------- Fiji technology specification ------------------------------------

FIJI_CANON = dict(   # Fiji / Lattice Drive Science Model 05_LATTICE_LAW and 04_ROOT_TRUTHS (read 2026-12-05), with status
    B_seed_T=(5.0, 'BASELINE 05!B9'), A_max=(30.0, 'WORKING 05!B10'), T_release_K=(550.0, 'WORKING'), T_activation_K=(650.0, 'WORKING'),
    T_operating_K=(1000.0, 'WORKING'), T_saturation_K=(1100.0, 'WORKING'), T_quench_K=(1400.0, 'WORKING'), B_sat_T=(150.0, 'DERIVED'),
    plasma_volume_m3_at_160TW=(34.9, 'WORKING 04 current plasma-scale calibration'), calibration_power_W=(160e12, 'WORKING 15!A25'),
    field_law=('B_eff = B_seed x A_B(T), bounded by saturation and quench', 'LOCKED'),
    energy_rule=('Fiji creates no energy; field energy is charged from electrical/thermal free energy and discharged safely', 'LOCKED'),
    thermal_rule=('heat only controls lattice state; the lattice is not a heat sink', 'LOCKED'),
    radiation_rule=('magnetic fields shape charged plasma only; no new neutral-radiation property', 'LOCKED PHYSICS 20_PROPULSION'),
    optical_rule=('light locally conditions lattice response as a trim layer; it creates no field and carries no thrust energy', 'WORKING'),
    topology=('1 core -> common plasma -> 1 manifold -> 4 channels -> 4 magnetic nozzles', 'LOCKED'),
)


def A_B(T):
    a, sat, amax = FIJI_CANON['T_activation_K'][0], FIJI_CANON['T_saturation_K'][0], FIJI_CANON['A_max'][0]
    if T <= a:
        return 1.0
    if T >= sat:
        return amax
    x = (T-a)/(sat-a)
    return 1+(amax-1)*(3*x*x-2*x**3)


def fiji_spec(base, P):
    """The canon law, its energy and structural consequences, and what Fiji does and does not do (CANON + THEORY + DERIVED)."""
    curve = [dict(T_K=T, A_B=A_B(T), B_T=5*A_B(T), p_B_GPa=(5*A_B(T))**2/(2*MU0)/1e9) for T in (550, 650, 750, 900, 1000, 1100, 1300, 1400)]
    V0 = P['fiji_plasma_volume_m3_per_W']*base['fusion_W']
    sweep = []
    for A in (1, 3, 10, 20, 30):
        B = 5.0*A; V = V0*(30.0/A)**4         # canon B^4 proxy (ROOT-04: order-of-magnitude only)
        W = B*B/(2*MU0)*V*P['field_extent']
        sweep.append(dict(A_B=A, B_T=B, plasma_volume_m3=V, plasma_radius_m=(V/(math.pi*5.68))**(1/3), field_energy_J=W,
                          virial_floor_t=W/P['sigma_over_rho_J_kg']/1e3, charge_time_L2_h=W/P['L2_electric_W']/3600))
    W = sweep[-1]['field_energy_J']
    seed_W = W/30.0**2
    lattice_mass_t = P['lattice_to_virial']*sweep[-1]['virial_floor_t']
    heat_J = lattice_mass_t*1e3*P['lattice_cp_J_kgK']*(1000-300)
    # density and fuel burn-down time in the canon core (beta and temperature PROTOTYPE): how fast fusion stops when feed stops
    p_plasma = P['beta']*150.0**2/(2*MU0); T = 100.0
    nD = p_plasma/(5*T*KEV_J)                 # 1:1 D:3He, Te = Ti: p = (n_e + n_i) kT = 5 n_D kT
    tau_burn = 1/(nD*reactivity('DHe3', T))
    return dict(
        evidence='CANON (Fiji workbook) + THEORY + DERIVED; sweep uses the canon B^4 proxy, which ROOT-04 limits to order of magnitude',
        canon={k: v for k, v in FIJI_CANON.items()}, activation_curve=curve, amplification_sweep=sweep,
        startup=dict(seed_field_energy_J=seed_W, full_field_energy_J=W, lattice_mass_t=lattice_mass_t, lattice_preheat_J=heat_J,
                     preheat_time_L2_h=heat_J/P['L2_electric_W']/3600, seed_charge_time_L2_s=seed_W/P['L2_electric_W'],
                     note='Canon: no free field. If the amplification is supplied thermally, the lattice heat and the field energy are both '
                          'paid before ignition; the ship\'s L2 electrical system (10.5 MWe) needs about a day for either. A planned First '
                          'Ignition can afford that; an emergency restart cannot. Requirement FDA-RQ-03.'),
        burn_down=dict(beta=P['beta'], T_keV=T, n_D_m3=nD, tau_burn_s=tau_burn,
                       note='At canon field and density the fuel in the core burns or leaves within about 0.1 s of feed stop, so fusion '
                            'power follows the feed. Only the coils and the lattice store energy for long.'),
        does=['raises the field per unit of coil and structure through heat-activated magnetization (canon law, A_B up to 30 on a 5 T seed)',
              'through the canon B^4 proxy, shrinks the plasma volume and the stored field energy at a given power (W ~ 1/B^2)',
              'holds the field while cooling (release 550 K below activation 650 K): a plasma stop need not collapse the field',
              'with optical gating, trims flux between the four channels (control, not power)'],
        does_not=['create energy, thrust or reaction mass', 'deflect photons or neutrons', 'reduce bremsstrahlung or D-D neutron production',
                  'act as a heat sink or radiator', 'carry structural load: 150 T is about 9 GPa of magnetic pressure that structure must hold',
                  'work above 1400 K (quench) or below its seed field'],
        research_conflicts=[
            'Vertex 1.6/1.6A (src/wayfarer/vertex_fiji*.py): bulk magnetization is bounded near 3.5 T (atomic moment bound); the canon 150 T '
            'needs a field multiplier the one Fiji property does not give (CANON_CONFLICT REC-1..5, owner decision open).',
            'Vertex 1.6A: every lattice in sight of the burn fails its face flux by 1,700-7,400x; only a lattice in the shield shadow survives.',
            'Fiji 04 P6 (OPEN FUNDAMENTAL): 150 T over 35 m3 is about 9 GPa and 3e11 J; the 250 t drive allowance is not shown to hold it.'])


# ---------------------------------------------------------------- the interception floor -------------------------------------------

def interception(base, phys, P):
    """Absorbed fraction = radiated share x hardware solid-angle share x deposited share (+ charged edge strike). Established physics:
    the field does not change it; only geometry, deposition and the radiated share do."""
    f_rad = phys['plasma_splits'][1]['radiated']
    hot_ion = phys['hot_ion_split']['radiated']
    cases = []
    for name, Om, dep in P['interception_cases']:
        cases.append(dict(case=name, solid_angle_share=Om, deposited_share=dep, f_abs_at_100keV=f_rad*Om*dep,
                          f_abs_hot_ion=hot_ion*Om*dep, x_canon=f_rad*Om*dep/base['f_abs']))
    need = base['f_abs']/f_rad
    return dict(evidence='THEORY + IMPORTED', radiated_share_100keV=f_rad, radiated_share_hot_ion=hot_ion,
                canon_f_abs=base['f_abs'], required_omega_x_deposit=need, cases=cases,
                note='The canon 4e-5 needs the hardware the burn can see to subtend, times the share of intercepted energy it keeps, at most '
                     f'{need:.1e} of the sky. A field strong enough to shape the burn needs material close to it; that material sees the burn. '
                     'Fiji helps only by making the same field with less material (smaller solid angle), never by deflecting the light.')


# ---------------------------------------------------------------- candidates --------------------------------------------------------

def candidates(base, phys, P):
    f_rad = phys['plasma_splits'][1]['radiated']
    can = base['f_abs']
    return [
        dict(id='F0', track='F', name='Vertex reference (WSI-1.1 canon drive)', drive='alpha', alpha=base['specific_jet_power_canon_W_kg'],
             f_abs=can, ve=base['ve_m_s'], cores=1,
             basis='The released ship as flown: 250 t drive allowance (HISTORICAL row), absorbed fraction 4e-5 (B01 requirement).',
             evidence='WSI + CANON requirement; no mechanism for 4e-5 or 250 t is demonstrated'),
        dict(id='R0', track='R', name='Vertex as drawn (research)', drive='alpha', alpha=base['jet_W']/(P['vertex_drawn_t']*1e3),
             f_abs=can*P['vertex_1_5_radiator_multiple'], ve=base['ve_m_s'], cores=4,
             basis='Drawn four-engine cluster 6,403 t (FPS V1.1) at the canon power; Vertex 1.5 radiator need 854x the canon share.',
             evidence='IMPORTED (Vertex 1.5, FPS V1.1); the drawn engine does not reach the canon thrust (0.74 MN coupled)'),
        dict(id='R1', track='R', name='Steady D-3He direct fusion drive, today\'s projections', drive='alpha', alpha=P['dfd_alpha_W_kg'],
             f_abs=P['dfd_f_abs'], ve=base['ve_m_s'], cores=1,
             basis='PFRC/DFD-class projections (about 1 kW/kg); a closed first wall takes the bremsstrahlung.',
             evidence='LITERATURE (recalled, not re-read) + ESTIMATE'),
        dict(id='F1', track='F', name='Fiji Lattice Core, canon law only', drive='fiji', A=30, f_abs=f_rad*P['omega_open_cage']*1.0,
             ve=base['ve_m_s'], cores=1,
             basis='Canon 1-core/4-nozzle topology at 150 T; virial-honest drive mass; open aft cage (solid angle 0.002 of the sky), '
                   'intercepted energy fully deposited. No radiation advance.',
             evidence='CANON law + THEORY (virial, interception) + PROTOTYPE geometry'),
        dict(id='F2', track='F', name='Fiji Lattice Core with radiation management (proposed preferred)', drive='fiji', A=30, f_abs=can,
             ve=base['ve_m_s'], cores=1,
             basis='F1 plus two declared advances: an aft-open shadowed lattice (FT-12) and a sacrificial propellant curtain that carries '
                   'intercepted soft X-rays out as exhaust enthalpy (FT-13), together meeting the canon 4e-5.',
             evidence='FICTION (FT-12, FT-13 proposed) on CANON law; values PROTOTYPE'),
        dict(id='F3', track='F', name='F2 with advanced field structure and a hotter HOT loop (stretch)', drive='fiji', A=30, f_abs=can,
             ve=base['ve_m_s'], cores=1, sigma_over_rho=P['stretch_sigma_over_rho_J_kg'], field_extent=P['stretch_field_extent'],
             lattice_to_virial=P['stretch_lattice_to_virial'], k_rad_factor=(base['hot_T_K']/P['stretch_hot_T_K'])**4,
             basis='F2 plus CNT-class tension structure for the field cage (FT-10 extended to strength), the field confined to the core '
                   '(extent 1.0), and a 2,400 K refractory HOT section (FT-01 extended): the radiator mass per watt falls as T^4.',
             evidence='FICTION (FT-10, FT-01 extensions proposed) + PROTOTYPE'),
        dict(id='F2x', track='F', name='F2 with a stricter radiation delta (1e-5)', drive='fiji', A=30, f_abs=1e-5, ve=base['ve_m_s'], cores=1,
             basis='What the high-acceleration cases need if radiators are to stay near today\'s size.', evidence='FICTION (sensitivity)'),
        dict(id='F4', track='F', name='Four Fiji cores, one per nozzle', drive='fiji', A=30, f_abs=can*P['multicore_abs_factor'],
             ve=base['ve_m_s'], cores=4, mass_factor=P['multicore_mass_factor'],
             basis='Independent cores: redundancy and staggered start; more hardware in sight of each burn. Breaks the LOCKED 1-core topology.',
             evidence='FICTION + PROTOTYPE factors'),
        dict(id='F5', track='F', name='Pulsed magneto-inertial with Fiji nozzle (FDP-1 class)', drive='alpha', alpha=P['fdp1_alpha_W_kg'],
             f_abs=P['fdp1_xray_share']*P['omega_fdp1']*1.0, ve=base['ve_m_s'], cores=1,
             basis='Pulsed targets: about 85 % of the yield leaves as X-rays (fusion-ignition study); stand-off loops still subtend 0.0195.',
             evidence='IMPORTED (FDP-1, fusion-ignition) + PROTOTYPE'),
    ]


def drive_mass_kg(c, P_fus, P_jet, P):
    if c['drive'] == 'alpha':
        return P_jet/c['alpha']
    V = P['fiji_plasma_volume_m3_per_W']*P_fus*(30.0/c['A'])**4
    W = (5.0*c['A'])**2/(2*MU0)*V*c.get('field_extent', P['field_extent'])
    vir = W/c.get('sigma_over_rho', P['sigma_over_rho_J_kg'])
    shield = P['shield_ref_t']*1e3*(1+P['shield_log_coeff']*math.log(max(P_fus, 1.0)/P['shield_ref_power_W']))
    nozzle = P['nozzle_ref_t']*1e3*math.sqrt(P_fus/P['shield_ref_power_W'])
    m = vir*(1+c.get('lattice_to_virial', P['lattice_to_virial']))+shield+nozzle
    return m*c.get('mass_factor', 1.0)


def structure_kg(base, F, P, law, mat2):
    s0 = base['structure_fe_t']*1e3 - (P['mat2_saving_t']*1e3 if mat2 else 0.0)
    extra = max(0.0, F*P['structural_design_factor']-base['thrust_N'])
    return s0+extra/1e6*P['struct_marginal_t_per_MN'][law]*1e3


def close(base, c, a0_g, P, law='existing', mat2=False, ve=None):
    """Departure mass of a ship that carries this drive at departure acceleration a0 (constant thrust, sized at departure), with the
    four-burn 0.016 c mission at ve. Returns None if the ship cannot close (dry mass needed grows without bound)."""
    ve = ve or c['ve']; R = math.exp(base['dv_per_burn_m_s']/ve); R4 = R**4
    m0 = base['departure_t']*1e3
    for _ in range(400):
        F = a0_g*G0*m0; P_jet = F*ve/2; P_fus = P_jet/base['eta']; Q = c['f_abs']*P_fus
        drive = drive_mass_kg(c, P_fus, P_jet, P)
        hot = base['k_rad_kg_per_W']*c.get('k_rad_factor', 1.0)*(Q+base['other_hot_load_W'])
        struct = structure_kg(base, F, P, law, mat2)
        # end mass = dry + residual; usable = end (R4-1); tankage on loaded propellant
        core = base['fixed_other_t']*1e3+drive+hot+struct
        k_t = base['tank_per_loaded']*(1+base['residual_per_usable']); k_r = base['residual_per_usable']
        # end = core + k_t U + k_r U, U = end (R4 - 1)  ->  end = core / (1 - (k_t + k_r)(R4 - 1))
        den = 1-(k_t+k_r)*(R4-1)
        if den <= 0:
            return None
        end = core/den; U = end*(R4-1); m_new = end+U
        if m_new > 1e10 or m_new != m_new:
            return None
        if abs(m_new-m0) < 1.0:
            m0 = m_new; break
        m0 = m0+0.7*(m_new-m0)
    else:
        return None
    F = a0_g*G0*m0; P_jet = F*ve/2; P_fus = P_jet/base['eta']; Q = c['f_abs']*P_fus
    return dict(a0_g=a0_g, ve_m_s=ve, departure_t=m0/1e3, end_t=end/1e3, dry_t=(end-k_r*U)/1e3, propellant_usable_t=U/1e3,
                drive_t=drive/1e3, hot_t=hot/1e3, structure_t=struct/1e3, tankage_t=base['tank_per_loaded']*(1+base['residual_per_usable'])*U/1e3,
                thrust_MN=F/1e6, jet_TW=P_jet/1e12, fusion_TW=P_fus/1e12, absorbed_GW=Q/1e9, mass_flow_kg_s=F/ve,
                hot_multiple=(Q+base['other_hot_load_W'])/base['hot_capacity_W'],
                hot_area_multiple=(Q+base['other_hot_load_W'])*c.get('k_rad_factor', 1.0)/base['hot_capacity_W'],
                radiator_planform_m2=(Q+base['other_hot_load_W'])*c.get('k_rad_factor', 1.0)/base['hot_flux_W_m2_planform'],
                cg_shift_m=((drive-base['drive_package_t']*1e3)*(P['x_drive_m']-P['x_cg_full_m'])
                            + (hot-base['hot_system_t']*1e3)*(P['x_hot_m']-P['x_cg_full_m']))/m0,
                p21b_ppm_allowed=784.0*base['jet_W']/P_jet, end_accel_constant_thrust_g=F/end/G0)


def closure_limit(base, c, P, law='existing', mat2=False, ve=None):
    """Largest departure acceleration that closes at any mass (bisection on close())."""
    lo, hi = 1e-4, 20.0
    if close(base, c, lo, P, law, mat2, ve) is None:
        return 0.0
    for _ in range(50):
        mid = math.sqrt(lo*hi)
        r = close(base, c, mid, P, law, mat2, ve)
        if r is not None and r['departure_t'] < P['closure_mass_ceiling_t']:
            lo = mid
        else:
            hi = mid
    return lo


# ---------------------------------------------------------------- burns, surge, human, missions -------------------------------------

def burn(m0, dv, F, ve, a_cap):
    """Constant thrust F until F/m reaches a_cap, then constant a_cap (throttled). Returns time, distance, end mass, a_start, a_end."""
    mdot = F/ve; a_cap = a_cap*G0
    m_c = F/a_cap                       # mass at which the cap is reached
    m_end_free = m0*math.exp(-dv/ve)
    if m_end_free >= m_c or m0 <= m_c:
        if m0 <= m_c:                    # capped from the start
            t = dv/a_cap; x = dv*dv/(2*a_cap)
            return dict(t=t, x=x, m_end=m0*math.exp(-dv/ve), a0=a_cap/G0, a1=a_cap/G0)
        t = (m0-m_end_free)/mdot
        x = ve*(t-(m_end_free/mdot)*math.log(m0/m_end_free))
        return dict(t=t, x=x, m_end=m_end_free, a0=F/m0/G0, a1=F/m_end_free/G0)
    t1 = (m0-m_c)/mdot; v1 = ve*math.log(m0/m_c); x1 = ve*(t1-(m_c/mdot)*math.log(m0/m_c))
    dv2 = dv-v1; t2 = dv2/a_cap; x2 = v1*t2+0.5*a_cap*t2*t2
    return dict(t=t1+t2, x=x1+x2, m_end=m_c*math.exp(-dv2/ve), a0=F/m0/G0, a1=a_cap/G0)


def four_burns(r, base, a_cap):
    m = r['departure_t']*1e3; F = r['thrust_MN']*1e6; out = []
    for i in range(4):
        b = burn(m, base['dv_per_burn_m_s'], F, r['ve_m_s'], a_cap)
        out.append(dict(burn=i+1, days=b['t']/DAY, a_start_g=b['a0'], a_end_g=b['a1'], a_avg_g=base['dv_per_burn_m_s']/b['t']/G0,
                        distance_AU=b['x']/AU))
        m = b['m_end']
    return out


def leg(m0, d, F, ve, a_cap, v_cap):
    """One transfer: accelerate to v, coast, brake to rest over distance d; v is the largest <= v_cap that fits."""
    def plan(v):
        a = burn(m0, v, F, ve, a_cap); b = burn(a['m_end'], v, F, ve, a_cap)
        return a, b
    lo, hi = 0.0, v_cap
    a, b = plan(hi)
    if a['x']+b['x'] > d:
        for _ in range(60):
            mid = (lo+hi)/2; a, b = plan(mid)
            if a['x']+b['x'] > d:
                hi = mid
            else:
                lo = mid
        v = lo; a, b = plan(v)
    else:
        v = hi
    coast = (d-a['x']-b['x'])/v if v > 0 else 0.0
    return dict(v_c=v/C, t_s=a['t']+b['t']+coast, burn_s=a['t']+b['t'], coast_s=coast, m_end=b['m_end'])


def missions(r, base, P, a_cap):
    out = []
    m_end_ship = r['end_t']*1e3
    for name, d_AU in P['destinations']:
        m = r['departure_t']*1e3; F = r['thrust_MN']*1e6; ve = r['ve_m_s']
        L1 = leg(m, d_AU*AU, F, ve, a_cap, 0.016*C); L2 = leg(L1['m_end'], d_AU*AU, F, ve, a_cap, 0.016*C)
        used = r['departure_t']*1e3-L2['m_end']
        cap = r['propellant_usable_t']*1e3
        out.append(dict(destination=name, distance_AU=d_AU, v_selected_c=L1['v_c'], one_way_d=L1['t_s']/DAY,
                        round_trip_d=(L1['t_s']+L2['t_s'])/DAY, burn_share=(L1['burn_s']+L2['burn_s'])/(L1['t_s']+L2['t_s']),
                        propellant_used_share=used/cap, return_reserve_ok=L2['m_end'] >= m_end_ship-1.0))
    return out


def surge(r, base, P):
    """FD-S1 (fortress-propulsion): the same jet power into more reaction mass. a = 2 P / (ve m): lower ve buys acceleration."""
    out = []
    m = r['departure_t']*1e3; Pj = r['jet_TW']*1e12
    for g, minutes in P['surge_cases']:
        ve_s = 2*Pj/(m*g*G0); dv = g*G0*minutes*60
        prop = m*(1-math.exp(-dv/ve_s))
        out.append(dict(accel_g=g, minutes=minutes, ve_km_s=ve_s/1e3, dv_km_s=dv/1e3, propellant_t=prop/1e3, share=prop/m,
                        mass_flow_t_s=2*Pj/ve_s**2/1e3, thrust_MN=m*g*G0/1e6,
                        structure_needed_x_wsi=m*g*G0*P['structural_design_factor']/base['thrust_N']))
    return out


def human_check(burns, P):
    lim = P['crew_limits']
    worst = max(b['a_end_g'] for b in burns); longest = max(b['days'] for b in burns)
    return dict(max_g=worst, longest_burn_d=longest,
                natural_upright_work_ok=worst <= lim['natural_upright_8h_day_g'],
                natural_couch_week_ok=worst <= lim['natural_couch_week_g'],
                burn_stack_week_ok=worst <= lim['burn_stack_couch_week_g'])


def r8_history(base, fiji, P):
    """R8 emergency thrust reduction (PSA/owner): 0.3 s detection, then a 2 s linear ramp to zero. The drive follows it if the commanded
    feed ramp is followed by fusion power with lag tau (burn-down) and by hydrogen flow with the valve lag."""
    tau = max(fiji['burn_down']['tau_burn_s'], P['valve_lag_s'])
    dt = 1e-3; t = 0.0; F = 1.0; I = 0.0; hist = []
    while t < 6.0:
        cmd = 1.0 if t < 0.3 else max(0.0, 1-(t-0.3)/2.0)
        F += (cmd-F)*dt/tau; I += F*dt
        if abs((t*1000) % 250) < 0.5:
            hist.append(dict(t_s=round(t, 3), thrust_share=F, command=cmd))
        t += dt
    return dict(evidence='DERIVED (first-order lag) + PROTOTYPE valve lag', tau_s=tau, impulse_full_thrust_s=I, required_s=1.3,
                history=hist, magnetic='Coils stay energized; the Fiji lattice holds its field through the cooldown (release 550 K); no '
                'quench or energy dump is part of R8. A dump is a separate, slower event (stored field energy / dump power).',
                thermal='Absorbed drive heat falls with fusion power within about tau; the HOT loop keeps flowing on the shutdown store '
                '(WSI-D7: 7.4 MW for 30 s). Lattice and nozzle hot structure release stored heat into HOT over minutes.',
                mechanical='Nozzle coil reaction forces fall with plasma flow; the thrust ring unloads over the 2 s ramp, no step.')


# ---------------------------------------------------------------- parameters (PROTOTYPE unless stated) -------------------------------

PARAMS = dict(
    fiji_plasma_volume_m3_per_W=34.9/160e12,         # CANON WORKING calibration (04 plasma-scale row)
    field_extent=2.0,                                # PROTOTYPE: stored field volume / plasma volume
    sigma_over_rho_J_kg=1.0e6,                       # PROTOTYPE: MAT2-class HM CFRP in tension with a 1.5 factor (about 1.5 MJ/kg / 1.5)
    lattice_to_virial=0.5,                           # PROTOTYPE: lattice + coils + cryostats as a share of the virial floor mass
    lattice_cp_J_kgK=500.0,                          # PROTOTYPE: iron-like heat capacity
    L2_electric_W=10.5e6,                            # WSI: 3 x 3.5 MWe
    beta=0.5,                                        # PROTOTYPE plasma beta in the canon core
    shield_ref_t=430.0, shield_ref_power_W=261.27e12, shield_log_coeff=0.06,   # IMPORTED FDP-1 LiH shield; THEORY log attenuation law
    nozzle_ref_t=150.0,                              # PROTOTYPE: four nozzles and manifold at the canon power
    vertex_drawn_t=6403.0, vertex_1_5_radiator_multiple=854.0,                 # IMPORTED
    dfd_alpha_W_kg=1.0e3, dfd_f_abs=0.25,            # LITERATURE recalled / ESTIMATE
    omega_open_cage=0.002, omega_fdp1=0.0195, fdp1_xray_share=0.85, fdp1_alpha_W_kg=2.0e7,   # IMPORTED (FDP-1, fusion-ignition) / PROTOTYPE
    multicore_abs_factor=1.5, multicore_mass_factor=1.25,                    # PROTOTYPE
    interception_cases=[('Vertex compact, 64 % of directions hit hardware (fusion-ignition C1)', 0.64, 1.0),
                        ('FDP-1 drawn stand-off loops + struts + shield', 0.0195, 1.0),
                        ('open aft cage, scenario value', 0.002, 1.0),
                        ('open aft cage + thin low-Z members (5 % deposited)', 0.002, 0.05),
                        ('shadowed lattice + propellant curtain (Track F FT-12/13)', 0.0005, 0.1)],
    structural_design_factor=1.0,                    # WSI load rule: design load = operating thrust (limit), x1.4 ultimate inside the PSA sizing
    struct_marginal_t_per_MN={'existing': 1.72, 'fortress_keel': 0.235},     # IMPORTED fortress-architecture: 10 G added to the present
                                                                             # layout (66 % of dry) vs designed-for (9 %), per MN above 21.8 MN
    mat2_saving_t=304.8,                             # WSI REPORT 4 (PSA b17226d), sensitivity only
    closure_mass_ceiling_t=200000.0,                 # PROTOTYPE: above 200 kt departure a case is reported as not closing in practice
    surge_cases=[(0.5, 60), (1.0, 10), (1.5, 10), (3.0, 10), (10.0, 1)],
    crew_limits=dict(natural_upright_8h_day_g=1.47, natural_couch_week_g=1.8, natural_couch_day_g=2.4, natural_couch_hour_g=4.1,
                     natural_couch_minute_g=9.6, burn_stack_couch_week_g=5.2, burn_stack_couch_minute_g=18.0),   # IMPORTED FORTRESS (FX-H2)
    valve_lag_s=0.05,
    x_drive_m=-170.0, x_hot_m=-47.0, x_cg_full_m=125.77,   # PROTOTYPE drive and HOT centroids; WSI mass_properties bodies CG (full)
    stretch_sigma_over_rho_J_kg=3.0e6, stretch_field_extent=1.0, stretch_lattice_to_virial=0.3, stretch_hot_T_K=2400.0,   # PROTOTYPE                                # PROTOTYPE
    destinations=[('Mars (1.5 AU)', 1.5), ('Jupiter (5.2 AU)', 5.2), ('Saturn (9.5 AU)', 9.5), ('Neptune (30 AU)', 30.0),
                  ('Kuiper belt (50 AU)', 50.0), ('Heliopause (120 AU)', 120.0), ('Solar gravitational lens (550 AU)', 550.0),
                  ('Deep space (2,000 AU)', 2000.0)],
)


def run():
    s, arch = load()
    P = PARAMS
    base = baseline(s, arch)
    phys = physics_limits(s, base)
    fiji = fiji_spec(base, P)
    icpt = interception(base, phys, P)
    cands = candidates(base, phys, P)
    table = []
    for c in cands:
        row = dict(id=c['id'], track=c['track'], name=c['name'], basis=c['basis'], evidence=c['evidence'], f_abs=c['f_abs'],
                   cases={}, limit_g={})
        for law in ('existing', 'fortress_keel'):
            for mat2 in (False, True):
                key = f"{law}{'+MAT2' if mat2 else ''}"
                row['limit_g'][key] = closure_limit(base, c, P, law, mat2)
        for a in SCENARIOS_G:
            for law in ('existing', 'fortress_keel'):
                for mat2 in (False, True):
                    key = f"{a:.3g}g {law}{'+MAT2' if mat2 else ''}"
                    r = close(base, c, a, P, law, mat2)
                    if r and r['departure_t'] > P['closure_mass_ceiling_t']:
                        r['note'] = 'closes only above the practical ceiling'
                    row['cases'][key] = r
        table.append(row)
    # the preferred candidates in detail
    F2 = [c for c in cands if c['id'] == 'F2'][0]
    detail = []
    for cid in ('F0', 'F2', 'F3'):
        cc = [c for c in cands if c['id'] == cid][0]
        for a in SCENARIOS_G:
            r = close(base, cc, a, P, 'fortress_keel', False)
            if r is None or r['departure_t'] > P['closure_mass_ceiling_t']:
                detail.append(dict(id=cid, a0_g=a, closes=False)); continue
            cap = max(CRUISE_CAP_G, a)
            burns = four_burns(r, base, cap)
            detail.append(dict(id=cid, a0_g=a, closes=True, ship=r, burns=burns, human=human_check(burns, P), surge=surge(r, base, P),
                               missions=missions(r, base, P, cap)))
    # what a generic drive must reach to fly each scenario on a ship no heavier than 1.25x / 2x the released one
    req = []
    for a in SCENARIOS_G[1:]:
        for f_abs in (4e-5, 1e-5, 2.5e-6):
            for T_hot in (1800.0, 2400.0):
                row = dict(a0_g=a, f_abs=f_abs, hot_T_K=T_hot)
                for lim in (1.25, 2.0):
                    lo, hi = 1e6, 1e13
                    def ok(al):
                        c = dict(drive='alpha', alpha=al, f_abs=f_abs, ve=base['ve_m_s'], k_rad_factor=(base['hot_T_K']/T_hot)**4)
                        r = close(base, c, a, P, 'fortress_keel', False)
                        return r is not None and r['departure_t'] <= lim*base['departure_t']
                    if not ok(hi):
                        row[f'alpha_W_kg_{lim}x'] = None; continue
                    for _ in range(60):
                        mid = math.sqrt(lo*hi)
                        if ok(mid):
                            hi = mid
                        else:
                            lo = mid
                    row[f'alpha_W_kg_{lim}x'] = hi
                req.append(row)
    ve_sweep = []
    for a in (0.25, 0.5, 1.0):
        best = None; pts = []
        for ve in [x*1e6 for x in (8, 10, 12, 14, 16, 18, 19.2, 20, 21)]:
            r = close(base, F2, a, P, 'fortress_keel', False, ve=ve)
            pts.append(dict(ve_km_s=ve/1e3, departure_t=r['departure_t'] if r else None, fusion_TW=r['fusion_TW'] if r else None))
            if r and (best is None or r['departure_t'] < best['departure_t']):
                best = dict(ve_km_s=ve/1e3, departure_t=r['departure_t'])
        ve_sweep.append(dict(a0_g=a, points=pts, best=best))
    current = close(base, cands[0], base['accel_departure_g'], P, 'existing', False)
    wsi_missions = missions(current, base, P, CRUISE_CAP_G)
    wsi_burns = four_burns(current, base, CRUISE_CAP_G)
    out = dict(study='FDA Phase I', version=1, brief='owner 2026-12-05 07:09Z', scenarios_g=SCENARIOS_G, params=P, baseline=base,
               reproduction=dict(departure_t=current['departure_t'], ledger_departure_t=base['departure_t'],
                                 residual_t=current['departure_t']-base['departure_t']),
               physics=phys, fiji=fiji, interception=icpt, candidates=table, preferred_detail=detail, requirement_map=req, ve_sweep=ve_sweep,
               wsi_burns=wsi_burns, wsi_missions=wsi_missions, wsi_surge=surge(current, base, P), r8=r8_history(base, fiji, P))
    out['inputs_hash'] = hashlib.sha256((ROOT/'data/wayfarer_3d.toml').read_bytes()+(ROOT/'data/architecture/wsi_1_0.json').read_bytes()
                                        + Path(__file__).read_bytes()).hexdigest()[:16]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, default=float)+'\n')
    return out


if __name__ == '__main__':
    o = run(); b = o['baseline']
    print(f"WSI-1.1: {b['departure_t']:.1f} t, F {b['thrust_N']/1e6:.2f} MN, jet {b['jet_W']/1e12:.1f} TW, fusion {b['fusion_W']/1e12:.1f} TW, "
          f"absorbed {b['absorbed_W']/1e9:.2f} GW; HOT {b['hot_capacity_W']/1e9:.2f} GW (S0 {b['s0_credit_W']/1e9:.2f}); reserve w/o S0 "
          f"{b['hot_reserve_without_s0_W']/1e9:.2f} GW; reproduce residual {o['reproduction']['residual_t']:.2f} t")
    print('limits (existing / keel / keel+MAT2) g:')
    for c in o['candidates']:
        L = c['limit_g']
        print(f"  {c['id']:4s} {L['existing']:.3f} / {L['fortress_keel']:.3f} / {L['fortress_keel+MAT2']:.3f}  {c['name']}")
    for d in o['preferred_detail']:
        if not d['closes']:
            print(f"{d['id']} {d['a0_g']} g: no closure"); continue
        r = d['ship']
        print(f"{d['id']} {d['a0_g']:.3g} g: {r['departure_t']:,.0f} t dry {r['dry_t']:,.0f} drive {r['drive_t']:,.0f} hot {r['hot_t']:,.0f} struct "
              f"{r['structure_t']:,.0f}; fusion {r['fusion_TW']:.0f} TW absorbed {r['absorbed_GW']:.1f} GW HOTx{r['hot_multiple']:.2f}; "
              f"burns {[round(x['days'], 1) for x in d['burns']]} max {d['human']['max_g']:.2f} g")
    for q in o['requirement_map']:
        print('need', q)
    print('R8 impulse', round(o['r8']['impulse_full_thrust_s'], 3), 'tau', round(o['r8']['tau_s'], 3))
