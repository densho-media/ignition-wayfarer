"""FDA Phase II: Fiji Lattice Core engineering and the coupled F3 ship (owner brief 2026-12-05 08:21Z). Track F development, Track R kept.

One model for the selected design point (0.5 g sustained at loaded departure, candidate F3, canon topology 1 core -> manifold -> 4 channels
-> 4 nozzles). It replaces the Phase I lumped drive (alpha / virial x factors) with a component-owned drive: a parametric core layout, a
ray-cast radiation exposure of that layout with species-dependent deposition, an energy and mass-flow ledger, a field-cage build-up, an
FT-15 HOT system, startup/shutdown, a load-path structure, T-A tanks, and one coupled convergence. Phase I (../fda.py, results/fda.json) is
kept as the historical record; section A of the output lists every Phase I value this model corrects.

    python3 lab/studies/fiji-drive-architecture/phase2/fda2.py     # writes phase2/results/fda2.json and phase2/results/layout.json

Nothing here changes data/, src/ or the production WSI-1.1 ship. numpy is used for the ray cast only.

Evidence classes: CANON, WSI (released ledger/data), DERIVED, THEORY, LITERATURE (recalled values, not re-read here), IMPORTED (an
earlier Wayfarer study), PROTOTYPE (a choice made here), FICTION (a Track F register assumption: FT-xx).
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE.parent))
import fda  # noqa: E402  Phase I model: baseline, plasma physics, Fiji law, burns and missions

OUT = HERE/'results'
G0, C, DAY, AU = fda.G0, fda.C, fda.DAY, fda.AU
SIGMA, MU0, MEV, KEV_J = fda.SIGMA, fda.MU0, fda.MEV, fda.KEV_J
A_DESIGN_G = 0.5                     # FDA-D1 (owner 2026-12-05): sustained departure acceleration at loaded departure mass
X_THRUST_RING = -135.25              # WSI structural_topology.stations.thrust_ring_x (kept: the ship's interface does not move)

# ---------------------------------------------------------------------------------------------------------------------------------
# Parameters. Every value is PROTOTYPE unless its comment names another class.
# ---------------------------------------------------------------------------------------------------------------------------------
P = dict(
    # burn regime and energy ledger
    Ti_keV=150.0, Te_keV=80.0,             # PROTOTYPE hot-ion regime needed for eta 0.8 (proposed FT-16); 1:1 D:He-3 by number (CANON mass share)
    synch_share=0.01,                      # CANON-equivalent assumption (Phase I); see research problem RP-SYN
    eta_canon=0.80,                        # CANON 05!B9 directed efficiency (jet / fusion)
    # core geometry (Track F representation)
    plasma_radius_m=None,                  # None: the radius that stores the least field (aspect >= 2); length from the canon volume law
    beta=0.5,                              # PROTOTYPE plasma beta (Phase I value)
    curtain_gap_m=0.45,                    # plasma edge to the vane tips: the curtain layer
    vanes=24,                              # radial lattice blades (FT-12 open lattice)
    vane_depth_m=1.10,                     # radial depth: tip blanket 0.35 + isolation 0.10 + Fiji lattice 0.55 + root 0.10
    vane_tip_m=0.35, vane_lattice_m=0.55,
    vane_thickness_m=0.16,                 # lattice body thickness (tangential)
    vane_tip_thickness_m=0.20,             # W-clad tip blanket, HOT-cooled at 2,500 K
    band_pitch_m=3.0, band_width_m=0.30,   # cage hoop bands: axial pitch and width (open cage)
    band_radial_m=0.35,
    seed_gap_m=0.55,                       # cage outer face to seed-coil centreline (cryostat + shielding)
    end_plug_length_m=2.0,                 # forward mirror plug; the aft end opens into the manifold
    manifold_length_m=7.0, channel_length_m=16.0, nozzle_length_m=10.0,
    channel_splay_deg=13.0,                # each channel leaves the axis at this angle
    nozzle_coil_radius_m=2.6, nozzle_coils=3, channel_coils=4,
    plume_half_angle_deg=15.0,             # WSI keep-out K-PLUME
    shield_gap_m=2.5,                      # plasma forward end to shield aft face
    shield_to_ring_m=9.0,                  # shield forward face to the thrust ring: the drive service bay (startup, dump, gating optics)
    longerons=4, longeron_azimuths_deg=(45.0, 135.0, 225.0, 315.0),   # behind the vanes at those azimuths (vane-shadowed)
    # materials (LITERATURE recalled, Science Baseline; Track F values marked)
    rho_W=19300.0, rho_CC=1800.0, rho_LiH=780.0, rho_B4C=2520.0, rho_lattice=7800.0, rho_cnt=1550.0,
    # field cage FT-14 build-up (FICTION FT-14B working allowable 6 MJ/kg, owner 2026-12-05 08:52Z)
    fibre_specific_strength_J_kg=24.0e6,   # FICTION constituent: macroscopic CNT fibre. 12 MJ/kg gives FT-14's approved 3 MJ/kg working;
                                           # 24 MJ/kg (6 MJ/kg working) is the stronger cage FT-14B, adopted by the owner card 2026-12-05 08:52Z
    ft14_approved_fibre_J_kg=24.0e6,
    fibre_volume_fraction=0.60, matrix_knockdown=0.625,   # composite ultimate = fibre x Vf x knockdown -> 9 MJ/kg
    working_factor=1.5,                    # ultimate / working -> 6.0 MJ/kg at 24 MJ/kg fibre (FT-14B)
    member_efficiency=0.60,                # virial floor / real tension+compression structure (hoops, axial ties, end plates)
    joint_allowance=0.15, alignment_allowance=0.03, maintenance_allowance=0.04,
    isolation_kg_m2=40.0,                  # radiation-shield stack between the 1,000 K lattice and the cage (refractory foils + C/C)
    cage_cooling_kg_per_MW=0.5,            # cage thermal loop on WARM (heat leaking through the isolation)
    seed_coil_kg_per_MJ=0.35,              # REBCO seed coils incl. cryostat (5 T stores little; set by force, not energy)
    seed_cryo_kg_per_W20K=3.0,             # 20 K cryocooler stations per watt lifted (incl. power conditioning and their WARM share)
    cryo_budget_W=10e3,                    # Track F heat budget of the 20 K seed coils
    lattice_to_virial=0.20,                # Fiji lattice body share of the virial floor (FT-14 adopted 0.3 = lattice 0.2 + cryostats 0.1)
    cryostat_to_virial=0.10,
    # radiation / shielding
    shield_neutron_attenuation=1e-14,      # PROTOTYPE design attenuation of the forward shadow shield, set by the crew dose (RP-DOSE, crew_dose());
                                           # the habitat rings sit aft of the propellant farm, so the shield is their only neutron shadow
    LiH_removal_per_cm=0.10,               # LITERATURE removal cross-section ~0.1 /cm (2.45 MeV, LiH)
    shield_W_cm=6.0,                       # gamma/X-ray layer
    shield_hot_face_kg_m2=150.0,           # HOT-cooled C/C-W hot face
    # nozzle, manifold and channels (IMPORTED Phase I scaling: 150 t at 261 TW, sqrt power), split by assembly
    nozzle_ref_t=150.0, nozzle_ref_W=261.27e12,
    # thermal tiers
    hot_r_outer_m=87.0,   # PROTOTYPE: three HOT blades widened from r 37 to r 87 m (quick coupled trade: r 60 -> 62.0 kt, 75 -> 57.9, 87 -> 56.4,
                          # 100 -> 55.7 kt departure): the extra length a narrow HOT forces costs casing, thrust path and stability mass
    hot_T_K=2400.0, tip_T_K=2500.0, lattice_T_K=1000.0, cage_T_K=400.0, seed_T_K=20.0,
    lattice_budget_W=0.10e9,               # what the lattice loop may take (regenerative H2 + an 896 K section): see thermal tiers
    # structure (Fortress materials; PSA rules)
    ultimate_factor=1.4, stability_factor=1.95,
    # startup / standby
    lattice_cp_J_kgK=500.0, standby_T_K=620.0, bootstrap_fusion_W=10e12,
    L2_electric_W=10.5e6, L1_electric_W=100e6,
    # mission
    cruise_caps_g=(0.25, 0.5, 1.0, 1.36),
    inner_ring_vessels=0, inner_ring_R_m=13.5,   # T-A kept as WSI-1.1 (9 outer a 6.45 m at R 27.75, 4 inner a 5.45 m at R 13.5) and stretched;
                                                 # extra vessels would have to clear the WSI keepout gaps (not checked): option only
    casing_t_per_m=2.25,                   # PROTOTYPE casing, frames and utility runs per metre of added ship length (0.6 x WSI structure per m)
)


# ---------------------------------------------------------------------------------------------------------------------------------
# A. Phase I reconciliation
# ---------------------------------------------------------------------------------------------------------------------------------

def reconcile(base, p1, ph):
    """FDA-II-A: every Phase I quantity the brief asks to audit, with the finding and the Phase II treatment."""
    d = [x for x in p1['preferred_detail'] if x['id'] == 'F3' and abs(x['a0_g']-0.5) < 1e-9][0]['ship']
    q = fda.load()[0]['physics']['operating_point']
    eps = q['dhe3_specific_energy_J_kg']; ve = base['ve_m_s']; eta = base['eta']
    usable = d['propellant_usable_t']; loaded = usable*(1+base['residual_per_usable'])
    E_fus = usable*1e3*ve**2/2/eta
    share = dict(he3=q['he3_mass_share']*ph['reacted_mass_share_of_exhaust'], d=(1-q['he3_mass_share'])*ph['reacted_mass_share_of_exhaust'],
                 h=1-ph['reacted_mass_share_of_exhaust'])
    other_hot = base['hot_capacity_W']-base['absorbed_W']-base['hot_reserve_W']
    rows = [
        dict(item='Sizing versus operation', phase1='a0 = 0.5 g at loaded departure; thrust constant over all four burns, so 1.36 g at the end',
             finding='correct as a sizing rule; it is one operating profile, not "0.5 g operation"',
             phase2='drive sized at 0.5 g departure; constant-thrust and acceleration-limited (0.25/0.5/1.0 g caps) profiles both flown (section O)'),
        dict(item='Usable and loaded propellant', phase1=f'{usable:,.0f} t usable reported as "propellant"',
             finding=f'loaded = usable + 2.0 % residual = {loaded:,.0f} t; departure mass already included it',
             phase2='both reported; tankage on loaded, the rocket equation on usable'),
        dict(item='Mission energy', phase1='"the total fusion energy of a mission does not depend on acceleration" (2.4e21 J, 4,040 t He-3)',
             finding=f'true per kilogram of ship only. At fixed ve and delta-v the mass ratio is fixed, so propellant and energy scale with the '
                     f'coupled ship: F3 at 0.5 g needs {E_fus:.2e} J and {usable*share["he3"]:,.0f} t of He-3 reacted (+{usable/base["propellant_usable_t"]*100-100:.0f} %)',
             phase2='absolute energy and species inventory recomputed at every convergence step; Phase I summary item 1 corrected'),
        dict(item='Directed efficiency 0.8', phase1='kept at 0.8 with the 100 keV 1:1 split (79.5 % charged)',
             finding='inconsistent: jet power cannot exceed the charged share times the nozzle efficiency; 0.8 > 0.795 x eta_nozzle for any eta_nozzle <= 1',
             phase2='energy ledger with the hot-ion regime (Ti 150 / Te 80 keV, 86.5 % charged) and nozzle efficiency 0.925 (proposed FT-16); curtain energy credited only through the nozzle'),
        dict(item='Species inventory', phase1='one tankage fraction per loaded tonne',
             finding=f'species shares of usable propellant are fixed by ve: He-3 {share["he3"]:.3f}, D {share["d"]:.3f}, H {share["h"]:.3f} by mass; He-3 at 3 K (58.7 kg/m3) is half the volume',
             phase2='T-A vessels sized per species (section N)'),
        dict(item='Absorbed fusion heat', phase1=f'{d["absorbed_GW"]:.1f} GW = 4e-5 of fusion, one sink',
             finding='the heat lands at three temperatures (2,500 K tip blankets and armour, the 1,000 K lattice, the 20 K seed coils); only the first can go to HOT',
             phase2='three thermal tiers with their own budgets (section F); the 4e-5 stays the Track F target, the drawn geometry is reported beside it'),
        dict(item='Other HOT loads', phase1=f'{base["other_hot_load_W"]/1e9:.2f} GW = HOT capacity - drive heat (it included the 1.83 GW reserve and the S0 credit)',
             finding=f'committed non-drive HOT loads are {other_hot/1e9:.2f} GW (capacity - drive - reserve); the reserve is a margin, S0 a conditional capacity',
             phase2='HOT sized for drive + committed loads + a 10 % reserve on its own area, with S0 excluded and reported separately (section G)'),
        dict(item='Startup and shutdown energy', phase1='about 1.0 TJ field energy (150 T, 261 TW, extent 2)',
             finding='not resized: the F3 core at 0.5 g holds several TJ, at 132 T (1,000 K) more than at 150 T',
             phase2='resized from the drawn field region at both field states (sections B, H)'),
        dict(item='Drive and radiator mass ownership', phase1='drive = virial x (1 + lattice share) + shield + nozzles; HOT mass = k x heat x (1800/2400)^4 for every HOT row',
             finding='the virial floor is not a cage; only radiating area scales as 1/T^4, transport and pumps scale with heat and length',
             phase2='component-owned drive (section C), FT-14 cage build-up (section E), HOT split into area, transport and machinery terms (section G)'),
        dict(item='Structural mass', phase1='marginal 1.72 or 0.235 t per MN above 21.8 MN',
             finding='imported marginal rates, not a load path',
             phase2='thrust-path sizing from the four pickups to the T-A farm for the existing rails, the Fortress keel and MAT2 (section K)'),
        dict(item='S0 radiator credit', phase1='inside the HOT capacity (1.61 GW)', finding='conditional on WSI-P21b; not verified',
             phase2='excluded from the HOT budget; P21b recomputed at the F3 point and S0 reported as conditional (section G)'),
    ]
    return dict(evidence='DERIVED (audit of results/fda.json)', phase1_point=d, rows=rows,
                corrected=dict(propellant_loaded_t=loaded, mission_fusion_energy_J=E_fus, he3_reacted_t=usable*share['he3'],
                               species_share_of_usable=share, committed_other_hot_W=other_hot))


# ---------------------------------------------------------------------------------------------------------------------------------
# B. Fiji field states
# ---------------------------------------------------------------------------------------------------------------------------------

def B_of_T(T):
    return 5.0*fda.A_B(T)


def dlnB_dT(T, h=0.01):
    return (math.log(B_of_T(T+h))-math.log(B_of_T(T-h)))/(2*h)


def plasma_volume(P_fus, B):
    """CANON proxy (Fiji 04, WORKING): 34.9 m3 per 160 TW at 150 T, power density ~ B^4. Order of magnitude only (ROOT-04)."""
    return 34.9*(P_fus/160e12)*(150.0/B)**4


# ---------------------------------------------------------------------------------------------------------------------------------
# C. Core layout: one parametric description that the ray cast, the masses and the Blender generator all read
# ---------------------------------------------------------------------------------------------------------------------------------

def layout(P_fus, T_lat=1000.0, p=P):
    B = B_of_T(T_lat); V = plasma_volume(P_fus, B)
    g = p['curtain_gap_m']+p['vane_tip_m']+0.10
    if p.get('plasma_radius_m'):
        a = p['plasma_radius_m']
    else:   # the radius that stores the least field for this plasma volume (gap and forward fringe fixed), aspect L >= 2a
        cands = [x/20 for x in range(20, 400)]
        a = min((x for x in cands if V/(math.pi*x*x) >= 2*x),
                key=lambda x: V*(1-p['beta'])+math.pi*((x+g)**2-x*x)*V/(math.pi*x*x)+math.pi*(x+g)**3, default=cands[0])
    Lp = V/(math.pi*a*a)
    r_tip = a+p['curtain_gap_m']; r_lat0 = r_tip+p['vane_tip_m']+0.10; r_lat1 = r_lat0+p['vane_lattice_m']; r_root = r_lat1+0.10
    r_band0 = r_root; r_band1 = r_band0+p['band_radial_m']; r_seed = r_band1+p['seed_gap_m']
    # axial stations (ship frame, x forward). The shield sits aft of the drive service bay, the plasma aft of the shield.
    x_shield_f = X_THRUST_RING-p['shield_to_ring_m']
    shield_t = math.log(1/p['shield_neutron_attenuation'])/p['LiH_removal_per_cm']/100+p['shield_W_cm']/100+0.15
    x_shield_a = x_shield_f-shield_t
    x_plug_f = x_shield_a-p['shield_gap_m']+p['end_plug_length_m']      # the plug overlaps the shield gap
    x_pf = x_shield_a-p['shield_gap_m']; x_pa = x_pf-Lp
    x_man_a = x_pa-p['manifold_length_m']
    sp = math.radians(p['channel_splay_deg'])
    r_ch_end = 1.6+p['channel_length_m']*math.sin(sp)
    x_ch_a = x_man_a-p['channel_length_m']*math.cos(sp)
    x_noz_a = x_ch_a-p['nozzle_length_m']
    bands = []
    n_b = max(2, int(Lp//p['band_pitch_m'])+1)
    for i in range(n_b):
        xc = x_pf-(i+0.5)*Lp/n_b
        bands.append(xc)
    az_v = [i*360.0/p['vanes'] for i in range(p['vanes'])]
    noz_az = [45.0, 135.0, 225.0, 315.0]
    # field region: inside the plasma the field is reduced by the plasma pressure (B_in^2 = B^2 (1 - beta), THEORY); the vacuum gap to the
    # lattice bore and a forward end fringe of one bore radius hold the full field. The aft flux continues into the manifold (its own energy).
    beta = p['beta']
    field_volume = V*(1-beta)+math.pi*(r_lat0**2-a*a)*Lp+math.pi*r_lat0**3
    return dict(
        evidence='PROTOTYPE Track F representation (FT-12/13/14 geometry); canon topology LOCKED',
        T_lattice_K=T_lat, B_T=B, plasma_volume_m3=V, plasma_radius_m=a, plasma_length_m=Lp, plasma_x=[x_pa, x_pf],
        field_volume_m3=field_volume, field_extent_actual=field_volume/V,
        radii=dict(tip=r_tip, lattice=[r_lat0, r_lat1], root=r_root, band=[r_band0, r_band1], seed=r_seed),
        vanes=dict(n=p['vanes'], az_deg=az_v, x=[x_pa-0.5, x_pf+0.5]),
        bands=dict(x=bands, width=p['band_width_m']),
        plug=dict(x=[x_pf, x_plug_f], r=[a*0.55, r_root]),
        shield=dict(x=[x_shield_a, x_shield_f], thickness_m=shield_t),
        service_bay=dict(x=[x_shield_f, X_THRUST_RING]),
        manifold=dict(x=[x_man_a, x_pa], r=[1.6, r_root]),
        channels=dict(az_deg=noz_az, splay_deg=p['channel_splay_deg'], x=[x_ch_a, x_man_a], r_end=r_ch_end, coil_r=1.9,
                      coils=p['channel_coils']),
        nozzles=dict(az_deg=noz_az, x=[x_noz_a, x_ch_a], r_axis=r_ch_end, coil_r=p['nozzle_coil_radius_m'], coils=p['nozzle_coils'],
                     plume_half_angle_deg=p['plume_half_angle_deg']),
        longerons=dict(az_deg=list(p['longeron_azimuths_deg']), r=r_seed+0.9, x=[x_ch_a, X_THRUST_RING]),
        drive_length_m=X_THRUST_RING-x_noz_a)


# ---------------------------------------------------------------------------------------------------------------------------------
# D. Radiation: ray cast of the drawn layout and species-dependent deposition
# ---------------------------------------------------------------------------------------------------------------------------------

# NIST XCOM / mass energy-absorption, rounded (LITERATURE, recalled; cm2/g): (keV, mu/rho, mu_en/rho)
XCOM = {
    'C':  [(10, 2.37, 2.08), (20, 0.442, 0.224), (30, 0.256, 0.066), (50, 0.187, 0.024), (80, 0.161, 0.0204), (100, 0.151, 0.0215),
           (150, 0.135, 0.0245), (200, 0.123, 0.0266), (300, 0.107, 0.0287), (500, 0.087, 0.0297)],
    'Fe': [(10, 171, 137), (20, 25.7, 22.0), (30, 8.18, 7.25), (50, 1.96, 1.64), (80, 0.595, 0.410), (100, 0.372, 0.218),
           (150, 0.196, 0.080), (200, 0.146, 0.048), (300, 0.110, 0.034), (500, 0.084, 0.028)],
    'W':  [(10, 96, 91), (20, 65.7, 60.0), (30, 22.7, 20.6), (50, 5.95, 5.25), (80, 7.81, 4.21), (100, 4.44, 1.97),
           (150, 1.58, 0.93), (200, 0.79, 0.44), (300, 0.32, 0.19), (500, 0.14, 0.08)],
    'LiH': [(10, 0.42, 0.11), (20, 0.24, 0.016), (30, 0.21, 0.020), (50, 0.19, 0.022), (80, 0.17, 0.025), (100, 0.165, 0.028),
            (150, 0.145, 0.031), (200, 0.133, 0.033), (300, 0.115, 0.034), (500, 0.093, 0.034)],
}
BANDS_KEV = [(1, 10), (10, 20), (20, 40), (40, 80), (80, 160), (160, 320), (320, 1000)]
NEUTRON = dict(C=(0.153, 0.25), Fe=(0.255, 0.30), W=(0.32, 0.30), LiH=(0.10, 0.60))   # LITERATURE recalled: removal-ish Sigma /cm, energy kept


def mu_at(mat, E):
    t = XCOM[mat]
    if E <= t[0][0]:
        return t[0][1], t[0][2]
    for (e0, m0, n0), (e1, m1, n1) in zip(t, t[1:]):
        if E <= e1:
            f = math.log(E/e0)/math.log(e1/e0)
            return math.exp(math.log(m0)+f*(math.log(m1)-math.log(m0))), math.exp(math.log(n0)+f*(math.log(n1)-math.log(n0)))
    return t[-1][1], t[-1][2]


def brems_bands(Te):
    """Share of bremsstrahlung power in each band for dP/dE ~ exp(-E/Te) (Gaunt factor 1, THEORY)."""
    out = []
    for e0, e1 in BANDS_KEV:
        out.append(math.exp(-e0/Te)-math.exp(-e1/Te))
    s = sum(out); return [x/s for x in out]


def layer_response(mat, thick_cm, rho_g_cc, Te):
    """Deposited and transmitted shares of the bremsstrahlung power, of neutrons and of synchrotron for one member layer (ESTIMATE:
    energy absorption with half of the scattered energy re-absorbed in thick members)."""
    dep = []; tr = []
    for (e0, e1), w in zip(BANDS_KEV, brems_bands(Te)):
        E = math.sqrt(e0*e1); mu, men = mu_at(mat, E); tau = mu*rho_g_cc*thick_cm
        T = math.exp(-tau); inter = 1-T
        f = men/mu+(1-men/mu)*0.5*(1-math.exp(-tau))
        dep.append(inter*min(1.0, f)); tr.append(T)
    Sig, keep = NEUTRON[mat]; Tn = math.exp(-Sig*thick_cm*rho_g_cc/{'C': 1.8, 'Fe': 7.87, 'W': 19.3, 'LiH': 0.78}[mat])
    return dict(brems_dep=dep, brems_tr=tr, n_dep=(1-Tn)*keep, n_tr=Tn, syn_dep={'C': 0.2, 'Fe': 0.05, 'W': 0.02, 'LiH': 0.3}[mat], syn_tr=0.0)


def stack(layers, Te):
    """Several layers in series along a ray: total deposited share per channel and the transmitted remainder."""
    w = brems_bands(Te); e = list(w); dep_b = 0.0; n = 1.0; dep_n = 0.0
    for mat, t_cm, rho in layers:
        r = layer_response(mat, t_cm, rho, Te)
        for i in range(len(e)):
            dep_b += e[i]*r['brems_dep'][i]; e[i] *= r['brems_tr'][i]
        dep_n += n*r['n_dep']; n *= r['n_tr']
    r0 = layer_response(layers[0][0], layers[0][1], layers[0][2], Te)
    return dict(brems_dep=dep_b, brems_tr=sum(e), n_dep=dep_n, n_tr=n, syn_dep=r0['syn_dep'])


def components(L, p=P):
    """Ray-cast primitives of the drive and the ship (ship frame). Each has the layer stack a ray meets when it hits it."""
    R = L['radii']; comps = []
    tipstack = [('W', 1.0, 19.3), ('LiH', 25.0, 0.78), ('W', 2.0, 19.3)]          # tip blanket: W armour, LiH moderator, W back plate
    latstack = [('W', 0.5, 19.3), ('Fe', 15.0, 7.8)]                              # vane face cladding + Fiji lattice body (Fe-like proxy)
    cagestack = [('W', 0.5, 19.3), ('C', 35.0, 1.55)]                             # band armour + CNT composite hoop
    noz = [('W', 1.0, 19.3), ('Fe', 20.0, 7.8)]
    shieldstack = [('W', 1.0, 19.3), ('LiH', 92.0, 0.78), ('W', p['shield_W_cm'], 19.3)]
    for az in L['vanes']['az_deg']:
        comps.append(dict(id=f'VANE-TIP-{az:03.0f}', group='lattice tip blankets', kind='vane', az=az, r=[R['tip'], R['lattice'][0]],
                          x=L['vanes']['x'], t=p['vane_tip_thickness_m'], layers=tipstack, tier='HOT'))
        comps.append(dict(id=f'VANE-LAT-{az:03.0f}', group='Fiji lattice bodies', kind='vane', az=az, r=[R['lattice'][0], R['root']],
                          x=L['vanes']['x'], t=p['vane_thickness_m'], layers=latstack, tier='LATTICE'))
    for i, xc in enumerate(L['bands']['x']):
        w = L['bands']['width']
        comps.append(dict(id=f'BAND-{i:02d}', group='field-cage hoop bands', kind='cyl', r=R['band'][0], x=[xc-w/2, xc+w/2],
                          layers=cagestack, tier='HOT'))
        comps.append(dict(id=f'SEED-{i:02d}', group='seed coils', kind='cyl', r=R['seed']-0.15, x=[xc-w*0.3, xc+w*0.3],
                          layers=[('Fe', 20.0, 7.8)], tier='CRYO'))
    pl = L['plug']
    comps.append(dict(id='PLUG', group='forward end plug', kind='disc', xd=L['plasma_x'][1]+0.3, r=[pl['r'][0], pl['r'][1]+0.6],
                      layers=tipstack, tier='HOT'))
    sh = L['shield']
    comps.append(dict(id='SHIELD', group='forward shadow shield', kind='disc', xd=sh['x'][0], r=[0.0, 30.0], layers=shieldstack, tier='HOT'))
    m = L['manifold']
    for k in range(3):
        xx = m['x'][1]-(k+0.5)*(m['x'][1]-m['x'][0])/3
        comps.append(dict(id=f'MANIFOLD-{k}', group='magnetic manifold', kind='cyl', r=R['root']-0.4*k, x=[xx-0.6, xx+0.6], layers=noz, tier='HOT'))
    ch = L['channels']; nz = L['nozzles']
    for az in ch['az_deg']:
        for k in range(ch['coils']):
            f = (k+0.5)/ch['coils']; xx = ch['x'][1]-f*(ch['x'][1]-ch['x'][0]); rc = 1.6+f*(ch['r_end']-1.6)
            comps.append(dict(id=f'CH-{az:03.0f}-{k}', group='propulsion channels', kind='ring', az=az, rc=rc, x=[xx-0.5, xx+0.5],
                              r=ch['coil_r'], layers=noz, tier='HOT'))
        for k in range(nz['coils']):
            xx = nz['x'][1]-(k+0.5)*(nz['x'][1]-nz['x'][0])/nz['coils']
            comps.append(dict(id=f'NOZ-{az:03.0f}-{k}', group='nozzle coils', kind='ring', az=az, rc=nz['r_axis'], x=[xx-0.6, xx+0.6],
                              r=nz['coil_r']+0.4*k, layers=noz, tier='HOT'))
    lo = L['longerons']
    for az in lo['az_deg']:
        comps.append(dict(id=f'LONGERON-{az:03.0f}', group='thrust longerons', kind='vane', az=az, r=[lo['r']-0.5, lo['r']+0.5],
                          x=[lo['x'][0], L['shield']['x'][0]], t=1.0, layers=[('C', 40.0, 1.8)], tier='HOT'))
    return comps


def _hits(O, u, comps):
    """Distance along each ray to each component (inf = miss)."""
    n = len(O)
    S = np.full((n, len(comps)), np.inf)
    for j, c in enumerate(comps):
        if c['kind'] == 'vane':
            phi = math.radians(c['az']); nrm = np.array([0.0, -math.sin(phi), math.cos(phi)]); ax = np.array([0.0, math.cos(phi), math.sin(phi)])
            dn = u@nrm; on = O@nrm
            with np.errstate(divide='ignore', invalid='ignore'):
                s = -on/dn
            P_ = O+s[:, None]*u; rad = P_@ax; xx = P_[:, 0]
            hit = (s > 0)&(rad >= c['r'][0])&(rad <= c['r'][1])&(xx >= c['x'][0])&(xx <= c['x'][1])
            # leading edge: the vane's thickness seen at its inner radius (cylinder strip of angular width t/r)
            s2 = _cyl_s(O, u, c['r'][0]); P2 = O+s2[:, None]*u
            ang = np.arctan2(P2[:, 2], P2[:, 1]); dphi = np.abs((ang-phi+np.pi) % (2*np.pi)-np.pi)
            edge = np.isfinite(s2)&(dphi <= c['t']/(2*c['r'][0]))&(P2[:, 0] >= c['x'][0])&(P2[:, 0] <= c['x'][1])
            s = np.where(edge, np.minimum(np.where(hit, s, np.inf), s2), np.where(hit, s, np.inf))
            S[:, j] = s
        elif c['kind'] == 'cyl':
            s = _cyl_s(O, u, c['r']); xx = O[:, 0]+s*u[:, 0]
            S[:, j] = np.where(np.isfinite(s)&(xx >= c['x'][0])&(xx <= c['x'][1]), s, np.inf)
        elif c['kind'] == 'disc':
            with np.errstate(divide='ignore', invalid='ignore'):
                s = (c['xd']-O[:, 0])/u[:, 0]
            P_ = O+s[:, None]*u; rad = np.hypot(P_[:, 1], P_[:, 2])
            S[:, j] = np.where((s > 0)&(rad >= c['r'][0])&(rad <= c['r'][1]), s, np.inf)
        elif c['kind'] == 'ring':   # coil ring around an off-axis channel axis: treat as a short cylinder of radius r about (rc, az)
            phi = math.radians(c['az']); cy, cz = c['rc']*math.cos(phi), c['rc']*math.sin(phi)
            Oc = O-np.array([0.0, cy, cz]); s = _cyl_s(Oc, u, c['r']); xx = O[:, 0]+s*u[:, 0]
            S[:, j] = np.where(np.isfinite(s)&(xx >= c['x'][0])&(xx <= c['x'][1]), s, np.inf)
    return S


def ray_sample(L, comps, n=600, seed=11, reach=90.0):
    """A small, displayable ray sample for the review file: origin, direction, first hit (group) or open sky."""
    rng = np.random.default_rng(seed)
    a = L['plasma_radius_m']; x0, x1 = L['plasma_x']
    rr = a*np.sqrt(rng.random(n)); th = rng.random(n)*2*np.pi
    O = np.stack([x0+(x1-x0)*rng.random(n), rr*np.cos(th), rr*np.sin(th)], 1)
    u = rng.normal(size=(n, 3)); u /= np.linalg.norm(u, axis=1)[:, None]
    S = _hits(O, u, comps); j = np.argmin(S, axis=1); d = S[np.arange(n), j]
    out = []
    for k in range(n):
        hit = bool(np.isfinite(d[k]))
        out.append(dict(o=O[k].tolist(), u=u[k].tolist(), s=float(d[k]) if hit else reach, group=comps[j[k]]['group'] if hit else 'open sky'))
    return out


def ray_cast(L, comps, n=80_000, seed=7, p=P, Te=None):
    """Isotropic rays from points spread uniformly in the plasma column; first and following hits in order; each hit deposits by its
    layer stack and passes the rest on. Returns, per group, the solid-angle share of first hits and the deposited share of each channel."""
    Te = Te or p['Te_keV']; rng = np.random.default_rng(seed)
    a = L['plasma_radius_m']; x0, x1 = L['plasma_x']
    rr = a*np.sqrt(rng.random(n)); th = rng.random(n)*2*np.pi
    O = np.stack([x0+(x1-x0)*rng.random(n), rr*np.cos(th), rr*np.sin(th)], 1)
    u = rng.normal(size=(n, 3)); u /= np.linalg.norm(u, axis=1)[:, None]
    S = _hits(O, u, comps)
    order = np.argsort(S, axis=1)[:, :3]
    stk = [stack(c['layers'], Te) for c in comps]
    groups = sorted(set(c['group'] for c in comps))
    gi = {g: i for i, g in enumerate(groups)}; cg = np.array([gi[c['group']] for c in comps])
    first = np.zeros(len(groups)); depb = np.zeros(len(groups)); depn = np.zeros(len(groups)); deps = np.zeros(len(groups))
    eb = np.ones(n); en = np.ones(n); es = np.ones(n)
    for k in range(3):
        j = order[:, k]; valid = np.isfinite(S[np.arange(n), j])
        if k == 0:
            np.add.at(first, cg[j[valid]], 1.0)
        bd = np.array([s['brems_dep'] for s in stk])[j]; bt = np.array([s['brems_tr'] for s in stk])[j]
        nd = np.array([s['n_dep'] for s in stk])[j]; nt = np.array([s['n_tr'] for s in stk])[j]; sd = np.array([s['syn_dep'] for s in stk])[j]
        np.add.at(depb, cg[j[valid]], (eb*bd)[valid]); np.add.at(depn, cg[j[valid]], (en*nd)[valid]); np.add.at(deps, cg[j[valid]], (es*sd)[valid])
        eb = np.where(valid, eb*bt, eb); en = np.where(valid, en*nt, en); es = np.where(valid, 0.0, es)
    tiers = {}
    for g in groups:
        tiers[g] = sorted(set(c['tier'] for c in comps if c['group'] == g))
    res = {g: dict(first_hit_share=first[gi[g]]/n, brems_dep_share=depb[gi[g]]/n, neutron_dep_share=depn[gi[g]]/n,
                   synch_dep_share=deps[gi[g]]/n, tier=tiers[g]) for g in groups}
    return dict(rays=n, Te_keV=Te, groups=res, open_sky_share=float(np.mean(~np.isfinite(S.min(axis=1)))),
                escaped_brems=float(np.mean(eb)), escaped_neutron=float(np.mean(en)))


def _cyl_s(O, u, r):
    """Smallest positive distance to the infinite cylinder y^2 + z^2 = r^2 (outgoing or incoming)."""
    a = u[:, 1]**2+u[:, 2]**2; b = 2*(O[:, 1]*u[:, 1]+O[:, 2]*u[:, 2]); c = O[:, 1]**2+O[:, 2]**2-r*r
    disc = b*b-4*a*c
    with np.errstate(invalid='ignore', divide='ignore'):
        sq = np.sqrt(np.where(disc >= 0, disc, np.nan))
        s1 = (-b-sq)/(2*a); s2 = (-b+sq)/(2*a)
    s = np.where(s1 > 1e-9, s1, np.where(s2 > 1e-9, s2, np.inf))
    return np.where(np.isfinite(s), s, np.inf)


def ship_silhouette(L, base):
    """What the burn sees of the released ship (point-source limit from the plasma centre): the shadow shield must cover this cone, so its
    solid-angle share is at least the ship's. T-A farm r 34.2 m, rings r 31.5 m, Brow r 45 m (WSI dimensions)."""
    xc = 0.5*sum(L['plasma_x']); rows = []
    for name, x, r in [('casing aft face', X_THRUST_RING, 6.5), ('habitat rings', 93.65, 31.5), ('T-A farm', 109.25, 27.75+6.45),
                       ('Brow', 208.24, 45.0)]:
        D = x-xc; half = math.atan(r/D)
        rows.append(dict(item=name, distance_m=D, radius_m=r, half_angle_deg=math.degrees(half), sky_share=(1-math.cos(half))/2))
    worst = max(rows, key=lambda q: q['half_angle_deg'])
    return dict(evidence='DERIVED (WSI dimensions)', rows=rows, governing=worst['item'], min_shield_sky_share=worst['sky_share'],
                note='Any shield that keeps the burn off the ship subtends at least the ship\'s own cone. FT-12\'s 5e-4 of the sky would need the '
                     f'governing item ({worst["item"]}, r {worst["radius_m"]:.1f} m) about '
                     f'{worst["radius_m"]/(2*math.sqrt(5e-4))/1:.0f} m from the burn instead of {worst["distance_m"]:.0f} m.')


