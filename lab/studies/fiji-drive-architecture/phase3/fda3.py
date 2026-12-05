"""FDA Phase III: compact Fiji Drive inside the WSI-1.1 spacecraft (owner brief 2026-12-05 10:10Z). Design-led Track F development.

The hierarchy is reversed against Phase II: the released WSI-1.1 ship is fixed (artistic and spatial reference), and this model asks what
the propulsion district, its technology and the FORTRESS structure must achieve to give that ship the intended fictional envelope
(cruise, 1.5 g ordinary, 3 g surge for an hour, 10 g emergency for 60 s). Spacecraft growth is not a free variable: the propellant farm,
radiator blades, rings, Brow and body keep their WSI-1.1 dimensions; the drive district gets a mass and volume allocation; whatever does not
fit becomes a quantified technology requirement (a register proposal), never silent growth.

    python3 lab/studies/fiji-drive-architecture/phase3/fda3.py      # writes phase3/results/fda3.json and phase3/results/concepts.json

Phase II (../phase2, 61,173 t, 764 m) is read, never changed: it is the research configuration of unconstrained growth. Phase I (../fda.py)
supplies the baseline, plasma split and missions. Nothing here changes data/, src/ or the production WSI-1.1 ship.

Frames: WSI frame (data/architecture) and production frame (the .blend): production x = WSI x + DX (DX = -33.2438 m, architecture.dx).

Evidence classes: CANON, WSI (released ledger/data), IMPORTED (another Wayfarer study, named), THEORY, LITERATURE (recalled, not re-read),
DERIVED, ESTIMATE, PROTOTYPE (a choice made here), FICTION (an approved register value FT-xx), PROPOSED (a new register proposal FT-P3-xx).
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(TASK)); sys.path.insert(0, str(TASK/'phase2'))
import fda    # noqa: E402  Phase I
import fda2   # noqa: E402  Phase II (read-only use of its physics functions)

OUT = HERE/'results'
G0, C, DAY, MU0, MEV = fda.G0, fda.C, fda.DAY, fda.MU0, fda.MEV
SIGMA = fda.SIGMA
DX = -33.24379999999999          # WSI -> production frame (src/wayfarer/architecture.dx on main c1a7672); checked in reference()
ACCELS = (0.25, 0.5, 1.0, 1.5, 3.0, 10.0)

# ---------------------------------------------------------------------------------------------------------------------------------
# Parameters (PROTOTYPE unless marked)
# ---------------------------------------------------------------------------------------------------------------------------------
Q = dict(
    a_ordinary_g=0.5,             # owner D1 kept as the desirable ordinary objective (brief 7): cruise at loaded departure, canon ve
    departure_cap_factor=1.10,    # PROTOTYPE architectural rule: compact departure <= 1.10 x WSI-1.1 with the WSI tank envelope (no growth)
    drive_budget_t=dict(core_field=420.0, shield=260.0, assemblies=320.0, distribution=60.0, service=60.0),   # allocation (sum 1,120 t)
    T_lattice_K=1000.0,           # nominal Fiji state (owner D5: heat-controlled law, ~132 T)
    beta=0.5,                     # Phase I/II plasma beta (PROTOTYPE); Phase III asks what beta the compact core needs (FT-P3-04)
    build_up=2.4503,              # Phase II field-system mass / virial floor (members, joints, alignment, maintenance, lattice, cryostats...)
    s_work_ft14b=6.0e6,           # FICTION FT-14B working allowable (owner card 2026-12-05 08:52Z)
    s_work_today=1.2e6,           # LITERATURE recalled: best qualified carbon-fibre composite working allowable in tension ~1.2 MJ/kg
    f_abs_canon=4e-5,             # CANON / FT-12 x FT-13
    hot_T_canon=1800.0, hot_T_ft15=2400.0, hot_T_fds2b=2600.0, hot_T_ceiling=3000.0,   # 3,000 K: no blade material (W melts 3,695 K, loop
                                                                                       # pressure and creep) PROTOTYPE practical ceiling
    hot_reserve=1.10,             # 10 % own reserve on the HOT area, no S0 credit (Phase II rule)
    hot_area_factor=1.0,          # HOT blade area kept after the aft-root sweep; set from the preferred concept's shield design
    channel_B_T=40.0, channel_r_m=1.4,      # magnetic distribution channels (canon topology: manifold -> 4 channels)
    nozzle_B_T=20.0, nozzle_r_m=3.0, nozzle_L_m=13.0,
    eta_mix_10g=0.92,             # PROPOSED FD-S1 sub-requirement: mixing efficiency at 10 g (wall heat <= regen capacity)
    regen_J_kg=40e6,              # IMPORTED fortress-propulsion: heat the injected hydrogen can take before injection (40 MJ/kg)
    li_latent_J_kg=20e6,          # LITERATURE lithium latent heat of vaporisation near 2,400 K (~20 MJ/kg)
    dose_budget_Sv=0.050,         # RP-DOSE budget per mission (Phase II)
    neutron_h_Sv_cm2=4.0e-10,     # LITERATURE ICRP 74 (recalled) ambient dose per fluence ~2.5 MeV
    LiH_removal_per_cm=0.10,
    surge_reserve=dict(emergency_10g_60s=1, surge_3g_1h=1),   # PROTOTYPE reserve held in the hydrogen vessels for every mission leg
)
BUDGET_T = sum(Q['drive_budget_t'].values())


# ---------------------------------------------------------------------------------------------------------------------------------
# 1. WSI-1.1 spatial reference and the available propulsion envelope
# ---------------------------------------------------------------------------------------------------------------------------------

def reference(base, wsi):
    sys.path.insert(0, str(ROOT/'src/wayfarer'))
    import spec, architecture, vertex_cluster as vc
    s = spec.load()[0]
    dx = architecture.dx(s)
    assert abs(dx-DX) < 1e-6, dx
    cl = json.loads(json.dumps(vc.__dict__['check'](s))) if 'check' in vc.__dict__ else None
    d = wsi['dimensions']; R = wsi['radiators']['layout']; st = wsi['structural_topology']['stations']
    eng = dict(pitch_m=24.0, cant_deg=2.0, azimuth_deg=[45, 135, 225, 315], engine_length_m=31.93, engine_max_radius_m=11.44,
               front_x_prod=-167.84, collar_x_prod=-177.74, burn_x_prod=-186.63, aft_x_prod=-200.02, outer_radius_m=36.46,
               central_opening_m=13.58, adjacent_gap_m=12.51, drawn_mass_t_each=1241.7, evidence='WSI-1.1 production (vertex_cluster fit screen)')
    hot_planform = 3*(R['r_outer']-R['r_root'])*R['hot_length_m']
    return dict(
        evidence='WSI (data/architecture/wsi_1_0.json, WSI-1.1) + production vertex_cluster fit screen (main c1a7672)',
        frame=dict(dx_prod_minus_wsi_m=DX, note='production x = WSI x + dx'),
        ship=dict(departure_t=base['departure_t'], dry_t=base['dry_t'], propellant_loaded_t=base['propellant_loaded_t'],
                  body_length_m=d['ship_length_m'], overall_hardware_m=387.72, envelope_m=[390, 90, 90], farm_length_m=d['farm_x'][1]-d['farm_x'][0],
                  hot_length_m=R['hot_length_m'], blades=3, occupancy=12, thrust_MN=base['thrust_N']/1e6, jet_TW=base['jet_W']/1e12,
                  fusion_TW=base['fusion_W']/1e12, accel_g=[wsi['ledger']['acceleration_g']['departure'], wsi['ledger']['acceleration_g']['end']]),
        stations_prod=dict(thrust_ring=st['thrust_ring_x']+DX, body_aft=-144.75+DX, hot_x=[R['hot_x'][0]+DX, R['hot_x'][1]+DX],
                           farm_x=[d['farm_x'][0]+DX, d['farm_x'][1]+DX], rings_x=[93.65+DX, 106.95+DX], brow_x=[d['brow_x'][0]+DX, d['brow_x'][1]+DX]),
        radii=dict(body=d['body_radius_m'], casing=R['casing_r'], radiator_root=R['r_root'], radiator_outer=R['r_outer'], ring=d['ring_radius_m'],
                   brow=d['brow_radius_m'], keepout_brow=37.0),
        vertex_cluster=eng,
        propulsion_district=dict(
            x_prod=[eng['aft_x_prod'], st['thrust_ring_x']+DX], length_m=st['thrust_ring_x']+DX-eng['aft_x_prod'],
            radius_m=37.0, volume_envelope_m3=math.pi*37.0**2*(st['thrust_ring_x']+DX-eng['aft_x_prod']),
            central_bay=dict(radius_m=eng['pitch_m']-eng['engine_max_radius_m'], note='clear radius on the axis between the four assemblies'),
            rules=['nothing outside r 37 m (radiator and Brow-shadow keepout K-BROW) without an owner proposal',
                   'aft of the thrust ring only; forward of it the HOT blades start at the root (x %.1f prod)' % (R['hot_x'][0]+DX),
                   'plume cones 15 deg (K-PLUME) clear of every blade and assembly',
                   'the four assemblies keep the owner nozzle order N1..N4 = +Y+Z, -Y+Z, +Y-Z, -Y-Z (canon one core -> four nozzles)']),
        budgets=dict(drive_package_wsi_t=base['drive_package_t'], hot_system_wsi_t=base['hot_system_t'],
                     hot_capacity_W=base['hot_capacity_W'], hot_planform_m2=hot_planform, hot_T_K=base['hot_T_K'],
                     other_hot_load_W=base['hot_capacity_W']-base['absorbed_W']-base['hot_reserve_W'],
                     propellant_loaded_t=base['propellant_loaded_t'], tankage_t=base['tankage_t'],
                     structure_ultimate_g=base['structural_ultimate_g_departure'], electrical_L1_W=100e6,
                     note='The WSI ledger carries the whole drive as a 250 t lumped package; the drawn Vertex cluster has a drawn-volume mass of '
                          '4 x 1,242 t that is not in the ledger (finding F3-01).'),
        maintenance=dict(mru_lane_r_m=2.9, mru_x_wsi=[-92.7, 92.0], yard_lane_r_m=3.6,
                         note='MRU rails stop at WSI x -92.7: the drive district has no in-flight carriage today (finding F3-02)'))


# ---------------------------------------------------------------------------------------------------------------------------------
# 2. Physics helpers
# ---------------------------------------------------------------------------------------------------------------------------------

def hot_capacity(T, base):
    """WSI-1.1 HOT capacity at temperature T on the blade area left after the aft-root sweep (RP-BLADE fix, Q['hot_area_factor'])."""
    return base['hot_capacity_W']*Q['hot_area_factor']*(T/base['hot_T_K'])**4


def hot_T_needed(Q_drive, base):
    other = base['hot_capacity_W']-base['absorbed_W']-base['hot_reserve_W']
    return base['hot_T_K']*(((Q_drive+other)*Q['hot_reserve'])/(base['hot_capacity_W']*Q['hot_area_factor']))**0.25


def f_abs_allowed(P_fus, T, base):
    other = base['hot_capacity_W']-base['absorbed_W']-base['hot_reserve_W']
    return max(0.0, hot_capacity(T, base)/Q['hot_reserve']-other)/P_fus


_PV = fda2.plasma_volume


def field_energy(P_fus, T=None, beta=None):
    """Stored field of the core (fda2.layout geometry). Fusion power density ~ beta^2 B^4 (THEORY: p ~ n^2 <sigma v>, n ~ beta B^2 / T), so
    the canon volume law (Phase I/II at beta 0.5) is scaled by (0.5/beta)^2; inside the plasma the field energy falls as (1 - beta)."""
    b = beta or Q['beta']
    fda2.plasma_volume = lambda P, B: _PV(P, B)*(0.5/b)**2
    P0 = fda2.P['beta']; fda2.P['beta'] = b
    try:
        L = fda2.layout(P_fus, T or Q['T_lattice_K'])
    finally:
        fda2.plasma_volume = _PV; fda2.P['beta'] = P0
    L['beta'] = b
    return L['B_T']**2/(2*MU0)*L['field_volume_m3'], L


def beta_needed(P_fus, mass_kg, s_work, T=None):
    """Smallest plasma beta whose core field system fits mass_kg at working allowable s_work (None if beta 0.95 does not)."""
    for b in [0.5+0.01*i for i in range(46)]:
        W, _ = field_energy(P_fus, T, b)
        if field_mass(W, s_work) <= mass_kg:
            return b
    return None


def field_mass(W, s_work):
    return Q['build_up']*W/s_work


def split():
    p = fda2.P
    return fda.plasma_split(p['Ti_keV'], p['Te_keV'], 1.0, p['synch_share'])


# ---------------------------------------------------------------------------------------------------------------------------------
# 3. Reverse sizing: what the drive must do inside the WSI-1.1 ship
# ---------------------------------------------------------------------------------------------------------------------------------

DRV = {}    # drive-district mass model of the preferred concept (set after the first concept pass; empty: the allocation)


def drive_mass_t(P_fus, m_t):
    """Drive district of the preferred concept at fusion power P_fus and departure m_t: core field system from the stored field at the
    concept's beta and the FT-14B allowable; assembly thrust structure with the emergency load (~ mass); the rest as drawn in the concept."""
    if not DRV:
        return BUDGET_T
    W, _ = field_energy(P_fus, DRV['T_lattice_K'], DRV['beta'])
    return field_mass(W, Q['s_work_ft14b'])/1e3+DRV['fixed_t']+DRV['assembly_t']*m_t/DRV['m_ref_t']