_RAD_CACHE = {}


def radiation(L, P_fus, base, p=P):
    key = (round(L['plasma_length_m'], 1), round(L['plasma_x'][0], 1))
    if key in _RAD_CACHE:
        r = dict(_RAD_CACHE[key]); r['absorbed'] = {g: dict(v, W=v['share_of_fusion']*P_fus) for g, v in r['absorbed'].items()}
        r['curtain'] = curtain(r['split'], P_fus, p); return r
    split = fda.plasma_split(p['Ti_keV'], p['Te_keV'], 1.0, p['synch_share'])
    comps = components(L, p)
    rc = ray_cast(L, comps, p=p)
    sil = ship_silhouette(L, base)
    # shield sized for the ship cone: the drawn shield is a 30 m disc in the ray cast; its required radius at its station
    xc = 0.5*sum(L['plasma_x']); half = math.radians(max(r['half_angle_deg'] for r in sil['rows']))
    r_need = (L['shield']['x'][0]-L['plasma_x'][0])*math.tan(half)+L['plasma_radius_m']   # umbra from the far end of the column
    absorbed = {}; tot = 0.0
    for g, r in rc['groups'].items():
        w = split['bremsstrahlung']*r['brems_dep_share']+split['neutron']*r['neutron_dep_share']+split['synchrotron']*r['synch_dep_share']
        absorbed[g] = dict(share_of_fusion=w, W=w*P_fus, first_hit=r['first_hit_share'], tier=r['tier'])
        tot += w
    target = base['f_abs']
    _RAD_CACHE[key] = out = dict(evidence='THEORY (straight-line transport) + LITERATURE (XCOM, recalled) + PROTOTYPE geometry; ESTIMATE deposition',
                split=split, brems_bands=dict(zip([f'{a}-{b} keV' for a, b in BANDS_KEV], brems_bands(p['Te_keV']))),
                raycast=rc, absorbed=absorbed, f_abs_drawn=tot, f_abs_target_FT=target, gap_factor=tot/target,
                shield_radius_needed_m=r_need, silhouette=sil,
                curtain=curtain(split, P_fus, p),
                note='f_abs_drawn is what the drawn Track F representation absorbs with Track R physics (no curtain, every hit deposits by its '
                     'layers). The Track F design uses the register value FT-12 x FT-13 (4e-5); the ratio is the size of the declared advance.')
    return out


def curtain(split, P_fus, p=P):
    """FT-13 ledger: the curtain is the hydrogen propellant feed injected at the in-sight hardware edges. How much sky it can cover."""
    P_rad = (split['bremsstrahlung']+split['synchrotron'])*P_fus
    Om = 5e-4; dep = 0.1                                   # FT-12 / FT-13 adopted
    intercepted = P_rad*Om; to_curtain = intercepted*(1-dep)
    return dict(evidence='FICTION FT-12/13 adopted values + DERIVED', photon_power_W=P_rad, intercepted_W=intercepted, curtain_absorbed_W=to_curtain,
                hardware_W=intercepted*dep,
                note='The curtain gas leaves with the exhaust; its energy is credited to thrust only through the nozzle (ledger section F).')


# ---------------------------------------------------------------------------------------------------------------------------------
# E. Field cage FT-14 build-up and the drive's component masses (one owner each)
# ---------------------------------------------------------------------------------------------------------------------------------

def tiers(rad, P_fus, f_abs, p=P):
    """Track F allocation of the register absorbed fraction (FT-12 x FT-13) over the three temperature tiers, in the proportions of the
    drawn layout, with the lattice and the seed coils held to their budgets: the factor by which each must be shadowed better than drawn is
    a stated FT-12 sub-requirement."""
    tot = sum(v['W'] for v in rad['absorbed'].values()) or 1.0
    by = {}
    for g, v in rad['absorbed'].items():
        t = v['tier'][0]; by[t] = by.get(t, 0.0)+v['W']/tot
    Q = f_abs*P_fus; budget = dict(LATTICE=p['lattice_budget_W'], CRYO=p['cryo_budget_W'])
    out = {}
    for t in ('LATTICE', 'CRYO'):
        alloc = by.get(t, 0.0)*Q
        out[t] = dict(drawn_share=by.get(t, 0.0), proportional_W=alloc, budget_W=budget[t], design_W=min(alloc, budget[t]),
                      extra_shadow_factor=max(1.0, alloc/budget[t]))
    out['HOT'] = dict(drawn_share=by.get('HOT', 0.0), design_W=Q-out['LATTICE']['design_W']-out['CRYO']['design_W'])
    return dict(evidence='FICTION (FT-12/13 register value) distributed by the drawn layout + PROTOTYPE tier budgets', Q_total_W=Q, tiers=out,
                temperatures_K=dict(HOT=p['tip_T_K'], LATTICE=p['lattice_T_K'], CRYO=p['seed_T_K']))