def compact_mass(base, P_fus, fort, hot_T, surge_t=50.0, m_t=None):
    """Departure mass of the compact ship at fixed tanks: WSI dry - lumped drive + drive district + FORTRESS-F + HOT upgrade + surge
    injection system, plus the WSI propellant (tank envelope fixed)."""
    hot = hot_upgrade(base, hot_T)
    drive = drive_mass_t(P_fus, m_t or base['departure_t'])
    dry = base['dry_t']-base['drive_package_t']+drive+fort['net_t']+hot['added_t']+surge_t
    return dict(dry_t=dry, departure_t=dry+base['propellant_loaded_t'], hot=hot, drive_t=drive)


def hot_upgrade(base, T):
    """FT-15 at fixed blade area: radiating sheet x1.25 areal (refractory), vapour transport per watt 0.55 of the WSI liquid loop (Phase II
    rule) over the larger design heat, P13 bulkhead. Mass added over the WSI HOT system."""
    if T <= base['hot_T_K']+1:
        return dict(T_K=T, capacity_W=base['hot_capacity_W'], added_t=0.0, total_t=base['hot_system_t'])
    rows = base['hot_rows_t']; cap = hot_capacity(T, base)
    area_t = (rows['HOT fin manifolds']+rows['radiators_thermal (historical)'])*1.25
    transport_t = rows['hot loop H6a']/base['hot_capacity_W']*0.55*cap
    total = area_t+transport_t*1.08+45.0+rows['H6a section S0']
    return dict(T_K=T, capacity_W=cap, total_t=total, added_t=total-base['hot_system_t'],
                items_t=dict(radiating_sheet=area_t, vapour_transport=transport_t, machinery=0.08*transport_t, bulkhead_P13=45.0,
                             s0_section=rows['H6a section S0']))


def reverse_sizing(base, fort):
    sp = split(); out = []
    ve = base['ve_m_s']; eta = base['eta']
    for a in (base['accel_departure_g'],)+ACCELS:
        # fixed point: departure mass depends on the HOT upgrade the power needs (small)
        m = base['departure_t']
        for _ in range(8):
            F = a*G0*m*1e3; P_jet = F*ve/2; P_fus = P_jet/eta
            T_need = hot_T_needed(Q['f_abs_canon']*P_fus, base)
            cm = compact_mass(base, P_fus, fort, min(max(T_need, Q['hot_T_ft15']), Q['hot_T_ceiling']), m_t=m)
            m = cm['departure_t']
        W, L = field_energy(P_fus)
        W9, L9 = field_energy(P_fus, None, 0.9)
        W150, L150 = field_energy(P_fus, 1100.0)
        s_need = Q['build_up']*W/(Q['drive_budget_t']['core_field']*1e3)
        row = dict(accel_g=a, departure_t=m, thrust_MN=F/1e6, jet_TW=P_jet/1e12, fusion_TW=P_fus/1e12,
                   mass_flow_kg_s=F/ve, burn1_days=None,
                   specific_jet_power_needed_GW_kg=P_jet/(BUDGET_T*1e3)/1e9,
                   factor_vs_canon_package=P_jet/(BUDGET_T*1e3)/base['specific_jet_power_canon_W_kg'],
                   factor_vs_phase2_accounting=(P_jet/(BUDGET_T*1e3))/(2.8698e15/7.678e6),
                   field_energy_TJ=W/1e12, field_energy_saturation_TJ=W150/1e12, plasma_volume_m3=L['plasma_volume_m3'],
                   plasma_length_m=L['plasma_length_m'], plasma_radius_m=L['plasma_radius_m'],
                   cage_working_needed_MJ_kg=s_need/1e6, cage_factor_vs_ft14b=s_need/Q['s_work_ft14b'], cage_factor_vs_today=s_need/Q['s_work_today'],
                   beta_needed_at_ft14b=beta_needed(P_fus, Q['drive_budget_t']['core_field']*1e3, Q['s_work_ft14b']),
                   field_energy_beta09_TJ=W9/1e12, cage_t_beta05_ft14b=field_mass(W, Q['s_work_ft14b'])/1e3,
                   cage_t_beta09_ft14b=field_mass(W9, Q['s_work_ft14b'])/1e3, drive_district_t=cm['drive_t'], dry_t=cm['dry_t'],
                   four_burn_v_c=base['ve_m_s']*math.log((cm['dry_t']+base['propellant_loaded_t'])/(cm['dry_t']+base['residual_t']))/4/C,
                   beta_needed_at_ft14b_saturation=beta_needed(P_fus, Q['drive_budget_t']['core_field']*1e3, Q['s_work_ft14b'], 1100.0),
                   absorbed_at_canon_GW=Q['f_abs_canon']*P_fus/1e9, hot_T_needed_at_canon_K=T_need,
                   f_abs_allowed_1800K=f_abs_allowed(P_fus, Q['hot_T_canon'], base), f_abs_allowed_2400K=f_abs_allowed(P_fus, Q['hot_T_ft15'], base),
                   f_abs_allowed_2600K=f_abs_allowed(P_fus, Q['hot_T_fds2b'], base), neutron_TW=sp['neutron']*P_fus/1e12)
        # first burn time at constant power (cruise ve): t = m0 ve/F (1 - 1/R)
        R1 = math.exp(base['dv_per_burn_m_s']/ve)
        row['burn1_days'] = m*1e3*ve/F*(1-1/R1)/DAY
        verdict = ('heat closes on FT-15 as approved (HOT <= 2,400 K)' if T_need <= Q['hot_T_ft15']+1 else
                   'heat closes with FT-15 extended to %.0f K (below the FD-S2b 2,600 K)' % T_need if T_need <= Q['hot_T_fds2b']+1 else
                   'needs FD-S2-class heat advances: HOT %.0f K, or f_abs %.1e at 2,600 K' % (T_need, row['f_abs_allowed_2600K'])
                   if T_need <= Q['hot_T_ceiling'] else
                   'not a sustained mode: no blade temperature closes (flown as surge or emergency through FD-S1)')
        row['verdict'] = verdict
        out.append(row)
    return dict(evidence='THEORY (F = m a, P = F ve / 2) + CANON (ve, eta, f_abs) + FICTION FT-14B/15 + PROTOTYPE allocation',
                budget_t=Q['drive_budget_t'], budget_total_t=BUDGET_T, rows=out,
                note='Sustained acceleration at the canon exhaust velocity is a power problem: every row needs P_jet = a g m ve / 2. The drive '
                     'district allocation is fixed (1,120 t), so the required specific power, cage strength and absorbed fraction are the outputs.')


# ---------------------------------------------------------------------------------------------------------------------------------
# 4. FORTRESS-F reconciled for the compact ship
# ---------------------------------------------------------------------------------------------------------------------------------

def fortress(base):
    fw = json.loads((ROOT/'lab/studies/fortress-wsi/results/fortress_wsi.json').read_text())
    em = [r for r in fw['regimes'] if r['id'] == 'emergency'][0]; su = [r for r in fw['regimes'] if r['id'] == 'surge'][0]
    core = em['cores']['C_braced_cfrp_ud']['mass_t_with_dlf']
    added = em['budget_C']['added_dry_t']
    parts = dict(braced_core=core, tank_compartments=added-core-em['equipment']['added_mount_t']-em['rings']['stays_two_rings_t'],
                 equipment_mounts=em['equipment']['added_mount_t'], burn_stays=em['rings']['stays_two_rings_t'])
    return dict(evidence='IMPORTED lab/studies/fortress-wsi (main c1a7672) + ESTIMATE integration', source_added_t=added, parts_t=parts,
                surge_only_added_t=su['budget_C']['added_dry_t'], wsi_departure_t=base['departure_t'])


def fortress_compact(fw, departure_t, mat2=False):
    """Scale FORTRESS-F (C: braced UD carbon core, compartmented vessels, mounts, stays) to the compact departure mass (loads are inertial:
    ~ mass at fixed acceleration and length), then take the integration credit: the six WSI H-rails become the braced core's batten and
    stay system (brace share 15 % of the core) and the core replaces the rails' thrust-path share (36 t, Phase II). MAT2 (PSA, leading
    research candidate) is applied to the core members (Phase II ratio 0.888 for an axial path)."""
    k = departure_t/fw['wsi_departure_t']
    p = {n: v*k for n, v in fw['parts_t'].items()}
    credit = 0.15*p['braced_core']+36.2
    mat2_credit = 0.112*p['braced_core'] if mat2 else 0.0
    net = sum(p.values())-credit-mat2_credit
    return dict(scale=k, parts_t=p, integration_credit_t=credit, mat2_credit_t=mat2_credit, net_t=net,
                reconciliation=f"{fw['source_added_t']:.0f} t (fortress-wsi at {fw['wsi_departure_t']:.0f} t, added on top of the rails) -> "
                               f"{sum(p.values()):.0f} t at {departure_t:.0f} t -> {net:.0f} t net once the rails serve as the core's battens and stays"
                               + (' and the core is MAT2' if mat2 else ''))


# ---------------------------------------------------------------------------------------------------------------------------------
# 5. Variable-performance Fiji Drive: cruise, surge, emergency at one directed jet power
# ---------------------------------------------------------------------------------------------------------------------------------

def modes(base, ship):
    """At constant directed jet power P, thrust F = 2 P / ve and mass flow mdot = 2 P / ve^2 (THEORY, energy and momentum). FD-S1 lowers ve by
    loading stored hydrogen into the nozzle flow downstream of the burn; the core does not change its fusion power, so its absorbed heat does
    not change. What changes: the reaction-mass flow, the nozzle and mixing loads, the structure and the propellant spent."""
    m0 = ship['departure_t']*1e3; P = ship['jet_W']; ve0 = base['ve_m_s']; sp = split(); P_fus = P/base['eta']
    rows = []
    for name, a, dur, note in (('cruise', None, None, 'canon ve, efficient: the burn the mission is planned on'),
                               ('ordinary 1.5 g', 1.5, 6*3600.0, 'any time a lighter ship or a short leg calls for it'),
                               ('surge 3 g', 3.0, 3600.0, 'about an hour (owner envelope)'),
                               ('emergency 10 g', 10.0, 60.0, 'about 60 s (owner envelope)')):
        for mass_case, m in (('departure', m0), ('end of mission', ship['end_t']*1e3)):
            eta = 1.0 if (a is None or a <= 0.5) else Q['eta_mix_10g']    # FD-S1 mixing: jet power kept in directed flow
            if a is None:
                F = 2*P/ve0; ve = ve0; t = None
            else:
                F = a*G0*m; ve = 2*eta*P/F; t = dur
                if ve > ve0:       # the plain drive already gives this acceleration
                    ve = ve0; F = 2*P/ve0; eta = 1.0
            mdot = F/ve
            used = mdot*t if t else None
            dv = ve*math.log(m/(m-used)) if t else None
            regen = mdot*Q['regen_J_kg']
            wall_allowed = regen/P
            p_nozzle = F/4
            B_throat = math.sqrt(2*MU0*p_nozzle/(math.pi*1.5**2))
            rows.append(dict(mode=name, mass_case=mass_case, accel_g=F/m/G0, thrust_MN=F/1e6, ve_km_s=ve/1e3, ve_over_canon=ve/ve0,
                             mass_flow_kg_s=mdot, duration_s=t, propellant_t=used/1e3 if used else None, dv_km_s=dv/1e3 if dv else None,
                             fusion_TW=P_fus/1e12, jet_TW=P/1e12, eta_mix=eta, exhaust_loss_TW=(1-eta)*P/1e12, core_absorbed_GW=Q['f_abs_canon']*P_fus/1e9,
                             regen_capacity_GW=regen/1e9, wall_fraction_allowed=wall_allowed,
                             force_per_assembly_MN=p_nozzle/1e6, throat_B_T_r1p5m=B_throat, neutron_TW=sp['neutron']*P_fus/1e12, note=note))
    # emergency overdrive option: fusion power x1.5 for 60 s, excess absorbed heat into a lithium vapour accumulator
    k = 1.5; dt = 60.0; Q_extra = Q['f_abs_canon']*P_fus*(k-1)*dt
    li_t = Q_extra/Q['li_latent_J_kg']/1e3
    graphite_t = Q_extra/(1.8e3*1000.0)/1e3
    reserve_W = ship['hot']['capacity_W']*(1-1/Q['hot_reserve'])
    overdrive = dict(fusion_factor=k, duration_s=dt, extra_heat_TJ=Q_extra/1e12, lithium_accumulator_t=li_t, graphite_sink_t=graphite_t,
                     recovery_s_on_hot_reserve=Q_extra/reserve_W, recovery_s_at_30pct_throttle=Q_extra/(0.7*Q['f_abs_canon']*P_fus),
                     thrust_gain=k, note='Not needed for 10 g at the design power (FD-S1 alone gives it). Kept as the transient-storage case the '
                                        'brief asks for: storage is finite and must be recovered before the next event.')
    return dict(evidence='THEORY (F = 2P/ve, mdot = 2P/ve^2, rocket equation) + FICTION FD-S1 + PROPOSED eta_mix', jet_W=P, rows=rows,
                overdrive=overdrive,
                findings=['Surge and emergency do not add core heat at constant jet power; the cost is reaction mass, nozzle force and structure.',
                          'Mixing losses (1 - eta_mix) leave as hotter, more divergent exhaust, not as wall heat; the walls may take only the '
                          'fraction the injected hydrogen can carry regeneratively (wall_fraction_allowed, ~1e-4 of jet power at 10 g).',
                          f"10 g at departure needs ve {rows[6]['ve_km_s']:.0f} km/s and {rows[6]['mass_flow_kg_s']:.0f} kg/s: "
                          f"{rows[6]['propellant_t']:.0f} t of hydrogen for 60 s; each assembly carries {rows[6]['force_per_assembly_MN']:.0f} MN.",
                          f"An hour at 3 g costs {rows[4]['propellant_t']:.0f} t at departure, {rows[5]['propellant_t']:.0f} t at the end of the mission.",
                          'No thermal storage is needed for FD-S1 at constant power; storage only enters if the core is overdriven (overdrive).'])


# ---------------------------------------------------------------------------------------------------------------------------------
# 6. Mission at the fixed tank envelope
# ---------------------------------------------------------------------------------------------------------------------------------

TANK_RATIO = 1458.0935/10541.3     # WSI-1.1 tankage per loaded propellant (wsi_1_0.json)


def mission(base, ship, md):
    ve = base['ve_m_s']; U = base['propellant_usable_t']; res = base['residual_t']
    dry = ship['dry_t']
    reserve = 0.0; rr = []
    for row in md['rows']:
        if row['mass_case'] == 'departure' and row['mode'] in ('surge 3 g', 'emergency 10 g'):
            n = Q['surge_reserve']['surge_3g_1h' if '3 g' in row['mode'] else 'emergency_10g_60s']
            reserve += n*row['propellant_t']; rr.append(dict(mode=row['mode'], count=n, t=n*row['propellant_t']))
    out = []
    for label, d, r_t in (('WSI-1.1 (reference)', base['dry_t'], 0.0), ('compact, no surge reserve', dry, 0.0), ('compact, surge reserve held', dry, reserve)):
        m_end = d+res+r_t; m0 = m_end+(U-r_t)
        dv = ve*math.log(m0/m_end)
        v_c = dv/4/C
        ve_need = 4*base['dv_per_burn_m_s']/math.log(m0/m_end)
        burns_full = dv/base['dv_per_burn_m_s']
        out.append(dict(case=label, dry_t=d, departure_t=m0, reserve_t=r_t, mission_dv_Mm_s=dv/1e6, four_burn_v_c=v_c, full_burns_at_0016c=burns_full,
                        ve_needed_for_four_burns_Mm_s=ve_need/1e6, ve_uplift=ve_need/ve-1))
    eps = fda.load()[0]['physics']['operating_point']['dhe3_specific_energy_J_kg']
    ve_ceiling = math.sqrt(2*base['eta']*eps)
    for c in out:
        dv = c['mission_dv_Mm_s']*1e6; v1 = 0.016*C
        c['outbound_c'] = 0.016 if dv >= 2*v1 else dv/2/C
        c['return_c'] = max(0.0, (dv-2*v1)/2/C) if dv >= 2*v1 else 0.0
        c['ve_needed_over_ceiling'] = c['ve_needed_for_four_burns_Mm_s']*1e6/ve_ceiling
        # farm growth that would restore four 0.016 c burns at canon ve (tankage at the WSI-1.1 ratio): NOT authorized (brief section 25)
        R = math.exp(4*base['dv_per_burn_m_s']/ve); tf = TANK_RATIO; extra = 0.0
        for _ in range(60):
            m_end = c['dry_t']+tf*extra+res+c['reserve_t']; P = m_end*(R-1)
            extra = max(0.0, P-(U-c['reserve_t']))
        c['farm_growth_for_four_burns'] = dict(propellant_extra_t=extra, tankage_extra_t=tf*extra, departure_t=m_end*R,
                                               propellant_share_of_wsi=extra/base['propellant_loaded_t'])
    return dict(evidence='THEORY (rocket equation) + WSI tanks (fixed) + CANON ve and 0.016 c', reserve=rr, reserve_t=reserve, cases=out,
                ve_ceiling_Mm_s=ve_ceiling/1e6,
                ve_ceiling_note='pure reacted D-He3 exhaust at the canon directed efficiency (sqrt(2 eta eps), no hydrogen, full burn-up): no exhaust '
                                'velocity of this drive can exceed it; the canon 19.2 Mm/s is %.0f %% of it' % (100*ve/ve_ceiling),
                options=['A: cruise exhaust velocity uplift: bounded by the D-He3 ceiling (see ve_ceiling): only a few per cent are available',
                         'B: mission-dependent loading: the maximum reference velocity stays 0.016 c; a full-return mission carries the surge '
                         'reserve only on the legs that need it (the reserve is spent or kept per leg)',
                         'C: a lighter dry ship (MAT2, smaller FORTRESS-F) recovers part of the gap'],
                note='The tank envelope is fixed (brief 5, 18): the propellant is the WSI-1.1 load. A heavier dry ship reaches a lower four-burn '
                     'velocity; this is reported, not hidden, and 0.016 c is not reduced.')