def field_and_cage(L, P_fus, rad, p=P, tier=None):
    B_nom = L['B_T']; B_sat = B_of_T(1100.0)
    Wn = B_nom**2/(2*MU0)*L['field_volume_m3']; Ws = B_sat**2/(2*MU0)*L['field_volume_m3']
    s_ult = p['fibre_specific_strength_J_kg']*p['fibre_volume_fraction']*p['matrix_knockdown']
    s_work = s_ult/p['working_factor']
    floor = Wn/s_work                                     # virial floor at nominal field and working allowable
    sat_factor = s_ult/(Ws/floor)                         # margin left at saturation
    members = floor/p['member_efficiency']
    joints = members*p['joint_allowance']; align = members*p['alignment_allowance']; maint = members*p['maintenance_allowance']
    R = L['radii']; area_iso = 2*math.pi*R['lattice'][1]*(L['plasma_length_m']+2)
    iso = area_iso*p['isolation_kg_m2']
    lattice = p['lattice_to_virial']*floor; cryostat = p['cryostat_to_virial']*floor
    W_seed = Wn/(B_nom/5.0)**2
    seed = max(W_seed/1e6*p['seed_coil_kg_per_MJ'], 0.02*floor)
    # heat that reaches the 20 K coils: the neutron part not stopped by blanket + lattice + cage (ray cast) and the conduction leak
    cryo_heat = (tier['tiers']['CRYO']['design_W'] if tier else p['cryo_budget_W'])+2e3*len(L['bands']['x'])
    cryo = cryo_heat*p['seed_cryo_kg_per_W20K']
    cage_heat = area_iso*2e3                              # isolation leak ~2 kW/m2 from the 1,000 K lattice to the cage loop (PROTOTYPE)
    lat_W = tier['tiers']['LATTICE']['design_W'] if tier else p['lattice_budget_W']
    regen = 2.05*1.4e7                                    # hydrogen feed 20 -> 1,000 K regenerative pick-up (~2 kg/s at 0.5 g)
    lat_rad_area = max(0.0, lat_W-regen)/(2*0.85*SIGMA*950.0**4)
    lattice_loop = lat_rad_area*12.0+lat_W/1e6*80.0       # 950 K radiator section (12 kg/m2) + NaK/K loop 80 kg/MW (PROTOTYPE)
    cooling = cage_heat/1e6*p['cage_cooling_kg_per_MW']*1e3
    dump = Wn/4.5e7*0.05+Wn/1e9*2.0                       # flush-dump: hydrogen reserve 5 % of a full dump + dump hardware 2 kg/MJ
    items = dict(cage_virial_floor=floor, cage_members_extra=members-floor, joints=joints, alignment=align, maintenance=maint,
                 thermal_isolation=iso, cage_cooling=cooling, fiji_lattice=lattice, cryostats=cryostat, seed_coils=seed,
                 seed_cryocoolers=cryo, field_dump=dump, lattice_thermal_loop=lattice_loop)
    return dict(evidence=f'FICTION FT-14 ({s_work/1e6:.0f} MJ/kg working; FT-14B adopted by owner 2026-12-05 08:52Z) + THEORY (virial) + PROTOTYPE allowances',
                B_nominal_T=B_nom, B_saturation_T=B_sat, field_volume_m3=L['field_volume_m3'], extent_actual=L['field_extent_actual'],
                W_nominal_J=Wn, W_saturation_J=Ws, W_seed_J=W_seed, pressure_nominal_GPa=B_nom**2/(2*MU0)/1e9,
                pressure_saturation_GPa=B_sat**2/(2*MU0)/1e9,
                material=dict(fibre_J_kg=p['fibre_specific_strength_J_kg'], composite_ultimate_J_kg=s_ult, working_J_kg=s_work,
                              rho_kg_m3=p['rho_cnt'], working_stress_GPa=s_work*p['rho_cnt']/1e9, ultimate_stress_GPa=s_ult*p['rho_cnt']/1e9,
                              saturation_safety_factor=sat_factor),
                items_kg=items, total_kg=sum(items.values()), cryo_heat_W=cryo_heat, cage_heat_W=cage_heat,
                dump_hydrogen_full_t=Wn/4.5e7/1e3, lattice_heat_W=lat_W, lattice_regen_W=regen, lattice_radiator_m2=lat_rad_area,
                note='The virial floor is the least tension mass that can hold the stored field at the working stress; the members, joints, '
                     'isolation, cooling, cryogenics, alignment, maintenance and dump are added on top of it.')