# ---------------------------------------------------------------------------------------------------------------------------------
# 7. Concepts: three hybrid Fiji-Vertex propulsion districts (one parametric description each; the Blender review reads it)
# ---------------------------------------------------------------------------------------------------------------------------------

def concept_geometry(L_core, ref, key):
    """Production-frame geometry of one concept. L_core is the fda2 layout at the design fusion power and the concept's plasma beta (radii
    and plasma length used; its axial stations are re-placed here). Every station is PROTOTYPE."""
    e = ref['vertex_cluster']; ring = ref['stations_prod']['thrust_ring']
    a = L_core['plasma_radius_m']; Lp = L_core['plasma_length_m']; Rr = L_core['radii']
    shield_t = 3.7
    x_sh_f = ring-1.0; x_sh_a = x_sh_f-shield_t
    if key == 'A':        # Crown Core: core forward, a shadow-crown collar, the four full-size assemblies moved aft into its umbra
        x_pf = x_sh_a-5.0; x_pa = x_pf-Lp; collar = [x_pa-5.5, x_pa-4.0]; man = [collar[0]-4.0, collar[0]]
        pitch, cant, scale = e['pitch_m'], e['cant_deg'], 1.0; front = man[0]-3.0
        arm, sleeve_r = 'straight', None
    elif key == 'B':      # Integrated Barrel: shorter core (saturation), 0.8-scale assemblies pulled in aft of the core, one barrel
        x_pf = x_sh_a-1.5; x_pa = x_pf-Lp; collar = [x_pa-2.0, x_pa-0.8]; man = [collar[0]-3.0, collar[0]]
        pitch, cant, scale = 15.5, 4.0, 0.80; front = man[0]-1.0
        arm, sleeve_r = 'straight', None
    else:                 # Open Lattice Crown: open lantern on a long standoff (shield and collar far from the burn), assemblies on pylons
        x_pf = x_sh_a-10.0; x_pa = x_pf-Lp; collar = [x_pa-9.5, x_pa-8.0]; man = [collar[0]-4.0, collar[0]]
        pitch, cant, scale = 26.0, 3.0, 1.0; front = man[0]-4.0
        arm, sleeve_r = 'arc', None
    st = {k: (e['front_x_prod']-e[k+'_x_prod'])*scale for k in ('collar', 'burn', 'aft')}
    A = dict(pitch_m=pitch, cant_deg=cant, scale=scale, front_x=front, collar_x=front-st['collar'], mixing_x=front-st['burn'],
             aft_x=front-st['aft'], max_radius_m=e['engine_max_radius_m']*scale, length_m=e['engine_length_m']*scale, azimuth_deg=[45, 135, 225, 315],
             shift_from_wsi_m=front-e['front_x_prod'])
    entry = A['front_x']
    aft = min(A['aft_x'], man[0])
    return dict(key=key, plasma_x=[x_pa, x_pf], plasma_radius_m=a, radii=Rr, beta=L_core['beta'], B_T=L_core['B_T'], shield_x=[x_sh_a, x_sh_f],
                collar_x=collar, manifold_x=man, assembly=A, arm=arm, arm_entry_x=entry, sleeve_r_m=sleeve_r,
                outer_radius_m=pitch+A['max_radius_m'], aft_x=aft, overall_length_m=ref['ship']['overall_hardware_m']+(e['aft_x_prod']-aft),
                envelope=dict(length_m=390.0, excess_m=ref['ship']['overall_hardware_m']+(e['aft_x_prod']-aft)-390.0,
                              width_m=90.0, stern_diameter_m=2*(pitch+A['max_radius_m']),
                              note='WSI-1.1 envelope 390 x 90 x 90 m (brief); the core, its shield, the shadow collar and the 32 m assemblies '
                                   'stand in series behind the thrust ring, which costs length; growth here is quantified, not adopted'))


def channel_length(g):
    """Centreline length of one distribution channel from the manifold to the assembly entry."""
    xm = 0.5*sum(g['manifold_x']); r0 = 1.6
    xe = g['arm_entry_x']; re = g['assembly']['pitch_m']
    if g['arm'] == 'elbow':                     # radial run out to the assembly, quarter-turn into its axis
        return (re-r0-4.0)+math.pi/2*4.0+abs(xm-xe)
    return math.hypot(xm-xe, re-r0)+2.0


def exposure(g, ref, n=160_000, seed=3, R_inner=None, R_outer=None, chamfer=0.0, R_collar=None):
    """Monte Carlo of straight lines from the plasma column (THEORY, geometry only): the share of all lines that first reaches the forward
    shield, the aft collar, a HOT blade (three planes r 6.5-37 m from the HOT aft edge forward, aft-root sweep 'chamfer' metres at the tip),
    an assembly envelope (cylinders) or the forward ship (r <= 45 m at the rings). The rest is open sky. Photons and neutrons are not
    deflected by fields: the share a hardware item sees is what it must absorb, unless a curtain stops it first."""
    rng = np.random.default_rng(seed)
    a = g['plasma_radius_m']; x0, x1 = g['plasma_x']
    rr = a*np.sqrt(rng.random(n)); th = rng.random(n)*2*np.pi
    O = np.stack([x0+(x1-x0)*rng.random(n), rr*np.cos(th), rr*np.sin(th)], 1)
    u = rng.normal(size=(n, 3)); u /= np.linalg.norm(u, axis=1)[:, None]
    inf = np.full(n, np.inf)

    def disc(xd, R):
        with np.errstate(divide='ignore', invalid='ignore'):
            t = (xd-O[:, 0])/u[:, 0]
        Pd = O+t[:, None]*u
        return np.where((t > 0) & (np.hypot(Pd[:, 1], Pd[:, 2]) <= R), t, inf)
    t_sh = disc(g['shield_x'][0], R_outer or g['shield_radius_m'])
    t_col = disc(g['collar_x'][1], R_collar or g.get('collar_radius_m', 0.0))
    hx0 = ref['stations_prod']['hot_x'][0]; hx1 = hx0+172.3
    t_bl = inf.copy()
    for phi in np.radians([30.0, 150.0, 270.0]):
        nrm = np.array([0.0, -math.sin(phi), math.cos(phi)]); den = u@nrm
        with np.errstate(divide='ignore', invalid='ignore'):
            t = -(O@nrm)/den
        Pp = O+t[:, None]*u; r = Pp[:, 1]*math.cos(phi)+Pp[:, 2]*math.sin(phi)
        ok = (t > 0) & (r >= 6.5) & (r <= 37.0) & (Pp[:, 0] <= hx1) & (Pp[:, 0] >= hx0+chamfer*(r-6.5)/30.5)
        t_bl = np.where(ok & (t < t_bl), t, t_bl)
    A = g['assembly']; t_as = inf.copy()
    for azd in A['azimuth_deg']:
        phi = math.radians(azd); cy, cz = A['pitch_m']*math.cos(phi), A['pitch_m']*math.sin(phi)
        oy = O[:, 1]-cy; oz = O[:, 2]-cz
        qa = u[:, 1]**2+u[:, 2]**2; qb = 2*(oy*u[:, 1]+oz*u[:, 2]); qc = oy**2+oz**2-A['max_radius_m']**2
        disc_ = qb*qb-4*qa*qc
        with np.errstate(invalid='ignore', divide='ignore'):
            t = (-qb-np.sqrt(np.maximum(disc_, 0)))/(2*qa)
        xh = O[:, 0]+t*u[:, 0]
        ok = (disc_ > 0) & (t > 0) & (xh <= A['front_x']) & (xh >= A['aft_x'])
        t_as = np.where(ok & (t < t_as), t, t_as)
    T = np.stack([t_sh, t_col, t_bl, t_as], 1); first = np.argmin(T, 1); hit = np.isfinite(T.min(1))
    share = {k: float(((first == i) & hit).mean()) for i, k in enumerate(('forward_shield', 'aft_collar', 'hot_blades', 'assemblies'))}
    with np.errstate(divide='ignore', invalid='ignore'):
        tr = (ref['stations_prod']['rings_x'][0]-O[:, 0])/u[:, 0]
    Pr = O+tr[:, None]*u
    share['forward_ship_unshielded'] = float((~hit & (tr > 0) & (np.hypot(Pr[:, 1], Pr[:, 2]) <= 45.0)).mean())
    share['open_sky'] = float((~hit).mean())-share['forward_ship_unshielded']
    return share


def shield_design(g, ref, base, P_fus):
    """Forward shield in two zones: a crew-grade core (LiH for the RP-DOSE attenuation) sized for the ship cone, and a heat-grade ring out to
    R_outer that, with a swept HOT blade root, keeps the blades below their share of the absorbed-heat budget (RP-BLADE). The smallest
    total (shield ring + blade area lost, counted at the HOT areal mass) is chosen."""
    x_p = g['plasma_x'][0]; xs = g['shield_x'][0]; a = g['plasma_radius_m']; st = ref['stations_prod']
    rows = []
    for name, x, r in (('habitat rings', st['rings_x'][0], 31.5), ('T-A farm', st['farm_x'][0], 34.2), ('Brow', st['brow_x'][0], 45.0)):
        rows.append(dict(item=name, r_needed_m=(xs-x_p)*math.tan(math.atan((r-a)/(x-x_p)))+a))
    r_core = max(q['r_needed_m'] for q in rows)+0.3
    sp = split(); target = 0.10*Q['f_abs_canon']/sp['radiated']          # blades may take 10 % of the absorbed-heat budget
    crew_kg_m2 = 780*2.6+19300*0.06+150; heat_kg_m2 = 780*0.6+19300*0.03+150   # LiH 2.6 m + W 6 cm; LiH 0.6 m + W 3 cm (attenuation ~1e-3)
    hot_kg_m2 = (base['hot_system_t']*1e3)/(3*30.5*172.3)
    best = None; trials = []
    for R_out in (r_core, 8.0, 10.0, 12.0, 14.0):
        if R_out < r_core:
            continue
        for c in (0.0, 10.0, 20.0, 30.0, 40.0, 55.0, 70.0):
            e = exposure(g, ref, n=100_000, R_outer=R_out, chamfer=c, R_collar=g.get('collar_radius_m', 0.0))
            lost = 3*0.5*c*30.5
            m = math.pi*r_core**2*crew_kg_m2+math.pi*(R_out**2-r_core**2)*heat_kg_m2
            trials.append(dict(R_outer_m=R_out, sweep_m=c, blade_share=e['hot_blades'], shield_t=m/1e3, blade_area_lost_m2=lost))
            if e['hot_blades'] <= target:
                cost = m+lost*hot_kg_m2*3            # area lost is bought back at HOT temperature: counted at 3 x the areal mass (ESTIMATE)
                if best is None or cost < best['cost_kg']:
                    best = dict(R_core_m=r_core, R_outer_m=R_out, sweep_m=c, blade_share=e['hot_blades'], shield_t=m/1e3, blade_area_lost_m2=lost,
                                blade_area_lost_share=lost/(3*30.5*172.3), cost_kg=cost)
                break
    return dict(ship_cone=rows, r_core_m=r_core, blade_share_target=target, chosen=best, trials=trials,
                areal_kg_m2=dict(crew_grade=crew_kg_m2, heat_grade=heat_kg_m2))


def radiation_budget(g, exp_, P_fus):
    """What the hardware in sight of the burn must take, against the absorbed-heat budget f_abs (THEORY: straight lines, every hit
    deposits unless stopped by something whose heat leaves the ship another way). The ladder: drawn share -> hot-faced shield and collar
    rims radiating directly at 3,000 K (their own radiator fins, 4 x their disc area) -> remaining gap factor, which FT-12/13 (approved
    working Track F) must close."""
    sp = split(); rad = sp['radiated']*P_fus
    items = {k: exp_[k]*rad for k in ('forward_shield', 'aft_collar', 'hot_blades', 'assemblies')}
    tot = sum(items.values()); budget = Q['f_abs_canon']*P_fus
    rim_area = 4*math.pi*(g['shield_radius_m']**2+g.get('collar_radius_m', 0.0)**2)
    rim_W = rim_area*0.85*SIGMA*3000.0**4
    remaining = max(0.0, tot-rim_W)
    return dict(radiated_TW=rad/1e12, in_sight_share=sum(exp_[k] for k in items), intercept_TW={k: v/1e12 for k, v in items.items()},
                intercept_total_TW=tot/1e12, budget_GW=budget/1e9, rim_radiator_m2=rim_area, rim_radiator_GW=rim_W/1e9,
                gap_factor_drawn=tot/budget, gap_factor_after_rims=remaining/budget,
                note='Phase II drew 7.1 % of fusion power deposited (gap 1,775 x); FT-12/13 (approved working Track F) carry the remainder.')


def sleeve_negative(P_fus, ship):
    """Negative result kept (brief 2A): an enclosing curtain sleeve around the column cannot work. Whatever stops the radiation must carry
    its energy away. At the cruise reaction-mass flow each kilogram would have to leave with ~300 keV per proton, and the ~30 g/cm2 column
    needed to stop 100 keV photons, held as a plasma at that energy, has a pressure no field can hold."""
    sp = split(); rad = 0.98*sp['radiated']*P_fus; budget = 0.9*Q['f_abs_canon']*P_fus
    efold = math.log(rad/budget); column = efold/0.28*10.0          # kg/m2
    mdot = ship['jet_W']*2/ship_ve()**2; e = rad/mdot
    kT = e*1.6726e-27                                                 # J per proton (fully ionised hydrogen ~ e per proton)
    n_layer = column/1.6726e-27/1.0                                   # per m3 for a 1 m thick layer
    p = 2*n_layer*kT
    B = math.sqrt(2*MU0*p)
    return dict(intercept_TW=rad/1e12, column_kg_m2=column, e_folds=efold, cruise_flow_kg_s=mdot, keV_per_proton=e*1.6726e-27/1.602e-16,
                layer_pressure_Pa_1m=p, confining_field_T=B,
                verdict=f"needs ~{B:.0e} T to hold the layer: rejected (no Fiction Delta can supply it without new physics)")


_VE = {}


def ship_ve():
    return _VE['ve']


def concepts(base, ref, ship, fort):
    P_fus = ship['fusion_W']; F_em = 10*G0*ship['departure_t']*1e3
    out = {}
    beta = ship['beta']
    for key, name, idea in (
            ('A', 'Crown Core', 'One Fiji Lattice Core on the axis just aft of the thrust ring, closed aft by a shadow crown (collar) with '
                                'four channel ports; the four full-size Vertex assemblies keep their 24 m pitch and move aft into the collar\'s '
                                'shadow; each takes its channel at the nose, where the target launcher was, and mixes it with reaction mass in the '
                                'former burn chamber'),
            ('B', 'Integrated Barrel', 'A shorter core (Fiji saturation state) forward, four 0.8-scale Vertex-derived assemblies pulled in '
                                       'close aft of it inside one armoured drive barrel; short straight channels from the manifold'),
            ('C', 'Open Lattice Crown', 'The core as an open lantern (lattice vanes, hoop bands and seed rings visible, no sleeve) forward of '
                                        'four full-size assemblies carried aft on canted thrust pylons; distribution arcs as coil trains')):
        T_lat = 1100.0 if key == 'B' else Q['T_lattice_K']
        W, L = field_energy(P_fus, T_lat, beta)
        g = concept_geometry(L, ref, key)
        g['shield_radius_m'] = 6.0; g['collar_radius_m'] = 0.0
        for Rc in (4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 12.0, 14.0, 16.0):   # aft collar sized to put the assemblies in its umbra
            g['collar_radius_m'] = Rc
            if exposure(g, ref, n=60_000)['assemblies'] <= 0.001:
                break
        sd = shield_design(g, ref, base, P_fus)
        ch = sd['chosen'] or sd['trials'][-1]
        g['shield_radius_m'] = ch['R_outer_m']; g['shield_core_radius_m'] = sd['r_core_m']; g['blade_sweep_m'] = ch['sweep_m']
        exp_bare = exposure(g, ref, R_outer=g['shield_radius_m'], chamfer=0.0)
        exp_ = exposure(g, ref, R_outer=g['shield_radius_m'], chamfer=g['blade_sweep_m'])
        cur = radiation_budget(g, exp_, P_fus)
        n_ch = 4; Lc = channel_length(g)
        W_ch = n_ch*Q['channel_B_T']**2/(2*MU0)*math.pi*Q['channel_r_m']**2*Lc
        A = g['assembly']
        W_noz = 4*Q['nozzle_B_T']**2/(2*MU0)*math.pi*(Q['nozzle_r_m']*A['scale'])**2*Q['nozzle_L_m']*A['scale']
        s = Q['s_work_ft14b']
        struct_each = 1.4*F_em/4/1.6e9*A['length_m']*1580*1.25
        coil_each = field_mass(W_noz/4, s)
        mix_each = 22.0e3*A['scale']**2
        collar_each = 3.0e3*A['scale']**2
        services_each = 6.0e3
        asm_each = struct_each+coil_each+mix_each+collar_each+services_each
        shield = ch['shield_t']*1e3
        collar = math.pi*g['collar_radius_m']**2*sd['areal_kg_m2']['heat_grade']
        sleeve = 0.0
        cage = field_mass(W, s)
        dist = field_mass(W_ch, s)+0.6e3*Lc*n_ch
        pylons = (0.0 if key != 'C' else 4*1.4*F_em/4/1.6e9*30.0*1580*1.4)
        barrel = (0.0 if key != 'B' else 2*math.pi*(A['pitch_m']+A['max_radius_m']+1.0)*(g['plasma_x'][1]-A['aft_x'])*25.0)
        items = dict(core_field_system=cage, forward_shield=shield, aft_collar=collar, curtain_sleeve=sleeve, distribution=dist,
                     assemblies=4*asm_each, pylons=pylons, barrel=barrel, service=60e3)
        total = sum(items.values())
        out[key] = dict(
            name=name, idea=idea, lattice_state_K=T_lat,
            field=dict(core_TJ=W/1e12, channels_TJ=W_ch/1e12, nozzles_TJ=W_noz/1e12, B_T=L['B_T'], beta=beta,
                       plasma_length_m=L['plasma_length_m'], plasma_radius_m=L['plasma_radius_m'], plasma_volume_m3=L['plasma_volume_m3']),
            geometry=g, shield=sd, channel_length_m=Lc, exposure_bare=exp_bare, exposure=exp_, radiation=cur,
            masses_t={k: v/1e3 for k, v in items.items()}, drive_total_t=total/1e3, allocation_t=BUDGET_T, over_allocation_t=total/1e3-BUDGET_T,
            assembly_each_t=dict(structure=struct_each/1e3, nozzle_coils=coil_each/1e3, mixing_injector=mix_each/1e3, shadow_collar=collar_each/1e3,
                                 services=services_each/1e3),
            silhouette=dict(outer_radius_m=g['outer_radius_m'], within_r37=g['outer_radius_m'] <= 37.0+1e-6, overall_length_m=g['overall_length_m'],
                            length_change_m=g['overall_length_m']-ref['ship']['overall_hardware_m'], aft_x_prod=g['aft_x']),
            reuse=REUSE[key], maintenance=MAINT[key], advantages=PROS[key], limitations=CONS[key], fiction=FICTION[key])
    return out


REUSE = {
    'A': dict(direct=['L1-L4 magnetic nozzle loops, joints and segments', 'cage hoops and longerons (nozzle reaction structure)',
                      'lithium supply/return and armour panels', 'cryo feeds and coil leads', 'exchange rail, trunnions, handling posts, status lamps',
                      'cluster frame and cross-fire baffle (moved aft with the assemblies)'],
              adapted=['C1/C2 compression coils -> flux-receiver (throat) coils', 'LiH shield and shadow -> core-facing shadow collar',
                       'thrust structure -> FORTRESS nozzle pickup'],
              reinterpreted=['burn chamber -> FD-S1 mixing and exhaust-conditioning chamber', 'target launcher bore -> channel receiver: '
                             'the core plasma enters where the targets did', 'driver optics -> reaction-mass injector head and gating optics'],
              replaced=['per-engine fusion (target, fuel, sabot, pulse pods): fusion happens only in the central core']),
    'B': dict(direct=['L1-L4 nozzle loops (scaled 0.8)', 'lithium armour panels', 'cryo and leads'],
              adapted=['C1/C2 -> throat coils', 'cage hoops -> barrel frames'],
              reinterpreted=['burn chamber -> mixing chamber', 'launcher -> injector'],
              replaced=['per-engine fusion', 'individual cage longerons (the barrel carries them)', 'cross-fire baffle (inside the barrel)']),
    'C': dict(direct=['complete assemblies at full scale', 'L1-L4 loops', 'cage hoops and longerons', 'lithium, cryo, service hardware'],
              adapted=['C1/C2 -> throat coils', 'trunnions -> pylon heads'],
              reinterpreted=['burn chamber -> mixing chamber', 'launcher -> injector'],
              replaced=['per-engine fusion', 'cluster hub and baffle (open lattice instead)'])}