def drive_masses(L, P_fus, F, cage, rad, p=P):
    sh = L['shield']; r_sh = rad['shield_radius_needed_m']
    sigma = p['rho_LiH']*(sh['thickness_m']-p['shield_W_cm']/100-0.15)+p['rho_W']*p['shield_W_cm']/100+p['shield_hot_face_kg_m2']
    shield = math.pi*r_sh**2*sigma
    nozzle_total = p['nozzle_ref_t']*1e3*math.sqrt(P_fus/p['nozzle_ref_W'])
    manifold, channels, nozzles = 0.25*nozzle_total, 0.25*nozzle_total, 0.50*nozzle_total
    R = L['radii']
    tips = p['vanes']*(R['lattice'][0]-R['tip'])*p['vane_tip_thickness_m']*(L['plasma_length_m']+1)*(0.4*p['rho_W']+0.6*p['rho_LiH'])
    # thrust longerons: F x 1.4 in compression, C/C composite at ~1,000 K (sigma_c 250 MPa / 1.5), braced every 6 m
    s_c = 250e6/1.5; Llon = L['longerons']['x'][1]-L['longerons']['x'][0]
    A = p['ultimate_factor']*F/s_c; longerons = A*Llon*p['rho_CC']*1.25
    # collection: HOT-tier absorbed heat is picked up by Li-vapour evaporators in the tips, bands, armour and nozzles (2 t/GW, PROTOTYPE)
    q_hot = sum(v['W'] for v in rad['absorbed'].values() if 'HOT' in v['tier'])
    service = 60e3+L['B_T']*0+0.0                          # service bay: gating optics, controls, power conditioning (PROTOTYPE 60 t)
    items = dict(field_system=cage['total_kg'], tip_blankets=tips, forward_shield=shield, magnetic_manifold=manifold,
                 propulsion_channels=channels, nozzles=nozzles, thrust_longerons=longerons, service_bay=service)
    return dict(evidence='PROTOTYPE component masses; IMPORTED nozzle scaling (Phase I); DERIVED shield and longerons',
                items_kg=items, total_kg=sum(items.values()), shield_radius_m=r_sh, shield_areal_kg_m2=sigma, longeron_area_m2=A,
                hot_tier_heat_drawn_W=q_hot)


# ---------------------------------------------------------------------------------------------------------------------------------
# F. Energy and mass-flow ledger
# ---------------------------------------------------------------------------------------------------------------------------------

def energy_ledger(P_fus, F, ve, split, p=P, f_abs=4e-5, curtain_W=0.0):
    eta = p['eta_canon']; P_jet = F*ve/2
    ch = split['charged']*P_fus; br = split['bremsstrahlung']*P_fus; sy = split['synchrotron']*P_fus; ne = split['neutron']*P_fus
    eta_noz = P_jet/(ch+curtain_W*0.5)                    # curtain enthalpy credited at half through the nozzle (ESTIMATE)
    absorbed = f_abs*P_fus
    escaped_photons = br+sy-absorbed*((br+sy)/(br+sy+ne))-curtain_W
    escaped_neutrons = ne-absorbed*(ne/(br+sy+ne))
    plasma_out = ch+curtain_W
    nozzle_loss = plasma_out-P_jet
    mdot = F/ve; q = fda.load()[0]['physics']['operating_point']; eps = q['dhe3_specific_energy_J_kg']
    reacted = P_fus/eps; lost = reacted/q['burnup']*(1-q['burnup'])*(1-q['recovery'])
    h = mdot-reacted-lost
    return dict(evidence='THEORY (energy conservation) + CANON (eta, ve, burnup, recovery) + PROTOTYPE regime',
                fusion_W=P_fus, charged_W=ch, bremsstrahlung_W=br, synchrotron_W=sy, neutron_W=ne,
                curtain_absorbed_W=curtain_W, to_hardware_W=absorbed, escaped_photons_W=escaped_photons, escaped_neutrons_W=escaped_neutrons,
                plasma_into_nozzle_W=plasma_out, jet_W=P_jet, nozzle_losses_W=nozzle_loss, nozzle_efficiency_required=eta_noz,
                eta_overall=P_jet/P_fus, electrical_L1_W=p['L1_electric_W'],
                exhaust_enthalpy_note='Nozzle losses leave as divergent and thermal exhaust energy (not absorbed by the ship).',
                mass_flow_kg_s=mdot, reacted_kg_s=reacted, he3_kg_s=reacted*q['he3_mass_share'], d_kg_s=reacted*(1-q['he3_mass_share']),
                unburned_feed_lost_kg_s=lost, hydrogen_kg_s=h,
                checks=dict(energy_closes=abs((P_jet+nozzle_loss+escaped_photons+escaped_neutrons+absorbed)-(P_fus))/P_fus,
                            reaction_mass_once='mass flow = reacted fuel + unburned feed + hydrogen (curtain hydrogen is part of it)'))


# ---------------------------------------------------------------------------------------------------------------------------------
# G. FT-15 HOT system, S0 and P21b
# ---------------------------------------------------------------------------------------------------------------------------------

def li_vapour_pressure_Pa(T):
    """Clausius-Clapeyron through the normal boiling point (1,615 K, 147 kJ/mol): THEORY + LITERATURE."""
    return 101325.0*math.exp(147e3/8.314*(1/1615.0-1/T))


def hot_system(Q_drive, base, wsi, p=P, F=None):
    """FT-15: 2,400 K radiating surface. Area scales with 1/T^4; transport with heat x length; pumps with heat."""
    R = wsi['radiators']['layout']
    other = base['hot_capacity_W']-base['absorbed_W']-base['hot_reserve_W']     # committed non-drive HOT loads (WSI)
    load = Q_drive+other; design = load*1.10                                     # 10 % reserve on its own area, no S0
    eps = 0.85; T = p['hot_T_K']
    flux_planform_2400 = base['hot_flux_W_m2_planform']*(T/base['hot_T_K'])**4    # same blade, view factors and emissivity, hotter
    planform = design/flux_planform_2400
    blades = len(R['blades']); width = p['hot_r_outer_m']-R['r_root']
    length = planform/(blades*width)
    trade = [dict(r_outer_m=ro, hot_length_m=planform/(blades*(ro-R['r_root'])), span_m=2*ro,
                  growth_vs_wsi_m=planform/(blades*(ro-R['r_root']))-R['hot_length_m']) for ro in (37.0, 60.0, 75.0, 87.0, 100.0)]
    hot_rows = base['hot_rows_t']
    # split the WSI HOT rows: area (fins + manifolds + panels) vs transport (H6a trunks, pumps, inventory)
    area_t_per_m2 = (hot_rows['HOT fin manifolds']+hot_rows['radiators_thermal (historical)'])*1e3/(base['hot_capacity_W']/base['hot_flux_W_m2_planform'])
    transport_t_per_W = hot_rows['hot loop H6a']*1e3/base['hot_capacity_W']
    area_mass = planform*area_t_per_m2*1.25        # refractory 2,400 K fins: C/C-W (x1.25 PROTOTYPE on the WSI areal mass)
    # transport: Li vapour (latent 20 MJ/kg at ~2,450 K) instead of a 300 K sensible-heat Li loop: mass flow falls ~16x, pressure rises
    p_sat = li_vapour_pressure_Pa(2450.0)
    mdot_v = design/20e6; mdot_liq_wsi = base['hot_capacity_W']/(4200*300)
    transport = transport_t_per_W*design*0.55      # vapour trunks + liquid return, refractory walls at 4 MPa (PROTOTYPE 0.55 of the WSI per-watt)
    machinery = 0.08*transport
    bulkhead = 45e3                                # P13 refractory bulkhead (W/C-C stack, 3 layers, r 6.1 m) PROTOTYPE
    s0 = base['s0_credit_W']*(T/base['hot_T_K'])**4
    # gradients and expansion (PROTOTYPE materials): C/C fins alpha ~1.5e-6/K, Mo-Re trunks ~6e-6/K, from 300 K to 2,450 K
    dT = 2450.0-300.0
    expansion = dict(fin_CC_mm_per_m=1.5e-6*dT*1e3, trunk_MoRe_mm_per_m=6e-6*dT*1e3, trunk_total_m=6e-6*dT*length,
                     joints='sliding fin clevises; trunk bellows every 20 m (%.0f per trunk run)' % (length/20.0))
    # pumping: capillary and EM-pump liquid-lithium return; liquid Li ~400 kg/m3 near 2,400 K, 0.3 MPa loop loss (PROTOTYPE)
    pump_W = mdot_v/400.0*0.3e6
    # frozen start: lithium freezes (454 K) between burns: holding HOT above it would radiate ~%s MW (L2 is 10.5 MW), so HOT thaws on
    # drive heat at low power. Sensible heat of the HOT hardware 300 -> 2,450 K: C/C 1.5 kJ/kgK, refractory 0.3 kJ/kgK
    warm_J = area_mass*1500.0*dT + (transport+machinery)*300.0*dT
    hold_500K_W = 2*planform*0.85*5.670374e-8*500.0**4
    thaw_power_share = 0.05
    thaw_s = warm_J/(thaw_power_share*max(Q_drive, 1.0))
    # degraded: one blade of three lost -> HOT capacity 2/3; the drive heat it can still take sets the allowed thrust share
    deg_share = max(0.0, (design*2/3-other)/Q_drive) if Q_drive > 0 else 0.0
    return dict(evidence='FICTION FT-15 (+ FT-01/02/06 extended) + THEORY (sigma T^4, Clausius-Clapeyron) + WSI ledger split',
                drive_heat_W=Q_drive, other_committed_W=other, load_W=load, design_W=design, reserve_W=design-load,
                surface_T_K=T, vapour_T_K=2450.0, wall_T_K=2500.0, source_T_K=p['tip_T_K'], emissivity=eps,
                li_vapour_pressure_MPa=p_sat/1e6, vapour_flow_kg_s=mdot_v, wsi_liquid_flow_kg_s=mdot_liq_wsi,
                planform_m2=planform, wsi_planform_m2=base['hot_capacity_W']/base['hot_flux_W_m2_planform'],
                hot_length_m=length, wsi_hot_length_m=R['hot_length_m'],
                masses_kg=dict(radiating_area=area_mass, transport=transport, machinery=machinery, bulkhead_P13=bulkhead),
                total_kg=area_mass+transport+machinery+bulkhead,
                s0_conditional_W=s0, r_outer_m=p['hot_r_outer_m'], blade_width_m=width, blade_trade=trade,
                expansion=expansion, pump_W=pump_W, frozen_start=dict(warm_energy_J=warm_J, hold_above_freeze_W=hold_500K_W,
                thaw_at_power_share=thaw_power_share, thaw_time_s=thaw_s,
                note='HOT cannot be kept liquid between burns on L2; every start runs a low-power thaw before the full-thrust ramp (FDA-RQ-04)'),
                degraded_one_blade_thrust_share=min(1.0, deg_share),
                note='Only the radiating area scales as 1/T^4. The Li vapour transport (two-phase, ~4 MPa at 2,450 K) carries the heat as latent '
                     'heat, so the flow is ~16x smaller than a 300 K sensible-heat loop, but every wall is at 2,450-2,500 K under pressure (FT-01 '
                     'extended from 2,000 K). S0 is conditional capacity and is not in the budget.')


def p21b(P_jet_W):
    """WSI-1.1 reciprocity result: 784 ppm of jet power fills the S0 credit at 209.3 TW (p21b.json). Allowed share falls as 1/P_jet."""
    return dict(evidence='WSI (p21b reciprocity) + DERIVED scaling', allowed_ppm_of_jet=783.94*209.29e12/P_jet_W, jet_W=P_jet_W,
                basis='jet power (not fusion power)',
                note='Reciprocity gives the plume-photon power that fills S0; it is a threshold, not a demonstrated plume. S0 stays uncredited.')


# ---------------------------------------------------------------------------------------------------------------------------------
# H. Startup, standby, shutdown, transients
# ---------------------------------------------------------------------------------------------------------------------------------