MAINT = {
    'A': 'Each assembly keeps its own exchange rail and trunnions; the core is reached from the drive service bay at the thrust ring through a '
         'removable shield sector; the channels unbolt at the collar ports. Needs a drive-district MRU extension (none today, F3-02).',
    'B': 'One barrel: access through four service doors between the assemblies; whole-assembly exchange needs the barrel opened. Tightest.',
    'C': 'Everything open: lattice vanes and hoop bands replaceable from outside by drones and the MRU; pylons give free access to each '
         'assembly. Best access.'}
PROS = {
    'A': ['the four big assemblies keep their pitch, size and look: the WSI-1.1 stern image stays', 'reuses the most production geometry',
          'the core is visible between ring and crown; the shadow crown is a strong new element'],
    'B': ['shortest channels and least stored field in the distribution', 'the barrel and aft collar keep the assemblies out of the core\'s sight',
          'smallest district'],
    'C': ['most expressive: the Fiji core is visible as a lantern of lattice vanes and cage hoops', 'the assemblies sit in the aft collar\'s '
          'shadow: least hardware in sight of the burn', 'best maintenance access']}
CONS = {
    'A': ['the stern grows aft by the core length (local adjustment, within the brief)', 'the shadow crown is large and in sight of the burn',
          'splayed channels turn the plasma flow ~60 deg outward (a fictional distribution requirement)'],
    'B': ['assemblies smaller, close together and partly hidden: the four-engine image weakens', 'the saturation state removes the Fiji '
          'margin (heat-controlled law at its plateau)', 'tightest maintenance access'],
    'C': ['the ship grows aft (assemblies behind the core)', 'pylons carry the full emergency thrust in bending-free struts only if canted '
          'along the load', 'open core needs the largest forward shield ring']}
FICTION = {
    'A': ['FT-P3-01 splayed magnetic channels (~60 deg, wall loss <= 5e-6 of the jet)', 'FT-P3-03 shadow crown with hot-faced rims'],
    'B': ['FT-P3-01 (straight channels, easiest)', 'operation at the Fiji saturation plateau (no amplification margin)'],
    'C': ['FT-P3-01 long arcs', 'FT-P3-03 (smallest: the standoff does most of the work)', 'open-cage stability without shroud']}


# ---------------------------------------------------------------------------------------------------------------------------------
# 8. Radiation, dose and the blade roots
# ---------------------------------------------------------------------------------------------------------------------------------

def dose(base, ship, ref, conc):
    """RP-DOSE kept: the mission fusion energy is fixed by the propellant (THEORY: same reacted fuel), so the neutron fluence at the rings
    depends on distance and shield, not on acceleration. Compact: the rings stay where WSI-1.1 put them."""
    sp = split(); out = {}
    E_fus = base['propellant_usable_t']*1e3*0.0+ship['mission_fusion_J']
    for key, c in conc.items():
        d = ref['stations_prod']['rings_x'][0]-0.5*sum(c['geometry']['plasma_x'])
        n_tot = E_fus*sp['neutron']/(2.45*MEV)
        fl = n_tot/(4*math.pi*(d*100)**2)
        unshielded = fl*Q['neutron_h_Sv_cm2']
        att = Q['dose_budget_Sv']*0.9/unshielded
        LiH_m = math.log(1/att)/Q['LiH_removal_per_cm']/100
        out[key] = dict(distance_m=d, unshielded_Sv=unshielded, attenuation_needed=att, LiH_m=LiH_m)
    return dict(evidence='THEORY + LITERATURE (ICRP 74 recalled) + ESTIMATE', mission_fusion_J=E_fus, by_concept=out,
                note='The design acceleration does not change the dose: the same propellant releases the same fusion energy at any power.')


# ---------------------------------------------------------------------------------------------------------------------------------
# 9. Burn Stack and crew requirements per mode
# ---------------------------------------------------------------------------------------------------------------------------------

def crew(md):
    h = json.loads((ROOT/'lab/studies/human-acceleration/results/human_g.json').read_text())['headline']
    rows = []
    for name, a, dur, key in (('cruise 0.5 g (days)', 0.5, '7d', 'op_7d'), ('ordinary 1.5 g (days)', 1.5, '7d', 'op_7d'),
                              ('surge 3 g (1 h)', 3.0, '1h', 'op_1h'), ('emergency 10 g (60 s)', 10.0, '60s', 'op_60s')):
        r = dict(regime=name, accel_g=a)
        for post in ('upright:natural', 'couch:natural', 'couch:stack', 'upright:stack'):
            lim = h[post][key]
            r[post] = dict(limit_g=lim, ok=lim is not None and lim >= a)
        rows.append(r)
    return dict(evidence='IMPORTED lab/studies/human-acceleration (headline limits, main c1a7672)', rows=rows,
                requirements=['Cruise to 0.5 g: unmodified crew, ordinary work upright (limit 1.28 g for a week).',
                              'Ordinary 1.5 g for days: crew on couches (natural 1.84 g a week lying) or Burn Stack upright (2.85 g); rings stopped '
                              'and locked, burn stays set.',
                              'Surge 3 g for an hour: natural crew on couches (4.1 g for an hour); upright work needs the Burn Stack (8.1 g).',
                              'Emergency 10 g for 60 s: beyond the natural couch limit (9.6 g for 60 s): the Burn Stack crew on couches (18 g). '
                              'This is a fictional capability, not a medical fact.',
                              'Onset: the ship ramps 0.5 g/s (20 s to 10 g), the structure carries the DLF (FORTRESS-F); the crew is in couches '
                              'before the ramp (emergency procedure: 60 s warning at 1.5 g, couch, lock, ramp).'],
                procedure=['ALERT: Burn Watch, rings to lock (spin-down already part of every burn: the rings are stopped in any burn)',
                           'CREW: couches in the refuge and the rings\' couch bays, restraint, Burnmod readiness check',
                           'FORTRESS: burn stays tensioned, tank compartments isolated, mounts at 10 g limit',
                           'DRIVE: FD-S1 injectors primed (hydrogen manifold pressurised), nozzle field to emergency current',
                           'RAMP: 0.5 g/s to 10 g, hold <= 60 s, ramp down; recovery before the next event'])


# ---------------------------------------------------------------------------------------------------------------------------------
# 10. Technology delta (register proposals; not adopted)
# ---------------------------------------------------------------------------------------------------------------------------------

CLOSE = {}


def proposals(rev, ship, md, conc, base):
    r05 = [r for r in rev['rows'] if abs(r['accel_g']-0.5) < 1e-9][0]
    r15 = [r for r in rev['rows'] if abs(r['accel_g']-1.5) < 1e-9][0]
    em = [r for r in md['rows'] if r['mode'] == 'emergency 10 g' and r['mass_case'] == 'departure'][0]
    A = conc['A']
    return [
        dict(id='FT-P3-01', name='Splayed magnetic distribution', klass='SPECULATIVE future engineering',
             requirement='carry the core plasma from one aft manifold through the collar ports into four assemblies at their pitch (splay up to ~60 deg)',
             principles='guiding-centre transport along curved field; curvature and grad-B drifts; magnetic mirror losses',
             today='laboratory plasma bends (tokamak divertor legs, curved solenoids) at kW-MW and m scale',
             limit='curvature drifts scale with the ion energy (MeV products): losses to the wall grow with the bend',
             required=f"<= {0.1*A['radiation']['budget_GW']*1e9/ship['jet_W']:.1e} of jet power lost to the walls in all four elbows together (a tenth of the "
                      f"absorbed-heat budget) at {A['field']['channels_TJ']*1e3:.0f} GJ stored in the channels; 40 T guide field",
             factor='no contemporary reference at this power (open)', mechanism='a lattice-backed elbow: Fiji lattice segments lining the bend '
             'hold a curvature-matched field (heat-controlled law, D5) so the drifts close on themselves', energy='losses become wall heat (HOT tier)',
             thermal=f"every 1e-3 of the {ship['jet_W']/1e12:.0f} TW jet lost in the elbows is {1e-3*ship['jet_W']/1e9:.0f} GW of wall heat, "
                     f"{1e-3*ship['jet_W']/(A['radiation']['budget_GW']*1e9):.0f} x the whole absorbed-heat budget", structural='elbow coils react the plasma\'s centrifugal force',
             depends=['FT-12', 'FT-14B', 'D5'], failure='a lost elbow takes its assembly out (3 of 4: 75 % thrust, differential trim)',
             model='WORK_FDA3 channel coils', uncertainty='no transport model of a 90 deg MeV-ion bend at PW'),
        dict(id='FT-P3-02', name='Compact drive specific mass', klass='Advanced extrapolation (Track F) on FT-12..15 and FT-P3-04',
             requirement=f"the drive district (core, cage, shield, collar, distribution, four assemblies) at {ship['jet_W']/1e12:.0f} TW of jet power "
                         f"within the dry-mass budget that keeps four 0.016 c burns on the WSI-1.1 farm",
             principles='virial theorem (field structure >= 2.45 W / s_work), rocket equation, energy conservation',
             today='best fusion concepts far below 1 W/kg of jet power',
             limit=f"Concept A as drawn: {A['drive_total_t']:,.0f} t ({ship['jet_W']/(A['drive_total_t']*1e3)/1e9:.2f} GW/kg); Phase II honest accounting 0.37 GW/kg",
             required=CLOSE['text'], factor=CLOSE['factor'],
             mechanism='lighter shield and collar faces (FT-P3-03 rims carry the heat, not mass), the high-beta core (FT-P3-04) and an FT-14B cage '
                       'at its full working stress',
             energy='none new', thermal='none new', structural='FORTRESS-F carries it', depends=['FT-14B', 'FT-P3-04', 'FT-P3-06'],
             failure='a heavier drive lowers the ordinary acceleration in proportion or costs mission delta-v (outbound 0.016 c, slower return)',
             model='mass ledger, fictional_closure()', uncertainty='component masses first-order'),
        dict(id='FT-P3-03', name='Shadow crown radiation-management assembly', klass='Advanced extrapolation + the declared FT-12/13 gap',
             requirement='keep the forward ship and the four assemblies out of the burn\'s sight, and radiate what the shield and collar stop',
             principles='photons and neutrons travel in straight lines and are stopped only by matter (no magnetic deflection); what is stopped '
                        'is heat; the ship cone (Brow r 45 m at ~380 m) sets a floor on the shield\'s solid angle',
             today='LiH/W shadow shields (space reactors), refractory radiators to ~2,000 K',
             limit=f"Concept A puts {A['radiation']['in_sight_share']:.1%} of all lines of sight on hardware: {A['radiation']['intercept_total_TW']:.0f} TW "
                   f"against a {A['radiation']['budget_GW']:.0f} GW budget (gap {A['radiation']['gap_factor_drawn']:.0f} x; Phase II drew 1,775 x)",
             required=f"forward shield (crew-grade core, heat-grade ring), aft collar (shadow crown) and swept HOT blade roots; hot-faced rims radiating "
                      f"at 3,000 K take {A['radiation']['rim_radiator_GW']:.0f} GW; the remaining {A['radiation']['gap_factor_after_rims']:.0f} x is the "
                      "unresolved FT-12/13 requirement", factor=f"{A['radiation']['gap_factor_after_rims']:.0f}",
             mechanism='a shield and a collar whose plasma-facing faces are tungsten-armoured, HOT-cooled and carry FT-13 edge curtains, with '
                       'refractory rim fins that radiate to space; the HOT blades lose their aft root corner (sweep) to the umbra',
             energy='none new', thermal='rims at 3,000 K (beyond today\'s refractory practice)', structural='collar in the thrust path (FORTRESS pickup)',
             depends=['FT-12', 'FT-13', 'FT-15', 'FT-16'], failure='loss of rim cooling: the drive throttles to the HOT budget',
             model='WORK_FDA3 forward shield, shadow crown, swept blade roots',
             uncertainty='RP-RAD (Phase II, kept): the absorbed fraction of a geometric drive is 10^2-10^3 x the canon 4e-5; a gas sleeve cannot '
                         'close it (sleeve_negative)'),
        dict(id='FT-P3-04', name='High-beta Fiji core', klass='Advanced extrapolation (fusion technology)',
             requirement=f"hold the 0.5 g core field inside the 420 t allocation at the approved cage allowable (FT-14B 6 MJ/kg)",
             principles='fusion power density ~ beta^2 B^4 (THEORY); the virial theorem binds the cage to the stored field',
             today='beta ~0.05-0.1 in tokamaks, ~0.5-0.9 in field-reversed configurations at small scale', limit='Phase I/II assumed beta 0.5',
             required=f"beta {ship['beta']:.2f} at 0.5 g (field {r05['field_energy_TJ']:.2f} TJ at beta 0.5)",
             factor=f"{ship['beta']/0.5:.2f} x beta, {(ship['beta']/0.5)**2:.1f} x power density",
             mechanism='the lattice field shapes a high-beta column (FRC-like) inside the vanes; less field is stored for the same fusion power',
             energy='none new', thermal='higher power density: more heat per m2 of tip blanket', structural='a smaller cage',
             depends=['FT-12', 'FT-14B', 'D5'], failure='lower beta: power falls as beta^2 at the same field', model='core field system',
             uncertainty='stability of a PW high-beta column (open)'),
        dict(id='FT-P3-05', name='Mixing efficiency of the surge injector', klass='SPECULATIVE (sub-requirement of FD-S1)',
             requirement=f"10 g for 60 s at {em['ve_km_s']:.0f} km/s and {em['mass_flow_kg_s']:.0f} kg/s with the wall heat inside the injected mass's "
                         'regenerative capacity', principles='momentum and energy conservation in mixing; heat exchange to cryogenic hydrogen',
             today='rocket regenerative cooling at ~1-10 GW per engine', limit='MW-GW in contemporary engines',
             required=f"eta_mix >= {Q['eta_mix_10g']} at 10 g and a wall-deposited share <= {em['wall_fraction_allowed']:.0e} of jet power "
                      f"({em['regen_capacity_GW']:.0f} GW regen)",
             factor='~10 x the largest regen-cooled engines per assembly', mechanism='the old Vertex burn chamber as a magnetically lined mixing '
             'chamber', energy='jet power conserved at eta_mix', thermal='wall heat -> reaction mass', structural=f"{em['force_per_assembly_MN']:.0f} MN per "
             'assembly into its pickup', depends=['FD-S1'], failure='poor mixing loses the thrust gain, never the conservation laws',
             model='mixing chamber', uncertainty='mixing of MeV ions into a dense hydrogen flow'),
        dict(id='FT-P3-06', name='Cruise exhaust-velocity uplift', klass='Advanced extrapolation of a canon value, bounded by physics (owner decision)',
             requirement='keep four burns of 0.016 c on the WSI-1.1 farm while the ship carries FORTRESS and a real drive district',
             principles='rocket equation; the exhaust cannot carry more than the directed share of the fuel\'s reaction energy: '
                        've <= sqrt(2 eta eps) for fully burnt D-He3 without added hydrogen',
             today='canon ve 19.2 Mm/s (64!B9) = 0.81 of that ceiling', limit=f"ceiling {CLOSE['ve_ceiling']:.2f} Mm/s",
             required=f"ve at the ceiling ({CLOSE['ve_ceiling']/19.2012:.2f} x canon) opens a dry budget of {CLOSE['dry_ceiling']:,.0f} t "
                      f"(WSI-1.1 {base['dry_t']:,.0f} t); at canon ve no dry mass may be added",
             factor=f"{CLOSE['ve_ceiling']/19.2012:.2f}", mechanism='near-complete burn-up of the D-He3 charge in cruise and no hydrogen dilution: '
             'the core runs hotter and the assemblies condition a lighter, faster exhaust', energy='jet power per thrust rises with ve (P = F ve / 2): '
             '24 % more power for the same thrust', thermal='the HOT load rises with the power (see fictional_closure: 2,644 K at 0.5 g)',
             structural='none', depends=['canon 64!B9', 'FT-16'], failure='burn-up below the ceiling: the return leg slows (outbound stays 0.016 c)',
             model='mission, fictional_closure', uncertainty='full burn-up at PW in a magnetic column is unproven; canon value: proposal only')]


# ---------------------------------------------------------------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------------------------------------------------------------

def fictional_closure(base, fc_net, ve_ceiling):
    """Design-led reverse question (brief sections 3, 11, 18): keep the WSI-1.1 farm and four 0.016 c burns, and ask what the drive district
    must weigh. For each exhaust velocity (canon, or the FT-P3-06 uplift toward the D-He3 ceiling) the rocket equation fixes the largest dry
    mass; subtracting the unchanged WSI-1.1 ship, the FORTRESS braced core, the HOT upgrade the power needs and the surge system leaves the
    drive-district allowance. Compared with Concept A at the same power it gives the specific-mass improvement the fiction must supply."""
    U = base['propellant_usable_t']; res = base['residual_t']; dv4 = 4*base['dv_per_burn_m_s']; rows = []
    for a_g in (base['accel_departure_g'], 0.25, 0.5):
        for frac_label, ve in (('canon', base['ve_m_s']), ('0.90 ceiling', 0.90*ve_ceiling), ('0.95 ceiling', 0.95*ve_ceiling),
                               ('ceiling', ve_ceiling)):
            R = math.exp(dv4/ve); end = U/(R-1); dry_max = end-res; dep = dry_max+base['propellant_loaded_t']
            F = a_g*G0*dep*1e3; P_jet = F*ve/2; P_fus = P_jet/base['eta']
            T_need = max(Q['hot_T_ft15'], hot_T_needed(Q['f_abs_canon']*P_fus, base))
            hot = hot_upgrade(base, min(T_need, Q['hot_T_ceiling']))
            fixed = base['dry_t']-base['drive_package_t']
            allow = dry_max-fixed-fc_net-hot['added_t']-50.0
            drv = drive_mass_t(P_fus, dep)
            rows.append(dict(a_g=a_g, ve_case=frac_label, ve_Mm_s=ve/1e6, dry_max_t=dry_max, departure_t=dep, thrust_MN=F/1e6, fusion_TW=P_fus/1e12,
                             hot_T_needed_K=T_need, hot_closes=T_need <= Q['hot_T_ceiling'], hot_added_t=hot['added_t'],
                             drive_allowance_t=allow, concept_A_drive_t=drv, specific_mass_factor_needed=(drv/allow if allow > 0 else None),
                             verdict=('no drive fits: the fixed ship, FORTRESS and HOT already exceed the dry budget' if allow <= 0 else
                                      f'drive district must weigh <= {allow:,.0f} t (Concept A today {drv:,.0f} t: x{drv/allow:.1f} lighter)')))
    return dict(evidence='THEORY (rocket equation, T^4 radiation) + PROTOTYPE masses + PROPOSED FT-P3-02/FT-P3-06', rows=rows,
                note='The four-burn 0.016 c mission at the WSI-1.1 farm does not admit any added dry mass at the canon exhaust velocity. '
                     'Only an exhaust-velocity uplift toward the D-He3 ceiling (FT-P3-06) opens a dry-mass budget for FORTRESS and a '
                     'heavier drive; the drive district must then also become lighter than Concept A by the factor shown (FT-P3-02).')