def operations(L, cage, P_fus, F, lat_heat_W, p=P):
    m_lat = cage['items_kg']['fiji_lattice']; cp = p['lattice_cp_J_kgK']
    Wn = cage['W_nominal_J']; Ws = cage['W_seed_J']
    heat_to_1000 = m_lat*cp*(1000-300); heat_standby = m_lat*cp*(1000-p['standby_T_K'])
    seq = [
        dict(state='Cold', T_K='300 (yard) / coast', field='0', fusion='0', duration='-', energy='-'),
        dict(state='Seed-field preparation', T_K='300', field='5 T seed (REBCO, 20 K)', fusion='0', duration=f'{Ws/p["L2_electric_W"]/60:.0f} min on L2',
             energy=f'{Ws/1e9:.1f} GJ electrical'),
        dict(state='Lattice thermal conditioning', T_K='300 -> 650 (activation)', field='5 T', fusion='0',
             duration=f'{m_lat*cp*350/(p["L2_electric_W"]*0.9)/3600:.1f} h on L2 heaters', energy=f'{m_lat*cp*350/1e12:.2f} TJ'),
        dict(state='Field establishment (thermal bootstrap)', T_K='650 -> 1,000', field=f'5 -> {L["B_T"]:.0f} T',
             fusion=f'low-power burn ~{p["bootstrap_fusion_W"]/1e12:.0f} TW at partial field', duration='~10-20 min',
             energy=f'{Wn/1e12:.2f} TJ field from thermal free energy (canon energy rule) + {m_lat*cp*350/1e12:.2f} TJ sensible'),
        dict(state='HOT thaw at low power', T_K='1,000 (held)', field=f'{L["B_T"]:.0f} T', fusion='<= 5 % of design',
             duration='~10 min (FDA-RQ-04: lithium frozen between burns)', energy='~3 TJ into the HOT hardware'),
        dict(state='Ignition to design power', T_K='1,000 (held +-1 K)', field=f'{L["B_T"]:.0f} T', fusion=f'-> {P_fus/1e12:.0f} TW',
             duration='thrust ramp >= 60 s (jerk-limited, PSA case T-1)', energy='-'),
        dict(state='Sustained burn', T_K='1,000 +-1', field=f'{L["B_T"]:.0f} T', fusion='set by feed', duration='days', energy='-'),
        dict(state='Throttle transitions', T_K='1,000 +-1', field='held', fusion='feed-controlled, <= 2 %/s', duration='-', energy='-'),
        dict(state='Controlled shutdown', T_K='1,000 -> 620', field='held (release 550 K)', fusion='feed ramp to zero, 60 s', duration='60 s',
             energy='-'),
        dict(state='Hot standby', T_K=f'{p["standby_T_K"]:.0f}', field=f'{L["B_T"]:.0f} T frozen (between release 550 K and activation 650 K)',
             fusion='0', duration='weeks (coast)', energy='heater power to cover the isolation leak'),
        dict(state='Restart from standby', T_K=f'{p["standby_T_K"]:.0f} -> 1,000', field='held', fusion='bootstrap burn',
             duration='~5 min', energy=f'{heat_standby/1e12:.2f} TJ sensible'),
        dict(state='Emergency shutdown (R8)', T_K='held', field='held', fusion='0.3 s detection + 2 s feed ramp; burn-down 0.10 s',
             duration='2.3 s', energy='-'),
        dict(state='Loss of lattice cooling (trip)', T_K=f'+{lat_heat_W/(m_lat*cp):.1f} K/s', field='rises toward 150 T',
             fusion='feed trip <= 0.5 s', duration=f'saturation in {100/(lat_heat_W/(m_lat*cp)):.0f} s, quench in {400/(lat_heat_W/(m_lat*cp)):.0f} s',
             energy=f'quench: {Wn/1e12:.2f} TJ to the flush dump'),
    ]
    options = [
        dict(id='S-A', name='L2 electrical charge of the full field', time_h=Wn/p['L2_electric_W']/3600, mass_t=0.0,
             verdict='first ignition only: days'),
        dict(id='S-B', name='Dedicated startup store (Li-ion 150 Wh/kg)', time_h=1.0, mass_t=Wn/(150*3600)/1e3,
             verdict='rejected: the store would weigh as much as the ship'),
        dict(id='S-C', name='Hot standby (frozen field)', time_h=heat_standby/(p['bootstrap_fusion_W']*2e-3)/3600, mass_t=12.0,
             verdict='preferred between burns: no field energy to replace; the cage stays loaded (creep, fatigue, stored-energy hazard)'),
        dict(id='S-D', name='Thermal bootstrap from a low-power burn', time_h=0.3, mass_t=0.0,
             verdict='preferred for every start with a seed field: the canon energy rule allows thermal free energy; ignition at partial field is RP-BOOT'),
    ]
    return dict(evidence='CANON (field law, release/activation/quench, energy rule) + DERIVED + PROTOTYPE sequence', sequence=seq,
                startup_options=options, recommendation='S-C between burns, S-D for every start, S-A for the first ignition in the yard (FDA-RQ-03)',
                lattice_heat_W=lat_heat_W, lattice_mass_t=m_lat/1e3, heat_to_1000K_J=heat_to_1000,
                field_energy_nominal_J=Wn, seed_energy_J=Ws)


def r8_reconcile(fiji_tau, p=P):
    r = fda.r8_history(None, dict(burn_down=dict(tau_burn_s=fiji_tau)), fda.PARAMS)
    cases = [
        dict(id='T-1', event='Startup thrust ramp', profile='5 % hold for the HOT thaw (~10 min), then 5 -> 100 % in >= 60 s, jerk-limited (<= 0.02 g/s at 0.5 g)', dlf='~1.0'),
        dict(id='T-2', event='Throttle transition', profile='<= 2 %/s of full thrust', dlf='~1.0'),
        dict(id='T-3', event='Controlled shutdown', profile='100 -> 0 % in 60 s', dlf='~1.0'),
        dict(id='T-4 (R8)', event='Emergency thrust reduction', profile=f'0.3 s full, then 2 s linear ramp; drive lag {fiji_tau:.2f} s; '
             f'{r["impulse_full_thrust_s"]:.2f} full-thrust-equivalent seconds (command 1.30)', dlf='unloading step: structure rebound'),
        dict(id='T-5', event='Trip on loss of lattice cooling', profile='feed cut within 0.5 s, thrust gone in ~0.6 s', dlf='~1.8 (sudden unload)'),
        dict(id='T-6', event='One channel lost', profile='25 % of thrust removed at one pickup within 0.1 s; optical gating moves flux to the '
             'opposite channel (or cuts it) within 1 s', dlf='differential thrust case'),
        dict(id='T-7', event='Surge (FD-S1)', profile='same jet power, more reaction mass; 1.0-1.36 g for minutes', dlf='~1.0 (ramped)'),
    ]
    return dict(evidence='DERIVED (first-order lag) + PROTOTYPE rates', r8_event='shutdown (emergency thrust reduction), not startup',
                r8_impulse_s=r['impulse_full_thrust_s'], r8_required_s=1.30, cases=cases)


# ---------------------------------------------------------------------------------------------------------------------------------
# K. Structure: the thrust path from the four pickups to the T-A farm
# ---------------------------------------------------------------------------------------------------------------------------------

MAT = {
    'CFRP-HM': dict(rho=1600.0, E=300e9, sc=1000e6),          # PSA allowables class (UD-dominant rail), LITERATURE recalled
    'CFRP-QI': dict(rho=1580.0, E=60e9, sc=600e6),
    'AlLi2195': dict(rho=2700.0, E=76e9, sc=500e6),
    'MAT2-rail': dict(rho=1600.0, E=330e9, sc=1100e6),        # hardened MAT2 rail laminate (PSA MAT2 direction; PROTOTYPE values)
}


def thrust_path(F, m0_t, base, wsi, layout_name, p=P, extra_m=0.0):
    """Axial path from the thrust ring (x -135.25) forward. Inertial load at a station = acceleration x mass forward of it. Mass split
    (PROTOTYPE from the WSI CG): T-A farm + propellant at x 109-204, the rest spread over the casing. Members sized for 1.4 x load
    (strength) and for global stability (Euler, 1.95) with the members' own radius; the existing rails sit at r 5 m."""
    a = F/(m0_t*1e3)
    farm_x = wsi['dimensions']['farm_x']; L_path = farm_x[0]-X_THRUST_RING+extra_m
    prop = m0_t-base['dry_t']*(m0_t/base['departure_t'])**0.0      # carried mass ahead of the farm station is mostly propellant
    M_farm = 0.78*m0_t                                             # propellant + tankage + farm structure at the farm (WSI CG 125.8 m)
    P_root = F*p['ultimate_factor']
    out = {}
    if layout_name == 'existing H rails':
        r = 5.0; m = MAT['CFRP-HM']
    elif layout_name == 'Fortress keel':
        r = 10.0; m = MAT['CFRP-HM']
    else:
        r = 5.0; m = MAT['MAT2-rail']
    s_allow = m['sc']/1.5
    A_strength = P_root/s_allow
    # global buckling of a column of length L carrying an end load ~ farm inertia: P_cr = pi^2 E I / (4 L^2) cantilever-like with lateral
    # support from the casing frames every 8 m -> local Euler of the rails between frames; global with the path radius (thin-walled ring)
    Lf = 8.0; n_r = 6
    I_req_local = p['stability_factor']*F/n_r*Lf**2/(math.pi**2*m['E'])        # per rail, pinned between frames
    r_rail = math.sqrt(2*I_req_local/(A_strength/n_r)) if A_strength > 0 else 0
    I_req_global = p['stability_factor']*F*4*L_path**2/(math.pi**2*m['E'])*0.25  # distributed-load cantilever (x0.25 vs end load) PROTOTYPE
    A_global = 2*I_req_global/r**2
    A = max(A_strength, A_global)
    mass = A*L_path*m['rho']*1.35                                                # frames, joints and splices x1.35
    return dict(layout=layout_name, material=m, path_radius_m=r, path_length_m=L_path, root_load_N=P_root, A_strength_m2=A_strength,
                A_global_m2=A_global, A_m2=A, governs='stability' if A_global > A_strength else 'strength', mass_kg=mass,
                accel_g=a/G0)


# ---------------------------------------------------------------------------------------------------------------------------------
# M. Coupled convergence
# ---------------------------------------------------------------------------------------------------------------------------------

def ship_growth(loaded_t, hot, wsi, p=P):
    """Whole-ship lengths that follow the drive and the propellant (PROTOTYPE placements, all forward of HOT):
    HOT growth (FT-15 blades), T-A farm growth, LOW extension for the larger cryogenic load. The T-A ring of 13 vessels gets an inner ring
    of p['inner_ring_vessels'] vessels (same radius 6.45 m, at R 14 m, inside the outer ring's 21.3 m inner edge) before it stretches."""
    t = wsi['tanks']; v0 = t['vessels'][0]; L0 = v0['x'][1]-v0['x'][0]; n0 = len(t['vessels'])
    g = loaded_t/wsi['ledger']['propellant_loaded_t']                       # every species grows by the same factor (shares fixed by ve)
    n = n0+p['inner_ring_vessels']
    farm_len = L0*max(1.0, g*n0/n)
    cryo0 = wsi['thermal_ledger']['cryo_input_W']; low = wsi['thermal_ledger']['low']
    cryo = cryo0*(1+(n*farm_len/(n0*L0)-1)*0.75)                          # ingress ~ vessel surface (heads unchanged)
    low_ext = max(0.0, (cryo-cryo0)-low['one_loop_margin_W'])*1.1/(800.0*3*30.5)
    dhot = max(0.0, hot['hot_length_m']-hot['wsi_hot_length_m'])
    shift = dhot+low_ext                                                    # everything forward of LOW moves forward by this
    farm_x = [wsi['dimensions']['farm_x'][0]+shift, wsi['dimensions']['farm_x'][0]+shift+farm_len]
    added = shift+(farm_len-L0)                                             # new casing length
    return dict(growth=g, vessels=n, inner_ring_vessels=p['inner_ring_vessels'], inner_ring_R_m=p['inner_ring_R_m'], farm_length_m=farm_len,
                wsi_farm_length_m=L0, stretch_m=farm_len-L0, cryo_input_W=cryo, low_extension_m=low_ext, hot_growth_m=dhot,
                forward_shift_m=shift, farm_x=farm_x, added_casing_m=added,
                added_casing_t=added*p['casing_t_per_m'])