def design_ship(base, fw, a_g, beta):
    """The compact ship at ordinary design acceleration a_g (loaded departure, canon ve): fixed point over departure mass."""
    ve = base['ve_m_s']; m = base['departure_t']
    for _ in range(40):
        fc = fortress_compact(fw, m)
        F = a_g*G0*m*1e3; P_jet = F*ve/2; P_fus = P_jet/base['eta']
        T = max(Q['hot_T_ft15'], hot_T_needed(Q['f_abs_canon']*P_fus, base))
        cm = compact_mass(base, P_fus, fc, min(T, Q['hot_T_ceiling']), m_t=m)
        if abs(cm['departure_t']-m) < 0.05:
            m = cm['departure_t']; break
        m = cm['departure_t']
    fc = fortress_compact(fw, m)
    F = a_g*G0*m*1e3; P_jet = F*ve/2; P_fus = P_jet/base['eta']
    T_need = hot_T_needed(Q['f_abs_canon']*P_fus, base); T = max(Q['hot_T_ft15'], T_need)
    cm = compact_mass(base, P_fus, fc, min(T, Q['hot_T_ceiling']), m_t=m)
    other = base['hot_capacity_W']-base['absorbed_W']-base['hot_reserve_W']
    end = cm['dry_t']+base['residual_t']
    return dict(departure_t=m, dry_t=cm['dry_t'], end_t=end, propellant_loaded_t=base['propellant_loaded_t'], thrust_N=F, jet_W=P_jet, fusion_W=P_fus,
                a_departure_g=a_g, a_end_g=F/(end*1e3)/G0, hot=cm['hot'], hot_T_needed_K=T_need, other_hot_W=other, beta=beta,
                four_burn_v_c=ve*math.log(m/end)/4/C,
                mission_fusion_J=base['propellant_usable_t']*1e3*(base['fusion_W']/base['mass_flow_kg_s']),
                ledger_t=dict(wsi_dry=base['dry_t'], minus_lumped_drive=-base['drive_package_t'], drive_district=cm['drive_t'],
                              fortress_f_net=fc['net_t'], hot_upgrade_ft15=cm['hot']['added_t'], surge_injection_system=50.0,
                              propellant_wsi=base['propellant_loaded_t']), fortress=fc)


def run():
    s, wsi = fda.load()
    base = fda.baseline(s, wsi)
    ref = reference(base, wsi)
    fw = fortress(base)
    _VE['ve'] = base['ve_m_s']
    beta = 0.9                                               # FT-P3-04 working value (proposal): see reverse_sizing beta columns
    # pass 1: allocation -> concepts -> the preferred concept's drive model and blade sweep; pass 2: the ship with that model
    ship = design_ship(base, fw, Q['a_ordinary_g'], beta)
    for _ in range(2):
        conc = concepts(base, ref, ship, ship['fortress'])
        A = conc['A']
        Q['hot_area_factor'] = 1-A['shield']['chosen']['blade_area_lost_share']
        DRV.update(T_lattice_K=A['lattice_state_K'], beta=beta, m_ref_t=ship['departure_t'], assembly_t=A['assembly_each_t']['structure']*4,
                   fixed_t=A['drive_total_t']-A['masses_t']['core_field_system']-A['assembly_each_t']['structure']*4)
        ship = design_ship(base, fw, Q['a_ordinary_g'], beta)
    conc = concepts(base, ref, ship, ship['fortress'])
    fc = ship['fortress']; fc_mat2 = fortress_compact(fw, ship['departure_t'], mat2=True)
    ship['mat2_option'] = dict(fortress_net_t=fc_mat2['net_t'], psa_wsi12m_departure_change_t=15036.5-16209.7,
                               note='WSI-1.2m it0 (WSI thread, f6bc71f): 15,036.5 t vs 16,209.7 t on the same loop; not converged')
    scan = []
    for a in (base['accel_departure_g'], 0.25, 0.35, 0.5):
        sh = design_ship(base, fw, a, beta)
        scan.append(dict(a_g=a, departure_t=sh['departure_t'], dry_t=sh['dry_t'], thrust_MN=sh['thrust_N']/1e6, fusion_TW=sh['fusion_W']/1e12,
                         a_end_g=sh['a_end_g'], hot_T_needed_K=sh['hot_T_needed_K'], ledger_t=sh['ledger_t'], four_burn_v_c=sh['four_burn_v_c'],
                         return_c_with_0016_out=max(0.0, (base['ve_m_s']*math.log(sh['departure_t']/sh['end_t'])-2*0.016*C)/2/C)))
    rev = reverse_sizing(base, fc)
    md = modes(base, ship)
    mi = mission(base, ship, md)
    ds = dose(base, ship, ref, conc)
    cr = crew(md)
    fcl = fictional_closure(base, fc['net_t'], mi['ve_ceiling_Mm_s']*1e6)
    r = [x for x in fcl['rows'] if abs(x['a_g']-0.5) < 1e-9 and x['ve_case'] == 'ceiling'][0]
    r25 = [x for x in fcl['rows'] if abs(x['a_g']-0.25) < 1e-9 and x['ve_case'] == 'ceiling'][0]
    CLOSE.update(text=f"at the D-He3 exhaust ceiling (FT-P3-06): 0.5 g needs the district <= {r['drive_allowance_t']:,.0f} t "
                      f"(x{r['specific_mass_factor_needed']:.1f} lighter than Concept A), 0.25 g <= {r25['drive_allowance_t']:,.0f} t "
                      f"(x{r25['specific_mass_factor_needed']:.1f}); at the canon exhaust velocity no drive fits",
                 factor=f"{r['specific_mass_factor_needed']:.1f}", ve_ceiling=r['ve_Mm_s'], dry_ceiling=r['dry_max_t'])
    pr = proposals(rev, ship, md, conc, base)
    sn = sleeve_negative(ship['fusion_W'], ship)
    ph2 = json.loads((TASK/'phase2/results/fda2.json').read_text())['reference']['ship']
    ship.pop('fortress')
    out = dict(study='FDA Phase III', version=1, brief='owner 2026-12-05 10:10Z', philosophy='Design-led Hard Science Fiction',
               params=Q, reference=ref, fortress=dict(source=fw, compact=fc, compact_mat2=fc_mat2), ship=ship, design_scan=scan,
               reverse_sizing=rev, modes=md, mission=mi, concepts=conc, dose=ds, crew=cr, proposals=pr, fictional_closure=fcl, sleeve_negative=sn, drive_model=dict(DRV),
               phase2_research_configuration=dict(departure_t=ph2['departure_t'], thrust_MN=ph2['thrust_MN'], fusion_TW=ph2['fusion_TW'],
                                                  length_m=764.0, status='research configuration, not selected for artistic development (owner 2026-12-05)'))
    out['inputs_hash'] = hashlib.sha256(b''.join((ROOT/p).read_bytes() for p in ('data/wayfarer_3d.toml', 'data/architecture/wsi_1_0.json',
                                                                                 'lab/studies/fortress-wsi/results/fortress_wsi.json'))
                                        + Path(__file__).read_bytes()+(TASK/'phase2/fda2.py').read_bytes()).hexdigest()[:16]
    OUT.mkdir(exist_ok=True)
    (OUT/'fda3.json').write_text(json.dumps(out, indent=1, default=float)+'\n')
    return out


if __name__ == '__main__':
    o = run()
    s = o['ship']
    print(f"compact ship: dep {s['departure_t']:,.0f} t dry {s['dry_t']:,.0f} t  F {s['thrust_N']/1e6:.1f} MN  jet {s['jet_W']/1e12:.0f} TW  "
          f"fus {s['fusion_W']/1e12:.0f} TW  a {s['a_departure_g']:.2f}->{s['a_end_g']:.2f} g  HOT T need {s['hot_T_needed_K']:.0f} K")
    print(' ledger', {k: round(v, 1) for k, v in s['ledger_t'].items()}, 'v4', round(s['four_burn_v_c'], 4), 'area', round(Q['hot_area_factor'], 3))
    for r in o['design_scan']:
        print('  scan', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k != 'ledger_t'})
    print(' fortress', o['fortress']['compact']['reconciliation'], '| MAT2', round(o['fortress']['compact_mat2']['net_t']))
    for r in o['reverse_sizing']['rows']:
        print(f"  {r['accel_g']:5.2f} g dep {r['departure_t']:8,.0f} F {r['thrust_MN']:7.1f} MN fus {r['fusion_TW']:7.0f} TW  sp {r['specific_jet_power_needed_GW_kg']:5.2f} GW/kg "
              f"x{r['factor_vs_phase2_accounting']:.1f}  W {r['field_energy_TJ']:6.2f} TJ cage {r['cage_working_needed_MJ_kg']:5.1f} MJ/kg  "
              f"T {r['hot_T_needed_at_canon_K']:5.0f} K  fabs2400 {r['f_abs_allowed_2400K']:.1e}  burn1 {r['burn1_days']:.1f} d  {r['verdict']}")
    for r in o['modes']['rows']:
        print(f"  {r['mode']:16s} {r['mass_case']:15s} a {r['accel_g']:5.2f} F {r['thrust_MN']:7.1f} ve {r['ve_km_s']:7.0f} mdot {r['mass_flow_kg_s']:8.1f} "
              f"prop {r['propellant_t'] or 0:7.0f} t  dv {r['dv_km_s'] or 0:6.1f} wallok {r['wall_fraction_allowed']:.1e} regen {r['regen_capacity_GW']:6.1f} "
              f"F/asm {r['force_per_assembly_MN']:6.1f} Bt {r['throat_B_T_r1p5m']:.1f}")
    print(' overdrive', {k: (round(v, 2) if isinstance(v, float) else v) for k, v in o['modes']['overdrive'].items() if k != 'note'})
    for c in o['mission']['cases']:
        print('  mission', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in c.items()})
    for k, c in o['concepts'].items():
        g = c['geometry']
        print(f"  {k} {c['name']:20s} drive {c['drive_total_t']:7.0f} t (alloc {c['allocation_t']:.0f}) {({kk: round(v) for kk, v in c['masses_t'].items()})}")
        print(f"     shield core r {g['shield_core_radius_m']:.1f} outer r {g['shield_radius_m']:.1f} sweep {g['blade_sweep_m']:.0f} m collar r {g['collar_radius_m']:.1f} "
              f"ch {c['channel_length_m']:.1f} m outer r {c['silhouette']['outer_radius_m']:.1f} len {c['silhouette']['overall_length_m']:.1f} beta {g['beta']:.2f} B {g['B_T']:.0f} "
              f"Lp {c['field']['plasma_length_m']:.1f} a {c['field']['plasma_radius_m']:.2f} W {c['field']['core_TJ']:.2f}")
        print('     bare', {kk: round(v, 5) for kk, v in c['exposure_bare'].items()})
        print('     swept', {kk: round(v, 5) for kk, v in c['exposure'].items()})
        print('     radiation', {kk: (round(v, 3) if isinstance(v, float) else v) for kk, v in c['radiation'].items() if kk not in ('note',)})
    print(' sleeve', o['sleeve_negative'])
    print(' dose', {k: (round(v['LiH_m'], 2), round(v['distance_m'])) for k, v in o['dose']['by_concept'].items()})