def converge(base, wsi, p=P, a0_g=A_DESIGN_G, structure='Fortress keel', mat2=False, history=None, quick=False, T_lat=1000.0, m_start=23673.7):
    """Iterate departure mass -> thrust -> fusion power -> core layout -> radiation, cage, drive -> HOT -> structure -> tanks -> mass,
    until the departure step is under 0.5 %."""
    ve = base['ve_m_s']; R4 = math.exp(base['dv_per_burn_m_s']/ve)**4
    m0 = m_start; hist = []
    k_t = base['tank_per_loaded']*(1+base['residual_per_usable']); k_r = base['residual_per_usable']
    # the existing thrust path share inside the WSI FE members (what this model replaces): the same model at the WSI point
    wsi_path = thrust_path(base['thrust_N'], base['departure_t'], base, wsi, 'existing H rails', p)['mass_kg']
    for it in range(40):
        F = a0_g*G0*m0*1e3; P_jet = F*ve/2; P_fus = P_jet/p['eta_canon']
        L = layout(P_fus, T_lat, p)
        rad = radiation(L, P_fus, base, p) if (it == 0 or not quick) else rad
        tr = tiers(rad, P_fus, base['f_abs'], p)
        cage = field_and_cage(L, P_fus, rad, p, tr)
        drv = drive_masses(L, P_fus, F, cage, rad, p)
        Q_drive = base['f_abs']*P_fus
        hot = hot_system(Q_drive, base, wsi, p)
        gr = ship_growth(m0*(1-1/R4)*(1+k_r) if it == 0 else U_prev*(1+k_r)/1e3, hot, wsi, p)
        path = thrust_path(F, m0, base, wsi, structure, p, extra_m=gr['forward_shift_m'])
        struct = base['structure_fe_t']*1e3-wsi_path+path['mass_kg']-(304.8e3 if mat2 else 0.0)+gr['added_casing_t']*1e3
        core = (base['fixed_other_t']*1e3+drv['total_kg']+hot['total_kg']+struct)
        den = 1-(k_t+k_r)*(R4-1)
        end = core/den; U = end*(R4-1); m_new = (end+U)/1e3; U_prev = U
        step = (m_new-m0)/m0
        hist.append(dict(iteration=it, departure_t=m_new, step_pct=100*step, thrust_MN=F/1e6, fusion_TW=P_fus/1e12, drive_t=drv['total_kg']/1e3,
                         hot_t=hot['total_kg']/1e3, structure_t=struct/1e3, end_t=end/1e3, usable_t=U/1e3))
        m0 = m0+0.85*(m_new-m0)
        if den <= 0 or m0 > 2e5 or m0 != m0:
            return None
        if abs(step) < 0.005 and it > 1:
            break
    else:
        return None
    F = a0_g*G0*m0*1e3; P_jet = F*ve/2; P_fus = P_jet/p['eta_canon']
    L = layout(P_fus, T_lat, p); rad = radiation(L, P_fus, base, p); tr = tiers(rad, P_fus, base['f_abs'], p)
    cage = field_and_cage(L, P_fus, rad, p, tr)
    drv = drive_masses(L, P_fus, F, cage, rad, p); hot = hot_system(base['f_abs']*P_fus, base, wsi, p)
    gr = ship_growth(U_prev*(1+k_r)/1e3, hot, wsi, p)
    path = thrust_path(F, m0, base, wsi, structure, p, extra_m=gr['forward_shift_m'])
    struct = base['structure_fe_t']*1e3-wsi_path+path['mass_kg']-(304.8e3 if mat2 else 0.0)+gr['added_casing_t']*1e3
    core = base['fixed_other_t']*1e3+drv['total_kg']+hot['total_kg']+struct
    end = core/(1-(k_t+k_r)*(R4-1)); U = end*(R4-1)
    ship = dict(departure_t=(end+U)/1e3, end_t=end/1e3, dry_t=(end-k_r*U)/1e3, propellant_usable_t=U/1e3,
                propellant_loaded_t=U*(1+k_r)/1e3, tankage_t=k_t*U/1e3, drive_t=drv['total_kg']/1e3, hot_t=hot['total_kg']/1e3,
                structure_t=struct/1e3, fixed_other_t=base['fixed_other_t'], thrust_MN=F/1e6, jet_TW=P_jet/1e12, fusion_TW=P_fus/1e12,
                absorbed_GW=base['f_abs']*P_fus/1e9, end_accel_g=F/end/G0, wsi_thrust_path_t=wsi_path/1e3, thrust_path_t=path['mass_kg']/1e3)
    return dict(structure=structure, mat2=mat2, history=hist, ship=ship, growth=ship_growth(ship['propellant_loaded_t'], hot, wsi, p), layout=L, radiation=rad, tiers=tr, cage=cage, drive=drv, hot=hot, path=path)



def crew_dose(ship, rad, drv, tk, prof, hot, p=P):
    """RP-DOSE (Track R research problem): neutron and hard-photon dose at the habitat rings behind the forward shadow shield. The rings
    (x ~94-109) sit aft of the propellant farm (x 109 forward), so the farm does not shadow them; the shield alone does. HOT growth moves
    the rings forward with everything else forward of HOT."""
    P_n = ship['fusion_TW']*1e12*rad['split']['neutron']
    E_n = 2.45*MEV                                     # D-D neutrons dominate the D-He3 side reactions (14.1 MeV D-T secondaries ignored)
    sil = {r['item']: r for r in rad['silhouette']['rows']}
    d = sil['habitat rings']['distance_m']+tk['forward_shift_m']
    flux = P_n/E_n/(4*math.pi*(d*100)**2)              # n/cm2/s, unshielded
    h = 4.0e-10                                        # LITERATURE (ICRP 74, recalled) ambient dose per fluence at ~2.5 MeV, Sv cm2
    burn_s = prof[0]['total_burn_days']*DAY
    budget_Sv = 0.05                                   # PROTOTYPE: 50 mSv from the drive over all four burns (Track R planning value)
    n_Sv = flux*h*p['shield_neutron_attenuation']*burn_s
    LiH_cm = math.log(1/p['shield_neutron_attenuation'])/p['LiH_removal_per_cm']
    # hard photons through the shield: W layer + LiH, per bremsstrahlung band at its geometric mean energy; tissue mu_en ~ water
    P_b = ship['fusion_TW']*1e12*rad['split']['bremsstrahlung']; bands = rad['brems_bands']
    ph_Gy_s = 0.0
    for (lo, hi), (k, share) in zip(BANDS_KEV, bands.items()):
        E = math.sqrt(lo*hi)
        muW = mu_at('W', E)[0]*p['rho_W']/1e3; muL = mu_at('LiH', E)[0]*p['rho_LiH']/1e3
        T = math.exp(-muW*p['shield_W_cm']-muL*LiH_cm)
        Iflux = P_b*share*T/(4*math.pi*d*d)            # W/m2
        mu_en_tissue = mu_at('C', E)[1]*0.1            # m2/kg, carbon as a tissue proxy (ESTIMATE)
        ph_Gy_s += Iflux*mu_en_tissue
    ph_Sv = ph_Gy_s*burn_s
    shield_t = drv['forward_shield']/1e3 if isinstance(drv.get('forward_shield'), float) else None
    return dict(evidence='THEORY (inverse square, exponential removal) + LITERATURE (ICRP 74, XCOM recalled) + PROTOTYPE budget',
                neutron_W=P_n, habitat_distance_m=d, unshielded_flux_n_cm2_s=flux, unshielded_Sv_s=flux*h,
                shield_attenuation=p['shield_neutron_attenuation'], LiH_m=LiH_cm/100, W_cm=p['shield_W_cm'],
                neutron_Sv_mission=n_Sv, photon_Sv_mission=ph_Sv, total_Sv_mission=n_Sv+ph_Sv, budget_Sv=budget_Sv,
                burn_days=burn_s/DAY, closes=(n_Sv+ph_Sv) <= budget_Sv,
                note='The rings are not in the propellant farm\'s shadow (they sit aft of it), so the forward shield carries the whole crew '
                     'budget. Scatter from the edge-on HOT blades and capture gammas in the shield are OPEN (RP-DOSE).')


# ---------------------------------------------------------------------------------------------------------------------------------
# N. Propellant and tanks (T-A), O. profiles and missions, P. human
# ---------------------------------------------------------------------------------------------------------------------------------

def tanks(ship, base, wsi, rec, gr):
    sh = rec['corrected']['species_share_of_usable']; prop = wsi['propellant']
    loaded = ship['propellant_loaded_t']; out = {}
    for sp, key in (('helium-3', 'he3'), ('deuterium', 'd'), ('hydrogen', 'h')):
        dens = prop['allowances']['density_kg_m3'][sp.replace('-', '_') if sp != 'helium-3' else 'helium_3']
        m = loaded*sh[key]; cap_wsi = prop['capacity_m3'][sp]; fill = prop['fill'][sp]
        need = m*1e3/dens/fill
        out[sp] = dict(loaded_t=m, wsi_loaded_t=wsi['ledger']['loaded_by_species_t'][sp], volume_m3=need, wsi_volume_m3=cap_wsi, growth=need/cap_wsi)
    n0 = len(wsi['tanks']['vessels']); L0 = gr['wsi_farm_length_m']
    alt_stretch = L0*(gr['growth']-1)
    low = wsi['thermal_ledger']['low']
    return dict(evidence='WSI (T-A vessels, densities, fill) + DERIVED', species=out, governing_growth=gr['growth'],
                vessels=gr['vessels'], farm_length_m=gr['farm_length_m'], wsi_farm_length_m=L0, stretch_m=gr['stretch_m'], new_farm_x=gr['farm_x'],
                cryo_input_W=gr['cryo_input_W'],
                low_one_loop_margin_before_W=low['one_loop_margin_W']-(gr['cryo_input_W']-wsi['thermal_ledger']['cryo_input_W']),
                low_extension_m=gr['low_extension_m'],
                note='T-A kept as WSI-1.1 (9 outer vessels a 6.45 m at R 27.75 m, 4 inner a 5.45 m at R 13.5 m, azimuths unchanged so the keepout '
                     'gaps stay) and all 13 stretched forward by the propellant growth. More vessels in the gaps would shorten the farm but must '
                     'clear the WSI keepouts (option, not checked). Cryocooler input grows with vessel surface; LOW restores its one-loop margin '
                     '(+10 %) by growing on its 3 x 30.5 m blades (as WSI-D8, ~800 W/m2 planform at 320 K, PROTOTYPE).')


def mass_properties(ship, base, wsi, ref, tk, p=P):
    """Whole-ship CG, length and pitch inertia (coarse: point and rod masses on the axis, WSI frame). Everything forward of HOT moves forward
    by the HOT growth; the farm stretches forward by the tank growth (both PROTOTYPE placements)."""
    L = ref['layout']; hot = ref['hot']; drv = ref['drive']['items_kg']
    mp = wsi['ledger']['mass_properties']; full, empty = mp['left 1.0'], mp['left 0.0']
    farm0 = wsi['dimensions']['farm_x']; x_farm0 = 0.5*(farm0[0]+farm0[1])
    gr = ref['growth']; dL = gr['forward_shift_m']
    x_vertex, x_hot_wsi = -170.0, -47.0                                  # PROTOTYPE centroids of the removed WSI rows (Phase I)
    rest_t = empty['mass_t']-base['drive_package_t']-base['hot_system_t']-base['tankage_t']
    rest_x = (empty['mass_t']*empty['cg_m'][0]-base['drive_package_t']*x_vertex-base['hot_system_t']*x_hot_wsi
              - base['tankage_t']*x_farm0)/rest_t + dL
    mid = lambda a: 0.5*(a[0]+a[1])
    xd = dict(field_system=mid(L['plasma_x']), tip_blankets=mid(L['plasma_x']), forward_shield=mid(L['shield']['x']),
              magnetic_manifold=mid(L['manifold']['x']), propulsion_channels=mid(L['channels']['x']), nozzles=mid(L['nozzles']['x']),
              thrust_longerons=mid(L['longerons']['x']), service_bay=mid(L['service_bay']['x']))
    drive_t = sum(drv.values())/1e3; drive_x = sum(drv[k]/1e3*xd[k] for k in drv)/drive_t
    hot_x0 = wsi['dimensions']['radiator_envelope']['hot_x'][0]; hot_x = hot_x0+0.5*hot['hot_length_m']
    farm = gr['farm_x']; x_farm = mid(farm)
    x_aft = L['nozzles']['x'][0]; x_fwd = wsi['dimensions']['brow_x'][1]+dL+gr['stretch_m']
    x_struct = 0.5*(L['longerons']['x'][0]+x_fwd)
    items = [('rest of ship (WSI bodies less drive, HOT, tankage)', rest_t, rest_x), ('Fiji drive', drive_t, drive_x),
             ('HOT section', ship['hot_t'], hot_x), ('primary structure + thrust path', ship['structure_t'], x_struct),
             ('tankage', ship['tankage_t'], x_farm)]
    dry_t = sum(m for _, m, _ in items)
    prop = ship['propellant_loaded_t']

    def state(m_prop):
        M = dry_t+m_prop; X = (sum(m*x for _, m, x in items)+m_prop*x_farm)/M
        I = sum(m*1e3*(x-X)**2 for _, m, x in items)+m_prop*1e3*((x_farm-X)**2+(farm[1]-farm[0])**2/12)
        I += ship['structure_t']*1e3*(x_fwd-x_aft)**2/12
        return dict(mass_t=M, cg_x_m=X, I_pitch_kg_m2=I)
    f, e = state(prop), state(ship['propellant_loaded_t']-ship['propellant_usable_t'])
    F = ship['thrust_MN']*1e6
    return dict(evidence='DERIVED (WSI mass properties, coarse axial placement) + PROTOTYPE centroids', items=[dict(item=a, mass_t=m, x_m=x) for a, m, x in items],
                forward_shift_m=dL, farm_x=farm, ship_x=[x_aft, x_fwd], ship_length_m=x_fwd-x_aft, wsi_length_m=wsi['dimensions']['ship_length_m'],
                full=f, empty=e, cg_travel_m=f['cg_x_m']-e['cg_x_m'], thrust_lever_full_m=f['cg_x_m']-L['nozzles']['x'][1],
                misalignment_torque_0p1deg_MNm=F*math.sin(math.radians(0.1))*(f['cg_x_m']-L['nozzles']['x'][1])/1e6,
                note='Thrust-vector control by differential channel flux (optical gating, T-6), not by RCS: a 0.1 deg misalignment at full '
                     'thrust is the torque in the row above; the four channels at r 5.2 m answer it with a few per cent of differential thrust.')



def profiles(ship, base, p=P):
    m0 = ship['departure_t']*1e3; F = ship['thrust_MN']*1e6; ve = base['ve_m_s']; out = []
    for name, cap in [('constant thrust', 99.0)]+[(f'acceleration-limited {c} g', c) for c in p['cruise_caps_g']]:
        if cap < 0.5 and name != 'constant thrust':
            F_use = cap*G0*m0                          # 0.25 g alternative: throttled from the start
        else:
            F_use = F
        bs = []; m = m0
        for i in range(4):
            b = fda.burn(m, base['dv_per_burn_m_s'], F_use, ve, cap)
            bs.append(dict(burn=i+1, days=b['t']/DAY, a_start_g=b['a0'], a_end_g=b['a1'], distance_AU=b['x']/AU)); m = b['m_end']
        out.append(dict(profile=name, cap_g=cap, burns=bs, total_burn_days=sum(b['days'] for b in bs), max_g=max(b['a_end_g'] for b in bs),
                        peak_fusion_TW=F_use*ve/2/p['eta_canon']/1e12))
    return out


def human(profs):
    lim = fda.PARAMS['crew_limits']; rows = []
    for pr in profs:
        g = pr['max_g']
        rows.append(dict(profile=pr['profile'], max_g=g, longest_burn_d=max(b['days'] for b in pr['burns']),
                         upright_work=g <= lim['natural_upright_8h_day_g'], couch_week=g <= lim['natural_couch_week_g']))
    return dict(evidence='IMPORTED FORTRESS FX-H2 limits (not independent medical facts)', rows=rows,
                recommendation='Fly acceleration-limited at 1.0 g (ship and crew cap): constant thrust until 1.0 g, then throttled. '
                               '0.5 g departure stays the sizing requirement; 1.36 g only as an approved surge.')


# ---------------------------------------------------------------------------------------------------------------------------------

def run(quick=False):
    s, wsi = fda.load()
    base = fda.baseline(s, wsi)
    phys = fda.physics_limits(s, base)
    p1 = json.loads((HERE.parent/'results'/'fda.json').read_text())
    rec = reconcile(base, p1, phys)
    runs = {}
    # closure scan: departure mass by acceleration, lattice state and cage strength (quick radiation)
    scan = []
    f0 = P['fibre_specific_strength_J_kg']
    for fib in (12e6, 24e6, 36e6):
        P['fibre_specific_strength_J_kg'] = fib
        for T in (1000.0, 1100.0):
            for a0 in (0.136, 0.25, 0.35, 0.5):
                r = converge(base, wsi, a0_g=a0, quick=True, T_lat=T, m_start=16000)
                scan.append(dict(working_J_kg=fib*P['fibre_volume_fraction']*P['matrix_knockdown']/P['working_factor'], T_lattice_K=T,
                                 a0_g=a0, departure_t=r['ship']['departure_t'] if r else None, drive_t=r['ship']['drive_t'] if r else None,
                                 hot_t=r['ship']['hot_t'] if r else None, thrust_MN=r['ship']['thrust_MN'] if r else None))
    P['fibre_specific_strength_J_kg'] = f0
    for name, mat2 in (('Fortress keel', False), ('existing H rails', False), ('Fortress keel', True)):
        key = f'{name}{" + MAT2" if mat2 else ""}'
        runs[key] = converge(base, wsi, structure=name, mat2=mat2, quick=quick, m_start=40000)
    ref = runs['Fortress keel']
    ship = ref['ship']; L = ref['layout']
    P_fus = ship['fusion_TW']*1e12; F = ship['thrust_MN']*1e6
    states = []
    for T in (1000.0, 1100.0):
        Lx = layout(P_fus, T); W = Lx['B_T']**2/(2*MU0)*Lx['field_volume_m3']
        states.append(dict(T_K=T, B_T=Lx['B_T'], dlnB_dT_per_K=dlnB_dT(T), power_sensitivity_per_K=4*dlnB_dT(T),
                           plasma_volume_m3=Lx['plasma_volume_m3'], plasma_length_m=Lx['plasma_length_m'], field_energy_J=W,
                           cage_floor_t=W/(P['fibre_specific_strength_J_kg']*P['fibre_volume_fraction']*P['matrix_knockdown']/P['working_factor'])/1e3,
                           band_for_1pct_power_K=0.01/(4*dlnB_dT(T)) if dlnB_dT(T) > 0 else None,
                           margin_to_quench_K=1400-T, margin_to_saturation_K=1100-T))
    split = ref['radiation']['split']
    led = energy_ledger(P_fus, F, base['ve_m_s'], split, f_abs=base['f_abs'], curtain_W=ref['radiation']['curtain']['curtain_absorbed_W'])
    lat_heat = ref['tiers']['tiers']['LATTICE']['design_W']
    ops = operations(L, ref['cage'], P_fus, F, lat_heat)
    burn_down = fda.fiji_spec(base, fda.PARAMS)['burn_down']['tau_burn_s']
    r8 = r8_reconcile(burn_down)
    tk = tanks(ship, base, wsi, rec, ref['growth'])
    prof = profiles(ship, base)
    hm = human(prof)
    mprops = mass_properties(ship, base, wsi, ref, tk)
    dose = crew_dose(ship, ref['radiation'], ref['drive'], ref['growth'], prof, ref['hot'])
    mis = []
    for cap in (0.5, 1.0):
        r = dict(departure_t=ship['departure_t'], thrust_MN=ship['thrust_MN'], ve_m_s=base['ve_m_s'], end_t=ship['end_t'],
                 propellant_usable_t=ship['propellant_usable_t'])
        mis.append(dict(cap_g=cap, missions=fda.missions(r, base, fda.PARAMS, cap)))
    out = dict(study='FDA Phase II', version=1, brief='owner 2026-12-05 08:21Z', design_point_g=A_DESIGN_G, params=P,
               reconciliation=rec, closure_scan=scan, fiji_states=states, reference=ref, structure_runs={k: (dict(ship=v['ship'], path=v['path'], growth=v['growth'], history=v['history']) if v else None)
                                                                                    for k, v in runs.items()},
               energy_ledger=led, p21b=p21b(ship['jet_TW']*1e12), operations=ops, transients=r8, tanks=tk, profiles=prof, human=hm, crew_dose=dose, mass_properties=mprops,
               missions=mis, wsi_missions=fda.missions(fda.close(base, fda.candidates(base, phys, fda.PARAMS)[0], base['accel_departure_g'],
                                                                  fda.PARAMS, 'existing', False), base, fda.PARAMS, 1.5))
    out['inputs_hash'] = hashlib.sha256((ROOT/'data/wayfarer_3d.toml').read_bytes()+(ROOT/'data/architecture/wsi_1_0.json').read_bytes()
                                        + Path(__file__).read_bytes()+(HERE.parent/'fda.py').read_bytes()).hexdigest()[:16]
    OUT.mkdir(exist_ok=True)
    (OUT/'fda2.json').write_text(json.dumps(out, indent=1, default=float)+'\n')
    (OUT/'layout.json').write_text(json.dumps(dict(layout=L, components=components(L), drive_masses=ref['drive'], cage=ref['cage'],
                                                   hot=ref['hot'], tanks=tk, ship=ship, mass_properties=mprops, rays=ray_sample(L, components(L)), growth=ref['growth'], radiation_groups=ref['radiation']['raycast']['groups'], wsi_radiators=wsi['radiators']['layout']), indent=1, default=float)+'\n')
    return out


if __name__ == '__main__':
    o = run(quick='--quick' in sys.argv)
    for k, v in o['structure_runs'].items():
        if v is None:
            print(f'{k:24s} NO CLOSURE (diverges)')
            continue
        s = v['ship']
        print(f"{k:24s} dep {s['departure_t']:9,.0f} t dry {s['dry_t']:8,.0f} drive {s['drive_t']:7,.0f} hot {s['hot_t']:6,.0f} "
              f"struct {s['structure_t']:7,.0f} F {s['thrust_MN']:6.1f} MN fus {s['fusion_TW']:6.0f} TW steps {[round(h['step_pct'], 2) for h in v['history']]}")
    r = o['reference']; rad = r['radiation']
    print('layout', {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r['layout'].items() if k in ('B_T', 'plasma_volume_m3', 'plasma_length_m', 'field_extent_actual', 'drive_length_m')})
    print('f_abs drawn', rad['f_abs_drawn'], 'gap', rad['gap_factor'], 'shield r', rad['shield_radius_needed_m'], 'open sky', rad['raycast']['open_sky_share'])
    for g, v in rad['absorbed'].items():
        print(f"   {g:28s} first {v['first_hit']:.4f} absorbed {v['share_of_fusion']:.2e} {v['W']/1e9:9.1f} GW {v['tier']}")
    print('cage', {k: round(v/1e3, 1) for k, v in r['cage']['items_kg'].items()}, 'W', r['cage']['W_nominal_J'])
    print('drive', {k: round(v/1e3, 1) for k, v in r['drive']['items_kg'].items()})
    print('hot', {k: round(v/1e3, 1) for k, v in r['hot']['masses_kg'].items()}, 'length', round(r['hot']['hot_length_m'], 1), 'p', r['hot']['li_vapour_pressure_MPa'])
    print('path', {k: v for k, v in r['path'].items() if k != 'material'})
    print('ledger eta_noz', o['energy_ledger']['nozzle_efficiency_required'], 'check', o['energy_ledger']['checks'])
    print('tanks', o['tanks']['governing_growth'], o['tanks']['stretch_m'], o['tanks']['low_extension_m'], o['mass_properties']['ship_length_m'])
    for st in o['fiji_states']:
        print('state', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in st.items()})
    for pr in o['profiles']:
        print(pr['profile'], round(pr['total_burn_days'], 1), round(pr['max_g'], 2))
